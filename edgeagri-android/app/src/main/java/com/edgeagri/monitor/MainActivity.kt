package com.edgeagri.monitor

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.lifecycle.viewmodel.compose.viewModel
import com.edgeagri.monitor.ui.app.EdgeAgriApp
import com.edgeagri.monitor.ui.theme.EdgeAgriTheme

/**
 * Android 端主入口。
 * 负责启用全屏沉浸显示、创建 ViewModel，并将界面事件统一交给业务状态层处理。
 */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            EdgeAgriTheme {
                val viewModel: MainViewModel = viewModel()
                val uiState by viewModel.uiState.collectAsState()

                // Compose 根界面只消费状态和回调，数据连接、账号和设备控制逻辑集中在 ViewModel。
                EdgeAgriApp(
                    uiState = uiState,
                    onReconnect = viewModel::reconnect,
                    onSaveConfig = viewModel::saveBrokerConfig,
                    onControl = viewModel::sendControl,
                    onPhoneLogin = viewModel::loginWithPhone,
                    onRegister = viewModel::registerAccount,
                    onWechatLogin = viewModel::loginWithWechatDemo,
                    onLookupProfile = viewModel::lookupProfile,
                    onLogout = viewModel::logout,
                )
            }
        }
    }
}
