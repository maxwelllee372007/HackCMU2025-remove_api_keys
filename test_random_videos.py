#!/usr/bin/env python3
"""
Random Videos API Test Script
Test the new randomized video endpoints for presentation purposes
"""

import requests
import json
from datetime import datetime


class RandomVideosAPITester:
    def __init__(self, base_url="http://localhost:8000", token=None):
        self.base_url = base_url
        self.headers = {"Authorization": f"Bearer {token}"} if token else {}
    
    def login(self, email, password):
        """Login and get auth token"""
        response = requests.post(
            f"{self.base_url}/api/auth/login",
            data={"username": email, "password": password}
        )
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            self.headers = {"Authorization": f"Bearer {token}"}
            print(f"✅ Logged in successfully")
            return token
        else:
            print(f"❌ Login failed: {response.status_code} - {response.text}")
            return None
    
    def test_random_videos(self, limit=5, include_own=True, processed_only=True):
        """Test GET /api/videos/random"""
        print(f"\n🎲 Testing: GET /api/videos/random")
        print("=" * 50)
        
        params = {
            "limit": limit,
            "include_own": include_own,
            "processed_only": processed_only
        }
        
        response = requests.get(
            f"{self.base_url}/api/videos/random",
            headers=self.headers,
            params=params
        )
        
        if response.status_code == 200:
            videos = response.json()
            print(f"✅ Random videos retrieved successfully")
            print(f"📊 Videos returned: {len(videos)}")
            
            if videos:
                print(f"\n📹 Sample Videos:")
                for i, video in enumerate(videos[:3], 1):  # Show first 3
                    print(f"   {i}. \"{video.get('title', 'Untitled')}\"")
                    print(f"      Prompt: {video.get('prompt_title', 'Unknown')}")
                    print(f"      User: {video.get('user_name', 'Unknown')}")
                    print(f"      Score: {'✅' if video.get('has_feedback') else '⏳'} "
                          f"{'Processed' if video.get('is_processed') else 'Processing'}")
                    print(f"      Duration: {video.get('duration_seconds', 0)}s")
            else:
                print("📋 No videos available with current filters")
            
            return videos
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            return None
    
    def test_video_showcase(self, limit=8):
        """Test GET /api/videos/showcase"""
        print(f"\n🎪 Testing: GET /api/videos/showcase")
        print("=" * 50)
        
        params = {"limit": limit}
        
        response = requests.get(
            f"{self.base_url}/api/videos/showcase",
            headers=self.headers,
            params=params
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Video showcase retrieved successfully")
            
            showcase_videos = data.get("showcase_videos", [])
            statistics = data.get("statistics", {})
            
            print(f"📊 Showcase Statistics:")
            print(f"   - Videos shown: {statistics.get('videos_shown', 0)}")
            print(f"   - Average score: {statistics.get('average_score', 'N/A')}/10")
            print(f"   - Total videos in system: {statistics.get('total_videos_in_system', 0)}")
            print(f"   - Processed videos: {statistics.get('processed_videos', 0)}")
            print(f"   - Success rate: {statistics.get('success_rate', 'N/A')}")
            
            print(f"\n🎬 Showcase Videos:")
            for i, video in enumerate(showcase_videos[:5], 1):  # Show first 5
                print(f"   {i}. \"{video.get('title', 'Untitled')}\"")
                print(f"      Prompt: {video.get('prompt_title', 'Unknown')}")
                print(f"      User: {video.get('user_name', 'Anonymous')}")
                
                if video.get('overall_score'):
                    print(f"      Score: {video.get('overall_score')}/10")
                    
                    # Show analysis preview
                    analysis = video.get('analysis_preview', {})
                    if analysis:
                        metrics = []
                        if analysis.get('wpm'):
                            metrics.append(f"{analysis['wpm']} WPM")
                        if analysis.get('eye_contact'):
                            metrics.append(f"{analysis['eye_contact']}% eye contact")
                        if analysis.get('filler_count') is not None:
                            metrics.append(f"{analysis['filler_count']} fillers")
                        
                        if metrics:
                            print(f"      Metrics: {', '.join(metrics)}")
                    
                    # Show strengths
                    strengths = video.get('top_strengths', [])
                    if strengths:
                        print(f"      Strengths: {', '.join(strengths)}")
                else:
                    print(f"      Score: Pending analysis")
                print()
            
            print(f"🕒 Generated at: {data.get('generated_at', 'Unknown')}")
            return data
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            return None
    
    def test_different_configurations(self):
        """Test different configurations of the random endpoint"""
        print(f"\n⚙️  Testing Different Configurations")
        print("=" * 50)
        
        configs = [
            {"limit": 3, "include_own": True, "processed_only": True, "desc": "3 processed videos (including own)"},
            {"limit": 5, "include_own": False, "processed_only": True, "desc": "5 processed videos (others only)"},
            {"limit": 2, "include_own": True, "processed_only": False, "desc": "2 videos (any processing status)"},
            {"limit": 10, "include_own": True, "processed_only": True, "desc": "10 processed videos (max variety)"}
        ]
        
        for i, config in enumerate(configs, 1):
            desc = config.pop("desc")
            print(f"\n🔧 Configuration {i}: {desc}")
            
            response = requests.get(
                f"{self.base_url}/api/videos/random",
                headers=self.headers,
                params=config
            )
            
            if response.status_code == 200:
                videos = response.json()
                print(f"   ✅ Returned {len(videos)} videos")
                
                # Show unique prompts
                unique_prompts = set(v.get('prompt_title', 'Unknown') for v in videos)
                print(f"   📋 Unique prompts: {len(unique_prompts)}")
                
                # Show processing status
                processed_count = sum(1 for v in videos if v.get('is_processed'))
                print(f"   ⚙️  Processed: {processed_count}/{len(videos)}")
            else:
                print(f"   ❌ Failed: {response.status_code}")


def main():
    """Main test function"""
    print("🎲 Random Videos API Test Suite")
    print("=" * 60)
    
    print("\n🚀 This test suite demonstrates the new random video endpoints:")
    print("   1. GET /api/videos/random - Get randomized videos with filters")
    print("   2. GET /api/videos/showcase - Get presentation-ready showcase")
    print("   3. Different configurations for various use cases")
    
    # Initialize tester
    base_url = input("\n🌐 Enter API base URL (default: http://localhost:8000): ").strip()
    if not base_url:
        base_url = "http://localhost:8000"
    
    tester = RandomVideosAPITester(base_url)
    
    # Login
    email = input("📧 Enter email for login: ").strip()
    password = input("🔒 Enter password: ").strip()
    
    if not tester.login(email, password):
        print("❌ Login failed. Cannot proceed with tests.")
        return
    
    # Test random videos endpoint
    print("\n" + "="*60)
    print("🧪 Running Tests...")
    
    # Basic random videos test
    tester.test_random_videos(limit=5)
    
    # Video showcase test
    tester.test_video_showcase()
    
    # Different configurations
    tester.test_different_configurations()
    
    print("\n" + "="*60)
    print("🎉 Random Videos API Tests Completed!")
    
    print("\n💡 Frontend Integration Examples:")
    print("   📱 Mobile App: Use /random?limit=3 for quick browsing")
    print("   🖥️  Dashboard: Use /showcase for admin overview")
    print("   🎪 Demo Mode: Use /random?processed_only=true for reliable showcase")
    print("   🎯 User Discovery: Use /random?include_own=false to show others' work")
    
    print("\n⚡ Performance Tips:")
    print("   - Use smaller limits (3-5) for mobile")
    print("   - Use processed_only=true for consistent results")
    print("   - Cache results for 30-60 seconds to improve UX")


if __name__ == "__main__":
    main()
