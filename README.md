# Pi Horn Buttons

A Raspberry Pi-based sound player with physical buttons and web interface for triggering audio clips.

## Features

- 🎵 Physical button controls (Next, Previous, Play)
- 🌐 Web interface for remote control
- 🎤 Text-to-speech integration with AWS Polly
- 🔊 Speaker amplifier control via relay
- 📱 Mobile-friendly web interface
- 🎲 Random sound selection
- 🔧 Configurable settings

## Hardware Requirements

- Raspberry Pi (any model with GPIO)
- 3 Push buttons
- Relay module for speaker amplifier control
- Speaker/amplifier
- MicroSD card (8GB+)

## Wiring

| Component | GPIO Pin | Description |
|-----------|----------|-------------|
| Play Button | 16 | Trigger sound playback |
| Forward Button | 21 | Next sound |
| Back Button | 20 | Previous sound |
| Relay | 4 | Speaker amplifier control |

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd pihornbuttons
   ```

2. **Install system dependencies:**
   ```bash
   sudo apt update
   sudo apt install python3-pip python3-venv ffmpeg mpg321
   ```

3. **Create virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

4. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Setup environment variables (optional, for TTS):**
   ```bash
   cp .env.example .env
   # Edit .env with your AWS credentials
   ```

6. **Add sound files:**
   - Place your sound files (MP3, WAV, OGG) in the `sounds/` directory
   - Supported formats: `.mp3`, `.wav`, `.ogg`

## Usage

### Physical Button Mode

Run the main horn player with physical button controls:

```bash
python improved_horn_player.py
```

### Web Interface Mode

Start the web server for remote control:

```bash
python network_player.py
```

Then open `http://your-pi-ip:5000` in a web browser.

### Command Line Usage

Play a specific sound:
```bash
python network_player.py --sound "mario-coin-sound.mp3"
```

Play random sound:
```bash
python network_player.py --random
```

Play sound by index:
```bash
python network_player.py --index 5
```

### Text-to-Speech

Convert text to speech and add to sound library:

```bash
python tts_manager.py "Hello, this is a test message"
```

## API Endpoints

When running in web mode, the following API endpoints are available:

- `GET /api/sounds` - List all available sounds
- `POST /api/play` - Play specific sound by name
- `POST /api/play/<index>` - Play sound by index
- `POST /api/stop` - Stop current playback
- `POST /api/random` - Play random sound
- `POST /api/volume` - Set volume level
- `GET /api/status` - Get current playback status

## Configuration

Edit the `Config` class in `improved_horn_player.py` to customize:

- GPIO pin assignments
- Sound directory location
- Relay timing
- Volume settings

## Sound File Management

The system automatically scans the `sounds/` directory for compatible audio files. Supported formats:
- MP3 (.mp3)
- WAV (.wav)
- OGG (.ogg)

## Auto-Start on Boot

To run the horn player automatically on boot:

1. Create a systemd service:
   ```bash
   sudo nano /etc/systemd/system/hornplayer.service
   ```

2. Add the following content:
   ```ini
   [Unit]
   Description=Pi Horn Player
   After=network.target

   [Service]
   Type=simple
   User=pi
   WorkingDirectory=/home/pi/pihornbuttons
   ExecStart=/home/pi/pihornbuttons/venv/bin/python improved_horn_player.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

3. Enable and start the service:
   ```bash
   sudo systemctl enable hornplayer.service
   sudo systemctl start hornplayer.service
   ```

## Troubleshooting

### Common Issues

1. **GPIO Permission Errors:**
   - Add user to gpio group: `sudo usermod -a -G gpio $USER`
   - Logout and login again

2. **Audio Issues:**
   - Check ALSA configuration: `alsamixer`
   - Verify audio output: `aplay /usr/share/sounds/alsa/Front_Left.wav`

3. **Import Errors:**
   - Ensure virtual environment is activated
   - Install missing dependencies: `pip install -r requirements.txt`

4. **AWS Polly Issues:**
   - Verify AWS credentials in `.env` file
   - Check AWS region settings
   - Ensure IAM user has Polly permissions

### Logging

Logs are written to `horn_player.log` in the project directory.

## Security Notes

- Never commit AWS credentials to version control
- Use environment variables for sensitive configuration
- Consider using IAM roles for AWS access on EC2
- Restrict web interface access if needed

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is open source. See LICENSE file for details.

## Author

Michael McCullough
