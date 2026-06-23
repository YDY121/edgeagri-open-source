package com.edgeagri.monitor.ui.app

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.DeviceThermostat
import androidx.compose.material.icons.filled.Grass
import androidx.compose.material.icons.filled.LightMode
import androidx.compose.material.icons.filled.PowerSettingsNew
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.SettingsEthernet
import androidx.compose.material.icons.filled.Water
import androidx.compose.material.icons.filled.WaterDrop
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.edgeagri.monitor.model.AppUiState
import com.edgeagri.monitor.ui.theme.EdgeBg
import com.edgeagri.monitor.ui.theme.EdgeBlue
import com.edgeagri.monitor.ui.theme.EdgeBorder
import com.edgeagri.monitor.ui.theme.EdgeGold
import com.edgeagri.monitor.ui.theme.EdgeGoldLight
import com.edgeagri.monitor.ui.theme.EdgeGreen
import com.edgeagri.monitor.ui.theme.EdgeGreenLight
import com.edgeagri.monitor.ui.theme.EdgeMuted
import com.edgeagri.monitor.ui.theme.EdgeOrange
import com.edgeagri.monitor.ui.theme.EdgePrimary
import com.edgeagri.monitor.ui.theme.EdgePrimaryDark
import com.edgeagri.monitor.ui.theme.EdgePrimaryLight
import com.edgeagri.monitor.ui.theme.EdgeRed
import com.edgeagri.monitor.ui.theme.EdgeRedLight
import com.edgeagri.monitor.ui.theme.EdgeSurface1
import com.edgeagri.monitor.ui.theme.EdgeSurface2
import com.edgeagri.monitor.ui.theme.EdgeText

/**
 * 边缘控制首页。
 * 展示实时传感器、MQTT 链路状态、执行器控制按钮和最近趋势曲线。
 */
@Composable
fun DashboardScreen(
    modifier: Modifier,
    uiState: AppUiState,
    onReconnect: () -> Unit,
    onControl: (String, Boolean) -> Unit,
    onOpenConfig: () -> Unit,
    onLogout: () -> Unit,
) {
    LazyColumn(
        modifier = modifier.padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item { Spacer(modifier = Modifier.height(8.dp)) }
        // 顶部标题与快捷操作。
        item { DashboardHeader(uiState, onReconnect, onOpenConfig, onLogout) }
        // MQTT 链路状态。
        item { ConnectionStatusBar(uiState) }
        // 六类核心传感器状态。
        item { SensorGrid(uiState) }
        // 水泵、补光和风扇控制。
        item { ControlPanel(uiState, onControl) }
        // 最近数据趋势。
        item { TrendSection(uiState) }
        item { Spacer(modifier = Modifier.height(24.dp)) }
    }
}

// 仪表盘标题区

/* 显示系统品牌、树莓派在线状态和常用操作按钮。 */
@Composable
private fun DashboardHeader(
    uiState: AppUiState,
    onReconnect: () -> Unit,
    onOpenConfig: () -> Unit,
    onLogout: () -> Unit,
) {
    SectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                BrandMark(size = 46.dp)
                Spacer(modifier = Modifier.width(14.dp))
                Column {
                    Text(
                        "EdgeAgri 控制台",
                        style = MaterialTheme.typography.headlineSmall,
                        color = EdgeText,
                    )
                    Spacer(modifier = Modifier.height(2.dp))
                    Text(
                        if (uiState.snapshot.mqttConnected) "边缘节点在线  数据实时同步"
                        else "等待边缘节点同步",
                        style = MaterialTheme.typography.bodySmall,
                        color = if (uiState.snapshot.mqttConnected) EdgeGreen else EdgeMuted,
                    )
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                HeaderActionButton(Icons.Default.Refresh, EdgePrimary, onClick = onReconnect)
                HeaderActionButton(Icons.Default.SettingsEthernet, EdgeGold, onClick = onOpenConfig)
                HeaderActionButton(Icons.AutoMirrored.Filled.Logout, EdgeRed, onClick = onLogout)
            }
        }
    }
}

/* 顶部圆角图标按钮，用于重连、配置和退出。 */
@Composable
private fun HeaderActionButton(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    accent: Color,
    onClick: () -> Unit,
) {
    Surface(
        modifier = Modifier
            .size(42.dp)
            .clip(RoundedCornerShape(14.dp))
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(14.dp),
        color = accent.copy(alpha = 0.12f),
        border = BorderStroke(1.dp, accent.copy(alpha = 0.2f)),
    ) {
        Box(contentAlignment = Alignment.Center) {
            Icon(icon, contentDescription = null, tint = accent, modifier = Modifier.size(20.dp))
        }
    }
}

// 连接状态条

/* 根据 MQTT 连接状态显示在线/同步中，并展示最新消息计数。 */
@Composable
private fun ConnectionStatusBar(uiState: AppUiState) {
    val connected = uiState.snapshot.mqttConnected
    val statusColor by animateColorAsState(
        if (connected) EdgeGreen else EdgeOrange,
        label = "statusColor",
    )
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = statusColor.copy(alpha = 0.10f),
        border = BorderStroke(1.dp, statusColor.copy(alpha = 0.25f)),
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                PulseDot(color = statusColor, pulseEnabled = connected)
                Spacer(modifier = Modifier.width(10.dp))
                Column {
                    Text(
                        if (connected) "MQTT 已连接" else "正在同步数据",
                        style = MaterialTheme.typography.titleSmall,
                        color = statusColor,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        uiState.lastMessageText,
                        style = MaterialTheme.typography.bodySmall,
                        color = EdgeMuted,
                    )
                }
            }
            Text(
                "消息 #${uiState.messageCounter}",
                style = MaterialTheme.typography.labelSmall,
                color = EdgeMuted,
            )
        }
    }
}

// 传感器状态网格

/* 以 2×3 网格展示空气、土壤、光照、烟雾和雨滴数据。 */
@Composable
private fun SensorGrid(uiState: AppUiState) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            SensorCard(
                modifier = Modifier.weight(1f),
                title = "空气温度",
                value = uiState.snapshot.temp?.let { "${it}℃" } ?: "--",
                icon = Icons.Default.DeviceThermostat,
                accent = EdgePrimary,
                subtitle = "实时监测",
            )
            SensorCard(
                modifier = Modifier.weight(1f),
                title = "空气湿度",
                value = uiState.snapshot.humi?.let { "${it}%" } ?: "--",
                icon = Icons.Default.WaterDrop,
                accent = EdgeGreen,
                subtitle = "实时监测",
            )
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            SensorCard(
                modifier = Modifier.weight(1f),
                title = "土壤湿度",
                value = "${uiState.snapshot.soilPercent}%",
                icon = Icons.Default.Grass,
                accent = EdgeGold,
                subtitle = "实时监测",
            )
            SensorCard(
                modifier = Modifier.weight(1f),
                title = "光照强度",
                value = "${uiState.snapshot.lightValue}",
                icon = Icons.Default.LightMode,
                accent = EdgeOrange,
                subtitle = "ADC 原始值",
            )
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            SensorCard(
                modifier = Modifier.weight(1f),
                title = "烟雾数值",
                value = "${uiState.snapshot.gasAdc}",
                icon = Icons.Default.Warning,
                accent = EdgeRed,
                subtitle = if (uiState.snapshot.gasAlarmActive) "⚠ 告警" else "正常",
            )
            SensorCard(
                modifier = Modifier.weight(1f),
                title = "雨滴状态",
                value = if (uiState.snapshot.rainStatus == 0) "降雨" else "无雨",
                icon = Icons.Default.WaterDrop,
                accent = EdgeBlue,
                subtitle = "${uiState.snapshot.rainPercent}%",
            )
        }
    }
}

/* 单个传感器卡片，包含图标、主数值、单位/状态和装饰进度条。 */
@Composable
private fun SensorCard(
    modifier: Modifier,
    title: String,
    value: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    accent: Color,
    subtitle: String,
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(20.dp),
        color = accent.copy(alpha = 0.10f),
        border = BorderStroke(1.dp, accent.copy(alpha = 0.25f)),
        tonalElevation = 1.dp,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .background(
                    Brush.verticalGradient(
                        listOf(accent.copy(alpha = 0.08f), Color.Transparent)
                    )
                )
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(
                    shape = CircleShape,
                    color = accent.copy(alpha = 0.18f),
                    modifier = Modifier.size(34.dp),
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Icon(icon, contentDescription = null, tint = accent, modifier = Modifier.size(18.dp))
                    }
                }
                Spacer(modifier = Modifier.width(10.dp))
                Text(title, style = MaterialTheme.typography.bodySmall, color = EdgeMuted)
            }
            Row(verticalAlignment = Alignment.Bottom) {
                Text(
                    value,
                    style = MaterialTheme.typography.headlineMedium,
                    fontWeight = FontWeight.Bold,
                    color = accent,
                )
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    subtitle,
                    style = MaterialTheme.typography.labelSmall,
                    color = accent.copy(alpha = 0.7f),
                    modifier = Modifier.padding(bottom = 4.dp),
                )
            }
            LinearProgressIndicator(
                // 该进度条用于视觉活性提示，不参与业务判断。
                progress = { accent.hashCode() % 100 / 100f },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(3.dp)
                    .clip(RoundedCornerShape(99.dp)),
                color = accent,
                trackColor = accent.copy(alpha = 0.10f),
            )
        }
    }
}

// 设备控制区

/* 下发手动常开或恢复自动控制命令，控制状态来自树莓派回传的 manualModes。 */
@Composable
private fun ControlPanel(uiState: AppUiState, onControl: (String, Boolean) -> Unit) {
    SectionCard {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("设备控制", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
            Surface(
                shape = RoundedCornerShape(12.dp),
                color = if (uiState.snapshot.mqttConnected) EdgeGreen.copy(alpha = 0.10f)
                else EdgeOrange.copy(alpha = 0.10f),
            ) {
                Text(
                    if (uiState.snapshot.mqttConnected) "就绪" else "离线",
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                    style = MaterialTheme.typography.labelSmall,
                    color = if (uiState.snapshot.mqttConnected) EdgeGreen else EdgeOrange,
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            ControlButton(
                modifier = Modifier.weight(1f),
                title = "灌溉水泵",
                icon = Icons.Default.Water,
                accent = EdgePrimary,
                active = uiState.snapshot.manualModes["water_pump"] == "FORCE_ON",
                running = uiState.snapshot.actuators["water_pump"] == true,
                onClick = { onControl("water_pump", uiState.snapshot.manualModes["water_pump"] != "FORCE_ON") },
            )
            ControlButton(
                modifier = Modifier.weight(1f),
                title = "补光紫外线",
                icon = Icons.Default.LightMode,
                accent = EdgeGold,
                active = uiState.snapshot.manualModes["light_strip"] == "FORCE_ON",
                running = uiState.snapshot.actuators["light_strip"] == true,
                onClick = {
                    onControl("light_strip", uiState.snapshot.manualModes["light_strip"] != "FORCE_ON")
                },
            )
            ControlButton(
                modifier = Modifier.weight(1f),
                title = "散热风扇",
                icon = Icons.Default.PowerSettingsNew,
                accent = EdgeGreen,
                active = uiState.snapshot.manualModes["fan"] == "FORCE_ON",
                running = uiState.snapshot.actuators["fan"] == true,
                onClick = { onControl("fan", uiState.snapshot.manualModes["fan"] != "FORCE_ON") },
            )
        }
    }
}

/* 执行器按钮：active 表示手动常开，running 表示树莓派当前实际输出。 */
@Composable
private fun ControlButton(
    modifier: Modifier,
    title: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    accent: Color,
    active: Boolean,
    running: Boolean,
    onClick: () -> Unit,
) {
    val bgAlpha by animateFloatAsState(if (active) 0.22f else 0.08f, label = "bgAlpha")
    val borderAlpha by animateFloatAsState(if (active) 0.55f else 0.20f, label = "borderAlpha")

    Surface(
        modifier = modifier.clickable(onClick = onClick),
        shape = RoundedCornerShape(22.dp),
        color = accent.copy(alpha = bgAlpha),
        border = BorderStroke(1.5f.dp, accent.copy(alpha = borderAlpha)),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = 16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            // 圆形图标区。
            Box(
                modifier = Modifier
                    .size(56.dp)
                    .clip(CircleShape)
                    .background(
                        Brush.radialGradient(
                            listOf(
                                accent.copy(alpha = if (active) 0.95f else 0.45f),
                                accent.copy(alpha = 0.10f),
                            )
                        )
                    ),
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    icon,
                    contentDescription = null,
                    tint = if (active) EdgeBg else accent,
                    modifier = Modifier.size(26.dp),
                )
            }
            // 状态文案。
            Text(title, style = MaterialTheme.typography.titleSmall, color = EdgeText, textAlign = TextAlign.Center)
            Surface(
                shape = RoundedCornerShape(8.dp),
                color = if (running) EdgeGreen.copy(alpha = 0.15f) else Color.White.copy(alpha = 0.05f),
            ) {
                Text(
                    if (active) "手动常开" else if (running) "运行中" else "自动判定",
                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 2.dp),
                    style = MaterialTheme.typography.labelSmall,
                    color = if (active) accent else if (running) EdgeGreen else EdgeMuted,
                )
            }
        }
    }
}

// 趋势曲线区

/* 将最近 40 条历史记录分组展示为环境曲线和辅助传感器曲线。 */
@Composable
private fun TrendSection(uiState: AppUiState) {
    SectionCard {
        Text("历史趋势", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
        Text("传感器数据曲线 · 近 40 条记录", style = MaterialTheme.typography.bodySmall, color = EdgeMuted)

        ChartCard(
            title = "环境曲线",
            subtitle = "温度 · 湿度 · 土壤",
            lines = listOf(
                ChartLine(uiState.trend.mapNotNull { it.temp }, EdgePrimary),
                ChartLine(uiState.trend.mapNotNull { it.humi }, EdgeGreen),
                ChartLine(uiState.trend.map { it.soil }, EdgeGold),
            ),
        )

        ChartCard(
            title = "光照 · 烟雾 · 雨滴",
            subtitle = "辅助传感器数据",
            lines = listOf(
                ChartLine(uiState.trend.map { it.light.toFloat() }, EdgeOrange),
                ChartLine(uiState.trend.map { it.gas.toFloat() }, EdgeRed),
                ChartLine(uiState.trend.map { it.rain }, EdgeBlue),
            ),
        )
    }
}
