#!/usr/bin/env python3
"""
Setup and run script for the Public Speaking Practice App
This script helps set up the environment and start the server for demo purposes.
"""

import os
import sys
import subprocess
import asyncio
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version.split()[0]} detected")

def install_dependencies():
    """Install required dependencies"""
    print("📦 Installing dependencies...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True)
        print("✅ Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        sys.exit(1)

def setup_env_file():
    """Set up environment file if it doesn't exist"""
    env_file = Path(".env")
    template_file = Path("env_template.txt")
    
    if not env_file.exists():
        if template_file.exists():
            print("🔧 Creating .env file from template...")
            with open(template_file, 'r') as f:
                content = f.read()
            
            with open(env_file, 'w') as f:
                f.write(content)
            print("✅ .env file created successfully")
            print("💡 Edit .env file if you want to customize settings")
        else:
            print("⚠️  No environment template found, using default settings")
    else:
        print("✅ .env file already exists")

def create_upload_directory():
    """Create uploads directory for local file storage"""
    upload_dir = Path("uploads")
    if not upload_dir.exists():
        upload_dir.mkdir(exist_ok=True)
        print("✅ Created uploads directory")

async def setup_database_and_sample_data():
    """Set up database and insert sample data"""
    print("🗄️  Setting up database and sample data...")
    try:
        from sample_data import insert_sample_data
        await insert_sample_data()
        print("✅ Database setup completed")
    except Exception as e:
        print(f"⚠️  Database setup failed: {e}")
        print("💡 Make sure MongoDB is running and accessible")

def start_server():
    """Start the FastAPI server"""
    print("🚀 Starting the server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📖 API documentation at: http://localhost:8000/docs")
    print("🛑 Press Ctrl+C to stop the server")
    
    try:
        subprocess.run([sys.executable, "main.py"])
    except KeyboardInterrupt:
        print("\n👋 Server stopped")

async def main():
    """Main setup and run function"""
    print("🎤 Public Speaking Practice App - Setup & Run")
    print("=" * 50)
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # Setup steps
    check_python_version()
    install_dependencies()
    setup_env_file()
    create_upload_directory()
    await setup_database_and_sample_data()
    
    print("\n✅ Setup completed successfully!")
    print("\n🚀 Starting the server...")
    print("-" * 30)
    
    start_server()

if __name__ == "__main__":
    asyncio.run(main())
