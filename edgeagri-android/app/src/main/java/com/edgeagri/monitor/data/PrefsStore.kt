package com.edgeagri.monitor.data

import android.content.Context
import com.edgeagri.monitor.model.BrokerConfig
import com.edgeagri.monitor.model.SensorSnapshot
import com.edgeagri.monitor.model.UserProfile
import org.json.JSONArray
import org.json.JSONObject

/**
 * 本地持久化存储。
 * 保存 MQTT 配置、登录账号、当前用户和最近历史数据，保证无网络场景下也能完成演示。
 */
class PrefsStore(context: Context) {
    private val prefs = context.getSharedPreferences("edgeagri_monitor", Context.MODE_PRIVATE)

    /* 读取 MQTT Broker 配置，默认值可直接连接常见树莓派局域网地址后再手动修改。 */
    fun loadBrokerConfig(): BrokerConfig {
        return BrokerConfig(
            host = prefs.getString("host", "192.168.1.100") ?: "192.168.1.100",
            port = prefs.getInt("port", 1883),
            clientId = prefs.getString("clientId", "edgeagri_android") ?: "edgeagri_android",
            username = prefs.getString("username", "") ?: "",
            password = prefs.getString("password", "") ?: "",
            sensorTopic = prefs.getString("sensorTopic", "sensor/data") ?: "sensor/data",
            controlTopic = prefs.getString("controlTopic", "control/command") ?: "control/command",
        )
    }

    /* 保存用户在设置弹窗中填写的 MQTT 参数。 */
    fun saveBrokerConfig(config: BrokerConfig) {
        prefs.edit()
            .putString("host", config.host)
            .putInt("port", config.port)
            .putString("clientId", config.clientId)
            .putString("username", config.username)
            .putString("password", config.password)
            .putString("sensorTopic", config.sensorTopic)
            .putString("controlTopic", config.controlTopic)
            .apply()
    }

    /* 注册手机号账号，账号仅保存在本机，便于比赛现场离线登录。 */
    fun registerPhoneUser(phone: String, password: String, name: String): Result<UserProfile> {
        val normalizedPhone = phone.trim()
        val normalizedName = name.trim()
        if (normalizedPhone.length < 6 || password.length < 6 || normalizedName.isBlank()) {
            return Result.failure(IllegalArgumentException("请填写有效的手机号、姓名和至少 6 位密码"))
        }

        val accounts = loadAccounts().toMutableList()
        if (accounts.any { it.phone == normalizedPhone }) {
            return Result.failure(IllegalStateException("该手机号已注册"))
        }

        val user = UserProfile(
            phone = normalizedPhone,
            name = normalizedName,
            school = "智慧农业创新团队",
            department = "树莓派5边缘计算项目组",
            role = "农业设备管理员",
            loginType = "PHONE",
        )
        accounts += LocalAccount(user = user, password = password)
        saveAccounts(accounts)
        saveCurrentUser(user)
        return Result.success(user)
    }

    /* 手机号登录，校验本机保存的账号和密码。 */
    fun loginWithPhone(phone: String, password: String): Result<UserProfile> {
        val account = loadAccounts().firstOrNull { it.phone == phone.trim() }
            ?: return Result.failure(IllegalStateException("未找到该手机号，请先注册"))
        if (account.password != password) {
            return Result.failure(IllegalStateException("密码不正确"))
        }
        saveCurrentUser(account.user)
        return Result.success(account.user)
    }

    /* 快捷演示账号，不依赖第三方登录 SDK。 */
    fun saveWechatDemoUser(): UserProfile {
        val profile = UserProfile(
            phone = "WX-${System.currentTimeMillis().toString().takeLast(8)}",
            name = "微信访客",
            school = "智慧农业创新团队",
            department = "树莓派5边缘计算项目组",
            role = "演示账号",
            loginType = "WECHAT_DEMO",
        )
        saveCurrentUser(profile)
        return profile
    }

    /* 读取当前登录用户，解析失败时返回 null，避免异常影响启动。 */
    fun loadCurrentUser(): UserProfile? {
        val raw = prefs.getString(KEY_CURRENT_USER, null) ?: return null
        return runCatching { jsonToUser(JSONObject(raw)) }.getOrNull()
    }

    /* 保存当前登录用户。 */
    fun saveCurrentUser(user: UserProfile) {
        prefs.edit().putString(KEY_CURRENT_USER, userToJson(user).toString()).apply()
    }

    /* 清除登录态。 */
    fun clearCurrentUser() {
        prefs.edit().remove(KEY_CURRENT_USER).apply()
    }

    /* 根据手机号查询本机注册账号。 */
    fun findRegisteredUser(phone: String): UserProfile? {
        val normalizedPhone = phone.trim()
        return loadAccounts().firstOrNull { it.phone == normalizedPhone }?.user
    }

    /* 加载历史传感器快照，用于历史列表和曲线展示。 */
    fun loadHistory(): List<SensorSnapshot> {
        val raw = prefs.getString(KEY_HISTORY, null) ?: return emptyList()
        return runCatching {
            val array = JSONArray(raw)
            buildList {
                for (index in 0 until array.length()) {
                    add(jsonToSnapshot(array.getJSONObject(index)))
                }
            }
        }.getOrElse { emptyList() }
    }

    /* 追加一条历史记录，并限制最大数量，避免本地存储持续膨胀。 */
    fun appendHistory(snapshot: SensorSnapshot, maxItems: Int = 240): List<SensorSnapshot> {
        val next = (loadHistory() + snapshot).takeLast(maxItems)
        saveHistory(next)
        return next
    }

    /* 以下 JSON 转换方法负责把数据模型写入 SharedPreferences。 */
    private fun saveHistory(history: List<SensorSnapshot>) {
        val array = JSONArray()
        history.forEach { array.put(snapshotToJson(it)) }
        prefs.edit().putString(KEY_HISTORY, array.toString()).apply()
    }

    private fun loadAccounts(): List<LocalAccount> {
        val raw = prefs.getString(KEY_ACCOUNTS, null) ?: return emptyList()
        return runCatching {
            val array = JSONArray(raw)
            buildList {
                for (index in 0 until array.length()) {
                    val item = array.getJSONObject(index)
                    add(
                        LocalAccount(
                            user = jsonToUser(item.getJSONObject("user")),
                            password = item.optString("password", ""),
                        )
                    )
                }
            }
        }.getOrElse { emptyList() }
    }

    private fun saveAccounts(accounts: List<LocalAccount>) {
        val array = JSONArray()
        accounts.forEach { account ->
            array.put(
                JSONObject()
                    .put("user", userToJson(account.user))
                    .put("password", account.password)
            )
        }
        prefs.edit().putString(KEY_ACCOUNTS, array.toString()).apply()
    }

    private fun userToJson(user: UserProfile): JSONObject {
        return JSONObject()
            .put("phone", user.phone)
            .put("name", user.name)
            .put("school", user.school)
            .put("department", user.department)
            .put("role", user.role)
            .put("loginType", user.loginType)
    }

    private fun jsonToUser(json: JSONObject): UserProfile {
        return UserProfile(
            phone = json.optString("phone", ""),
            name = json.optString("name", ""),
            school = json.optString("school", "智慧农业创新团队"),
            department = json.optString("department", "树莓派5边缘计算项目组"),
            role = json.optString("role", "农业设备管理员"),
            loginType = json.optString("loginType", "PHONE"),
        )
    }

    private fun snapshotToJson(snapshot: SensorSnapshot): JSONObject {
        return JSONObject()
            .put("timestamp", snapshot.timestamp)
            .put("uptimeSeconds", snapshot.uptimeSeconds)
            .put("mqttConnected", snapshot.mqttConnected)
            .put("historyCount", snapshot.historyCount)
            .put("controlCycleMs", snapshot.controlCycleMs.toDouble())
            .put("temp", snapshot.temp?.toDouble() ?: JSONObject.NULL)
            .put("humi", snapshot.humi?.toDouble() ?: JSONObject.NULL)
            .put("soilPercent", snapshot.soilPercent.toDouble())
            .put("lightValue", snapshot.lightValue)
            .put("gasAdc", snapshot.gasAdc)
            .put("rainPercent", snapshot.rainPercent.toDouble())
            .put("rainStatus", snapshot.rainStatus)
            .put("gasAlarmActive", snapshot.gasAlarmActive)
            .put("actuators", JSONObject(snapshot.actuators))
            .put("manualModes", JSONObject(snapshot.manualModes))
            .put("actuatorReasons", JSONObject(snapshot.actuatorReasons))
            .put("rules", JSONArray(snapshot.rules))
    }

    private fun jsonToSnapshot(json: JSONObject): SensorSnapshot {
        return SensorSnapshot(
            timestamp = json.optString("timestamp", "--"),
            uptimeSeconds = json.optInt("uptimeSeconds", 0),
            mqttConnected = json.optBoolean("mqttConnected", false),
            historyCount = json.optInt("historyCount", 0),
            controlCycleMs = json.optDouble("controlCycleMs", 0.0).toFloat(),
            temp = json.optFloatOrNull("temp"),
            humi = json.optFloatOrNull("humi"),
            soilPercent = json.optDouble("soilPercent", 0.0).toFloat(),
            lightValue = json.optInt("lightValue", 0),
            gasAdc = json.optInt("gasAdc", 0),
            rainPercent = json.optDouble("rainPercent", 0.0).toFloat(),
            rainStatus = json.optInt("rainStatus", 1),
            gasAlarmActive = json.optBoolean("gasAlarmActive", false),
            actuators = json.optJSONObject("actuators").toBooleanMap(),
            manualModes = json.optJSONObject("manualModes").toStringMap(),
            actuatorReasons = json.optJSONObject("actuatorReasons").toStringMap(),
            rules = json.optJSONArray("rules").toStringList(),
        )
    }

    private data class LocalAccount(
        val user: UserProfile,
        val password: String,
    ) {
        val phone: String
            get() = user.phone
    }

    private companion object {
        const val KEY_CURRENT_USER = "current_user"
        const val KEY_ACCOUNTS = "accounts"
        const val KEY_HISTORY = "history"
    }
}

private fun JSONObject.optFloatOrNull(key: String): Float? {
    if (isNull(key)) return null
    val value = opt(key) ?: return null
    return when (value) {
        is Number -> value.toFloat()
        else -> value.toString().toFloatOrNull()
    }
}

private fun JSONObject?.toBooleanMap(): Map<String, Boolean> {
    if (this == null) return emptyMap()
    return keys().asSequence().associateWith { optBoolean(it, false) }
}

private fun JSONObject?.toStringMap(): Map<String, String> {
    if (this == null) return emptyMap()
    return keys().asSequence().associateWith { optString(it, "") }
}

private fun JSONArray?.toStringList(): List<String> {
    if (this == null) return emptyList()
    return buildList {
        for (index in 0 until length()) {
            add(optString(index))
        }
    }
}
