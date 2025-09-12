"""
Real Audio Test Web Interface for Pi Horn Buttons
A web interface that actually plays real sound files
"""

import os
import sys
import subprocess
import threading
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional
from flask import Flask, request, jsonify, render_template_string

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Real hardware simulation with actual audio
class RealAudioPlayer:
    def __init__(self):
        self.current_process = None
        self.is_busy = False
        self.current_sound = None
        self.volume = 0.8
    
    def init(self):
        logger.info("🎵 Real Audio Player: Initialized")
    
    def load(self, sound_path):
        self.current_sound = Path(sound_path).name
        logger.info(f"🎵 Real Audio Player: Loaded {self.current_sound}")
    
    def play(self):
        if self.current_sound:
            self.is_busy = True
            logger.info(f"🎵 Real Audio Player: Playing {self.current_sound}")
            
            # Use mpg321 or fallback to aplay
            sound_path = Path("sounds") / self.current_sound
            
            try:
                # Try mpg321 first (for MP3)
                if sound_path.suffix.lower() == '.mp3':
                    self.current_process = subprocess.Popen(
                        ['mpg321', str(sound_path)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                else:
                    # Use aplay for WAV files
                    self.current_process = subprocess.Popen(
                        ['aplay', str(sound_path)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                
                # Monitor playback in background
                threading.Thread(target=self._monitor_playback, daemon=True).start()
                
            except FileNotFoundError as e:
                logger.error(f"Audio player not found: {e}")
                self.is_busy = False
            except Exception as e:
                logger.error(f"Error playing audio: {e}")
                self.is_busy = False
    
    def stop(self):
        if self.current_process:
            try:
                self.current_process.terminate()
                self.current_process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.current_process.kill()
            except Exception as e:
                logger.error(f"Error stopping audio: {e}")
        
        self.is_busy = False
        self.current_process = None
        logger.info("🎵 Real Audio Player: Stopped")
    
    def get_busy(self):
        return self.is_busy
    
    def set_volume(self, volume):
        self.volume = max(0.0, min(1.0, volume))
        logger.info(f"🔊 Real Audio Player: Volume set to {int(self.volume * 100)}%")
        
        # Try to set system volume using amixer
        try:
            volume_percent = int(self.volume * 100)
            subprocess.run(['amixer', 'set', 'Master', f'{volume_percent}%'], 
                         capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("Could not set system volume")
    
    def _monitor_playback(self):
        """Monitor the audio process and update status when finished"""
        if self.current_process:
            try:
                self.current_process.wait()
                self.is_busy = False
                logger.info(f"🎵 Real Audio Player: Finished playing {self.current_sound}")
            except Exception as e:
                logger.error(f"Error monitoring playback: {e}")
                self.is_busy = False

class MockRelay:
    def __init__(self):
        self.state = False
    
    def on(self):
        self.state = True
        logger.info("🔌 Mock Relay: ON")
    
    def off(self):
        self.state = False
        logger.info("🔌 Mock Relay: OFF")

# Hardware instances
mock_relay = MockRelay()
real_audio = RealAudioPlayer()
real_audio.init()

# Configuration
CONFIG = {
    'sounds_dir': Path('sounds'),
    'relay_pin': 4,
    'button_pins': [16, 20, 21],
    'volume': 0.8
}

class RealSoundManager:
    """Sound manager with real audio playback"""
    
    def __init__(self, sounds_dir: Path):
        self.sounds_dir = sounds_dir
        self.sound_files = self._load_sound_files()
        self.current_index = 0
        
    def _load_sound_files(self) -> List[str]:
        """Load sound files"""
        if not self.sounds_dir.exists():
            logger.warning(f"Sounds directory {self.sounds_dir} not found")
            return []
        
        sound_extensions = {'.mp3', '.wav', '.ogg'}
        files = []
        
        for file_path in self.sounds_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in sound_extensions:
                files.append(file_path.name)
        
        files.sort()
        logger.info(f"Loaded {len(files)} sound files")
        return files
    
    def get_current_sound(self) -> Optional[str]:
        if not self.sound_files:
            return None
        return self.sound_files[self.current_index]
    
    def next_sound(self) -> None:
        if self.sound_files:
            self.current_index = (self.current_index + 1) % len(self.sound_files)
            logger.info(f"Selected: {self.get_current_sound()} ({self.current_index + 1}/{len(self.sound_files)})")
    
    def previous_sound(self) -> None:
        if self.sound_files:
            self.current_index = (self.current_index - 1) % len(self.sound_files)
            logger.info(f"Selected: {self.get_current_sound()} ({self.current_index + 1}/{len(self.sound_files)})")
    
    def play_current_sound(self) -> bool:
        current_sound = self.get_current_sound()
        if not current_sound:
            return False
        
        sound_path = self.sounds_dir / current_sound
        real_audio.load(str(sound_path))
        real_audio.play()
        return True
    
    def stop_sound(self) -> None:
        real_audio.stop()
    
    def is_playing(self) -> bool:
        return real_audio.get_busy()
    
    def play_random_sound(self) -> bool:
        if self.sound_files:
            import random
            old_index = self.current_index
            while self.current_index == old_index and len(self.sound_files) > 1:
                self.current_index = random.randint(0, len(self.sound_files) - 1)
            return self.play_current_sound()
        return False

# Initialize sound manager
sound_manager = RealSoundManager(CONFIG['sounds_dir'])

# Enhanced HTML template
REAL_AUDIO_WEB_INTERFACE = """
<!DOCTYPE html>
<html>
<head>
    <title>Pi Horn Controller - Real Audio Test</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { 
            font-family: Arial, sans-serif; 
            margin: 0; 
            padding: 20px; 
            background: linear-gradient(135deg, #2E8B57 0%, #228B22 100%);
            color: white;
            min-height: 100vh;
        }
        .container { 
            max-width: 800px; 
            margin: 0 auto; 
            background: rgba(255, 255, 255, 0.1); 
            padding: 30px; 
            border-radius: 15px; 
            backdrop-filter: blur(10px);
            box-shadow: 0 8px 32px rgba(31, 38, 135, 0.37);
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .header h1 {
            margin: 0;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .real-badge {
            background: #32CD32;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.8em;
            display: inline-block;
            margin-top: 10px;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(50, 205, 50, 0.7); }
            70% { box-shadow: 0 0 0 10px rgba(50, 205, 50, 0); }
            100% { box-shadow: 0 0 0 0 rgba(50, 205, 50, 0); }
        }
        .controls { 
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin: 20px 0; 
        }
        .control-section {
            background: rgba(255, 255, 255, 0.1);
            padding: 20px;
            border-radius: 10px;
            margin: 10px 0;
        }
        .control-section h3 {
            margin-top: 0;
            color: #fff;
            border-bottom: 2px solid rgba(255,255,255,0.3);
            padding-bottom: 10px;
        }
        .sound-grid { 
            display: grid; 
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); 
            gap: 10px; 
        }
        .button { 
            padding: 15px; 
            background: rgba(255, 255, 255, 0.2); 
            color: white; 
            border: none; 
            border-radius: 8px; 
            cursor: pointer; 
            font-size: 16px;
            transition: all 0.3s ease;
            backdrop-filter: blur(5px);
        }
        .button:hover { 
            background: rgba(255, 255, 255, 0.3); 
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        .button:active { 
            transform: translateY(0);
        }
        .button.primary { background: rgba(0, 123, 255, 0.6); }
        .button.danger { background: rgba(220, 53, 69, 0.6); }
        .button.success { background: rgba(40, 167, 69, 0.6); }
        .button.warning { background: rgba(255, 193, 7, 0.6); color: #333; }
        
        .status { 
            padding: 15px; 
            margin: 10px 0; 
            border-radius: 8px; 
            backdrop-filter: blur(5px);
        }
        .status.success { background: rgba(40, 167, 69, 0.3); }
        .status.error { background: rgba(220, 53, 69, 0.3); }
        .status.info { background: rgba(0, 123, 255, 0.3); }
        
        .volume-control { 
            margin: 20px 0; 
        }
        .volume-slider { 
            width: 100%; 
            height: 8px;
            border-radius: 4px;
            background: rgba(255,255,255,0.3);
            outline: none;
        }
        .hardware-status {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 10px;
            margin: 20px 0;
        }
        .status-indicator {
            text-align: center;
            padding: 10px;
            border-radius: 8px;
            background: rgba(255,255,255,0.1);
        }
        .status-indicator.active {
            background: rgba(40, 167, 69, 0.6);
        }
        .log-container {
            max-height: 200px;
            overflow-y: auto;
            background: rgba(0,0,0,0.3);
            padding: 15px;
            border-radius: 8px;
            font-family: monospace;
            font-size: 0.9em;
        }
        .log-entry {
            margin: 2px 0;
            padding: 2px 0;
        }
        .real-notice {
            background: rgba(50, 205, 50, 0.3);
            padding: 15px;
            border-radius: 8px;
            margin: 15px 0;
            border-left: 4px solid #32CD32;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔊 Pi Horn Controller</h1>
            <span class="real-badge">REAL AUDIO MODE</span>
        </div>
        
        <div class="real-notice">
            <strong>🎵 Real Audio Mode Active!</strong><br>
            This interface will play actual sound files through your speakers. Make sure your volume is at a comfortable level.
        </div>
        
        <div class="control-section">
            <h3>🎮 Main Controls</h3>
            <div class="controls">
                <button onclick="stopSound()" class="button danger">⏹️ Stop All</button>
                <button onclick="randomSound()" class="button success">🎲 Random Sound</button>
                <button onclick="previousSound()" class="button primary">⏮️ Previous</button>
                <button onclick="nextSound()" class="button primary">⏭️ Next</button>
            </div>
        </div>
        
        <div class="control-section">
            <h3>🔊 System Volume Control</h3>
            <div class="volume-control">
                <label for="volume">Volume: <span id="volumeValue">80</span>%</label>
                <input type="range" id="volume" class="volume-slider" min="0" max="100" value="80" 
                       onchange="setVolume(this.value)">
                <small>Note: This attempts to control system volume</small>
            </div>
        </div>
        
        <div class="control-section">
            <h3>🔧 Hardware Status</h3>
            <div class="hardware-status">
                <div class="status-indicator" id="relayStatus">
                    <div>🔌 Relay</div>
                    <div id="relayState">OFF</div>
                </div>
                <div class="status-indicator" id="audioStatus">
                    <div>🎵 Audio</div>
                    <div id="audioState">READY</div>
                </div>
                <div class="status-indicator" id="buttonStatus">
                    <div>🎮 Buttons</div>
                    <div>READY</div>
                </div>
            </div>
        </div>
        
        <div id="status" class="status" style="display: none;"></div>
        
        <div class="control-section">
            <h3>🎵 Available Sounds (<span id="soundCount">0</span>)</h3>
            <div id="soundGrid" class="sound-grid">
                <!-- Sounds will be loaded here -->
            </div>
        </div>
        
        <div class="control-section">
            <h3>📋 Audio Logs</h3>
            <div id="logContainer" class="log-container">
                <div class="log-entry">Real audio system initialized...</div>
            </div>
        </div>
    </div>

    <script>
        let sounds = [];
        let currentLogCount = 0;
        
        async function loadSounds() {
            try {
                const response = await fetch('/api/sounds');
                sounds = await response.json();
                renderSounds();
                document.getElementById('soundCount').textContent = sounds.length;
                addLog(`Loaded ${sounds.length} real sound files`);
            } catch (error) {
                showStatus('Failed to load sounds', 'error');
                addLog('Error: Failed to load sounds');
            }
        }
        
        function renderSounds() {
            const grid = document.getElementById('soundGrid');
            grid.innerHTML = sounds.map((sound, index) => 
                `<button class="button" onclick="playSound('${sound}', ${index})">
                    🎵 ${sound.replace(/\\.(mp3|wav|ogg)$/i, '').replace(/[-_]/g, ' ')}
                </button>`
            ).join('');
        }
        
        async function playSound(filename, index = null) {
            try {
                const response = await fetch('/api/play', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ sound: filename })
                });
                const result = await response.json();
                showStatus(result.message, result.success ? 'success' : 'error');
                addLog(`Playing: ${filename}`);
                
                if (result.success) {
                    updateAudioStatus('PLAYING');
                }
            } catch (error) {
                showStatus('Failed to play sound', 'error');
                addLog('Error: Failed to play sound');
            }
        }
        
        async function stopSound() {
            try {
                const response = await fetch('/api/stop', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, 'success');
                addLog('Stopped all audio playback');
                updateAudioStatus('READY');
            } catch (error) {
                showStatus('Failed to stop sound', 'error');
            }
        }
        
        async function randomSound() {
            try {
                const response = await fetch('/api/random', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, result.success ? 'success' : 'error');
                addLog('Playing random sound');
                
                if (result.success) {
                    updateAudioStatus('PLAYING');
                }
            } catch (error) {
                showStatus('Failed to play random sound', 'error');
            }
        }
        
        async function nextSound() {
            try {
                const response = await fetch('/api/next', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, 'info');
                addLog('Selected next sound');
            } catch (error) {
                showStatus('Failed to navigate', 'error');
            }
        }
        
        async function previousSound() {
            try {
                const response = await fetch('/api/previous', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, 'info');
                addLog('Selected previous sound');
            } catch (error) {
                showStatus('Failed to navigate', 'error');
            }
        }
        
        async function setVolume(value) {
            document.getElementById('volumeValue').textContent = value;
            try {
                await fetch('/api/volume', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ volume: parseInt(value) / 100 })
                });
                addLog(`System volume set to ${value}%`);
            } catch (error) {
                console.error('Failed to set volume');
            }
        }
        
        function updateRelayStatus(active) {
            const element = document.getElementById('relayStatus');
            const state = document.getElementById('relayState');
            
            if (active) {
                element.classList.add('active');
                state.textContent = 'ON';
            } else {
                element.classList.remove('active');
                state.textContent = 'OFF';
            }
        }
        
        function updateAudioStatus(status) {
            const element = document.getElementById('audioStatus');
            const state = document.getElementById('audioState');
            
            state.textContent = status;
            
            if (status === 'PLAYING') {
                element.classList.add('active');
            } else {
                element.classList.remove('active');
            }
        }
        
        function showStatus(message, type) {
            const status = document.getElementById('status');
            status.textContent = message;
            status.className = `status ${type}`;
            status.style.display = 'block';
            setTimeout(() => status.style.display = 'none', 3000);
        }
        
        function addLog(message) {
            const container = document.getElementById('logContainer');
            const timestamp = new Date().toLocaleTimeString();
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            entry.textContent = `[${timestamp}] ${message}`;
            
            container.appendChild(entry);
            container.scrollTop = container.scrollHeight;
            
            currentLogCount++;
            if (currentLogCount > 50) {
                container.removeChild(container.firstChild);
                currentLogCount--;
            }
        }
        
        // Auto-refresh status
        setInterval(async () => {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                updateAudioStatus(status.is_playing ? 'PLAYING' : 'READY');
                updateRelayStatus(status.hardware.relay);
            } catch (error) {
                // Ignore errors in status polling
            }
        }, 1000);
        
        // Load sounds on page load
        loadSounds();
        addLog('Real audio interface loaded successfully');
        addLog('Ready to play actual sound files!');
    </script>
</body>
</html>
"""

# Setup Flask routes
@app.route('/')
def index():
    return render_template_string(REAL_AUDIO_WEB_INTERFACE)

@app.route('/api/sounds', methods=['GET'])
def get_sounds():
    return jsonify(sound_manager.sound_files)

@app.route('/api/play', methods=['POST'])
def play_sound():
    data = request.get_json()
    sound_name = data.get('sound')
    
    if not sound_name:
        return jsonify({'success': False, 'message': 'No sound specified'})
    
    if sound_name not in sound_manager.sound_files:
        return jsonify({'success': False, 'message': 'Sound not found'})
    
    # Stop any current playback
    sound_manager.stop_sound()
    
    # Set the sound and play it
    sound_manager.current_index = sound_manager.sound_files.index(sound_name)
    
    # Simulate relay control
    mock_relay.on()
    threading.Thread(target=lambda: [time.sleep(0.3), mock_relay.off()], daemon=True).start()
    
    if sound_manager.play_current_sound():
        return jsonify({'success': True, 'message': f'Playing: {sound_name}'})
    else:
        return jsonify({'success': False, 'message': 'Failed to play sound'})

@app.route('/api/stop', methods=['POST'])
def stop_sound():
    sound_manager.stop_sound()
    mock_relay.off()
    return jsonify({'success': True, 'message': 'Sound stopped'})

@app.route('/api/random', methods=['POST'])
def play_random():
    sound_manager.stop_sound()
    mock_relay.on()
    threading.Thread(target=lambda: [time.sleep(0.3), mock_relay.off()], daemon=True).start()
    
    if sound_manager.play_random_sound():
        current_sound = sound_manager.get_current_sound()
        return jsonify({'success': True, 'message': f'Playing random: {current_sound}'})
    else:
        return jsonify({'success': False, 'message': 'Failed to play random sound'})

@app.route('/api/next', methods=['POST'])
def next_sound():
    sound_manager.next_sound()
    current_sound = sound_manager.get_current_sound()
    return jsonify({'success': True, 'message': f'Selected: {current_sound}'})

@app.route('/api/previous', methods=['POST'])
def previous_sound():
    sound_manager.previous_sound()
    current_sound = sound_manager.get_current_sound()
    return jsonify({'success': True, 'message': f'Selected: {current_sound}'})

@app.route('/api/volume', methods=['POST'])
def set_volume():
    data = request.get_json()
    volume = data.get('volume', 0.8)
    
    real_audio.set_volume(float(volume))
    return jsonify({'success': True, 'message': f'Volume set to {int(volume * 100)}%'})

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify({
        'is_playing': sound_manager.is_playing(),
        'current_sound': sound_manager.get_current_sound(),
        'current_index': sound_manager.current_index,
        'total_sounds': len(sound_manager.sound_files),
        'hardware': {
            'relay': mock_relay.state,
            'audio_volume': real_audio.volume,
            'audio_busy': real_audio.is_busy
        }
    })

def main():
    """Run the real audio test interface"""
    print("🎵 Starting Pi Horn Buttons Real Audio Test Interface")
    print("=" * 55)
    print(f"📁 Sounds directory: {CONFIG['sounds_dir']}")
    print(f"🎵 Real sounds loaded: {len(sound_manager.sound_files)}")
    print("🌐 Starting web server...")
    print("")
    print("🔗 Open your browser to: http://localhost:5002")
    print("📱 Or from another device: http://your-ip:5002")
    print("")
    print("✨ Features available in real audio mode:")
    print("   • ACTUAL sound playback through speakers")
    print("   • Real volume control (system level)")
    print("   • Hardware status monitoring")
    print("   • All web interface features")
    print("")
    print("🔊 Make sure your volume is at a comfortable level!")
    print("Press Ctrl+C to stop")
    print("=" * 55)
    
    try:
        app.run(host='0.0.0.0', port=5002, debug=False)
    except KeyboardInterrupt:
        print("\n👋 Real audio test interface stopped")

if __name__ == "__main__":
    main()
