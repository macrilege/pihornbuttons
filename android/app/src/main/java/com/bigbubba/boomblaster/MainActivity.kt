package com.bigbubba.boomblaster

import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {

    private lateinit var soundPlayer: SoundPlayer
    private lateinit var usbLoader: UsbSoundLoader

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        soundPlayer = SoundPlayer(this)
        usbLoader = UsbSoundLoader(this)

        setContent {
            BoomBlasterTheme {
                BoomBlasterApp(soundPlayer, usbLoader, lifecycleScope)
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        soundPlayer.release()
        usbLoader.unregister()
    }
}

// ── Theme ──────────────────────────────────────────────────────────────────────

val BoomDark = Color(0xFF1A1A2E)
val BoomDarker = Color(0xFF0F0F23)
val BoomRed = Color(0xFFD32F2F)
val BoomOrange = Color(0xFFFF6F00)
val BoomGold = Color(0xFFFFD700)
val BoomGreen = Color(0xFF4CAF50)
val BoomText = Color(0xFFFAFAFA)
val BoomDimText = Color(0xFFB0B0B0)

@Composable
fun BoomBlasterTheme(content: @Composable () -> Unit) {
    val colorScheme = darkColorScheme(
        primary = BoomRed,
        secondary = BoomOrange,
        tertiary = BoomGold,
        background = BoomDark,
        surface = BoomDarker,
        onPrimary = BoomText,
        onBackground = BoomText,
        onSurface = BoomText,
    )
    MaterialTheme(colorScheme = colorScheme, content = content)
}

// ── Main App ───────────────────────────────────────────────────────────────────

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BoomBlasterApp(
    soundPlayer: SoundPlayer,
    usbLoader: UsbSoundLoader,
    scope: kotlinx.coroutines.CoroutineScope
) {
    val context = LocalContext.current
    val allSounds = remember { SoundItem.allSounds() }
    val categories = remember { listOf("All") + SoundItem.categories() }

    var selectedIndex by remember { mutableIntStateOf(0) }
    var selectedCategory by remember { mutableStateOf("All") }

    val isPlaying by soundPlayer.isPlaying.collectAsState()
    val currentSound by soundPlayer.currentSound.collectAsState()
    val usbEnabled by usbLoader.enabled.collectAsState()
    val usbStatus by usbLoader.usbStatus.collectAsState()
    val transferProgress by usbLoader.transferProgress.collectAsState()

    val filteredSounds = remember(selectedCategory) {
        if (selectedCategory == "All") allSounds
        else allSounds.filter { it.category == selectedCategory }
    }

    // Reset index when category changes
    LaunchedEffect(selectedCategory) {
        selectedIndex = 0
    }

    Scaffold(
        containerColor = BoomDark,
        topBar = {
            CenterAlignedTopAppBar(
                title = {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(
                            "\uD83D\uDD0A BOOM BLASTER",
                            fontWeight = FontWeight.Black,
                            fontSize = 20.sp,
                            color = BoomGold
                        )
                        Text(
                            "BIG BUBBA",
                            fontWeight = FontWeight.Black,
                            fontSize = 14.sp,
                            color = BoomOrange,
                            letterSpacing = 4.sp
                        )
                    }
                },
                colors = TopAppBarDefaults.centerAlignedTopAppBarColors(
                    containerColor = BoomDarker
                )
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Spacer(modifier = Modifier.height(8.dp))

            // ── USB Status Banner with On/Off Switch ──
            UsbStatusBanner(
                status = usbStatus,
                progress = transferProgress,
                enabled = usbEnabled,
                onToggle = { usbLoader.setEnabled(it) }
            )

            Spacer(modifier = Modifier.height(12.dp))

            // ── Category Filter Chips ──
            CategoryChips(categories, selectedCategory) { selectedCategory = it }

            Spacer(modifier = Modifier.height(12.dp))

            // ── Now Playing Display ──
            NowPlayingDisplay(
                sound = if (selectedIndex in filteredSounds.indices) filteredSounds[selectedIndex] else null,
                isPlaying = isPlaying
            )

            Spacer(modifier = Modifier.height(16.dp))

            // ── Big Control Buttons ──
            ControlButtons(
                onPrev = {
                    if (filteredSounds.isNotEmpty()) {
                        selectedIndex = if (selectedIndex > 0) selectedIndex - 1 else filteredSounds.size - 1
                    }
                },
                onPlay = {
                    if (filteredSounds.isNotEmpty() && selectedIndex in filteredSounds.indices) {
                        soundPlayer.play(filteredSounds[selectedIndex])
                    }
                },
                onStop = { soundPlayer.stop() },
                onNext = {
                    if (filteredSounds.isNotEmpty()) {
                        selectedIndex = if (selectedIndex < filteredSounds.size - 1) selectedIndex + 1 else 0
                    }
                },
                isPlaying = isPlaying
            )

            Spacer(modifier = Modifier.height(12.dp))

            // ── Load to USB Button ──
            LoadToUsbButton(
                usbStatus = usbStatus,
                onLoad = {
                    scope.launch {
                        val result = usbLoader.loadSoundsToUsb(allSounds)
                        result.fold(
                            onSuccess = { count ->
                                Toast.makeText(context, "Loaded $count sounds to Boom Blaster! 🎉", Toast.LENGTH_LONG).show()
                            },
                            onFailure = { error ->
                                Toast.makeText(context, "Error: ${error.message}", Toast.LENGTH_LONG).show()
                            }
                        )
                    }
                }
            )

            Spacer(modifier = Modifier.height(8.dp))

            // ── Sound List ──
            SoundList(
                sounds = filteredSounds,
                selectedIndex = selectedIndex,
                currentPlayingSound = currentSound,
                isPlaying = isPlaying,
                onSelect = { index ->
                    selectedIndex = index
                },
                onPlay = { index ->
                    selectedIndex = index
                    soundPlayer.play(filteredSounds[index])
                }
            )
        }
    }
}

// ── USB Status Banner ──────────────────────────────────────────────────────────

@Composable
fun UsbStatusBanner(
    status: UsbSoundLoader.UsbStatus,
    progress: UsbSoundLoader.TransferProgress?,
    enabled: Boolean,
    onToggle: (Boolean) -> Unit
) {
    val (icon, text, color) = when (status) {
        is UsbSoundLoader.UsbStatus.Disabled -> Triple(Icons.Filled.UsbOff, "USB: Off", BoomDimText)
        is UsbSoundLoader.UsbStatus.Disconnected -> Triple(Icons.Filled.UsbOff, "USB: No device connected", BoomDimText)
        is UsbSoundLoader.UsbStatus.Requesting -> Triple(Icons.Filled.Usb, "USB: Requesting permission...", BoomOrange)
        is UsbSoundLoader.UsbStatus.Connected -> Triple(Icons.Filled.Usb, status.message, BoomGreen)
        is UsbSoundLoader.UsbStatus.Error -> Triple(Icons.Filled.Error, status.message, BoomRed)
    }

    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = BoomDarker),
        shape = RoundedCornerShape(8.dp)
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Icon(icon, contentDescription = null, tint = color, modifier = Modifier.size(20.dp))
            Spacer(modifier = Modifier.width(8.dp))
            Column(modifier = Modifier.weight(1f)) {
                Text(text, color = color, fontSize = 13.sp)
                if (progress != null) {
                    Spacer(modifier = Modifier.height(4.dp))
                    LinearProgressIndicator(
                        progress = progress.current.toFloat() / progress.total,
                        modifier = Modifier.fillMaxWidth(),
                        color = BoomGreen,
                    )
                    Text(
                        "Copying: ${progress.currentFile} (${progress.current}/${progress.total})",
                        color = BoomDimText,
                        fontSize = 11.sp
                    )
                }
            }
            Spacer(modifier = Modifier.width(8.dp))
            Switch(
                checked = enabled,
                onCheckedChange = onToggle,
                colors = SwitchDefaults.colors(
                    checkedThumbColor = BoomGreen,
                    checkedTrackColor = BoomGreen.copy(alpha = 0.4f),
                    uncheckedThumbColor = BoomDimText,
                    uncheckedTrackColor = BoomDimText.copy(alpha = 0.2f)
                )
            )
        }
    }
}

// ── Category Chips ─────────────────────────────────────────────────────────────

@Composable
fun CategoryChips(categories: List<String>, selected: String, onSelect: (String) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        categories.forEach { cat ->
            val isSelected = cat == selected
            val bg by animateColorAsState(
                if (isSelected) BoomRed else BoomDarker,
                label = "chipBg"
            )
            Box(
                modifier = Modifier
                    .clip(RoundedCornerShape(16.dp))
                    .background(bg)
                    .border(1.dp, if (isSelected) BoomRed else BoomDimText.copy(alpha = 0.3f), RoundedCornerShape(16.dp))
                    .clickable { onSelect(cat) }
                    .padding(horizontal = 12.dp, vertical = 6.dp)
            ) {
                Text(
                    cat,
                    fontSize = 12.sp,
                    fontWeight = if (isSelected) FontWeight.Bold else FontWeight.Normal,
                    color = if (isSelected) BoomText else BoomDimText
                )
            }
        }
    }
}

// ── Now Playing Display ────────────────────────────────────────────────────────

@Composable
fun NowPlayingDisplay(sound: SoundItem?, isPlaying: Boolean) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(
            containerColor = Color.Transparent
        ),
        shape = RoundedCornerShape(16.dp)
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(
                    Brush.verticalGradient(
                        colors = listOf(BoomDarker, BoomDark)
                    )
                )
                .border(
                    2.dp,
                    if (isPlaying) BoomOrange.copy(alpha = 0.6f) else BoomDimText.copy(alpha = 0.2f),
                    RoundedCornerShape(16.dp)
                )
                .padding(20.dp),
            contentAlignment = Alignment.Center
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    if (isPlaying) "🔊 NOW PLAYING" else "📻 SELECTED",
                    fontSize = 11.sp,
                    letterSpacing = 3.sp,
                    color = if (isPlaying) BoomOrange else BoomDimText,
                    fontWeight = FontWeight.Bold
                )
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    sound?.displayName ?: "—",
                    fontSize = 22.sp,
                    fontWeight = FontWeight.Black,
                    color = BoomText,
                    textAlign = TextAlign.Center
                )
                if (sound != null) {
                    Spacer(modifier = Modifier.height(4.dp))
                    Text(
                        sound.category,
                        fontSize = 13.sp,
                        color = BoomGold,
                        fontWeight = FontWeight.Medium
                    )
                }
            }
        }
    }
}

// ── Control Buttons ────────────────────────────────────────────────────────────

@Composable
fun ControlButtons(
    onPrev: () -> Unit,
    onPlay: () -> Unit,
    onStop: () -> Unit,
    onNext: () -> Unit,
    isPlaying: Boolean
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceEvenly,
        verticalAlignment = Alignment.CenterVertically
    ) {
        // Back button
        BigRoundButton(
            onClick = onPrev,
            color = BoomDarker,
            borderColor = BoomDimText.copy(alpha = 0.4f),
            size = 60
        ) {
            Icon(Icons.Filled.SkipPrevious, contentDescription = "Previous", tint = BoomText, modifier = Modifier.size(28.dp))
        }

        // PLAY / STOP button (big center button)
        val playScale by animateFloatAsState(
            targetValue = if (isPlaying) 1.1f else 1.0f,
            animationSpec = tween(300),
            label = "playScale"
        )
        BigRoundButton(
            onClick = { if (isPlaying) onStop() else onPlay() },
            color = if (isPlaying) BoomRed else BoomGreen,
            borderColor = if (isPlaying) BoomOrange else BoomGreen,
            size = 90,
            modifier = Modifier.scale(playScale)
        ) {
            Icon(
                if (isPlaying) Icons.Filled.Stop else Icons.Filled.PlayArrow,
                contentDescription = if (isPlaying) "Stop" else "Play",
                tint = Color.White,
                modifier = Modifier.size(44.dp)
            )
        }

        // Forward button
        BigRoundButton(
            onClick = onNext,
            color = BoomDarker,
            borderColor = BoomDimText.copy(alpha = 0.4f),
            size = 60
        ) {
            Icon(Icons.Filled.SkipNext, contentDescription = "Next", tint = BoomText, modifier = Modifier.size(28.dp))
        }
    }
}

@Composable
fun BigRoundButton(
    onClick: () -> Unit,
    color: Color,
    borderColor: Color,
    size: Int,
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit
) {
    Box(
        modifier = modifier
            .size(size.dp)
            .shadow(8.dp, CircleShape)
            .clip(CircleShape)
            .background(color)
            .border(2.dp, borderColor, CircleShape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) {
        content()
    }
}

// ── Load to USB Button ─────────────────────────────────────────────────────────

@Composable
fun LoadToUsbButton(
    usbStatus: UsbSoundLoader.UsbStatus,
    onLoad: () -> Unit
) {
    val isConnected = usbStatus is UsbSoundLoader.UsbStatus.Connected

    Button(
        onClick = onLoad,
        enabled = isConnected,
        modifier = Modifier
            .fillMaxWidth()
            .height(48.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = if (isConnected) BoomOrange else BoomDarker,
            disabledContainerColor = BoomDarker
        ),
        shape = RoundedCornerShape(12.dp)
    ) {
        Icon(
            Icons.Filled.Usb,
            contentDescription = null,
            modifier = Modifier.size(20.dp),
            tint = if (isConnected) Color.White else BoomDimText
        )
        Spacer(modifier = Modifier.width(8.dp))
        Text(
            if (isConnected) "LOAD ALL SOUNDS TO BIG BUBBA"
            else "CONNECT USB TO LOAD SOUNDS",
            fontWeight = FontWeight.Bold,
            fontSize = 13.sp,
            color = if (isConnected) Color.White else BoomDimText
        )
    }
}

// ── Sound List ─────────────────────────────────────────────────────────────────

@Composable
fun SoundList(
    sounds: List<SoundItem>,
    selectedIndex: Int,
    currentPlayingSound: SoundItem?,
    isPlaying: Boolean,
    onSelect: (Int) -> Unit,
    onPlay: (Int) -> Unit,
) {
    LazyColumn(
        modifier = Modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        itemsIndexed(sounds) { index, sound ->
            val isSelected = index == selectedIndex
            val isCurrentlyPlaying = isPlaying && currentPlayingSound?.fileName == sound.fileName

            val bgColor by animateColorAsState(
                when {
                    isCurrentlyPlaying -> BoomRed.copy(alpha = 0.3f)
                    isSelected -> BoomDarker
                    else -> Color.Transparent
                },
                label = "itemBg"
            )

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(8.dp))
                    .background(bgColor)
                    .border(
                        width = if (isSelected) 1.dp else 0.dp,
                        color = if (isSelected) BoomOrange.copy(alpha = 0.5f) else Color.Transparent,
                        shape = RoundedCornerShape(8.dp)
                    )
                    .clickable { onSelect(index) }
                    .padding(horizontal = 12.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                // Track number
                Text(
                    "${index + 1}",
                    modifier = Modifier.width(28.dp),
                    fontSize = 12.sp,
                    color = BoomDimText,
                    fontWeight = FontWeight.Bold
                )

                // Sound info
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        sound.displayName,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = if (isCurrentlyPlaying) BoomOrange else BoomText,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    Text(
                        sound.category,
                        fontSize = 11.sp,
                        color = BoomDimText
                    )
                }

                // Play indicator or button
                if (isCurrentlyPlaying) {
                    Icon(
                        Icons.Filled.GraphicEq,
                        contentDescription = "Playing",
                        tint = BoomOrange,
                        modifier = Modifier.size(20.dp)
                    )
                } else {
                    IconButton(
                        onClick = { onPlay(index) },
                        modifier = Modifier.size(32.dp)
                    ) {
                        Icon(
                            Icons.Filled.PlayCircle,
                            contentDescription = "Play ${sound.displayName}",
                            tint = BoomDimText,
                            modifier = Modifier.size(20.dp)
                        )
                    }
                }
            }
        }

        item { Spacer(modifier = Modifier.height(16.dp)) }
    }
}
