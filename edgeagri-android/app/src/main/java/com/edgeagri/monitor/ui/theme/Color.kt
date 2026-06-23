package com.edgeagri.monitor.ui.theme

import androidx.compose.ui.graphics.Color

// Background
val EdgeBg = Color(0xFF071214)
val EdgeBgAlt = Color(0xFF0B1F25)
val EdgeBgDeep = Color(0xFF040D0F)

// Surface layers — from deepest to shallowest
val EdgeSurface0 = Color(0xFF0A1A1E)
val EdgeSurface1 = Color(0xCC102427)
val EdgeSurface2 = Color(0xEE122B2E)
val EdgeSurface3 = Color(0x991A3437)
val EdgeSurfaceGlass = Color(0x99122E32)

// Primary — teal-cyan
val EdgePrimary = Color(0xFF2DD4BF)
val EdgePrimaryLight = Color(0xFF5EEAD4)
val EdgePrimaryDark = Color(0xFF14B8A6)
val EdgePrimaryMuted = Color(0x332DD4BF)

// Secondary — green
val EdgeGreen = Color(0xFF5EEAD4)
val EdgeGreenLight = Color(0xFF86EFAC)
val EdgeGreenDark = Color(0xFF22C55E)

// Accent — warm gold
val EdgeGold = Color(0xFFFACC15)
val EdgeGoldLight = Color(0xFFFDE68A)
val EdgeGoldDark = Color(0xFFEAB308)

// Semantic
val EdgeOrange = Color(0xFFFB923C)
val EdgeRed = Color(0xFFFB7185)
val EdgeRedLight = Color(0xFFFDA4AF)
val EdgeBlue = Color(0xFF72C7FF)
val EdgeBlueDark = Color(0xFF38BDF8)
val EdgePurple = Color(0xFFA78BFA)

// Text
val EdgeText = Color(0xFFF8FAFC)
val EdgeTextSecondary = Color(0xFFCBD5E1)
val EdgeMuted = Color(0xFF94A3B8)
val EdgeHint = Color(0xFF64748B)

// Line & border
val EdgeLine = Color(0x332DD4BF)
val EdgeLineStrong = Color(0x662DD4BF)
val EdgeBorder = Color(0x22FFFFFF)

// Legacy aliases for backward compat — keep existing references working
@Deprecated("Use EdgeSurface1", ReplaceWith("EdgeSurface1"))
val EdgePanel = EdgeSurface1
@Deprecated("Use EdgeSurface2", ReplaceWith("EdgeSurface2"))
val EdgePanelStrong = EdgeSurface2
@Deprecated("Use EdgeSurfaceGlass", ReplaceWith("EdgeSurfaceGlass"))
val EdgePanelSoft = EdgeSurfaceGlass
@Deprecated("Use EdgePrimary", ReplaceWith("EdgePrimary"))
val EdgeCyan = EdgePrimary
@Deprecated("Use EdgePrimaryDark", ReplaceWith("EdgePrimaryDark"))
val EdgeCyanDeep = EdgePrimaryDark
