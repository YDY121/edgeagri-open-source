package com.edgeagri.monitor.ui.app

import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.AssistChipDefaults
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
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
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.edgeagri.monitor.model.ActuatorUi
import com.edgeagri.monitor.model.BrokerConfig
import com.edgeagri.monitor.model.SensorSnapshot
import com.edgeagri.monitor.model.UserProfile
import com.edgeagri.monitor.ui.theme.EdgeBg
import com.edgeagri.monitor.ui.theme.EdgeBorder
import com.edgeagri.monitor.ui.theme.EdgeGold
import com.edgeagri.monitor.ui.theme.EdgeGreen
import com.edgeagri.monitor.ui.theme.EdgeHint
import com.edgeagri.monitor.ui.theme.EdgeLine
import com.edgeagri.monitor.ui.theme.EdgeLineStrong
import com.edgeagri.monitor.ui.theme.EdgeMuted
import com.edgeagri.monitor.ui.theme.EdgePrimary
import com.edgeagri.monitor.ui.theme.EdgePrimaryDark
import com.edgeagri.monitor.ui.theme.EdgePrimaryLight
import com.edgeagri.monitor.ui.theme.EdgeRed
import com.edgeagri.monitor.ui.theme.EdgeSurface1
import com.edgeagri.monitor.ui.theme.EdgeSurface2
import com.edgeagri.monitor.ui.theme.EdgeSurfaceGlass
import com.edgeagri.monitor.ui.theme.EdgeText
import kotlin.math.max
import kotlin.math.min

val ActuatorItems = listOf(
    ActuatorUi("water_pump", "灌溉水泵", "GPIO26", "P"),
    ActuatorUi("light_strip", "补光紫外线", "GPIO27", "UV"),
    ActuatorUi("fan", "散热风扇", "GPIO6", "F"),
)

data class ChartLine(val values: List<Float>, val color: Color)

// ── Section Card ──────────────────────────────────────────────────────────────

@Composable
fun SectionCard(
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit,
) {
    Card(
        modifier = modifier
            .fillMaxWidth()
            .drawBehind {
                drawRoundRect(
                    color = EdgePrimary.copy(alpha = 0.04f),
                    cornerRadius = CornerRadius(28.dp.toPx()),
                )
            },
        colors = CardDefaults.cardColors(
            containerColor = EdgeSurface1.copy(alpha = 0.92f),
        ),
        shape = RoundedCornerShape(28.dp),
        border = BorderStroke(1.dp, EdgeBorder),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
            content = content,
        )
    }
}

// ── Brand Mark ────────────────────────────────────────────────────────────────

@Composable
fun BrandMark(size: Dp = 52.dp) {
    Box(
        modifier = Modifier
            .size(size)
            .clip(RoundedCornerShape(size / 3f))
            .background(
                Brush.linearGradient(
                    listOf(
                        EdgePrimary.copy(alpha = 0.95f),
                        EdgeGreen.copy(alpha = 0.82f),
                        EdgePrimaryDark.copy(alpha = 0.90f),
                    )
                )
            )
            .drawBehind {
                drawCircle(
                    color = Color.White.copy(alpha = 0.12f),
                    radius = size.toPx(),
                    center = Offset(size.toPx() * 0.35f, size.toPx() * 0.28f),
                )
            },
        contentAlignment = Alignment.Center,
    ) {
        Canvas(modifier = Modifier.fillMaxSize().padding(size / 5f)) {
            val w = this.size.width
            val h = this.size.height
            // Outer glow ring
            drawCircle(
                color = Color.White.copy(alpha = 0.25f),
                radius = this.size.minDimension * 0.48f,
                center = center,
                style = Stroke(width = 2.5f),
            )
            // Main arc
            drawArc(
                color = Color.White,
                startAngle = -30f,
                sweepAngle = 240f,
                useCenter = false,
                style = Stroke(width = 6f, cap = StrokeCap.Round),
            )
            // Leaf blade
            val blade = Path().apply {
                moveTo(w * 0.20f, h * 0.58f)
                cubicTo(w * 0.40f, h * 0.22f, w * 0.72f, h * 0.28f, w * 0.82f, h * 0.14f)
                cubicTo(w * 0.76f, h * 0.60f, w * 0.44f, h * 0.76f, w * 0.20f, h * 0.58f)
            }
            drawPath(blade, color = Color(0xFF072327).copy(alpha = 0.82f))
            // Diagonal accent
            drawLine(
                color = Color.White,
                start = Offset(w * 0.24f, h * 0.74f),
                end = Offset(w * 0.76f, h * 0.32f),
                strokeWidth = 4.5f,
                cap = StrokeCap.Round,
            )
        }
    }
}

// ── Status Chip ───────────────────────────────────────────────────────────────

@Composable
fun StatusChip(text: String, color: Color) {
    Surface(
        shape = RoundedCornerShape(20.dp),
        color = color.copy(alpha = 0.14f),
        border = BorderStroke(1.dp, color.copy(alpha = 0.30f)),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(color),
            )
            Spacer(modifier = Modifier.width(6.dp))
            Text(text, style = MaterialTheme.typography.labelSmall, color = color)
        }
    }
}

// ── Pulse Dot (animated status indicator) ─────────────────────────────────────

@Composable
fun PulseDot(
    color: Color,
    modifier: Modifier = Modifier,
    pulseEnabled: Boolean = true,
) {
    val infiniteTransition = rememberInfiniteTransition(label = "pulse")
    val alpha by if (pulseEnabled) {
        infiniteTransition.animateFloat(
            initialValue = 0.4f,
            targetValue = 1f,
            animationSpec = infiniteRepeatable(
                animation = tween(800),
                repeatMode = RepeatMode.Reverse,
            ),
            label = "pulseAlpha",
        )
    } else {
        remember { mutableStateOf(1f) }
    }
    Box(modifier = modifier.size(10.dp)) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .clip(CircleShape)
                .background(color.copy(alpha = alpha)),
        )
    }
}

// ── Telemetry Badge ───────────────────────────────────────────────────────────

@Composable
fun TelemetryBadge(icon: ImageVector, text: String) {
    Surface(
        shape = RoundedCornerShape(20.dp),
        color = Color.White.copy(alpha = 0.05f),
        border = BorderStroke(1.dp, EdgeLine),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(icon, contentDescription = null, tint = EdgePrimary, modifier = Modifier.size(18.dp))
            Spacer(modifier = Modifier.width(8.dp))
            Text(text, style = MaterialTheme.typography.bodySmall, color = EdgeMuted)
        }
    }
}

// ── Hero Mini Stat ────────────────────────────────────────────────────────────

@Composable
fun HeroMiniStat(
    modifier: Modifier = Modifier,
    title: String,
    value: String,
    accent: Color,
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(18.dp),
        color = EdgeSurfaceGlass,
        border = BorderStroke(1.dp, accent.copy(alpha = 0.12f)),
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Text(title, style = MaterialTheme.typography.labelSmall, color = EdgeHint)
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                value,
                style = MaterialTheme.typography.titleMedium,
                color = accent,
                fontWeight = FontWeight.Bold,
            )
        }
    }
}

// ── User Profile Card ─────────────────────────────────────────────────────────

@Composable
fun UserProfileCard(user: UserProfile) {
    Surface(
        shape = RoundedCornerShape(22.dp),
        color = EdgeSurface2,
        border = BorderStroke(1.dp, EdgeBorder),
    ) {
        Column(modifier = Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    modifier = Modifier
                        .size(52.dp)
                        .clip(CircleShape)
                        .background(
                            Brush.radialGradient(
                                listOf(
                                    EdgePrimary.copy(alpha = 0.3f),
                                    EdgePrimary.copy(alpha = 0.08f),
                                )
                            )
                        ),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(
                        Icons.Default.AccountCircle,
                        contentDescription = null,
                        tint = EdgePrimary,
                        modifier = Modifier.size(32.dp),
                    )
                }
                Spacer(modifier = Modifier.width(14.dp))
                Column {
                    Text(user.name, style = MaterialTheme.typography.titleLarge, color = EdgeText)
                    Spacer(modifier = Modifier.height(2.dp))
                    StatusChip(text = user.role, color = EdgePrimary)
                }
            }
            ProfileInfoRow("手机号", user.phone)
            ProfileInfoRow("学校团队", user.school)
            ProfileInfoRow("所属项目", user.department)
            ProfileInfoRow("登录方式", user.loginType)
        }
    }
}

@Composable
private fun ProfileInfoRow(label: String, value: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, style = MaterialTheme.typography.bodySmall, color = EdgeHint)
        Text(value, style = MaterialTheme.typography.bodyMedium, color = EdgeMuted)
    }
}

// ── Metric Card with progress bar ─────────────────────────────────────────────

@Composable
fun MetricCard(
    modifier: Modifier = Modifier,
    title: String,
    value: String,
    progress: Float,
    icon: ImageVector,
    accent: Color,
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(24.dp),
        color = EdgeSurface1,
        border = BorderStroke(1.dp, accent.copy(alpha = 0.15f)),
    ) {
        Column(modifier = Modifier.padding(18.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(accent.copy(alpha = 0.14f)),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(icon, contentDescription = null, tint = accent, modifier = Modifier.size(20.dp))
                }
                Spacer(modifier = Modifier.width(12.dp))
                Text(title, style = MaterialTheme.typography.titleSmall, color = EdgeMuted)
            }
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                value,
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.Bold,
                color = EdgeText,
            )
            Spacer(modifier = Modifier.height(14.dp))
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(6.dp)
                    .clip(RoundedCornerShape(99.dp))
                    .background(Color.White.copy(alpha = 0.06f))
            ) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth(progress.coerceIn(0f, 1f))
                        .height(6.dp)
                        .clip(RoundedCornerShape(99.dp))
                        .background(
                            Brush.horizontalGradient(
                                listOf(accent.copy(alpha = 0.6f), accent, accent)
                            )
                        )
                )
            }
        }
    }
}

// ── Chart Card ────────────────────────────────────────────────────────────────

@Composable
fun ChartCard(title: String, subtitle: String, lines: List<ChartLine>) {
    Surface(
        shape = RoundedCornerShape(24.dp),
        color = EdgeSurface2.copy(alpha = 0.85f),
        border = BorderStroke(1.dp, EdgeLine),
    ) {
        Column(modifier = Modifier.padding(18.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                if (subtitle.isNotBlank()) {
                    Text(subtitle, style = MaterialTheme.typography.labelSmall, color = EdgeHint)
                }
            }
            Spacer(modifier = Modifier.height(4.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                lines.forEachIndexed { index, line ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(
                            modifier = Modifier
                                .size(10.dp)
                                .clip(CircleShape)
                                .background(line.color)
                        )
                        Spacer(modifier = Modifier.width(4.dp))
                        Text(
                            when (index) {
                                0 -> "系列1"
                                1 -> "系列2"
                                2 -> "系列3"
                                else -> "系列${index + 1}"
                            },
                            style = MaterialTheme.typography.labelSmall,
                            color = EdgeMuted,
                        )
                    }
                }
            }
            Spacer(modifier = Modifier.height(16.dp))
            MultiLineChart(lines = lines)
        }
    }
}

// ── Multi-Line Chart with gradient fill ───────────────────────────────────────

@Composable
fun MultiLineChart(lines: List<ChartLine>) {
    val filtered = lines.filter { it.values.size >= 2 }
    if (filtered.isEmpty()) {
        Box(modifier = Modifier.fillMaxWidth().height(190.dp), contentAlignment = Alignment.Center) {
            Text("暂无足够数据绘制图表", style = MaterialTheme.typography.bodySmall, color = EdgeHint)
        }
        return
    }
    val maxValue = max(1f, filtered.flatMap { it.values }.maxOrNull() ?: 1f)
    val minValue = min(0f, filtered.flatMap { it.values }.minOrNull() ?: 0f)
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(200.dp)
            .clip(RoundedCornerShape(18.dp))
            .background(EdgeBg.copy(alpha = 0.25f))
            .padding(12.dp)
    ) {
        Canvas(modifier = Modifier.fillMaxSize()) {
            val chartHeight = size.height
            val chartWidth = size.width
            val range = if (maxValue == minValue) 1f else maxValue - minValue

            // Grid lines
            val gridLines = 4
            for (i in 0..gridLines) {
                val y = chartHeight * i / gridLines
                drawLine(
                    color = Color.White.copy(alpha = 0.05f),
                    start = Offset(0f, y),
                    end = Offset(chartWidth, y),
                    strokeWidth = 1f,
                )
            }

            // Draw each line with gradient fill
            filtered.forEach { line ->
                val xStep = chartWidth / (line.values.size - 1).coerceAtLeast(1)
                val points = line.values.mapIndexed { index, value ->
                    val normalizedY = chartHeight - ((value - minValue) / range) * chartHeight
                    Offset(index * xStep, normalizedY)
                }

                if (points.size < 2) return@forEach

                // Gradient area fill
                val areaPath = Path().apply {
                    moveTo(points.first().x, chartHeight)
                    lineTo(points.first().x, points.first().y)
                    points.drop(1).forEach { lineTo(it.x, it.y) }
                    lineTo(points.last().x, chartHeight)
                    close()
                }
                drawPath(
                    path = areaPath,
                    brush = Brush.verticalGradient(
                        listOf(
                            line.color.copy(alpha = 0.18f),
                            line.color.copy(alpha = 0.02f),
                        ),
                        startY = 0f,
                        endY = chartHeight,
                    ),
                )

                // Line path
                val linePath = Path().apply {
                    moveTo(points.first().x, points.first().y)
                    points.drop(1).forEach { lineTo(it.x, it.y) }
                }
                drawPath(
                    path = linePath,
                    color = line.color,
                    style = Stroke(width = 3.5f, cap = StrokeCap.Round),
                )

                // Data point dots
                points.forEach { point ->
                    drawCircle(
                        color = line.color,
                        radius = 3.5f,
                        center = point,
                    )
                    drawCircle(
                        color = Color.White.copy(alpha = 0.3f),
                        radius = 2f,
                        center = point,
                    )
                }
            }
        }
    }
}

// ── History Record Card ───────────────────────────────────────────────────────

@Composable
fun HistoryRecordCard(snapshot: SensorSnapshot, title: String, value: String) {
    Surface(
        shape = RoundedCornerShape(18.dp),
        color = EdgeSurface2,
        border = BorderStroke(1.dp, EdgeLine.copy(alpha = 0.3f)),
    ) {
        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .clip(CircleShape)
                            .background(EdgePrimary.copy(alpha = 0.6f)),
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(snapshot.timestamp, style = MaterialTheme.typography.titleSmall, color = EdgeText)
                }
                StatusChip(text = "$title $value", color = EdgePrimary)
            }
            DividerLine()
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                MiniSensorBadge("温度", "${snapshot.temp ?: "--"}℃", EdgePrimaryLight)
                MiniSensorBadge("湿度", "${snapshot.humi ?: "--"}%", EdgeGreen)
                MiniSensorBadge("土壤", "${snapshot.soilPercent}%", EdgeGold)
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                MiniSensorBadge("光照", "${snapshot.lightValue}", EdgeGold)
                MiniSensorBadge("烟雾", "${snapshot.gasAdc}", EdgeRed)
                MiniSensorBadge(
                    "雨滴",
                    if (snapshot.rainStatus == 0) "降雨" else "无雨",
                    EdgePrimaryLight,
                )
            }
        }
    }
}

@Composable
private fun MiniSensorBadge(label: String, value: String, color: Color) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(label, style = MaterialTheme.typography.labelSmall, color = EdgeHint)
        Spacer(modifier = Modifier.width(4.dp))
        Text(value, style = MaterialTheme.typography.labelSmall, color = color, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun DividerLine() {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(1.dp)
            .background(Brush.horizontalGradient(listOf(Color.Transparent, EdgeLine, Color.Transparent)))
    )
}

// ── Broker Config Dialog ──────────────────────────────────────────────────────

@Composable
fun BrokerConfigDialog(
    current: BrokerConfig,
    onDismiss: () -> Unit,
    onSave: (BrokerConfig) -> Unit,
) {
    var host by remember { mutableStateOf(current.host) }
    var port by remember { mutableStateOf(current.port.toString()) }
    var clientId by remember { mutableStateOf(current.clientId) }
    var username by remember { mutableStateOf(current.username) }
    var password by remember { mutableStateOf(current.password) }
    var sensorTopic by remember { mutableStateOf(current.sensorTopic) }
    var controlTopic by remember { mutableStateOf(current.controlTopic) }

    AlertDialog(
        onDismissRequest = onDismiss,
        shape = RoundedCornerShape(28.dp),
        containerColor = EdgeSurface2,
        tonalElevation = 6.dp,
        icon = {
            Box(
                modifier = Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(EdgePrimary.copy(alpha = 0.15f)),
                contentAlignment = Alignment.Center,
            ) {
                Text("⚙️", fontSize = 24.sp)
            }
        },
        title = {
            Text("MQTT 链路配置", style = MaterialTheme.typography.headlineSmall, color = EdgeText)
        },
        text = {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                DialogField(value = host, onValueChange = { host = it }, label = "树莓派 IP 地址")
                DialogField(
                    value = port,
                    onValueChange = { port = it },
                    label = "MQTT 端口",
                    keyboardType = KeyboardType.Number,
                )
                DialogField(value = clientId, onValueChange = { clientId = it }, label = "客户端 ID")
                DialogField(value = username, onValueChange = { username = it }, label = "MQTT 用户名")
                DialogField(value = password, onValueChange = { password = it }, label = "MQTT 密码")
                DialogField(value = sensorTopic, onValueChange = { sensorTopic = it }, label = "订阅主题")
                DialogField(value = controlTopic, onValueChange = { controlTopic = it }, label = "控制主题")
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSave(
                        BrokerConfig(
                            host = host.trim(),
                            port = port.toIntOrNull() ?: 1883,
                            clientId = clientId.trim(),
                            username = username.trim(),
                            password = password,
                            sensorTopic = sensorTopic.trim(),
                            controlTopic = controlTopic.trim(),
                        )
                    )
                },
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = EdgePrimary,
                    contentColor = EdgeBg,
                ),
            ) {
                Text("保存并重连", fontWeight = FontWeight.SemiBold)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("取消", color = EdgeMuted)
            }
        },
    )
}

@Composable
private fun DialogField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    keyboardType: KeyboardType = KeyboardType.Text,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label) },
        modifier = Modifier.fillMaxWidth(),
        singleLine = true,
        shape = RoundedCornerShape(14.dp),
        keyboardOptions = KeyboardOptions(keyboardType = keyboardType),
        colors = OutlinedTextFieldDefaults.colors(
            focusedContainerColor = Color.White.copy(alpha = 0.05f),
            unfocusedContainerColor = Color.White.copy(alpha = 0.03f),
            focusedBorderColor = EdgePrimary,
            unfocusedBorderColor = EdgeLineStrong,
            focusedLabelColor = EdgePrimary,
            unfocusedLabelColor = EdgeMuted,
            cursorColor = EdgePrimary,
        ),
    )
}

// ── Gradient Button ───────────────────────────────────────────────────────────

@Composable
fun GradientButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    content: @Composable RowScope.() -> Unit,
) {
    Button(
        onClick = onClick,
        modifier = modifier.animateContentSize(),
        enabled = enabled,
        shape = RoundedCornerShape(16.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = Color.Transparent,
            disabledContainerColor = Color.Transparent,
        ),
        contentPadding = ButtonDefaults.ButtonWithIconContentPadding,
    ) {
        content()
    }
}
