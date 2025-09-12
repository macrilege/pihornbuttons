#!/usr/bin/env python3
"""
Sound Management Utility
Helps manage sound files and test the horn player system
"""

import os
import sys
import argparse
import json
from pathlib import Path
from typing import List, Dict
import time

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from improved_horn_player import SoundManager, Config
    DEPENDENCIES_OK = True
except ImportError as e:
    print(f"Warning: Could not import horn player modules: {e}")
    DEPENDENCIES_OK = False


def list_sounds(sounds_dir: Path) -> List[Dict]:
    """List all sound files with metadata"""
    sounds = []
    
    if not sounds_dir.exists():
        print(f"Sounds directory {sounds_dir} does not exist")
        return sounds
    
    for file_path in sounds_dir.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in {'.mp3', '.wav', '.ogg'}:
            stat = file_path.stat()
            sounds.append({
                'name': file_path.name,
                'path': str(file_path),
                'size': stat.st_size,
                'modified': time.ctime(stat.st_mtime)
            })
    
    return sorted(sounds, key=lambda x: x['name'])


def test_sound_playback(sounds_dir: Path, sound_name: str = None):
    """Test sound playback functionality"""
    if not DEPENDENCIES_OK:
        print("Cannot test playback - dependencies not available")
        return False
    
    try:
        config = Config()
        config.sounds_dir = sounds_dir
        sound_manager = SoundManager(sounds_dir)
        
        if not sound_manager.sound_files:
            print("No sound files found")
            return False
        
        if sound_name:
            if sound_name in sound_manager.sound_files:
                sound_manager.current_index = sound_manager.sound_files.index(sound_name)
            else:
                print(f"Sound '{sound_name}' not found")
                return False
        
        print(f"Testing playback of: {sound_manager.get_current_sound()}")
        
        if sound_manager.play_current_sound():
            print("Playback started successfully")
            
            # Wait for playback to finish
            while sound_manager.is_playing():
                time.sleep(0.1)
            
            print("Playback completed")
            return True
        else:
            print("Failed to start playback")
            return False
    
    except Exception as e:
        print(f"Error during playback test: {e}")
        return False


def validate_sound_files(sounds_dir: Path) -> Dict:
    """Validate sound files and report issues"""
    results = {
        'valid': [],
        'invalid': [],
        'missing': [],
        'duplicates': []
    }
    
    if not sounds_dir.exists():
        results['missing'].append(str(sounds_dir))
        return results
    
    file_names = {}
    
    for file_path in sounds_dir.iterdir():
        if file_path.is_file():
            name = file_path.name.lower()
            
            if file_path.suffix.lower() in {'.mp3', '.wav', '.ogg'}:
                # Check file size
                if file_path.stat().st_size == 0:
                    results['invalid'].append(f"{file_path.name} (empty file)")
                else:
                    results['valid'].append(file_path.name)
                
                # Check for duplicates (same name, different extension)
                base_name = file_path.stem.lower()
                if base_name in file_names:
                    results['duplicates'].append({
                        'name': base_name,
                        'files': [file_names[base_name], file_path.name]
                    })
                else:
                    file_names[base_name] = file_path.name
    
    return results


def organize_sounds(sounds_dir: Path, dry_run: bool = True):
    """Organize sound files by category"""
    categories = {
        'movies': ['vader', 'luke', 'yoda', 'chewbacca', 'r2d2', 'darthvader', 
                  'trek', 'star', 'terminator', 'robocop', 'fifth-element'],
        'games': ['mario', 'pikachu'],
        'misc': ['austin', 'clint', 'knight', 'thx']
    }
    
    sounds = list_sounds(sounds_dir)
    
    for sound in sounds:
        name_lower = sound['name'].lower()
        categorized = False
        
        for category, keywords in categories.items():
            if any(keyword in name_lower for keyword in keywords):
                category_dir = sounds_dir / category
                
                if dry_run:
                    print(f"Would move {sound['name']} -> {category}/")
                else:
                    category_dir.mkdir(exist_ok=True)
                    old_path = Path(sound['path'])
                    new_path = category_dir / sound['name']
                    old_path.rename(new_path)
                    print(f"Moved {sound['name']} -> {category}/")
                
                categorized = True
                break
        
        if not categorized:
            if dry_run:
                print(f"Would keep {sound['name']} in root")
            else:
                print(f"Kept {sound['name']} in root")


def generate_playlist(sounds_dir: Path, output_file: str = "playlist.json"):
    """Generate a playlist file"""
    sounds = list_sounds(sounds_dir)
    
    playlist = {
        'name': 'Horn Player Playlist',
        'created': time.ctime(),
        'sounds': [
            {
                'index': i,
                'name': sound['name'],
                'display_name': sound['name'].replace('-', ' ').replace('_', ' ').title(),
                'path': sound['path']
            }
            for i, sound in enumerate(sounds)
        ]
    }
    
    output_path = Path(output_file)
    with open(output_path, 'w') as f:
        json.dump(playlist, f, indent=2)
    
    print(f"Playlist saved to: {output_path}")
    print(f"Contains {len(playlist['sounds'])} sounds")


def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(description='Sound Management Utility')
    parser.add_argument('--sounds-dir', '-d', type=Path, default=Path('sounds'),
                       help='Sounds directory path')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List all sound files')
    list_parser.add_argument('--json', action='store_true', help='Output as JSON')
    
    # Test command
    test_parser = subparsers.add_parser('test', help='Test sound playback')
    test_parser.add_argument('sound', nargs='?', help='Specific sound to test')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate sound files')
    
    # Organize command
    organize_parser = subparsers.add_parser('organize', help='Organize sounds by category')
    organize_parser.add_argument('--execute', action='store_true', 
                               help='Actually move files (default is dry run)')
    
    # Playlist command
    playlist_parser = subparsers.add_parser('playlist', help='Generate playlist file')
    playlist_parser.add_argument('--output', '-o', default='playlist.json',
                               help='Output file path')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    sounds_dir = args.sounds_dir
    
    if args.command == 'list':
        sounds = list_sounds(sounds_dir)
        
        if args.json:
            print(json.dumps(sounds, indent=2))
        else:
            print(f"Found {len(sounds)} sound files in {sounds_dir}:")
            print("-" * 60)
            for sound in sounds:
                size_mb = sound['size'] / (1024 * 1024)
                print(f"{sound['name']:<30} {size_mb:>6.1f} MB  {sound['modified']}")
    
    elif args.command == 'test':
        success = test_sound_playback(sounds_dir, args.sound)
        sys.exit(0 if success else 1)
    
    elif args.command == 'validate':
        results = validate_sound_files(sounds_dir)
        
        print(f"Sound File Validation Results for {sounds_dir}")
        print("=" * 50)
        print(f"Valid files: {len(results['valid'])}")
        print(f"Invalid files: {len(results['invalid'])}")
        print(f"Missing directories: {len(results['missing'])}")
        print(f"Potential duplicates: {len(results['duplicates'])}")
        
        if results['invalid']:
            print("\nInvalid files:")
            for invalid in results['invalid']:
                print(f"  - {invalid}")
        
        if results['duplicates']:
            print("\nPotential duplicates:")
            for dup in results['duplicates']:
                print(f"  - {dup['name']}: {', '.join(dup['files'])}")
    
    elif args.command == 'organize':
        organize_sounds(sounds_dir, dry_run=not args.execute)
        
        if not args.execute:
            print("\nThis was a dry run. Use --execute to actually move files.")
    
    elif args.command == 'playlist':
        generate_playlist(sounds_dir, args.output)


if __name__ == "__main__":
    main()
