#!/usr/bin/env python3
"""
Test Interface Launcher
Handles dependencies and provides fallback options
"""

import sys
import subprocess
from pathlib import Path

def check_and_install_flask():
    """Check if Flask is available and offer to install it"""
    try:
        import flask
        return True
    except ImportError:
        print("🔧 Flask is required for the test web interface")
        print("Would you like to install it? (This will use pip)")
        
        choice = input("Install Flask? [y/N]: ").lower().strip()
        if choice in ['y', 'yes']:
            try:
                print("📦 Installing Flask...")
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'flask'])
                print("✅ Flask installed successfully!")
                return True
            except subprocess.CalledProcessError:
                print("❌ Failed to install Flask")
                return False
        else:
            print("❌ Flask is required for the web interface")
            return False

def main():
    """Main launcher"""
    print("🧪 Pi Horn Buttons Test Interface Launcher")
    print("=" * 45)
    
    # Check Python version
    if sys.version_info < (3, 6):
        print("❌ Python 3.6 or higher is required")
        sys.exit(1)
    
    # Check and install Flask if needed
    if not check_and_install_flask():
        print("\n💡 Alternative: You can test the core functionality without web interface:")
        print("   python sound_manager.py list")
        print("   python sound_manager.py test")
        sys.exit(1)
    
    # Try to run the test interface
    try:
        print("\n🚀 Starting test web interface...")
        from test_web_interface import main as run_test_interface
        run_test_interface()
    except Exception as e:
        print(f"❌ Error starting test interface: {e}")
        print("\n🔧 Troubleshooting:")
        print("   • Make sure you're in the project directory")
        print("   • Check that all files are present")
        print("   • Try: python test_web_interface.py")
        sys.exit(1)

if __name__ == "__main__":
    main()
