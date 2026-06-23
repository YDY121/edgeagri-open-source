package com.edgeagri.monitor
import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.edgeagri.monitor.data.MqttRepository
import com.edgeagri.monitor.data.PrefsStore
import com.edgeagri.monitor.data.RepoEvent
import com.edgeagri.monitor.model.AppUiState
import com.edgeagri.monitor.model.BrokerConfig
import com.edgeagri.monitor.model.SensorSnapshot
import com.edgeagri.monitor.model.TrendSample
import com.edgeagri.monitor.model.UserProfile
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
/**
 * App 的业务状态中心。
 * 负责 MQTT 数据订阅、设备控制命令发送、账号登录状态和历史趋势数据整理。
 */
class MainViewModel(application: Application) : AndroidViewModel(application) {
    private val prefsStore = PrefsStore(application)
    private val repository = MqttRepository()
    private var observeJob: Job? = null

    /* UI 统一从 StateFlow 读取状态，保证 Compose 界面和 MQTT 数据同步刷新。 */
    private val _uiState = MutableStateFlow(
        AppUiState(
            brokerConfig = prefsStore.loadBrokerConfig(),
            currentUser = prefsStore.loadCurrentUser(),
            history = prefsStore.loadHistory(),
        )
    )
    val uiState: StateFlow<AppUiState> = _uiState.asStateFlow()

    init {
        val history = _uiState.value.history
        _uiState.update { it.copy(trend = historyToTrend(history)) }
        connect()
    }
    /**
     * 连接树莓派 MQTT Broker，并订阅传感器主题。
     * 连接状态和传感器快照都会转成 AppUiState，供界面实时展示。
     */
    fun connect() {
        observeJob?.cancel()
        val config = _uiState.value.brokerConfig
        _uiState.update { it.copy(isConnecting = true, connectionText = "正在连接 ${config.host}:${config.port}") }
        observeJob = viewModelScope.launch {
            repository.observe(config).collect { event ->
                when (event) {
                    is RepoEvent.Connection -> {
                        _uiState.update {
                            it.copy(
                                isConnecting = !event.connected,
                                connectionText = event.text,
                            )
                        }
                    }

                    is RepoEvent.Snapshot -> {
                        val history = prefsStore.appendHistory(event.snapshot)
                        _uiState.update {
                            // 每收到一条快照，立即更新当前数据、历史列表和趋势曲线。
                            it.copy(
                                snapshot = event.snapshot,
                                history = history,
                                trend = historyToTrend(history),
                                isConnecting = false,
                                messageCounter = it.messageCounter + 1,
                                lastMessageText = "最新同步: ${event.snapshot.timestamp}",
                                connectionText = if (event.snapshot.mqttConnected) {
                                    "与树莓派 Broker 已连接"
                                } else {
                                    "App 已接收数据，后端当前离线自治"
                                },
                            )
                        }
                    }
                }
            }
        }
    }

    /* 保存 MQTT 连接参数后立即重连，便于现场切换树莓派地址或主题。 */
    fun saveBrokerConfig(config: BrokerConfig) {
        prefsStore.saveBrokerConfig(config)
        _uiState.update { it.copy(brokerConfig = config) }
        reconnect()
    }

    /* 手动重连：先关闭旧连接，再按当前配置重新订阅。 */
    fun reconnect() {
        viewModelScope.launch {
            repository.disconnect()
            connect()
        }
    }

    /**
     * 下发设备控制命令。
     * forceOn=true 表示强制开启，false 表示恢复树莓派自动控制。
     */
    fun sendControl(actuator: String, forceOn: Boolean) {
        viewModelScope.launch {
            repository.publishControl(_uiState.value.brokerConfig, actuator, forceOn)
            _uiState.update {
                it.copy(
                    lastMessageText = if (forceOn) {
                        "已发送 $actuator 强制开启命令"
                    } else {
                        "已发送 $actuator 恢复自动命令"
                    }
                )
            }
        }
    }

    /* 本地手机号登录，账号数据保存在 SharedPreferences，适合比赛离线演示。 */
    fun loginWithPhone(phone: String, password: String) {
        val result = prefsStore.loginWithPhone(phone, password)
        result.onSuccess { user ->
            updateUser(user, "手机号登录成功，已进入边缘监控中心")
        }.onFailure { error ->
            _uiState.update { it.copy(authNotice = error.message ?: "登录失败，请检查手机号和密码") }
        }
    }

    /* 注册本地演示账号，并自动写入当前登录状态。 */
    fun registerAccount(phone: String, password: String, name: String) {
        val result = prefsStore.registerPhoneUser(phone, password, name)
        result.onSuccess { user ->
            updateUser(user, "注册成功，已为你创建本地工业监控账号")
        }.onFailure { error ->
            _uiState.update { it.copy(authNotice = error.message ?: "注册失败，请稍后再试") }
        }
    }

    /* 微信快捷登录用于现场快速进入系统，不依赖真实微信 SDK。 */
    fun loginWithWechatDemo() {
        val user = prefsStore.saveWechatDemoUser()
        updateUser(user, "微信快捷登录已进入演示模式")
    }

    /* 退出当前账号，仅清除登录态，不删除历史传感器数据。 */
    fun logout() {
        prefsStore.clearCurrentUser()
        _uiState.update {
            it.copy(
                currentUser = null,
                authNotice = "已退出登录",
            )
        }
    }

    /* 个人中心账号查询，用于展示本机注册账号资料。 */
    fun lookupProfile(phone: String) {
        val normalizedPhone = phone.trim()
        val result = if (normalizedPhone.isBlank()) null else prefsStore.findRegisteredUser(normalizedPhone)
        _uiState.update {
            it.copy(
                profileLookupPhone = normalizedPhone,
                profileLookupResult = result,
                profileLookupNotice = when {
                    normalizedPhone.isBlank() -> "请输入手机号后再查询"
                    result == null -> "本机未找到该注册账号"
                    else -> "已查询到本机账号资料"
                },
            )
        }
    }

    /* ViewModel 销毁时释放 MQTT 连接，避免后台连接残留。 */
    override fun onCleared() {
        super.onCleared()
        viewModelScope.launch {
            repository.disconnect()
        }
    }

    /* 统一保存登录用户并刷新个人中心查询结果。 */
    private fun updateUser(user: UserProfile, message: String) {
        _uiState.update {
            it.copy(
                currentUser = user,
                authNotice = message,
                profileLookupResult = user,
                profileLookupPhone = user.phone,
                profileLookupNotice = "当前已登录账号资料",
            )
        }
    }

    /* 历史数据取最近 40 条用于绘制移动端趋势曲线，避免点位过密影响阅读。 */
    private fun historyToTrend(history: List<SensorSnapshot>): List<TrendSample> {
        return history.takeLast(40).map { snapshot ->
            TrendSample(
                label = snapshot.timestamp.takeLast(8),
                temp = snapshot.temp,
                humi = snapshot.humi,
                soil = snapshot.soilPercent,
                light = snapshot.lightValue,
                gas = snapshot.gasAdc,
                rain = snapshot.rainPercent,
            )
        }
    }
}
