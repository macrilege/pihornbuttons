# Big Bubba Boom Blaster - Android Radio App

Android app version of the Raspberry Pi horn button sound player. Features a radio-style interface with big buttons for browsing and playing sounds, plus USB transfer to load sounds onto the Big Bubba Boom Blaster hardware.

## Features

- **Radio-style UI** with forward/back/play buttons (just like the original Pi GPIO buttons)
- **24 sound effects** from movies, games, and pop culture (Star Wars, Mario, Terminator, etc.)
- **Category filtering** — browse by Movies, Star Wars, Games, TV, or All
- **USB transfer** — connect the Boom Blaster via USB OTG and load all sounds with one tap
- **Now Playing display** with animated playback indicator
- **Dark theme** with red/orange/gold accent colors

## Setup

### 1. Copy sounds into assets
Before building, copy the sound files from the project root into the Android assets folder:

```powershell
# From the project root (pihornbuttons/)
Copy-Item -Path "sounds/*" -Destination "android/app/src/main/assets/sounds/" -Recurse
```

### 2. Build with Android Studio
1. Open the `android/` folder in Android Studio
2. Sync Gradle
3. Build & Run on a device or emulator

### USB OTG Transfer
1. Connect the Big Bubba Boom Blaster to your Android phone via USB OTG cable
2. Grant USB permission when prompted
3. Tap **"LOAD ALL SOUNDS TO BOOM BLASTER"**
4. Sounds are copied to a `BoomBlaster/` folder on the USB device

## Architecture

| File | Purpose |
|------|---------|
| `MainActivity.kt` | Jetpack Compose UI — radio-style interface with all controls |
| `SoundPlayer.kt` | MediaPlayer wrapper for playing sounds from assets |
| `SoundItem.kt` | Sound data model with categories and display names |
| `UsbSoundLoader.kt` | USB mass storage detection & file transfer to Boom Blaster |

## Original Pi Version
The original Raspberry Pi version used GPIO buttons (pins 16, 20, 21) and a relay on pin 4 to control a PA speaker. This Android version replaces the physical buttons with touchscreen controls and adds USB transfer capability.
