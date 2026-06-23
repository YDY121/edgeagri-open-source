package com.edgeagri.monitor.ui.app

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.QueryStats
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.QueryStats
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.edgeagri.monitor.model.AppUiState
import com.edgeagri.monitor.model.BrokerConfig
import com.edgeagri.monitor.model.MainTab
import com.edgeagri.monitor.ui.theme.EdgeBg
import com.edgeagri.monitor.ui.theme.EdgeBlue
import com.edgeagri.monitor.ui.theme.EdgeBorder
import com.edgeagri.monitor.ui.theme.EdgeGold
import com.edgeagri.monitor.ui.theme.EdgeMuted
import com.edgeagri.monitor.ui.theme.EdgePrimary
import com.edgeagri.monitor.ui.theme.EdgePrimaryDark
import com.edgeagri.monitor.ui.theme.EdgePrimaryLight
import com.edgeagri.monitor.ui.theme.EdgeRed
import com.edgeagri.monitor.ui.theme.EdgeSurface2

/**
 * 应用根界面。
 * 根据登录状态切换认证页和主监控页，并统一承载 MQTT 配置弹窗和底部导航。
 */
@Composable
fun EdgeAgriApp(
    uiState: AppUiState,
    onReconnect: () -> Unit,
    onSaveConfig: (BrokerConfig) -> Unit,
    onControl: (String, Boolean) -> Unit,
    onPhoneLogin: (String, String) -> Unit,
    onRegister: (String, String, String) -> Unit,
    onWechatLogin: () -> Unit,
    onLookupProfile: (String) -> Unit,
    onLogout: () -> Unit,
) {
    var showConfig by rememberSaveable { mutableStateOf(false) }
    var currentTab by rememberSaveable { mutableStateOf(MainTab.DASHBOARD.name) }

    Box(modifier = Modifier.fillMaxSize()) {
        // 多层工业风背景，作为所有页面的统一视觉底板。
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(
                    Brush.radialGradient(
                        colors = listOf(
                            Color(0xFF0B1F25),
                            Color(0xFF071214),
                            Color(0xFF040D0F),
                        ),
                        center = Offset(600f, 200f),
                        radius = 1800f,
                    )
                )
        )
        IndustrialOverlay()

        // 未登录时显示登录/注册界面；登录后进入三页式监控主界面。
        if (uiState.currentUser == null) {
            AuthScreen(
                uiState = uiState,
                onPhoneLogin = onPhoneLogin,
                onRegister = onRegister,
                onOpenConfig = { showConfig = true },
            )
        } else {
            Scaffold(
                containerColor = Color.Transparent,
                bottomBar = {
                    EdgeNavigationBar(
                        currentTab = currentTab,
                        onTabSelected = { currentTab = it },
                    )
                },
            ) { padding ->
                AnimatedContent(
                    targetState = currentTab,
                    modifier = Modifier.padding(padding),
                    transitionSpec = {
                        // 根据页签方向做轻量滑动过渡，减少页面切换的突兀感。
                        val direction = when {
                            targetState > initialState -> 1
                            targetState < initialState -> -1
                            else -> 0
                        }
                        if (direction > 0) {
                            (slideInHorizontally { it / 4 } + fadeIn()) togetherWith
                                (slideOutHorizontally { -it / 4 } + fadeOut())
                        } else if (direction < 0) {
                            (slideInHorizontally { -it / 4 } + fadeIn()) togetherWith
                                (slideOutHorizontally { it / 4 } + fadeOut())
                        } else {
                            fadeIn() togetherWith fadeOut()
                        }
                    },
                    label = "tab-content",
                ) { tab ->
                    when (MainTab.valueOf(tab)) {
                        MainTab.DASHBOARD -> DashboardScreen(
                            modifier = Modifier,
                            uiState = uiState,
                            onReconnect = onReconnect,
                            onControl = onControl,
                            onOpenConfig = { showConfig = true },
                            onLogout = onLogout,
                        )

                        MainTab.HISTORY -> HistoryScreen(
                            modifier = Modifier,
                            uiState = uiState,
                        )

                        MainTab.PROFILE -> ProfileScreen(
                            modifier = Modifier,
                            uiState = uiState,
                            onOpenConfig = { showConfig = true },
                            onReconnect = onReconnect,
                            onLookupProfile = onLookupProfile,
                            onLogout = onLogout,
                        )
                    }
                }
            }
        }

        // MQTT 配置可从登录页、仪表盘和个人中心打开，保存后立即重连。
        if (showConfig) {
            BrokerConfigDialog(
                current = uiState.brokerConfig,
                onDismiss = { showConfig = false },
                onSave = {
                    onSaveConfig(it)
                    showConfig = false
                },
            )
        }
    }
}

// 底部导航栏

private data class BottomTabItem(
    val page: MainTab,
    val selectedIcon: ImageVector,
    val unselectedIcon: ImageVector,
)

/* 三个主功能页：边缘控制、历史数据、个人中心。 */
private val BottomTabs = listOf(
    BottomTabItem(MainTab.DASHBOARD, Icons.Filled.Home, Icons.Outlined.Home),
    BottomTabItem(MainTab.HISTORY, Icons.Filled.QueryStats, Icons.Outlined.QueryStats),
    BottomTabItem(MainTab.PROFILE, Icons.Filled.Person, Icons.Outlined.Person),
)

/* 自定义底部导航样式，突出当前页签并保持深色工业界面风格。 */
@Composable
private fun EdgeNavigationBar(currentTab: String, onTabSelected: (String) -> Unit) {
    Box(
        modifier = Modifier
            .padding(horizontal = 24.dp, vertical = 12.dp)
            .clip(RoundedCornerShape(24.dp))
            .background(EdgeSurface2.copy(alpha = 0.92f))
    ) {
        NavigationBar(
            containerColor = Color.Transparent,
            tonalElevation = 0.dp,
            modifier = Modifier.clip(RoundedCornerShape(24.dp)),
        ) {
            BottomTabs.forEach { tab ->
                val selected = currentTab == tab.page.name
                NavigationBarItem(
                    selected = selected,
                    onClick = { onTabSelected(tab.page.name) },
                    icon = {
                        Box(contentAlignment = Alignment.Center) {
                            if (selected) {
                                Box(
                                    modifier = Modifier
                                        .size(36.dp)
                                        .clip(CircleShape)
                                        .background(EdgePrimary.copy(alpha = 0.18f)),
                                    contentAlignment = Alignment.Center,
                                ) {
                                    Icon(
                                        tab.selectedIcon,
                                        contentDescription = tab.page.label,
                                        tint = EdgePrimary,
                                        modifier = Modifier.size(22.dp),
                                    )
                                }
                            } else {
                                Icon(
                                    tab.unselectedIcon,
                                    contentDescription = tab.page.label,
                                    tint = EdgeMuted,
                                    modifier = Modifier.size(22.dp),
                                )
                            }
                        }
                    },
                    label = {
                        Text(
                            tab.page.label,
                            style = androidx.compose.material3.MaterialTheme.typography.labelSmall,
                            fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal,
                            color = if (selected) EdgePrimary else EdgeMuted,
                        )
                    },
                    colors = NavigationBarItemDefaults.colors(
                        indicatorColor = Color.Transparent,
                    ),
                )
            }
        }
    }
}

// 背景工业网格

/* 绘制背景光晕、网格线和暗角，增强移动端大屏感。 */
@Composable
private fun IndustrialOverlay() {
    Canvas(modifier = Modifier.fillMaxSize()) {
        // 左上主光晕。
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    EdgePrimary.copy(alpha = 0.18f),
                    EdgePrimaryDark.copy(alpha = 0.06f),
                    Color.Transparent,
                ),
                center = Offset(size.width * 0.12f, size.height * 0.08f),
                radius = size.minDimension * 0.48f,
            ),
            radius = size.minDimension * 0.48f,
            center = Offset(size.width * 0.12f, size.height * 0.08f),
        )
        // 右上辅助光晕。
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    EdgePrimaryLight.copy(alpha = 0.10f),
                    Color.Transparent,
                ),
                center = Offset(size.width * 0.88f, size.height * 0.18f),
                radius = size.minDimension * 0.38f,
            ),
            radius = size.minDimension * 0.38f,
            center = Offset(size.width * 0.88f, size.height * 0.18f),
        )
        // 底部冷色光晕。
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    EdgeBlue.copy(alpha = 0.07f),
                    Color.Transparent,
                ),
                center = Offset(size.width * 0.45f, size.height * 0.88f),
                radius = size.minDimension * 0.40f,
            ),
            radius = size.minDimension * 0.40f,
            center = Offset(size.width * 0.45f, size.height * 0.88f),
        )
        // 左下金色点缀光晕。
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    EdgeGold.copy(alpha = 0.06f),
                    Color.Transparent,
                ),
                center = Offset(size.width * 0.20f, size.height * 0.70f),
                radius = size.minDimension * 0.32f,
            ),
            radius = size.minDimension * 0.32f,
            center = Offset(size.width * 0.20f, size.height * 0.70f),
        )

        // 纵向网格线。
        val gridStep = size.width / 10f
        for (index in 0..10) {
            val x = index * gridStep
            val alpha = if (index % 3 == 0) 0.12f else 0.05f
            drawLine(
                color = EdgePrimary.copy(alpha = alpha),
                start = Offset(x, 0f),
                end = Offset(x, size.height),
                strokeWidth = 0.8f,
            )
        }
        // 横向网格线。
        val rowStep = size.height / 12f
        for (index in 0..12) {
            val y = index * rowStep
            drawLine(
                color = EdgePrimary.copy(alpha = 0.05f),
                start = Offset(0f, y),
                end = Offset(size.width, y),
                strokeWidth = 0.8f,
            )
        }

        // 顶部和底部暗角，保证内容区域对比度。
        drawRect(
            brush = Brush.verticalGradient(
                colors = listOf(
                    EdgeBg.copy(alpha = 0.15f),
                    Color.Transparent,
                    Color.Transparent,
                    EdgeBg.copy(alpha = 0.25f),
                )
            )
        )
    }
}
