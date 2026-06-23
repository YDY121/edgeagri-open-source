package com.edgeagri.monitor.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable

private val EdgeDarkColors = darkColorScheme(
    primary = EdgePrimary,
    onPrimary = EdgeBg,
    primaryContainer = EdgePrimaryDark,
    onPrimaryContainer = EdgeText,
    secondary = EdgeGreen,
    onSecondary = EdgeBg,
    secondaryContainer = EdgeGreenDark,
    onSecondaryContainer = EdgeText,
    tertiary = EdgeGold,
    onTertiary = EdgeBg,
    tertiaryContainer = EdgeGoldDark,
    onTertiaryContainer = EdgeBg,
    error = EdgeRed,
    onError = EdgeBg,
    errorContainer = EdgeRed.copy(alpha = 0.2f),
    onErrorContainer = EdgeRedLight,
    background = EdgeBg,
    onBackground = EdgeText,
    surface = EdgeSurface0,
    onSurface = EdgeText,
    surfaceVariant = EdgeSurface1,
    onSurfaceVariant = EdgeTextSecondary,
    outline = EdgeLineStrong,
    outlineVariant = EdgeLine,
    inverseSurface = EdgeText,
    inverseOnSurface = EdgeBg,
    inversePrimary = EdgePrimaryDark,
    scrim = EdgeBgDeep,
)

@Composable
fun EdgeAgriTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = EdgeDarkColors,
        typography = EdgeTypography,
        content = content,
    )
}
