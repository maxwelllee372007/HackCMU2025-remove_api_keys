#!/usr/bin/env python3
"""
AI Service Test Script
Test the new advanced AI feedback system with a sample video
"""

import asyncio
import os
from app.services.ai_service import ai_service


async def test_ai_feedback():
    """Test the AI feedback system"""
    print("🤖 Testing Advanced AI Feedback System")
    print("=" * 50)
    
    # Test with a mock video (you would replace this with actual video path/URL)
    test_video_url = "/uploads/test_video.mp4"  # Replace with actual video
    prompt_title = "Introduce Yourself"
    prompt_description = "Give a 1-minute introduction about yourself"
    duration_seconds = 60.0
    
    print(f"📹 Analyzing video: {test_video_url}")
    print(f"📝 Prompt: {prompt_title}")
    print(f"⏱️  Duration: {duration_seconds} seconds")
    print("\n🔄 Processing... (this may take a few minutes)")
    
    try:
        # Generate feedback
        feedback = await ai_service.generate_video_feedback(
            video_url=test_video_url,
            prompt_title=prompt_title,
            prompt_description=prompt_description,
            duration_seconds=duration_seconds
        )
        
        print("\n✅ Analysis Complete!")
        print("=" * 50)
        
        # Display results
        print(f"📊 Overall Score: {feedback['overall_score']}/10")
        print(f"📝 Transcript: {feedback['transcript'][:100]}...")
        
        print(f"\n🎯 Criteria Scores:")
        for criteria in feedback['criteria_scores']:
            print(f"  • {criteria['name']}: {criteria['score']:.1f}/10 - {criteria['feedback']}")
        
        if 'analysis_metadata' in feedback:
            metadata = feedback['analysis_metadata']
            print(f"\n📈 Detailed Analysis:")
            print(f"  • Filler words: {metadata.get('filler_word_count', 'N/A')}")
            print(f"  • Words per minute: {metadata.get('words_per_minute', 'N/A')}")
            print(f"  • Eye contact: {metadata.get('eye_contact_percentage', 'N/A')}%")
        
        print(f"\n💪 Strengths:")
        for strength in feedback['strengths']:
            print(f"  • {strength}")
        
        print(f"\n🎯 Areas for Improvement:")
        for improvement in feedback['areas_for_improvement']:
            print(f"  • {improvement}")
        
        print(f"\n💬 Overall Feedback:")
        print(f"  {feedback['overall_feedback']}")
        
    except Exception as e:
        print(f"❌ Error during analysis: {e}")
        print("💡 This might be because:")
        print("   - Video file doesn't exist")
        print("   - AI dependencies not installed")
        print("   - API keys not configured")


def check_dependencies():
    """Check if AI dependencies are installed"""
    print("🔍 Checking AI Dependencies")
    print("=" * 30)
    
    dependencies = [
        ("whisper", "Whisper (speech-to-text)"),
        ("cv2", "OpenCV (computer vision)"),
        ("mediapipe", "MediaPipe (face analysis)"),
        ("ffmpeg", "FFmpeg-Python (audio extraction)"),
    ]
    
    all_good = True
    for dep, name in dependencies:
        try:
            __import__(dep)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - Not installed")
            all_good = False
    
    # Check Gemini API
    from app.config import settings
    if settings.gemini_api_key:
        print(f"✅ Gemini API Key - Configured")
    else:
        print(f"⚠️  Gemini API Key - Not configured (will use fallback)")
        
    print()
    return all_good


async def main():
    """Main test function"""
    print("🎤 AI Service Test Suite")
    print("=" * 50)
    
    # Check dependencies first
    if not check_dependencies():
        print("⚠️  Some dependencies are missing.")
        print("   Run: python install_ai_dependencies.py")
        print("   Or: pip install -r requirements.txt")
        response = input("\n📋 Continue with test anyway? (y/N): ").lower().strip()
        if response not in ['y', 'yes']:
            return
    
    # Run the test
    await test_ai_feedback()
    
    print("\n" + "=" * 50)
    print("🎉 Test completed!")
    print("\n💡 To test with a real video:")
    print("   1. Place a video file in the uploads/ directory")
    print("   2. Update test_video_url in this script")
    print("   3. Run this script again")


if __name__ == "__main__":
    asyncio.run(main())
