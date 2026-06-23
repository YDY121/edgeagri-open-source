package com.edgeagri.monitor.ui.app

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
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
import androidx.compose.material.icons.automirrored.filled.ManageSearch
import androidx.compose.material.icons.filled.Hub
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.SettingsEthernet
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.edgeagri.monitor.model.AppUiState
import com.edgeagri.monitor.model.HistoryMetric
import com.edgeagri.monitor.ui.theme.EdgeBg
import com.edgeagri.monitor.ui.theme.EdgeBlue
import com.edgeagri.monitor.ui.theme.EdgeBorder
import com.edgeagri.monitor.ui.theme.EdgeGold
import com.edgeagri.monitor.ui.theme.EdgeGreen
import com.edgeagri.monitor.ui.theme.EdgeHint
import com.edgeagri.monitor.ui.theme.EdgeLine
import com.edgeagri.monitor.ui.theme.EdgeMuted
import com.edgeagri.monitor.ui.theme.EdgeOrange
import com.edgeagri.monitor.ui.theme.EdgePrimary
import com.edgeagri.monitor.ui.theme.EdgePrimaryDark
import com.edgeagri.monitor.ui.theme.EdgeRed
import com.edgeagri.monitor.ui.theme.EdgeSurface1
import com.edgeagri.monitor.ui.theme.EdgeSurface2
import com.edgeagri.monitor.ui.theme.EdgeSurfaceGlass
import com.edgeagri.monitor.ui.theme.EdgeText

// 历史数据页

/**
 * 历史数据中心。
 * 支持按指标切换曲线、按时间关键字筛选，并展示本机缓存的历史快照。
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun HistoryScreen(
    modifier: Modifier,
    uiState: AppUiState,
) {
    var selectedMetric by rememberSaveable { mutableStateOf(HistoryMetric.TEMP.name) }
    var keyword by rememberSaveable { mutableStateOf("") }
    val metric = HistoryMetric.valueOf(selectedMetric)
    val filteredHistory = uiState.history.asReversed().filter { snapshot ->
        keyword.isBlank() ||
            snapshot.timestamp.contains(keyword, ignoreCase = true) ||
            metric.label.contains(keyword, ignoreCase = true)
    }

    LazyColumn(
        modifier = modifier.padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item { Spacer(modifier = Modifier.height(8.dp)) }

        // 概览与筛选卡片。
        item {
            SectionCard {
                Text("历史数据中心", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                Text(
                    "面向答辩和现场运维，支持本机缓存的传感器历史记录筛选与趋势回看。",
                    style = MaterialTheme.typography.bodySmall,
                    color = EdgeMuted,
                )

                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "历史样本",
                        value = "${uiState.history.size} 条",
                        accent = EdgePrimary,
                    )
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "链路状态",
                        value = uiState.connectionText,
                        accent = if (uiState.snapshot.mqttConnected) EdgeGreen else EdgeOrange,
                    )
                }

                // 指标筛选标签。
                Text("筛选指标", style = MaterialTheme.typography.labelMedium, color = EdgeHint)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    HistoryMetric.values().forEach { item ->
                        val isSelected = selectedMetric == item.name
                        val metricColor = metricColor(item)
                        Surface(
                            modifier = Modifier
                                .clip(RoundedCornerShape(20.dp))
                                .clickable { selectedMetric = item.name },
                            shape = RoundedCornerShape(20.dp),
                            color = if (isSelected) metricColor.copy(alpha = 0.25f) else EdgeSurfaceGlass,
                            border = BorderStroke(
                                1.dp,
                                if (isSelected) metricColor.copy(alpha = 0.5f) else EdgeLine,
                            ),
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 14.dp, vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                if (isSelected) {
                                    Box(
                                        modifier = Modifier
                                            .size(6.dp)
                                            .clip(CircleShape)
                                            .background(metricColor),
                                    )
                                    Spacer(modifier = Modifier.width(6.dp))
                                }
                                Text(
                                    item.label,
                                    style = MaterialTheme.typography.labelMedium,
                                    color = if (isSelected) metricColor else EdgeMuted,
                                    fontWeight = if (isSelected) FontWeight.SemiBold else FontWeight.Normal,
                                )
                            }
                        }
                    }
                }

                // 时间关键字检索。
                OutlinedTextField(
                    value = keyword,
                    onValueChange = { keyword = it },
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("按时间关键字检索，例如 20:15 或 2026-04") },
                    leadingIcon = {
                        Icon(Icons.Default.Search, contentDescription = null, tint = EdgePrimary, modifier = Modifier.size(20.dp))
                    },
                    singleLine = true,
                    shape = RoundedCornerShape(16.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = Color.White.copy(alpha = 0.05f),
                        unfocusedContainerColor = Color.White.copy(alpha = 0.03f),
                        focusedBorderColor = EdgePrimary,
                        unfocusedBorderColor = EdgeLine,
                        focusedLabelColor = EdgePrimary,
                        unfocusedLabelColor = EdgeHint,
                        cursorColor = EdgePrimary,
                    ),
                )

                // 当前筛选条件下的快速统计。
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "当前指标",
                        value = metric.label,
                        accent = EdgePrimary,
                    )
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "最新读数",
                        value = filteredHistory.firstOrNull()?.let { metric.read(it)?.let { v -> "$v${metric.unit}" } } ?: "--",
                        accent = EdgeGold,
                    )
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "匹配数",
                        value = "${filteredHistory.size} 条",
                        accent = EdgeGreen,
                    )
                }
            }
        }

        // 单指标趋势曲线。
        item {
            SectionCard {
                Text("指标趋势回放", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                ChartCard(
                    title = metric.label,
                    subtitle = "最近 ${minOf(36, filteredHistory.size)} 条记录",
                    lines = listOf(
                        ChartLine(
                            filteredHistory.take(36).asReversed().mapNotNull { metric.read(it) },
                            metricColor(metric),
                        )
                    ),
                )
            }
        }

        // 历史记录明细。
        item {
            SectionCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text("历史明细", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = EdgePrimary.copy(alpha = 0.08f),
                    ) {
                        Text(
                            "共 ${filteredHistory.size} 条",
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                            style = MaterialTheme.typography.labelSmall,
                            color = EdgePrimary,
                        )
                    }
                }
                Text("下方记录均来自本机真实缓存样本。", style = MaterialTheme.typography.bodySmall, color = EdgeMuted)

                if (filteredHistory.isEmpty()) {
                    EmptyState("没有匹配到历史数据，请调整关键字或稍后等待更多样本。")
                } else {
                    filteredHistory.take(30).forEach { snapshot ->
                        HistoryRecordCard(
                            snapshot = snapshot,
                            title = metric.label,
                            value = snapshot.let {
                                metric.read(it)?.let { v -> "$v${metric.unit}" } ?: "--"
                            },
                        )
                    }
                }
            }
        }
        item { Spacer(modifier = Modifier.height(24.dp)) }
    }
}

// 个人中心页

/**
 * 个人中心。
 * 提供账号资料、手机号查询、MQTT 参数查看/配置和退出登录入口。
 */
@Composable
fun ProfileScreen(
    modifier: Modifier,
    uiState: AppUiState,
    onOpenConfig: () -> Unit,
    onReconnect: () -> Unit,
    onLookupProfile: (String) -> Unit,
    onLogout: () -> Unit,
) {
    var lookupPhone by rememberSaveable(uiState.profileLookupPhone) { mutableStateOf(uiState.profileLookupPhone) }

    LazyColumn(
        modifier = modifier.padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item { Spacer(modifier = Modifier.height(8.dp)) }

        // 当前用户概览。
        item {
            SectionCard {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    BrandMark(size = 48.dp)
                    Spacer(modifier = Modifier.width(16.dp))
                    Column {
                        Text("个人中心", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                        Text("系统配置与账号管理", style = MaterialTheme.typography.bodySmall, color = EdgeMuted)
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "当前用户",
                        value = uiState.currentUser?.name ?: "未登录",
                        accent = EdgePrimary,
                    )
                    HeroMiniStat(
                        modifier = Modifier.weight(1f),
                        title = "项目角色",
                        value = uiState.currentUser?.role ?: "--",
                        accent = EdgeGreen,
                    )
                }
            }
        }

        // 当前登录账号资料。
        item {
            SectionCard {
                Text("账号资料", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                uiState.currentUser?.let { UserProfileCard(it) }
            }
        }

        // 本机注册账号查询。
        item {
            SectionCard {
                Text("个人信息查找", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                Text("输入手机号可查询本机已注册的演示账号资料。", style = MaterialTheme.typography.bodySmall, color = EdgeMuted)

                OutlinedTextField(
                    value = lookupPhone,
                    onValueChange = { lookupPhone = it },
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("查询手机号") },
                    leadingIcon = {
                        Icon(Icons.AutoMirrored.Filled.ManageSearch, contentDescription = null, tint = EdgePrimary, modifier = Modifier.size(20.dp))
                    },
                    singleLine = true,
                    shape = RoundedCornerShape(16.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = Color.White.copy(alpha = 0.05f),
                        unfocusedContainerColor = Color.White.copy(alpha = 0.03f),
                        focusedBorderColor = EdgePrimary,
                        unfocusedBorderColor = EdgeLine,
                        focusedLabelColor = EdgePrimary,
                        unfocusedLabelColor = EdgeHint,
                        cursorColor = EdgePrimary,
                    ),
                )

                Button(
                    onClick = { onLookupProfile(lookupPhone) },
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = EdgePrimary, contentColor = EdgeBg),
                    shape = RoundedCornerShape(16.dp),
                ) {
                    Icon(Icons.Default.Search, contentDescription = null, modifier = Modifier.size(20.dp))
                    Spacer(modifier = Modifier.width(8.dp))
                    Text("查找账号", style = MaterialTheme.typography.labelLarge)
                }

                if (uiState.profileLookupNotice.isNotBlank()) {
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = EdgeGold.copy(alpha = 0.08f),
                        border = BorderStroke(1.dp, EdgeGold.copy(alpha = 0.15f)),
                    ) {
                        Text(
                            uiState.profileLookupNotice,
                            modifier = Modifier.padding(12.dp),
                            style = MaterialTheme.typography.bodySmall,
                            color = EdgeGold,
                        )
                    }
                }
                uiState.profileLookupResult?.let { UserProfileCard(it) }
            }
        }

        // MQTT 链路信息与重连入口。
        item {
            SectionCard {
                Text("MQTT 与设备链路", style = MaterialTheme.typography.headlineSmall, color = EdgeText)

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    TelemetryBadge(Icons.Default.SettingsEthernet, "${uiState.brokerConfig.host}:${uiState.brokerConfig.port}")
                    TelemetryBadge(Icons.Default.Hub, uiState.brokerConfig.sensorTopic)
                }

                Surface(
                    shape = RoundedCornerShape(14.dp),
                    color = EdgeSurface2,
                    border = BorderStroke(1.dp, EdgeLine),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        InfoRow("订阅主题", uiState.brokerConfig.sensorTopic)
                        InfoRow("控制主题", uiState.brokerConfig.controlTopic)
                        InfoRow("客户端 ID", uiState.brokerConfig.clientId)
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Button(
                        onClick = onOpenConfig,
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.buttonColors(containerColor = EdgePrimary, contentColor = EdgeBg),
                        shape = RoundedCornerShape(14.dp),
                    ) {
                        Icon(Icons.Default.SettingsEthernet, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(modifier = Modifier.width(6.dp))
                        Text("MQTT 配置", style = MaterialTheme.typography.labelLarge)
                    }
                    FilledTonalButton(
                        onClick = onReconnect,
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.filledTonalButtonColors(
                            containerColor = EdgeGreen.copy(alpha = 0.16f),
                            contentColor = EdgeGreen,
                        ),
                        shape = RoundedCornerShape(14.dp),
                    ) {
                        Icon(Icons.Default.Refresh, contentDescription = null, modifier = Modifier.size(18.dp))
                        Spacer(modifier = Modifier.width(6.dp))
                        Text("重新连接", style = MaterialTheme.typography.labelLarge)
                    }
                }
            }
        }

        // 项目说明和退出登录。
        item {
            SectionCard {
                Text("项目说明", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
                Text(
                    "本 APP 与树莓派5智慧农业边缘控制主程序同属于一个项目，强调低延时、实时感知、工业控制反馈与专利级展示效果。",
                    style = MaterialTheme.typography.bodyMedium,
                    color = EdgeMuted,
                )
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp),
                    color = EdgeRed.copy(alpha = 0.08f),
                    border = BorderStroke(1.dp, EdgeRed.copy(alpha = 0.15f)),
                    onClick = onLogout,
                ) {
                    Row(
                        modifier = Modifier.padding(vertical = 12.dp),
                        horizontalArrangement = Arrangement.Center,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Icon(Icons.AutoMirrored.Filled.Logout, contentDescription = null, tint = EdgeRed, modifier = Modifier.size(18.dp))
                        Spacer(modifier = Modifier.width(8.dp))
                        Text("退出当前账号", style = MaterialTheme.typography.labelLarge, color = EdgeRed)
                    }
                }
            }
        }
        item { Spacer(modifier = Modifier.height(24.dp)) }
    }
}

// 页面辅助组件

/* 历史为空或筛选无结果时的占位提示。 */
@Composable
private fun EmptyState(message: String) {
    Surface(
        shape = RoundedCornerShape(16.dp),
        color = EdgeSurfaceGlass,
        border = BorderStroke(1.dp, EdgeLine),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Text(
            message,
            modifier = Modifier.padding(24.dp),
            style = MaterialTheme.typography.bodyMedium,
            color = EdgeMuted,
        )
    }
}

/* 个人中心配置项行。 */
@Composable
private fun InfoRow(label: String, value: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(label, style = MaterialTheme.typography.bodySmall, color = EdgeHint)
        Text(value, style = MaterialTheme.typography.bodySmall, color = EdgeMuted, fontWeight = FontWeight.Medium)
    }
}

/* 不同历史指标对应不同主题色，便于曲线和筛选项保持一致。 */
private fun metricColor(metric: HistoryMetric): androidx.compose.ui.graphics.Color = when (metric) {
    HistoryMetric.TEMP -> EdgePrimary
    HistoryMetric.HUMI -> EdgeGreen
    HistoryMetric.SOIL -> EdgeGold
    HistoryMetric.LIGHT -> EdgeOrange
    HistoryMetric.GAS -> EdgeRed
    HistoryMetric.RAIN -> EdgeBlue
}
