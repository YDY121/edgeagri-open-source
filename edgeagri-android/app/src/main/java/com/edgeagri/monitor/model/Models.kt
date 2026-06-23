package com.edgeagri.monitor.model

/* 底部导航页签。 */
enum class MainTab(val label: String) {
    DASHBOARD("边缘控制"),
    HISTORY("历史数据"),
    PROFILE("个人中心"),
}

/* 登录页签。 */
enum class AuthPane(val label: String) {
    LOGIN("手机号登录"),
    REGISTER("用户注册"),
}

/* 历史曲线可选指标，并提供从传感器快照读取数值的方法。 */
enum class HistoryMetric(val label: String, val unit: String) {
    TEMP("空气温度", "℃"),
    HUMI("空气湿度", "%"),
    SOIL("土壤湿度", "%"),
    LIGHT("光照强度", ""),
    GAS("烟雾原始值", ""),
    RAIN("雨滴状态", "%");

    fun read(snapshot: SensorSnapshot): Float? {
        return when (this) {
            TEMP -> snapshot.temp
            HUMI -> snapshot.humi
            SOIL -> snapshot.soilPercent
            LIGHT -> snapshot.lightValue.toFloat()
            GAS -> snapshot.gasAdc.toFloat()
            RAIN -> snapshot.rainPercent
        }
    }
}

/* MQTT Broker 连接配置，对应树莓派端 Mosquitto 服务和主题名称。 */
data class BrokerConfig(
    val host: String = "192.168.1.100",
    val port: Int = 1883,
    val clientId: String = "edgeagri_android",
    val username: String = "",
    val password: String = "",
    val sensorTopic: String = "sensor/data",
    val controlTopic: String = "control/command",
)

/* 本地账号资料，用于登录状态、个人中心和演示身份展示。 */
data class UserProfile(
    val phone: String,
    val name: String,
    val school: String = "智慧农业创新团队",
    val department: String = "树莓派5边缘计算项目组",
    val role: String = "系统管理员",
    val loginType: String = "PHONE",
)

/* 树莓派发布的一帧传感器与执行器状态快照。 */
data class SensorSnapshot(
    val timestamp: String = "--",
    val uptimeSeconds: Int = 0,
    val mqttConnected: Boolean = false,
    val historyCount: Int = 0,
    val controlCycleMs: Float = 0f,
    val temp: Float? = null,
    val humi: Float? = null,
    val soilPercent: Float = 0f,
    val lightValue: Int = 0,
    val gasAdc: Int = 0,
    val rainPercent: Float = 0f,
    val rainStatus: Int = 1,
    val gasAlarmActive: Boolean = false,
    val actuators: Map<String, Boolean> = emptyMap(),
    val manualModes: Map<String, String> = emptyMap(),
    val actuatorReasons: Map<String, String> = emptyMap(),
    val rules: List<String> = emptyList(),
)

/* 移动端趋势曲线数据点，来自历史快照压缩后的展示数据。 */
data class TrendSample(
    val label: String,
    val temp: Float?,
    val humi: Float?,
    val soil: Float,
    val light: Int,
    val gas: Int,
    val rain: Float,
)

/* 执行器控制按钮的 UI 描述。 */
data class ActuatorUi(
    val id: String,
    val title: String,
    val pin: String,
    val icon: String,
)

/* Compose 界面的完整状态集合，所有页面共享同一个状态源。 */
data class AppUiState(
    val brokerConfig: BrokerConfig = BrokerConfig(),
    val currentUser: UserProfile? = null,
    val snapshot: SensorSnapshot = SensorSnapshot(),
    val history: List<SensorSnapshot> = emptyList(),
    val trend: List<TrendSample> = emptyList(),
    val connectionText: String = "未连接",
    val lastMessageText: String = "等待树莓派数据",
    val authNotice: String = "请先登录后再进入系统",
    val profileLookupPhone: String = "",
    val profileLookupResult: UserProfile? = null,
    val profileLookupNotice: String = "输入手机号可查询本机已注册账号",
    val isConnecting: Boolean = false,
    val messageCounter: Int = 0,
)
