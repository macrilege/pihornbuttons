"""
Network-triggered sound player
Improved version with web interface and API
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from flask import Flask, request, jsonify, render_template_string
import threading
import time

# Import our sound manager
from improved_horn_player import SoundManager, Config

# Hide pygame support prompt
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

logger = logging.getLogger(__name__)

app = Flask(__name__)

# HTML template for web interface
WEB_INTERFACE = """
<!DOCTYPE html>
<html>
<head>
    <title>Pi Horn Controller</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f0f0f0; }
        .container { max-width: 600px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; }
        .sound-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
        .sound-button { 
            padding: 15px; 
            background: #007bff; 
            color: white; 
            border: none; 
            border-radius: 5px; 
            cursor: pointer; 
            font-size: 16px;
        }
        .sound-button:hover { background: #0056b3; }
        .sound-button:active { background: #004085; }
        .controls { margin: 20px 0; text-align: center; }
        .status { padding: 10px; margin: 10px 0; border-radius: 5px; }
        .success { background: #d4edda; color: #155724; }
        .error { background: #f8d7da; color: #721c24; }
        .volume-control { margin: 10px 0; }
        .volume-slider { width: 100%; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔊 Pi Horn Controller</h1>
        
        <div class="controls">
            <button onclick="stopSound()" class="sound-button" style="background: #dc3545;">Stop All</button>
            <button onclick="randomSound()" class="sound-button" style="background: #28a745;">Random Sound</button>
        </div>
        
        <div class="volume-control">
            <label for="volume">Volume: <span id="volumeValue">80</span>%</label>
            <input type="range" id="volume" class="volume-slider" min="0" max="100" value="80" 
                   onchange="setVolume(this.value)">
        </div>
        
        <div id="status" class="status" style="display: none;"></div>
        
        <h3>Available Sounds:</h3>
        <div id="soundGrid" class="sound-grid">
            <!-- Sounds will be loaded here -->
        </div>
    </div>

    <script>
        let sounds = [];
        
        async function loadSounds() {
            try {
                const response = await fetch('/api/sounds');
                sounds = await response.json();
                renderSounds();
            } catch (error) {
                showStatus('Failed to load sounds', 'error');
            }
        }
        
        function renderSounds() {
            const grid = document.getElementById('soundGrid');
            grid.innerHTML = sounds.map(sound => 
                `<button class="sound-button" onclick="playSound('${sound}')">
                    ${sound.replace(/\.(mp3|wav|ogg)$/i, '').replace(/[-_]/g, ' ')}
                </button>`
            ).join('');
        }
        
        async function playSound(filename) {
            try {
                const response = await fetch('/api/play', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ sound: filename })
                });
                const result = await response.json();
                showStatus(result.message, result.success ? 'success' : 'error');
            } catch (error) {
                showStatus('Failed to play sound', 'error');
            }
        }
        
        async function stopSound() {
            try {
                const response = await fetch('/api/stop', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, 'success');
            } catch (error) {
                showStatus('Failed to stop sound', 'error');
            }
        }
        
        async function randomSound() {
            try {
                const response = await fetch('/api/random', { method: 'POST' });
                const result = await response.json();
                showStatus(result.message, result.success ? 'success' : 'error');
            } catch (error) {
                showStatus('Failed to play random sound', 'error');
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
            } catch (error) {
                console.error('Failed to set volume');
            }
        }
        
        function showStatus(message, type) {
            const status = document.getElementById('status');
            status.textContent = message;
            status.className = `status ${type}`;
            status.style.display = 'block';
            setTimeout(() => status.style.display = 'none', 3000);
        }
        
        // Load sounds on page load
        loadSounds();
    </script>
</body>
</html>
"""


class NetworkSoundPlayer:
    """Network-controlled sound player"""
    
    def __init__(self, config: Config):
        self.config = config
        self.sound_manager = SoundManager(config.sounds_dir)
        self.is_playing = False
        
        # Setup Flask routes
        self._setup_routes()
        
        logger.info("Network sound player initialized")
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @app.route('/')
        def index():
            return render_template_string(WEB_INTERFACE)
        
        @app.route('/api/sounds', methods=['GET'])
        def get_sounds():
            return jsonify(self.sound_manager.sound_files)
        
        @app.route('/api/play', methods=['POST'])
        def play_sound():
            data = request.get_json()
            sound_name = data.get('sound')
            
            if not sound_name:
                return jsonify({'success': False, 'message': 'No sound specified'})
            
            if sound_name not in self.sound_manager.sound_files:
                return jsonify({'success': False, 'message': 'Sound not found'})
            
            # Set the sound and play it
            self.sound_manager.current_index = self.sound_manager.sound_files.index(sound_name)
            
            if self.sound_manager.play_current_sound():
                threading.Thread(target=self._monitor_playback, daemon=True).start()
                return jsonify({'success': True, 'message': f'Playing: {sound_name}'})
            else:
                return jsonify({'success': False, 'message': 'Failed to play sound'})
        
        @app.route('/api/play/<int:index>', methods=['POST'])
        def play_sound_by_index(index):
            if 0 <= index < len(self.sound_manager.sound_files):
                self.sound_manager.current_index = index
                sound_name = self.sound_manager.get_current_sound()
                
                if self.sound_manager.play_current_sound():
                    threading.Thread(target=self._monitor_playback, daemon=True).start()
                    return jsonify({'success': True, 'message': f'Playing: {sound_name}'})
                else:
                    return jsonify({'success': False, 'message': 'Failed to play sound'})
            else:
                return jsonify({'success': False, 'message': 'Invalid sound index'})
        
        @app.route('/api/stop', methods=['POST'])
        def stop_sound():
            self.sound_manager.stop_sound()
            self.is_playing = False
            return jsonify({'success': True, 'message': 'Sound stopped'})
        
        @app.route('/api/random', methods=['POST'])
        def play_random():
            if self.sound_manager.play_random_sound():
                threading.Thread(target=self._monitor_playback, daemon=True).start()
                current_sound = self.sound_manager.get_current_sound()
                return jsonify({'success': True, 'message': f'Playing random: {current_sound}'})
            else:
                return jsonify({'success': False, 'message': 'Failed to play random sound'})
        
        @app.route('/api/volume', methods=['POST'])
        def set_volume():
            data = request.get_json()
            volume = data.get('volume', 0.8)
            
            try:
                from pygame import mixer
                mixer.music.set_volume(max(0.0, min(1.0, float(volume))))
                return jsonify({'success': True, 'message': f'Volume set to {int(volume * 100)}%'})
            except Exception as e:
                return jsonify({'success': False, 'message': f'Failed to set volume: {e}'})
        
        @app.route('/api/status', methods=['GET'])
        def get_status():
            return jsonify({
                'is_playing': self.sound_manager.is_playing(),
                'current_sound': self.sound_manager.get_current_sound(),
                'current_index': self.sound_manager.current_index,
                'total_sounds': len(self.sound_manager.sound_files)
            })
    
    def _monitor_playback(self):
        """Monitor playback and update status"""
        self.is_playing = True
        while self.sound_manager.is_playing() and self.is_playing:
            time.sleep(0.1)
        self.is_playing = False
    
    def run(self, host='0.0.0.0', port=5000, debug=False):
        """Start the web server"""
        logger.info(f"Starting web server on http://{host}:{port}")
        app.run(host=host, port=port, debug=debug)


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Network Sound Player')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=5000, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--sound', help='Play specific sound file and exit')
    parser.add_argument('--index', type=int, help='Play sound by index and exit')
    parser.add_argument('--random', action='store_true', help='Play random sound and exit')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    config = Config()
    
    if not config.sounds_dir.exists():
        logger.error(f"Sounds directory '{config.sounds_dir}' not found!")
        return
    
    player = NetworkSoundPlayer(config)
    
    # Command line sound playing
    if args.sound or args.index is not None or args.random:
        if args.sound:
            if args.sound in player.sound_manager.sound_files:
                player.sound_manager.current_index = player.sound_manager.sound_files.index(args.sound)
                player.sound_manager.play_current_sound()
            else:
                print(f"Sound '{args.sound}' not found")
                return
        elif args.index is not None:
            if 0 <= args.index < len(player.sound_manager.sound_files):
                player.sound_manager.current_index = args.index
                player.sound_manager.play_current_sound()
            else:
                print(f"Invalid index {args.index}")
                return
        elif args.random:
            player.sound_manager.play_random_sound()
        
        # Wait for playback to finish
        while player.sound_manager.is_playing():
            time.sleep(0.1)
        return
    
    # Start web server
    player.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
