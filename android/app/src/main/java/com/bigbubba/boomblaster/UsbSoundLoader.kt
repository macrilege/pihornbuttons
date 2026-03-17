package com.bigbubba.boomblaster

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.hardware.usb.UsbConstants
import android.hardware.usb.UsbDevice
import android.hardware.usb.UsbManager
import android.os.Build
import android.os.storage.StorageManager
import android.os.storage.StorageVolume
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.withContext
import java.io.File
import java.io.FileOutputStream

/**
 * Handles detecting USB mass storage devices and copying sound files
 * to the Big Bubba Boom Blaster USB storage.
 */
class UsbSoundLoader(private val context: Context) {

    companion object {
        private const val ACTION_USB_PERMISSION = "com.bigbubba.boomblaster.USB_PERMISSION"
        private const val USB_MASS_STORAGE_CLASS = 8
    }

    private val usbManager: UsbManager =
        context.getSystemService(Context.USB_SERVICE) as UsbManager

    private val _usbStatus = MutableStateFlow<UsbStatus>(UsbStatus.Disabled)
    val usbStatus: StateFlow<UsbStatus> = _usbStatus

    private val _transferProgress = MutableStateFlow<TransferProgress?>(null)
    val transferProgress: StateFlow<TransferProgress?> = _transferProgress

    private val _enabled = MutableStateFlow(false)
    val enabled: StateFlow<Boolean> = _enabled

    private var isRegistered = false

    private val usbReceiver = object : BroadcastReceiver() {
        override fun onReceive(ctx: Context, intent: Intent) {
            when (intent.action) {
                UsbManager.ACTION_USB_DEVICE_ATTACHED -> checkForUsbStorage()
                UsbManager.ACTION_USB_DEVICE_DETACHED -> {
                    _usbStatus.value = UsbStatus.Disconnected
                }
                ACTION_USB_PERMISSION -> {
                    val granted = intent.getBooleanExtra(UsbManager.EXTRA_PERMISSION_GRANTED, false)
                    if (granted) {
                        _usbStatus.value = UsbStatus.Connected("USB device ready")
                    } else {
                        _usbStatus.value = UsbStatus.Error("USB permission denied")
                    }
                }
            }
        }
    }

    fun setEnabled(on: Boolean) {
        _enabled.value = on
        if (on) {
            register()
        } else {
            unregister()
            _usbStatus.value = UsbStatus.Disabled
        }
    }

    private fun register() {
        if (isRegistered) return
        val filter = IntentFilter().apply {
            addAction(UsbManager.ACTION_USB_DEVICE_ATTACHED)
            addAction(UsbManager.ACTION_USB_DEVICE_DETACHED)
            addAction(ACTION_USB_PERMISSION)
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            context.registerReceiver(usbReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
        } else {
            context.registerReceiver(usbReceiver, filter)
        }
        isRegistered = true
        checkForUsbStorage()
    }

    fun unregister() {
        if (!isRegistered) return
        try {
            context.unregisterReceiver(usbReceiver)
        } catch (_: Exception) {}
        isRegistered = false
    }

    fun checkForUsbStorage() {
        val devices = usbManager.deviceList.values
        val massStorage = devices.find { device ->
            (0 until device.interfaceCount).any { i ->
                device.getInterface(i).interfaceClass == USB_MASS_STORAGE_CLASS
            }
        }

        if (massStorage != null) {
            if (usbManager.hasPermission(massStorage)) {
                _usbStatus.value = UsbStatus.Connected("Big Bubba Boom Blaster detected!")
            } else {
                val flags = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S)
                    PendingIntent.FLAG_MUTABLE else 0
                val pi = PendingIntent.getBroadcast(
                    context, 0,
                    Intent(ACTION_USB_PERMISSION),
                    flags
                )
                usbManager.requestPermission(massStorage, pi)
                _usbStatus.value = UsbStatus.Requesting
            }
        } else {
            _usbStatus.value = UsbStatus.Disconnected
        }
    }

    /**
     * Copy selected sound files from app assets to the USB storage.
     * Uses Storage Access Framework to find removable volumes.
     */
    suspend fun loadSoundsToUsb(sounds: List<SoundItem>): Result<Int> =
        withContext(Dispatchers.IO) {
            try {
                val usbPath = findUsbMountPath()
                    ?: return@withContext Result.failure(Exception("USB storage not mounted. Make sure the Boom Blaster is connected via USB OTG."))

                val targetDir = File(usbPath, "BoomBlaster")
                if (!targetDir.exists()) targetDir.mkdirs()

                var copied = 0
                sounds.forEachIndexed { index, sound ->
                    _transferProgress.value = TransferProgress(
                        current = index + 1,
                        total = sounds.size,
                        currentFile = sound.displayName
                    )

                    try {
                        context.assets.open("sounds/${sound.fileName}").use { input ->
                            FileOutputStream(File(targetDir, sound.fileName)).use { output ->
                                input.copyTo(output, bufferSize = 8192)
                            }
                        }
                        copied++
                    } catch (e: Exception) {
                        // Skip files that fail, continue with others
                    }
                }

                _transferProgress.value = null
                Result.success(copied)
            } catch (e: Exception) {
                _transferProgress.value = null
                Result.failure(e)
            }
        }

    /**
     * Find the mount path for removable USB storage.
     */
    private fun findUsbMountPath(): String? {
        val storageManager = context.getSystemService(Context.STORAGE_SERVICE) as StorageManager

        // Check for removable storage volumes
        val volumes: List<StorageVolume> = storageManager.storageVolumes
        for (volume in volumes) {
            if (volume.isRemovable) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    volume.directory?.absolutePath?.let { return it }
                }
            }
        }

        // Fallback: check common USB mount paths
        val commonPaths = listOf(
            "/storage/usbotg",
            "/mnt/usb_storage",
            "/mnt/media_rw"
        )
        for (path in commonPaths) {
            val dir = File(path)
            if (dir.exists() && dir.canWrite()) return path
        }

        return null
    }

    sealed class UsbStatus {
        data object Disabled : UsbStatus()
        data object Disconnected : UsbStatus()
        data object Requesting : UsbStatus()
        data class Connected(val message: String) : UsbStatus()
        data class Error(val message: String) : UsbStatus()
    }

    data class TransferProgress(
        val current: Int,
        val total: Int,
        val currentFile: String
    )
}
