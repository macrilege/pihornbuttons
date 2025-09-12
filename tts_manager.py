"""
Text-to-Speech module using AWS Polly
Improved version with better error handling and security
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class TextToSpeechManager:
    """Manages text-to-speech conversion using AWS Polly"""
    
    def __init__(self, output_dir: Path = Path("sounds")):
        self.output_dir = output_dir
        self.output_dir.mkdir(exist_ok=True)
        
        # Initialize Polly client
        self.polly_client = self._create_polly_client()
    
    def _create_polly_client(self):
        """Create AWS Polly client with credentials from environment"""
        try:
            aws_access_key = os.getenv('AWS_ACCESS_KEY_ID')
            aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
            aws_region = os.getenv('AWS_REGION', 'us-east-1')
            
            if not aws_access_key or not aws_secret_key:
                raise ValueError("AWS credentials not found in environment variables")
            
            session = boto3.Session(
                aws_access_key_id=aws_access_key,
                aws_secret_access_key=aws_secret_key,
                region_name=aws_region
            )
            
            return session.client('polly')
            
        except Exception as e:
            logger.error(f"Failed to create Polly client: {e}")
            raise
    
    def synthesize_speech(
        self, 
        text: str, 
        voice_id: str = 'Salli',
        output_filename: Optional[str] = None,
        volume_boost: float = 3.5
    ) -> Optional[Path]:
        """
        Convert text to speech and save as MP3 file
        
        Args:
            text: Text to convert to speech
            voice_id: Polly voice ID to use
            output_filename: Custom filename (without extension)
            volume_boost: Volume amplification factor
            
        Returns:
            Path to the generated audio file, or None if failed
        """
        if not text.strip():
            logger.error("Empty text provided")
            return None
        
        if not output_filename:
            # Generate filename from text (sanitized)
            safe_text = "".join(c for c in text if c.isalnum() or c in (' ', '-', '_')).rstrip()
            output_filename = safe_text[:50].replace(' ', '_').lower()
        
        try:
            # Synthesize speech
            response = self.polly_client.synthesize_speech(
                VoiceId=voice_id,
                OutputFormat='mp3',
                Text=text
            )
            
            # Save original audio
            temp_path = self.output_dir / f"{output_filename}_temp.mp3"
            final_path = self.output_dir / f"{output_filename}.mp3"
            
            with open(temp_path, 'wb') as file:
                file.write(response['AudioStream'].read())
            
            # Amplify volume using ffmpeg
            if self._amplify_audio(temp_path, final_path, volume_boost):
                temp_path.unlink()  # Remove temporary file
                logger.info(f"Successfully created: {final_path}")
                return final_path
            else:
                # If amplification fails, use original
                temp_path.rename(final_path)
                logger.warning(f"Volume amplification failed, using original: {final_path}")
                return final_path
                
        except (BotoCoreError, ClientError) as e:
            logger.error(f"AWS Polly error: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return None
    
    def _amplify_audio(self, input_path: Path, output_path: Path, volume: float) -> bool:
        """Amplify audio using ffmpeg"""
        try:
            import subprocess
            
            command = [
                'ffmpeg', '-y',
                '-i', str(input_path),
                '-af', f'volume={volume}',
                str(output_path)
            ]
            
            result = subprocess.run(
                command, 
                capture_output=True, 
                text=True, 
                check=True
            )
            
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg error: {e.stderr}")
            return False
        except FileNotFoundError:
            logger.warning("ffmpeg not found, skipping volume amplification")
            return False
        except Exception as e:
            logger.error(f"Error amplifying audio: {e}")
            return False
    
    def play_audio(self, audio_path: Path) -> bool:
        """Play audio file using mpg321 or pygame"""
        try:
            import subprocess
            
            # Try mpg321 first
            try:
                subprocess.run(['mpg321', str(audio_path)], check=True)
                return True
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
            
            # Fallback to pygame
            try:
                import pygame
                pygame.mixer.init()
                pygame.mixer.music.load(str(audio_path))
                pygame.mixer.music.play()
                
                while pygame.mixer.music.get_busy():
                    import time
                    time.sleep(0.1)
                
                return True
            except ImportError:
                logger.error("Neither mpg321 nor pygame available for audio playback")
                return False
                
        except Exception as e:
            logger.error(f"Error playing audio: {e}")
            return False


def main():
    """CLI interface for text-to-speech conversion"""
    if len(sys.argv) < 2:
        print("Usage: python tts_manager.py 'text to convert'")
        print("Example: python tts_manager.py 'Hello, this is a test'")
        sys.exit(1)
    
    text = sys.argv[1]
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        tts = TextToSpeechManager()
        audio_path = tts.synthesize_speech(text)
        
        if audio_path:
            print(f"Audio saved to: {audio_path}")
            
            # Play the audio
            if tts.play_audio(audio_path):
                print("Audio played successfully")
            else:
                print("Failed to play audio")
        else:
            print("Failed to generate audio")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"TTS conversion failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
