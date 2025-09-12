"""
Test Web Interface for Pi Horn Buttons
A standalone web interface for testing without hardware dependencies
"""

import os
import sys
import json
import logging
import time
import threading
from pathlib import Path
from typing import Dict, List, Optional
from flask import Flask, request, jsonify, render_template_string
import random

# Hide pygame support prompt
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Mock hardware for testing
class MockRelay:
    def __init__(self):
        self.state = False
    
    def on(self):
        self.state = True
        logger.info("🔌 Mock Relay: ON")
    
    def off(self):
        self.state = False
        logger.info("🔌 Mock Relay: OFF")

class MockMixer:
    def __init__(self):
        self.is_busy = False
        self.current_sound = None
        self.volume = 0.8
    
    def init(self):
        logger.info("🎵 Mock Mixer: Initialized")
    
    def load(self, sound_path):
        self.current_sound = Path(sound_path).name
        logger.info(f"🎵 Mock Mixer: Loaded {self.current_sound}")
    
    def play(self):
        self.is_busy = True
        logger.info(f"🎵 Mock Mixer: Playing {self.current_sound}")
        # Simulate playback duration
        threading.Thread(target=self._simulate_playback, daemon=True).start()
    
    def stop(self):
        self.is_busy = False
        logger.info("🎵 Mock Mixer: Stopped")
    
    def get_busy(self):
        return self.is_busy
    
    def set_volume(self, volume):
        self.volume = max(0.0, min(1.0, volume))
        logger.info(f"🔊 Mock Mixer: Volume set to {int(self.volume * 100)}%")
    
    def _simulate_playback(self):
        # Simulate random playback duration (1-5 seconds)
        duration = random.uniform(1, 5)
        time.sleep(duration)
        self.is_busy = False
        logger.info(f"🎵 Mock Mixer: Finished playing {self.current_sound}")

# Mock hardware instances
mock_relay = MockRelay()
mock_mixer = MockMixer()
mock_mixer.init()

# Test configuration
TEST_CONFIG = {
    'sounds_dir': Path('sounds'),
    'relay_pin': 4,
    'button_pins': [16, 20, 21],
    'volume': 0.8
}

class TestSoundManager:
    """Test sound manager with mock functionality"""
    
    def __init__(self, sounds_dir: Path):
        self.sounds_dir = sounds_dir
        self.sound_files = self._load_sound_files()
        self.current_index = 0
        
    def _load_sound_files(self) -> List[str]:
        """Load sound files or create mock ones if directory doesn't exist"""
        if not self.sounds_dir.exists():
            logger.warning(f"Sounds directory {self.sounds_dir} not found, using mock sounds")
            return [
                "1-21-gigawatts.mp3",
                "austin_behave.mp3", 
                "chewbaca-1.mp3",
                "darthvader_circleiscomplete.mp3",
                "doc-88-miles-per-hour.mp3",
                "mario-coin-sound.mp3",
                "mario-jump-sound.mp3",
                "pikachu-pika.mp3",
                "r2d2.mp3",
                "star-trek-theme.mp3",
                "thx.mp3",
                "vader-iam-your-father.mp3"
            ]
        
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
        mock_mixer.load(str(sound_path))
        mock_mixer.play()
        return True
    
    def stop_sound(self) -> None:
        mock_mixer.stop()
    
    def is_playing(self) -> bool:
        return mock_mixer.get_busy()
    
    def play_random_sound(self) -> bool:
        if self.sound_files:
            old_index = self.current_index
            while self.current_index == old_index and len(self.sound_files) > 1:
                self.current_index = random.randint(0, len(self.sound_files) - 1)
            return self.play_current_sound()
        return False

# Initialize test sound manager
sound_manager = TestSoundManager(TEST_CONFIG['sounds_dir'])

# Enhanced HTML template with testing features
TEST_WEB_INTERFACE = """
<!DOCTYPE html>
<html>
<head>
    <title>Pi Horn Controller - Test Interface</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { 
            font-family: Arial, sans-serif; 
            margin: 0; 
            padding: 20px; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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
        .test-badge {
            background: #ff6b6b;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.8em;
            display: inline-block;
            margin-top: 10px;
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
        .test-controls {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔊 Pi Horn Controller</h1>
            <span class="test-badge">TEST MODE</span>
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
            <h3>🔊 Volume Control</h3>
            <div class="volume-control">
                <label for="volume">Volume: <span id="volumeValue">80</span>%</label>
                <input type="range" id="volume" class="volume-slider" min="0" max="100" value="80" 
                       onchange="setVolume(this.value)">
            </div>
        </div>
        
        <div class="control-section">
            <h3>🔧 Hardware Status (Simulated)</h3>
            <div class="hardware-status">
                <div class="status-indicator" id="relayStatus">
                    <div>🔌 Relay</div>
                    <div id="relayState">OFF</div>
                </div>
                <div class="status-indicator" id="mixerStatus">
                    <div>🎵 Audio</div>
                    <div id="mixerState">READY</div>
                </div>
                <div class="status-indicator" id="buttonStatus">
                    <div>🎮 Buttons</div>
                    <div>READY</div>
                </div>
            </div>
        </div>
        
        <div class="control-section">
            <h3>🧪 Test Functions</h3>
            <div class="test-controls">
                <button onclick="testHardware()" class="button warning">🔧 Test Hardware</button>
                <button onclick="testAllSounds()" class="button warning">🎵 Test All Sounds</button>
                <button onclick="simulateButtonPress('play')" class="button primary">📱 Simulate Play Button</button>
                <button onclick="simulateButtonPress('next')" class="button primary">📱 Simulate Next Button</button>
                <button onclick="refreshSounds()" class="button primary">🔄 Refresh Sounds</button>
                <button onclick="clearLogs()" class="button">🗑️ Clear Logs</button>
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
            <h3>📋 System Logs</h3>
            <div id="logContainer" class="log-container">
                <div class="log-entry">System initialized in test mode...</div>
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
                addLog(`Loaded ${sounds.length} sounds`);
            } catch (error) {
                showStatus('Failed to load sounds', 'error');
                addLog('Error: Failed to load sounds');
            }
        }
        
        function renderSounds() {
            const grid = document.getElementById('soundGrid');
            grid.innerHTML = sounds.map((sound, index) => 
                `<button class="button" onclick="playSound('${sound}', ${index})">
                    ${sound.replace(/\.(mp3|wav|ogg)$/i, '').replace(/[-_]/g, ' ')}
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
                addLog(`Play: ${filename}`);
                
                if (result.success) {
                    updateMixerStatus('PLAYING');
                    setTimeout(() => updateMixerStatus('READY'), 2000);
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
                addLog('Stop: All sounds stopped');
                updateMixerStatus('READY');
            } catch (error) {
                showStatus('Failed to stop sound', 'error');
            }
        }
        
        async function randomSound() {
            try {
                const response = await fetch('/api/random', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, result.success ? 'success' : 'error');
                addLog('Random: Playing random sound');
                
                if (result.success) {
                    updateMixerStatus('PLAYING');
                    setTimeout(() => updateMixerStatus('READY'), 2000);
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
                addLog('Navigation: Next sound selected');
            } catch (error) {
                showStatus('Failed to navigate', 'error');
            }
        }
        
        async function previousSound() {
            try {
                const response = await fetch('/api/previous', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, 'info');
                addLog('Navigation: Previous sound selected');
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
                addLog(`Volume: Set to ${value}%`);
            } catch (error) {
                console.error('Failed to set volume');
            }
        }
        
        async function testHardware() {
            addLog('Test: Starting hardware test...');
            
            // Test relay
            updateRelayStatus(true);
            addLog('Test: Relay ON');
            setTimeout(() => {
                updateRelayStatus(false);
                addLog('Test: Relay OFF');
            }, 1000);
            
            // Test mixer
            updateMixerStatus('TESTING');
            setTimeout(() => {
                updateMixerStatus('READY');
                addLog('Test: Hardware test completed');
                showStatus('Hardware test completed', 'success');
            }, 2000);
        }
        
        async function testAllSounds() {
            if (sounds.length === 0) {
                showStatus('No sounds to test', 'error');
                return;
            }
            
            addLog(`Test: Testing ${sounds.length} sounds...`);
            let index = 0;
            
            function testNext() {
                if (index < sounds.length) {
                    addLog(`Test: ${index + 1}/${sounds.length} - ${sounds[index]}`);
                    playSound(sounds[index], index);
                    index++;
                    setTimeout(testNext, 1500);
                } else {
                    addLog('Test: All sounds tested');
                    showStatus('All sounds tested', 'success');
                }
            }
            
            testNext();
        }
        
        function simulateButtonPress(button) {
            addLog(`Simulate: ${button} button pressed`);
            
            switch(button) {
                case 'play':
                    if (sounds.length > 0) {
                        playSound(sounds[Math.floor(Math.random() * sounds.length)]);
                    }
                    break;
                case 'next':
                    nextSound();
                    break;
                case 'previous':
                    previousSound();
                    break;
            }
        }
        
        function refreshSounds() {
            addLog('Refresh: Reloading sound list...');
            loadSounds();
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
        
        function updateMixerStatus(status) {
            const element = document.getElementById('mixerStatus');
            const state = document.getElementById('mixerState');
            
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
        
        function clearLogs() {
            const container = document.getElementById('logContainer');
            container.innerHTML = '<div class="log-entry">Logs cleared...</div>';
            currentLogCount = 1;
        }
        
        // Auto-refresh status
        setInterval(async () => {
            try {
                const response = await fetch('/api/status');
                const status = await response.json();
                updateMixerStatus(status.is_playing ? 'PLAYING' : 'READY');
            } catch (error) {
                // Ignore errors in status polling
            }
        }, 1000);
        
        // Load sounds on page load
        loadSounds();
        addLog('Test interface loaded successfully');
    </script>
</body>
</html>
"""

# Setup Flask routes
@app.route('/')
def index():
    return render_template_string(TEST_WEB_INTERFACE)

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
    
    mock_mixer.set_volume(float(volume))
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
            'mixer_volume': mock_mixer.volume,
            'mixer_busy': mock_mixer.is_busy
        }
    })

def main():
    """Run the test web interface"""
    print("🧪 Starting Pi Horn Buttons Test Interface")
    print("=" * 50)
    print(f"📁 Sounds directory: {TEST_CONFIG['sounds_dir']}")
    print(f"🎵 Mock sounds loaded: {len(sound_manager.sound_files)}")
    print("🌐 Starting web server...")
    print("")
    print("🔗 Open your browser to: http://localhost:5001")
    print("📱 Or from another device: http://your-ip:5001")
    print("")
    print("✨ Features available in test mode:")
    print("   • All sound controls (with simulation)")
    print("   • Hardware status monitoring")
    print("   • Test functions for debugging")
    print("   • Real-time logging")
    print("   • Volume control")
    print("")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    try:
        app.run(host='0.0.0.0', port=5001, debug=False)
    except KeyboardInterrupt:
        print("\n👋 Test interface stopped")

if __name__ == "__main__":
    main()
