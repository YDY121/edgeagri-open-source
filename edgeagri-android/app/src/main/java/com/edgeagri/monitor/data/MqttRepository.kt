package com.edgeagri.monitor.data

import android.util.Log
import com.edgeagri.monitor.model.BrokerConfig
import com.edgeagri.monitor.model.SensorSnapshot
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.withContext
import org.eclipse.paho.client.mqttv3.IMqttActionListener
import org.eclipse.paho.client.mqttv3.IMqttDeliveryToken
import org.eclipse.paho.client.mqttv3.MqttAsyncClient
import org.eclipse.paho.client.mqttv3.MqttCallback
import org.eclipse.paho.client.mqttv3.MqttConnectOptions
import org.eclipse.paho.client.mqttv3.MqttException
import org.eclipse.paho.client.mqttv3.MqttMessage
import org.eclipse.paho.client.mqttv3.persist.MemoryPersistence
import org.json.JSONArray
import org.json.JSONObject
import java.nio.charset.StandardCharsets
import java.util.UUID

/**
 * MQTT 通信仓库。
 * 负责连接树莓派 Broker、订阅传感器数据主题，并向控制主题发布执行器命令。
 */
class MqttRepository(
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
) {
    private var client: MqttAsyncClient? = null

    /**
     * 建立 MQTT 订阅流。
     * callbackFlow 将 Paho 的回调事件转换为 Kotlin Flow，便于 ViewModel 统一收集。
     */
    fun observe(config: BrokerConfig): Flow<RepoEvent> = callbackFlow {
        val serverUri = "tcp://${config.host}:${config.port}"
        val actualClientId = "${config.clientId}_${UUID.randomUUID().toString().takeLast(6)}"
        val mqttClient = MqttAsyncClient(serverUri, actualClientId, MemoryPersistence())
        client = mqttClient

        val options = MqttConnectOptions().apply {
            isAutomaticReconnect = true
            isCleanSession = true
            connectionTimeout = 8
            keepAliveInterval = 20
            if (config.username.isNotBlank()) userName = config.username
            if (config.password.isNotBlank()) password = config.password.toCharArray()
        }

        mqttClient.setCallback(object : MqttCallback {
            override fun connectionLost(cause: Throwable?) {
                trySend(RepoEvent.Connection("连接中断: ${cause?.message ?: "未知原因"}", false))
            }

            override fun messageArrived(topic: String?, message: MqttMessage?) {
                val text = message?.payload?.toString(StandardCharsets.UTF_8) ?: return
                try {
                    // 树莓派端发布 JSON 快照，App 在这里解析为统一的 SensorSnapshot。
                    val snapshot = parseSnapshot(JSONObject(text))
                    trySend(RepoEvent.Snapshot(snapshot))
                } catch (e: Exception) {
                    Log.e("EdgeAgri", "parse mqtt payload failed", e)
                    trySend(RepoEvent.Connection("收到数据但解析失败", mqttClient.isConnected))
                }
            }

            override fun deliveryComplete(token: IMqttDeliveryToken?) = Unit
        })

        trySend(RepoEvent.Connection("正在连接树莓派 MQTT...", false))

        try {
            mqttClient.connect(options, null, object : IMqttActionListener {
                override fun onSuccess(asyncActionToken: org.eclipse.paho.client.mqttv3.IMqttToken?) {
                    trySend(RepoEvent.Connection("MQTT 已连接", true))
                    mqttClient.subscribe(config.sensorTopic, 1)
                }

                override fun onFailure(
                    asyncActionToken: org.eclipse.paho.client.mqttv3.IMqttToken?,
                    exception: Throwable?,
                ) {
                    trySend(RepoEvent.Connection("连接失败: ${exception?.message ?: "未知错误"}", false))
                }
            })
        } catch (e: MqttException) {
            trySend(RepoEvent.Connection("连接异常: ${e.message}", false))
        }

        awaitClose {
            try {
                if (mqttClient.isConnected) mqttClient.disconnect()
            } catch (_: Exception) {
            }
            try {
                mqttClient.close()
            } catch (_: Exception) {
            }
        }
    }

    /* 发布执行器控制命令，payload 与树莓派控制端保持 actuator + mode 的结构。 */
    suspend fun publishControl(config: BrokerConfig, actuator: String, forceOn: Boolean) {
        withContext(ioDispatcher) {
            val mqttClient = client ?: return@withContext
            if (!mqttClient.isConnected) return@withContext
            val payload = JSONObject()
                .put("actuator", actuator)
                .put("mode", if (forceOn) "FORCE_ON" else "AUTO")
                .toString()

            mqttClient.publish(config.controlTopic, MqttMessage(payload.toByteArray(StandardCharsets.UTF_8)).apply {
                qos = 1
                isRetained = false
            })
        }
    }

    /* 主动断开并释放 Paho 客户端。 */
    suspend fun disconnect() {
        withContext(ioDispatcher) {
            val mqttClient = client ?: return@withContext
            try {
                if (mqttClient.isConnected) mqttClient.disconnect()
            } catch (_: Exception) {
            }
            try {
                mqttClient.close()
            } catch (_: Exception) {
            }
        }
    }

    /* 将树莓派 JSON 状态快照映射为移动端数据模型。 */
    private fun parseSnapshot(json: JSONObject): SensorSnapshot {
        return SensorSnapshot(
            timestamp = json.optString("timestamp", "--"),
            uptimeSeconds = json.optInt("uptime_seconds", 0),
            mqttConnected = json.optBoolean("mqtt_connected", false),
            historyCount = json.optInt("history_count", 0),
            controlCycleMs = json.optDouble("control_cycle_ms", 0.0).toFloat(),
            temp = json.optDoubleOrNull("temp")?.toFloat(),
            humi = json.optDoubleOrNull("humi")?.toFloat(),
            soilPercent = json.optDouble("soil_percent", 0.0).toFloat(),
            lightValue = json.optInt("light_value", 0),
            gasAdc = json.optInt("gas_adc", 0),
            rainPercent = json.optDouble("rain_percent", 0.0).toFloat(),
            rainStatus = json.optInt("rain_status", 1),
            gasAlarmActive = json.optBoolean("gas_alarm_active", false),
            actuators = json.optJSONObject("actuators").toBooleanMap(),
            manualModes = json.optJSONObject("manual_modes").toStringMap(),
            actuatorReasons = json.optJSONObject("actuator_reasons").toStringMap(),
            rules = json.optJSONArray("rules").toStringList(),
        )
    }
}

/* 仓库向 ViewModel 输出的两类事件：连接状态和传感器快照。 */
sealed interface RepoEvent {
    data class Connection(val text: String, val connected: Boolean) : RepoEvent
    data class Snapshot(val snapshot: SensorSnapshot) : RepoEvent
}

/* 以下扩展函数用于兼容树莓派端可选字段，字段缺失时返回安全默认值。 */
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

private fun JSONObject.optDoubleOrNull(key: String): Double? {
    if (isNull(key)) return null
    val value = opt(key) ?: return null
    return when (value) {
        is Number -> value.toDouble()
        else -> value.toString().toDoubleOrNull()
    }
}
