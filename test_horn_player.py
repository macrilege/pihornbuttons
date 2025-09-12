"""
Test suite for Pi Horn Buttons
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from improved_horn_player import SoundManager, HornPlayer, Config
from tts_manager import TextToSpeechManager


class TestSoundManager:
    """Test SoundManager functionality"""
    
    @pytest.fixture
    def temp_sounds_dir(self):
        """Create temporary sounds directory with test files"""
        temp_dir = Path(tempfile.mkdtemp())
        
        # Create test sound files
        (temp_dir / "test1.mp3").touch()
        (temp_dir / "test2.wav").touch()
        (temp_dir / "test3.ogg").touch()
        (temp_dir / "not_audio.txt").touch()  # Should be ignored
        
        yield temp_dir
        
        # Cleanup
        shutil.rmtree(temp_dir)
    
    def test_load_sound_files(self, temp_sounds_dir):
        """Test loading sound files from directory"""
        with patch('pygame.mixer.init'):
            sound_manager = SoundManager(temp_sounds_dir)
        
        expected_files = ["test1.mp3", "test2.wav", "test3.ogg"]
        assert sound_manager.sound_files == expected_files
        assert len(sound_manager.sound_files) == 3
    
    def test_navigation(self, temp_sounds_dir):
        """Test sound navigation"""
        with patch('pygame.mixer.init'):
            sound_manager = SoundManager(temp_sounds_dir)
        
        # Test next
        assert sound_manager.current_index == 0
        sound_manager.next_sound()
        assert sound_manager.current_index == 1
        
        # Test wrap around
        sound_manager.current_index = 2  # Last file
        sound_manager.next_sound()
        assert sound_manager.current_index == 0  # Should wrap to first
        
        # Test previous
        sound_manager.previous_sound()
        assert sound_manager.current_index == 2  # Should wrap to last
    
    @patch('pygame.mixer.music.load')
    @patch('pygame.mixer.music.play')
    @patch('pygame.mixer.init')
    def test_play_sound(self, mock_init, mock_play, mock_load, temp_sounds_dir):
        """Test sound playback"""
        sound_manager = SoundManager(temp_sounds_dir)
        
        result = sound_manager.play_current_sound()
        
        assert result is True
        mock_load.assert_called_once()
        mock_play.assert_called_once()


class TestConfig:
    """Test configuration handling"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = Config()
        
        assert config.sounds_dir == Path("sounds")
        assert config.relay_pin == 4
        assert config.button_back_pin == 20
        assert config.button_forward_pin == 21
        assert config.button_play_pin == 16


class TestTextToSpeechManager:
    """Test TTS functionality"""
    
    @pytest.fixture
    def temp_output_dir(self):
        """Create temporary output directory"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @patch.dict(os.environ, {
        'AWS_ACCESS_KEY_ID': 'test_key',
        'AWS_SECRET_ACCESS_KEY': 'test_secret',
        'AWS_REGION': 'us-east-1'
    })
    @patch('boto3.Session')
    def test_create_polly_client(self, mock_session, temp_output_dir):
        """Test Polly client creation"""
        mock_client = Mock()
        mock_session.return_value.client.return_value = mock_client
        
        tts = TextToSpeechManager(temp_output_dir)
        
        assert tts.polly_client == mock_client
        mock_session.assert_called_once()
    
    def test_missing_credentials(self, temp_output_dir):
        """Test handling of missing AWS credentials"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="AWS credentials not found"):
                TextToSpeechManager(temp_output_dir)


class TestHardwareIntegration:
    """Test hardware integration (mocked)"""
    
    @patch('gpiozero.OutputDevice')
    @patch('gpiozero.Button')
    @patch('pygame.mixer.init')
    def test_horn_player_init(self, mock_mixer, mock_button, mock_output, temp_sounds_dir):
        """Test HornPlayer initialization"""
        config = Config()
        config.sounds_dir = temp_sounds_dir
        
        # Create test sound files
        (temp_sounds_dir / "test.mp3").touch()
        
        player = HornPlayer(config)
        
        # Verify hardware setup
        mock_output.assert_called_once_with(4, active_high=False, initial_value=True)
        assert mock_button.call_count == 3  # Three buttons
    
    @patch('gpiozero.OutputDevice')
    @patch('gpiozero.Button')
    @patch('pygame.mixer.init')
    @patch('pygame.mixer.music.load')
    @patch('pygame.mixer.music.play')
    @patch('pygame.mixer.music.get_busy', side_effect=[True, True, False])
    def test_play_button_press(self, mock_busy, mock_play, mock_load, mock_mixer, 
                              mock_button, mock_output, temp_sounds_dir):
        """Test play button functionality"""
        config = Config()
        config.sounds_dir = temp_sounds_dir
        
        # Create test sound file
        (temp_sounds_dir / "test.mp3").touch()
        
        player = HornPlayer(config)
        
        # Simulate button press
        player._on_play()
        
        # Verify sound was loaded and played
        mock_load.assert_called_once()
        mock_play.assert_called_once()


class TestErrorHandling:
    """Test error handling scenarios"""
    
    def test_nonexistent_sounds_dir(self):
        """Test handling of non-existent sounds directory"""
        with patch('pygame.mixer.init'):
            sound_manager = SoundManager(Path("/nonexistent/directory"))
        
        assert sound_manager.sound_files == []
    
    @patch('pygame.mixer.music.load', side_effect=Exception("Load error"))
    @patch('pygame.mixer.init')
    def test_sound_load_error(self, mock_init, mock_load, temp_sounds_dir):
        """Test handling of sound loading errors"""
        (temp_sounds_dir / "test.mp3").touch()
        
        sound_manager = SoundManager(temp_sounds_dir)
        result = sound_manager.play_current_sound()
        
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
