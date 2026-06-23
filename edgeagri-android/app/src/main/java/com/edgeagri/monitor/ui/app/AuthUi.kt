package com.edgeagri.monitor.ui.app

import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AppRegistration
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.PhoneAndroid
import androidx.compose.material.icons.filled.SettingsEthernet
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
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
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.edgeagri.monitor.model.AppUiState
import com.edgeagri.monitor.model.AuthPane
import com.edgeagri.monitor.ui.theme.EdgeBg
import com.edgeagri.monitor.ui.theme.EdgeBorder
import com.edgeagri.monitor.ui.theme.EdgeGreen
import com.edgeagri.monitor.ui.theme.EdgeHint
import com.edgeagri.monitor.ui.theme.EdgeLine
import com.edgeagri.monitor.ui.theme.EdgeMuted
import com.edgeagri.monitor.ui.theme.EdgePrimary
import com.edgeagri.monitor.ui.theme.EdgePrimaryDark
import com.edgeagri.monitor.ui.theme.EdgePrimaryLight
import com.edgeagri.monitor.ui.theme.EdgeSurface1
import com.edgeagri.monitor.ui.theme.EdgeSurface2
import com.edgeagri.monitor.ui.theme.EdgeSurfaceGlass
import com.edgeagri.monitor.ui.theme.EdgeText

@Composable
fun AuthScreen(
    uiState: AppUiState,
    onPhoneLogin: (String, String) -> Unit,
    onRegister: (String, String, String) -> Unit,
    onOpenConfig: () -> Unit,
) {
    var authPane by rememberSaveable { mutableStateOf(AuthPane.LOGIN.name) }
    var phone by rememberSaveable { mutableStateOf("") }
    var password by rememberSaveable { mutableStateOf("") }
    var name by rememberSaveable { mutableStateOf("") }
    var passwordVisible by rememberSaveable { mutableStateOf(false) }
    val isLogin = authPane == AuthPane.LOGIN.name

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        item {
            // Brand header
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                modifier = Modifier.fillMaxWidth(),
            ) {
                BrandMark(size = 72.dp)
                Spacer(modifier = Modifier.height(20.dp))
                Text(
                    "EdgeAgri",
                    style = MaterialTheme.typography.displaySmall,
                    color = EdgeText,
                    fontWeight = FontWeight.Black,
                )
                Spacer(modifier = Modifier.height(6.dp))
                Text(
                    "智慧农业边缘监控",
                    style = MaterialTheme.typography.titleMedium,
                    color = EdgePrimary,
                    fontWeight = FontWeight.SemiBold,
                )
                Spacer(modifier = Modifier.height(8.dp))
                Surface(
                    shape = RoundedCornerShape(20.dp),
                    color = EdgePrimary.copy(alpha = 0.08f),
                    border = BorderStroke(1.dp, EdgePrimary.copy(alpha = 0.15f)),
                ) {
                    Text(
                        "低延时 · MQTT · 本地自治",
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp),
                        style = MaterialTheme.typography.labelSmall,
                        color = EdgePrimaryLight,
                    )
                }
            }
        }

        item { Spacer(modifier = Modifier.height(32.dp)) }

        // Login card
        item {
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(32.dp),
                color = EdgeSurface1.copy(alpha = 0.88f),
                border = BorderStroke(1.dp, EdgeBorder),
                tonalElevation = 4.dp,
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .background(
                            Brush.verticalGradient(
                                listOf(
                                    Color.White.copy(alpha = 0.04f),
                                    Color.Transparent,
                                )
                            )
                        )
                        .padding(24.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp),
                ) {
                    // Title
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(
                            modifier = Modifier
                                .size(40.dp)
                                .clip(CircleShape)
                                .background(EdgePrimary.copy(alpha = 0.12f)),
                            contentAlignment = Alignment.Center,
                        ) {
                            Icon(
                                Icons.Default.Shield,
                                contentDescription = null,
                                tint = EdgePrimary,
                                modifier = Modifier.size(22.dp),
                            )
                        }
                        Spacer(modifier = Modifier.width(12.dp))
                        Column {
                            Text(
                                "安全登录",
                                style = MaterialTheme.typography.headlineSmall,
                                color = EdgeText,
                            )
                            Text(
                                "手机号账号接入边缘节点",
                                style = MaterialTheme.typography.bodySmall,
                                color = EdgeMuted,
                            )
                        }
                    }

                    // Login/Register toggle
                    AuthSegment(
                        isLogin = isLogin,
                        onSelectLogin = { authPane = AuthPane.LOGIN.name },
                        onSelectRegister = { authPane = AuthPane.REGISTER.name },
                    )

                    // Phone input
                    GlassInput(
                        value = phone,
                        onValueChange = { phone = it },
                        label = "手机号",
                        leadingIcon = Icons.Default.PhoneAndroid,
                        keyboardType = KeyboardType.Phone,
                    )

                    // Name input (register only)
                    if (!isLogin) {
                        GlassInput(
                            value = name,
                            onValueChange = { name = it },
                            label = "姓名",
                            leadingIcon = Icons.Default.AppRegistration,
                        )
                    }

                    // Password input
                    GlassInput(
                        value = password,
                        onValueChange = { password = it },
                        label = "密码",
                        leadingIcon = Icons.Default.Lock,
                        visualTransformation = if (passwordVisible) VisualTransformation.None
                        else PasswordVisualTransformation(),
                        trailingIcon = {
                            IconButton(onClick = { passwordVisible = !passwordVisible }) {
                                Icon(
                                    if (passwordVisible) Icons.Default.VisibilityOff
                                    else Icons.Default.Visibility,
                                    contentDescription = null,
                                    tint = EdgeMuted,
                                )
                            }
                        },
                    )

                    // Action button
                    Button(
                        onClick = {
                            if (isLogin) onPhoneLogin(phone, password)
                            else onRegister(phone, password, name)
                        },
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(52.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = EdgePrimary,
                            contentColor = EdgeBg,
                            disabledContainerColor = EdgePrimaryDark.copy(alpha = 0.4f),
                        ),
                        shape = RoundedCornerShape(16.dp),
                        elevation = ButtonDefaults.buttonElevation(
                            defaultElevation = 4.dp,
                            pressedElevation = 1.dp,
                        ),
                    ) {
                        Icon(
                            if (isLogin) Icons.Default.Shield else Icons.Default.AppRegistration,
                            contentDescription = null,
                            modifier = Modifier.size(20.dp),
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            if (isLogin) "登录系统" else "注册账号",
                            style = MaterialTheme.typography.labelLarge,
                        )
                    }

                    // Auth notice
                    if (uiState.authNotice.isNotBlank()) {
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = EdgeGreen.copy(alpha = 0.08f),
                            border = BorderStroke(1.dp, EdgeGreen.copy(alpha = 0.15f)),
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text(
                                text = uiState.authNotice,
                                modifier = Modifier.padding(12.dp),
                                style = MaterialTheme.typography.bodySmall,
                                color = EdgeGreen,
                                textAlign = TextAlign.Center,
                            )
                        }
                    }

                    // Divider
                    GradientDivider()

                    // Config entry
                    TextButton(
                        onClick = onOpenConfig,
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Icon(
                            Icons.Default.SettingsEthernet,
                            contentDescription = null,
                            tint = EdgeMuted,
                            modifier = Modifier.size(18.dp),
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text("节点与 MQTT 配置", color = EdgeMuted)
                    }
                }
            }
        }

        item { Spacer(modifier = Modifier.height(24.dp)) }
    }
}

// ── Auth Segment Toggle ───────────────────────────────────────────────────────

@Composable
private fun AuthSegment(
    isLogin: Boolean,
    onSelectLogin: () -> Unit,
    onSelectRegister: () -> Unit,
) {
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = Color.White.copy(alpha = 0.06f),
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(4.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            SegmentButton(
                modifier = Modifier.weight(1f),
                selected = isLogin,
                text = "登录",
                onClick = onSelectLogin,
            )
            SegmentButton(
                modifier = Modifier.weight(1f),
                selected = !isLogin,
                text = "注册",
                onClick = onSelectRegister,
            )
        }
    }
}

@Composable
private fun SegmentButton(
    modifier: Modifier,
    selected: Boolean,
    text: String,
    onClick: () -> Unit,
) {
    Surface(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(14.dp),
        color = if (selected) EdgePrimary.copy(alpha = 0.92f) else Color.Transparent,
        tonalElevation = if (selected) 3.dp else 0.dp,
    ) {
        Text(
            text,
            modifier = Modifier.padding(vertical = 12.dp),
            textAlign = TextAlign.Center,
            style = MaterialTheme.typography.labelLarge,
            color = if (selected) EdgeBg else EdgeMuted,
        )
    }
}

// ── Glass Input Field ─────────────────────────────────────────────────────────

@Composable
private fun GlassInput(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    leadingIcon: androidx.compose.ui.graphics.vector.ImageVector,
    keyboardType: KeyboardType = KeyboardType.Text,
    visualTransformation: VisualTransformation = VisualTransformation.None,
    trailingIcon: @Composable (() -> Unit)? = null,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label, style = MaterialTheme.typography.bodyMedium) },
        modifier = Modifier
            .fillMaxWidth()
            .animateContentSize(),
        singleLine = true,
        shape = RoundedCornerShape(16.dp),
        leadingIcon = {
            Icon(leadingIcon, contentDescription = null, tint = EdgePrimary, modifier = Modifier.size(20.dp))
        },
        trailingIcon = trailingIcon,
        visualTransformation = visualTransformation,
        keyboardOptions = KeyboardOptions(keyboardType = keyboardType),
        colors = OutlinedTextFieldDefaults.colors(
            focusedContainerColor = Color.White.copy(alpha = 0.06f),
            unfocusedContainerColor = Color.White.copy(alpha = 0.04f),
            focusedBorderColor = EdgePrimary,
            unfocusedBorderColor = EdgeLine,
            focusedLabelColor = EdgePrimary,
            unfocusedLabelColor = EdgeHint,
            cursorColor = EdgePrimary,
            focusedTextColor = EdgeText,
            unfocusedTextColor = EdgeText,
        ),
    )
}

@Composable
private fun GradientDivider() {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(1.dp)
            .background(
                Brush.horizontalGradient(
                    listOf(Color.Transparent, EdgeLine, Color.Transparent)
                )
            )
    )
}
