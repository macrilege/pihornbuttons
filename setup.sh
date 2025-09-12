#!/bin/bash

# Pi Horn Buttons Setup Script
# Automates the installation and configuration process

set -e

echo "🔊 Pi Horn Buttons Setup Script"
echo "==============================="

# Check if running on Raspberry Pi
if ! grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null; then
    echo "⚠️  Warning: This doesn't appear to be a Raspberry Pi"
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Update system
echo "📦 Updating system packages..."
sudo apt update
sudo apt upgrade -y

# Install system dependencies
echo "📦 Installing system dependencies..."
sudo apt install -y \
    python3-pip \
    python3-venv \
    python3-dev \
    ffmpeg \
    mpg321 \
    git \
    vim

# Setup GPIO permissions
echo "🔧 Setting up GPIO permissions..."
sudo usermod -a -G gpio $USER

# Create virtual environment
echo "🐍 Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python packages
echo "📦 Installing Python packages..."
pip install --upgrade pip
pip install -r requirements.txt

# Create sounds directory if it doesn't exist
echo "📁 Setting up directories..."
mkdir -p sounds
mkdir -p logs

# Copy environment template
if [ ! -f .env ]; then
    echo "⚙️  Creating environment configuration..."
    cp .env.example .env
    echo "✏️  Please edit .env file with your AWS credentials if you plan to use TTS"
fi

# Set up systemd service (optional)
echo ""
read -p "🚀 Do you want to set up auto-start on boot? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    PROJECT_DIR=$(pwd)
    SERVICE_FILE="/etc/systemd/system/hornplayer.service"
    
    echo "📝 Creating systemd service..."
    sudo tee $SERVICE_FILE > /dev/null <<EOF
[Unit]
Description=Pi Horn Player
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
ExecStart=$PROJECT_DIR/venv/bin/python improved_horn_player.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable hornplayer.service
    
    echo "✅ Service created and enabled"
    echo "   Start: sudo systemctl start hornplayer"
    echo "   Stop:  sudo systemctl stop hornplayer"
    echo "   Status: sudo systemctl status hornplayer"
fi

# Test installation
echo ""
echo "🧪 Testing installation..."
if python -c "import pygame, gpiozero; print('✅ Core dependencies OK')"; then
    echo "✅ Installation successful!"
else
    echo "❌ Installation test failed"
    exit 1
fi

echo ""
echo "🎉 Setup Complete!"
echo "=================="
echo ""
echo "Next steps:"
echo "1. Add your sound files to the 'sounds/' directory"
echo "2. If using TTS, edit .env with your AWS credentials"
echo "3. Test the hardware connections"
echo "4. Run the application:"
echo "   - Physical buttons: python improved_horn_player.py"
echo "   - Web interface:    python network_player.py"
echo ""
echo "⚠️  Note: You may need to logout and login again for GPIO permissions to take effect"
echo ""
echo "📖 See README.md for detailed usage instructions"
