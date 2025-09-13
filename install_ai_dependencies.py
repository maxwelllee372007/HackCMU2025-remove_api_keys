#!/usr/bin/env python3
"""
AI Dependencies Installation Helper
This script helps install the required system dependencies for advanced AI analysis
"""

import os
import sys
import subprocess
import platform


def run_command(command, description):
    """Run a command with error handling"""
    print(f"📋 {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} - Success")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed: {e.stderr}")
        return False


def install_system_dependencies():
    """Install system-level dependencies"""
    system = platform.system().lower()
    
    print(f"🖥️  Detected system: {system}")
    
    if system == "darwin":  # macOS
        print("Installing dependencies for macOS...")
        commands = [
            ("brew --version || /bin/bash -c \"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"", "Installing Homebrew"),
            ("brew install ffmpeg", "Installing FFmpeg"),
        ]
    elif system == "linux":
        # Try to detect the package manager
        if os.path.exists("/usr/bin/apt"):  # Ubuntu/Debian
            commands = [
                ("sudo apt update", "Updating package list"),
                ("sudo apt install -y ffmpeg", "Installing FFmpeg"),
            ]
        elif os.path.exists("/usr/bin/yum"):  # CentOS/RHEL
            commands = [
                ("sudo yum update", "Updating package list"),
                ("sudo yum install -y ffmpeg", "Installing FFmpeg"),
            ]
        else:
            print("❓ Unknown Linux distribution. Please install FFmpeg manually:")
            print("   - Ubuntu/Debian: sudo apt install ffmpeg")
            print("   - CentOS/RHEL: sudo yum install ffmpeg")
            return False
    elif system == "windows":
        print("⚠️  Windows detected. Please install FFmpeg manually:")
        print("   1. Download FFmpeg from https://ffmpeg.org/download.html")
        print("   2. Extract to a folder (e.g., C:\\ffmpeg)")
        print("   3. Add C:\\ffmpeg\\bin to your PATH environment variable")
        print("   4. Restart your command prompt/IDE")
        return False
    else:
        print(f"❓ Unsupported system: {system}")
        return False
    
    success = True
    for command, description in commands:
        if not run_command(command, description):
            success = False
    
    return success


def install_python_dependencies():
    """Install Python dependencies"""
    print("🐍 Installing Python AI dependencies...")
    
    # Use the requirements.txt file
    success = run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Installing Python packages from requirements.txt"
    )
    
    return success


def verify_installation():
    """Verify that all dependencies are properly installed"""
    print("🔍 Verifying installation...")
    
    verification_tests = [
        ("ffmpeg -version", "FFmpeg"),
        (f"{sys.executable} -c 'import whisper; print(\"Whisper:\", whisper.__version__)'", "Whisper"),
        (f"{sys.executable} -c 'import mediapipe; print(\"MediaPipe:\", mediapipe.__version__)'", "MediaPipe"),
        (f"{sys.executable} -c 'import cv2; print(\"OpenCV:\", cv2.__version__)'", "OpenCV"),
    ]
    
    all_good = True
    for command, name in verification_tests:
        if not run_command(command, f"Verifying {name}"):
            all_good = False
    
    return all_good


def main():
    """Main installation process"""
    print("🤖 AI Dependencies Installation Helper")
    print("=" * 50)
    
    print("\n🎯 This will install:")
    print("   - FFmpeg (system dependency)")
    print("   - Whisper (speech-to-text)")
    print("   - MediaPipe (face analysis)")
    print("   - OpenCV (computer vision)")
    print("   - Other Python AI packages")
    
    response = input("\n📋 Continue with installation? (y/N): ").lower().strip()
    if response not in ['y', 'yes']:
        print("Installation cancelled.")
        return
    
    success = True
    
    # Step 1: Install system dependencies
    print("\n" + "="*50)
    print("Step 1: System Dependencies")
    if not install_system_dependencies():
        success = False
        print("⚠️  System dependencies failed, but continuing with Python packages...")
    
    # Step 2: Install Python dependencies
    print("\n" + "="*50)
    print("Step 2: Python Dependencies")
    if not install_python_dependencies():
        success = False
    
    # Step 3: Verify installation
    print("\n" + "="*50)
    print("Step 3: Verification")
    verification_success = verify_installation()
    
    # Final report
    print("\n" + "="*50)
    if success and verification_success:
        print("✅ Installation completed successfully!")
        print("\n🎉 Your AI analysis system is ready!")
        print("\n📋 Next steps:")
        print("   1. Add your Gemini API key to the .env file:")
        print("      GEMINI_API_KEY=your-key-here")
        print("   2. Start the server: python main.py")
        print("   3. Upload a video to test AI analysis!")
    else:
        print("❌ Installation encountered some issues.")
        print("\n🛠️  Manual installation may be required for some components.")
        print("\n📋 Check the error messages above and install missing components manually.")


if __name__ == "__main__":
    main()
