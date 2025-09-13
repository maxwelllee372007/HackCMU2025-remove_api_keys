#!/usr/bin/env python3
"""
S3 Download Test Script
Test the S3 video download functionality for AI analysis
"""

import asyncio
import os
from app.services.ai_service import ai_service


async def test_s3_url_parsing():
    """Test S3 URL parsing functionality"""
    print("🔗 Testing S3 URL Parsing")
    print("=" * 30)
    
    test_urls = [
        # S3 protocol URLs
        "s3://my-bucket/videos/test_video.mp4",
        "s3://public-speaking-videos/user123_video.mov",
        
        # S3 HTTPS URLs (bucket.s3.region.amazonaws.com format)
        "https://my-bucket.s3.us-east-1.amazonaws.com/videos/test_video.mp4",
        "https://public-speaking-videos.s3.us-west-2.amazonaws.com/user456_video.mov",
        
        # Local URLs (should not parse as S3)
        "/uploads/local_video.mp4",
        
        # Regular HTTP URLs (should not parse as S3)
        "https://example.com/video.mp4",
    ]
    
    for url in test_urls:
        s3_info = ai_service._parse_s3_url(url)
        if s3_info:
            print(f"✅ {url}")
            print(f"   Bucket: {s3_info['bucket']}")
            print(f"   Key: {s3_info['key']}")
        else:
            print(f"❌ {url} (not S3 or invalid format)")
        print()


async def test_s3_download():
    """Test actual S3 download (requires valid S3 setup)"""
    print("📥 Testing S3 Download")
    print("=" * 30)
    
    # Check if S3 is configured
    if not ai_service.s3_client:
        print("❌ S3 client not available. Check your AWS credentials in .env:")
        print("   AWS_ACCESS_KEY_ID=your-access-key")
        print("   AWS_SECRET_ACCESS_KEY=your-secret-key")
        print("   AWS_REGION=your-region")
        return
    
    print("✅ S3 client initialized")
    
    # Test with a sample S3 URL (replace with your actual S3 URL)
    test_s3_url = "s3://your-bucket/path/to/test-video.mp4"
    
    print(f"🔄 Testing download from: {test_s3_url}")
    print("   (Replace with your actual S3 video URL)")
    
    try:
        video_path = await ai_service._download_video(test_s3_url)
        
        if video_path:
            print(f"✅ Download successful: {video_path}")
            
            # Check file exists and has content
            if os.path.exists(video_path):
                file_size = os.path.getsize(video_path)
                print(f"   File size: {file_size} bytes")
                
                # Cleanup
                ai_service._cleanup_temp_files(video_path)
                print("✅ Cleanup completed")
            else:
                print("❌ Downloaded file doesn't exist")
        else:
            print("❌ Download failed")
            
    except Exception as e:
        print(f"❌ Error during download: {e}")


async def test_full_ai_analysis_with_s3():
    """Test full AI analysis pipeline with S3 video"""
    print("🤖 Testing Full AI Analysis with S3")
    print("=" * 40)
    
    # Replace with your actual S3 video URL
    s3_video_url = "s3://your-bucket/path/to/speaking-video.mp4"
    
    print(f"📹 Analyzing S3 video: {s3_video_url}")
    print("   (Replace with your actual S3 video URL)")
    
    try:
        feedback = await ai_service.generate_video_feedback(
            video_url=s3_video_url,
            prompt_title="Test S3 Analysis",
            prompt_description="Testing AI analysis with S3 video",
            duration_seconds=60.0
        )
        
        print("✅ Analysis completed!")
        print(f"📊 Overall Score: {feedback['overall_score']}/10")
        print(f"📝 Transcript: {feedback['transcript'][:100]}...")
        
        if 'analysis_metadata' in feedback:
            metadata = feedback['analysis_metadata']
            print(f"🎯 Metrics: {metadata.get('filler_word_count', 'N/A')} fillers, "
                  f"{metadata.get('words_per_minute', 'N/A')} WPM, "
                  f"{metadata.get('eye_contact_percentage', 'N/A')}% eye contact")
        
    except Exception as e:
        print(f"❌ Analysis failed: {e}")


async def main():
    """Main test function"""
    print("🪣 S3 Integration Test Suite")
    print("=" * 50)
    
    print("\n📋 This test suite will:")
    print("   1. Test S3 URL parsing")
    print("   2. Test S3 video download")
    print("   3. Test full AI analysis with S3 video")
    
    print("\n⚙️  Prerequisites:")
    print("   - AWS credentials in .env file")
    print("   - S3 bucket with video files")
    print("   - AI dependencies installed")
    
    response = input("\n📋 Continue with tests? (y/N): ").lower().strip()
    if response not in ['y', 'yes']:
        print("Tests cancelled.")
        return
    
    # Run tests
    await test_s3_url_parsing()
    
    print("\n" + "="*50)
    await test_s3_download()
    
    print("\n" + "="*50)
    await test_full_ai_analysis_with_s3()
    
    print("\n" + "="*50)
    print("🎉 S3 integration tests completed!")
    print("\n💡 Next steps:")
    print("   1. Upload videos to your S3 bucket")
    print("   2. Update video URLs in test script")
    print("   3. Run AI analysis on real S3 videos")


if __name__ == "__main__":
    asyncio.run(main())
