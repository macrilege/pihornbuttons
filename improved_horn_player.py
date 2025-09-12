"""
Raspberry Pi Horn Sound Player
Author: Michael McCullough
Improved version with better organization and error handling
"""

import os
import time
import logging
from pathlib import Path
from typing import List, Optional
import gpiozero
from gpiozero import Button
import random
from signal import pause
from dataclasses import dataclass
from dotenv import load_dotenv

# Hide pygame support prompt
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
from pygame import mixer

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('horn_player.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Configuration class for the horn player"""
    sounds_dir: Path = Path("sounds")
    relay_pin: int = 4
    button_back_pin: int = 20
    button_forward_pin: int = 21
    button_play_pin: int = 16
    relay_delay: float = 0.3
    volume: float = 0.8


class SoundManager:
    """Manages sound files and playback"""
    
    def __init__(self, sounds_dir: Path):
        self.sounds_dir = sounds_dir
        self.sound_files = self._load_sound_files()
        self.current_index = 0
        mixer.init()
        mixer.music.set_volume(0.8)
    
    def _load_sound_files(self) -> List[str]:
        """Load all sound files from the sounds directory"""
        if not self.sounds_dir.exists():
            logger.error(f"Sounds directory {self.sounds_dir} does not exist")
            return []
        
        sound_extensions = {'.mp3', '.wav', '.ogg'}
        files = []
        
        for file_path in self.sounds_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in sound_extensions:
                files.append(file_path.name)
        
        files.sort()  # Sort alphabetically
        logger.info(f"Loaded {len(files)} sound files")
        return files
    
    def get_current_sound(self) -> Optional[str]:
        """Get the currently selected sound"""
        if not self.sound_files:
            return None
        return self.sound_files[self.current_index]
    
    def next_sound(self) -> None:
        """Move to the next sound"""
        if self.sound_files:
            self.current_index = (self.current_index + 1) % len(self.sound_files)
            logger.info(f"Selected: {self.get_current_sound()} ({self.current_index + 1}/{len(self.sound_files)})")
    
    def previous_sound(self) -> None:
        """Move to the previous sound"""
        if self.sound_files:
            self.current_index = (self.current_index - 1) % len(self.sound_files)
            logger.info(f"Selected: {self.get_current_sound()} ({self.current_index + 1}/{len(self.sound_files)})")
    
    def play_current_sound(self) -> bool:
        """Play the currently selected sound"""
        current_sound = self.get_current_sound()
        if not current_sound:
            logger.error("No sound files available")
            return False
        
        sound_path = self.sounds_dir / current_sound
        if not sound_path.exists():
            logger.error(f"Sound file not found: {sound_path}")
            return False
        
        try:
            mixer.music.load(str(sound_path))
            mixer.music.play()
            logger.info(f"Playing: {current_sound}")
            return True
        except Exception as e:
            logger.error(f"Error playing sound: {e}")
            return False
    
    def stop_sound(self) -> None:
        """Stop the currently playing sound"""
        try:
            mixer.music.stop()
            logger.info("Sound stopped")
        except Exception as e:
            logger.error(f"Error stopping sound: {e}")
    
    def is_playing(self) -> bool:
        """Check if a sound is currently playing"""
        return mixer.music.get_busy()
    
    def play_random_sound(self) -> bool:
        """Play a random sound"""
        if self.sound_files:
            old_index = self.current_index
            while self.current_index == old_index and len(self.sound_files) > 1:
                self.current_index = random.randint(0, len(self.sound_files) - 1)
            return self.play_current_sound()
        return False


class HornPlayer:
    """Main horn player class"""
    
    def __init__(self, config: Config):
        self.config = config
        self.sound_manager = SoundManager(config.sounds_dir)
        
        # Setup hardware
        self.relay = gpiozero.OutputDevice(
            config.relay_pin, 
            active_high=False, 
            initial_value=True
        )
        self.relay.off()
        
        # Setup buttons
        self.button_back = Button(config.button_back_pin)
        self.button_forward = Button(config.button_forward_pin)
        self.button_play = Button(config.button_play_pin)
        
        # Bind button events
        self.button_back.when_pressed = self._on_previous
        self.button_forward.when_pressed = self._on_next
        self.button_play.when_pressed = self._on_play
        
        logger.info("Horn player initialized successfully")
    
    def _on_previous(self):
        """Handle previous button press"""
        self.sound_manager.stop_sound()
        self.sound_manager.previous_sound()
    
    def _on_next(self):
        """Handle next button press"""
        self.sound_manager.stop_sound()
        self.sound_manager.next_sound()
    
    def _on_play(self):
        """Handle play button press"""
        self.sound_manager.stop_sound()
        
        if self.sound_manager.play_current_sound():
            # Turn on speaker amplifier
            self.relay.on()
            time.sleep(self.config.relay_delay)
            
            # Wait for sound to finish
            while self.sound_manager.is_playing():
                time.sleep(0.1)
            
            # Turn off speaker amplifier
            time.sleep(0.5)
            self.relay.off()
    
    def run(self):
        """Start the horn player"""
        logger.info("Horn player started. Press Ctrl+C to exit.")
        try:
            pause()
        except KeyboardInterrupt:
            logger.info("Shutting down horn player")
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        self.sound_manager.stop_sound()
        self.relay.off()
        mixer.quit()


def main():
    """Main entry point"""
    config = Config()
    
    if not config.sounds_dir.exists():
        logger.error(f"Sounds directory '{config.sounds_dir}' not found!")
        return
    
    player = HornPlayer(config)
    player.run()


if __name__ == "__main__":
    main()
