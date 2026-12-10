package com.eli.transcriber

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val BrandA = Color(0xFF5B4BDB)   // indigo
val BrandB = Color(0xFF9B4DE0)   // violet

private val Light = lightColorScheme(
    primary = Color(0xFF5546D6), onPrimary = Color.White,
    primaryContainer = Color(0xFFE6E1FF), onPrimaryContainer = Color(0xFF1B0D6E),
    secondary = Color(0xFF7E57C2), secondaryContainer = Color(0xFFF0E6FF), onSecondaryContainer = Color(0xFF2E1255),
    tertiary = Color(0xFF00897B), tertiaryContainer = Color(0xFFD5F5EF), onTertiaryContainer = Color(0xFF00382F),
    background = Color(0xFFFBF9FF), onBackground = Color(0xFF1B1A22),
    surface = Color(0xFFFBF9FF), onSurface = Color(0xFF1B1A22), onSurfaceVariant = Color(0xFF5F5C6E),
    surfaceContainerLowest = Color.White, surfaceContainerLow = Color(0xFFF4F1FC),
    surfaceContainer = Color(0xFFEEEBF8), surfaceContainerHigh = Color(0xFFE8E5F3),
    outlineVariant = Color(0xFFDCD8E8),
)

private val Dark = darkColorScheme(
    primary = Color(0xFFC5BDFF), onPrimary = Color(0xFF2A1A9E),
    primaryContainer = Color(0xFF3F31B8), onPrimaryContainer = Color(0xFFE6E1FF),
    secondary = Color(0xFFD7BBFF), secondaryContainer = Color(0xFF4A2E7A), onSecondaryContainer = Color(0xFFF0E6FF),
    tertiary = Color(0xFF7FDACB), tertiaryContainer = Color(0xFF00504A), onTertiaryContainer = Color(0xFFD5F5EF),
    background = Color(0xFF121118), onBackground = Color(0xFFE6E3EE),
    surface = Color(0xFF121118), onSurface = Color(0xFFE6E3EE), onSurfaceVariant = Color(0xFFB2AEC2),
    surfaceContainerLowest = Color(0xFF0D0C12), surfaceContainerLow = Color(0xFF1B1A22),
    surfaceContainer = Color(0xFF201E28), surfaceContainerHigh = Color(0xFF2A2833),
    outlineVariant = Color(0xFF3A3746),
)

@Composable
fun AppTheme(content: @Composable () -> Unit) =
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) Dark else Light, content = content)
