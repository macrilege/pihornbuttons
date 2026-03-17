package com.bigbubba.boomblaster

import android.content.Context
import android.content.res.AssetFileDescriptor
import android.media.MediaPlayer
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

class SoundPlayer(private val context: Context) {

    private var mediaPlayer: MediaPlayer? = null

    private val _isPlaying = MutableStateFlow(false)
    val isPlaying: StateFlow<Boolean> = _isPlaying

    private val _currentSound = MutableStateFlow<SoundItem?>(null)
    val currentSound: StateFlow<SoundItem?> = _currentSound

    fun play(sound: SoundItem) {
        stop()
        _currentSound.value = sound

        try {
            val afd: AssetFileDescriptor = context.assets.openFd("sounds/${sound.fileName}")
            mediaPlayer = MediaPlayer().apply {
                setDataSource(afd.fileDescriptor, afd.startOffset, afd.length)
                afd.close()
                prepare()
                setOnCompletionListener {
                    _isPlaying.value = false
                }
                start()
            }
            _isPlaying.value = true
        } catch (e: Exception) {
            _isPlaying.value = false
            _currentSound.value = null
        }
    }

    fun stop() {
        mediaPlayer?.let {
            if (it.isPlaying) it.stop()
            it.release()
        }
        mediaPlayer = null
        _isPlaying.value = false
    }

    fun release() {
        stop()
        _currentSound.value = null
    }
}
