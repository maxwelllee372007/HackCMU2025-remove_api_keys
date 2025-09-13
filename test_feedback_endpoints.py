#!/usr/bin/env python3
"""
Feedback Endpoints Test Script
Test the enhanced feedback API endpoints for frontend integration
"""

import requests
import json
from datetime import datetime


class FeedbackAPITester:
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
    
    def test_get_specific_feedback(self, video_id):
        """Test GET /api/feedback/{video_id}"""
        print(f"\n🔍 Testing: GET /api/feedback/{video_id}")
        print("=" * 50)
        
        response = requests.get(
            f"{self.base_url}/api/feedback/{video_id}",
            headers=self.headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Feedback retrieved successfully")
            print(f"📊 Overall Score: {data.get('overall_score')}/10")
            print(f"📝 Overall Feedback: {data.get('overall_feedback', 'N/A')[:100]}...")
            print(f"💪 Strengths: {', '.join(data.get('strengths', []))}")
            print(f"📈 Areas for Improvement: {', '.join(data.get('areas_for_improvement', []))}")
            
            if data.get('analysis_metadata'):
                metadata = data['analysis_metadata']
                print(f"🎯 Analysis Metrics:")
                print(f"   - WPM: {metadata.get('words_per_minute', 'N/A')}")
                print(f"   - Eye Contact: {metadata.get('eye_contact_percentage', 'N/A')}%")
                print(f"   - Filler Words: {metadata.get('filler_word_count', 'N/A')}")
            
            return data
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            return None
    
    def test_get_all_feedback(self, limit=None, skip=0):
        """Test GET /api/feedback/user/all - NEW ENDPOINT"""
        print(f"\n📋 Testing: GET /api/feedback/user/all")
        print("=" * 50)
        
        params = {}
        if limit:
            params["limit"] = limit
        if skip > 0:
            params["skip"] = skip
        
        response = requests.get(
            f"{self.base_url}/api/feedback/user/all",
            headers=self.headers,
            params=params
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ All feedback retrieved successfully")
            print(f"📊 Total Feedback Entries: {data.get('total_count', 0)}")
            print(f"📋 Returned Entries: {len(data.get('feedback_entries', []))}")
            
            # Show statistics
            stats = data.get('statistics', {})
            print(f"\n📈 Statistics Summary:")
            print(f"   - Total Videos: {stats.get('total_videos', 0)}")
            print(f"   - Videos with Feedback: {stats.get('videos_with_feedback', 0)}")
            print(f"   - Average Score: {stats.get('average_score', 'N/A')}")
            
            # Show score distribution
            distribution = stats.get('score_distribution', {})
            if distribution:
                print(f"   - Score Distribution:")
                for range_name, count in distribution.items():
                    print(f"     {range_name}: {count} videos")
            
            # Show criteria averages
            criteria_avg = stats.get('criteria_averages', {})
            if criteria_avg:
                print(f"   - Criteria Averages:")
                for criteria, avg_score in criteria_avg.items():
                    print(f"     {criteria}: {avg_score}/10")
            
            # Show metadata summary
            metadata_summary = stats.get('analysis_metadata_summary', {})
            if metadata_summary:
                print(f"   - Analysis Metrics:")
                if 'average_wpm' in metadata_summary:
                    print(f"     Average WPM: {metadata_summary['average_wpm']}")
                if 'average_eye_contact' in metadata_summary:
                    print(f"     Average Eye Contact: {metadata_summary['average_eye_contact']}%")
                if 'average_filler_count' in metadata_summary:
                    print(f"     Average Filler Words: {metadata_summary['average_filler_count']}")
            
            # Show recent entries
            entries = data.get('feedback_entries', [])[:3]  # Show first 3
            print(f"\n📝 Sample Feedback Entries:")
            for i, entry in enumerate(entries, 1):
                print(f"   {i}. {entry.get('video_title', 'Untitled')} ({entry.get('prompt_title', 'Unknown Prompt')})")
                print(f"      Score: {entry.get('overall_score')}/10 | Created: {entry.get('created_at')}")
            
            return data
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            return None
    
    def test_get_statistics(self):
        """Test GET /api/feedback/user/statistics - NEW ENDPOINT"""
        print(f"\n📊 Testing: GET /api/feedback/user/statistics")
        print("=" * 50)
        
        response = requests.get(
            f"{self.base_url}/api/feedback/user/statistics",
            headers=self.headers
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Statistics retrieved successfully")
            print(f"📊 {data.get('message', 'No message')}")
            
            stats = data.get('statistics', {})
            
            # Detailed statistics display
            print(f"\n📈 Detailed Statistics:")
            print(f"   Basic Stats:")
            print(f"     - Total Videos: {stats.get('total_videos', 0)}")
            print(f"     - Videos with Feedback: {stats.get('videos_with_feedback', 0)}")
            print(f"     - Average Score: {stats.get('average_score', 'N/A')}/10")
            
            # Improvement trends
            trends = stats.get('improvement_trends', {})
            if trends.get('common_strengths'):
                print(f"   Top Strengths:")
                for strength, count in trends['common_strengths'].items():
                    print(f"     - {strength}: {count} times")
            
            if trends.get('common_improvements'):
                print(f"   Common Improvement Areas:")
                for improvement, count in trends['common_improvements'].items():
                    print(f"     - {improvement}: {count} times")
            
            return data
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            return None
    
    def test_get_summary(self, limit=5):
        """Test GET /api/feedback/user/summary - EXISTING ENDPOINT"""
        print(f"\n📄 Testing: GET /api/feedback/user/summary")
        print("=" * 50)
        
        response = requests.get(
            f"{self.base_url}/api/feedback/user/summary",
            headers=self.headers,
            params={"limit": limit}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Summary retrieved successfully")
            print(f"📊 Total Videos: {data.get('total_videos', 0)}")
            print(f"📊 Videos with Feedback: {data.get('videos_with_feedback', 0)}")
            print(f"📊 Average Score: {data.get('average_score', 'N/A')}/10")
            
            recent = data.get('recent_feedback', [])
            print(f"\n📝 Recent Feedback ({len(recent)} entries):")
            for i, feedback in enumerate(recent, 1):
                print(f"   {i}. {feedback.get('prompt_title', 'Unknown')} - {feedback.get('overall_score')}/10")
            
            return data
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            return None


def main():
    """Main test function"""
    print("🎯 Feedback API Endpoints Test Suite")
    print("=" * 60)
    
    print("\n🚀 This test suite demonstrates the enhanced feedback endpoints:")
    print("   1. GET /api/feedback/{video_id} - Get specific feedback")
    print("   2. GET /api/feedback/user/all - Get ALL feedback with full details")
    print("   3. GET /api/feedback/user/statistics - Get detailed statistics")
    print("   4. GET /api/feedback/user/summary - Get summary (existing)")
    
    # Initialize tester
    base_url = input("\n🌐 Enter API base URL (default: http://localhost:8000): ").strip()
    if not base_url:
        base_url = "http://localhost:8000"
    
    tester = FeedbackAPITester(base_url)
    
    # Login
    email = input("📧 Enter email for login: ").strip()
    password = input("🔒 Enter password: ").strip()
    
    if not tester.login(email, password):
        print("❌ Login failed. Cannot proceed with tests.")
        return
    
    # Test all endpoints
    print("\n" + "="*60)
    print("🧪 Running Tests...")
    
    # Test summary first (lightweight)
    tester.test_get_summary()
    
    # Test detailed statistics
    tester.test_get_statistics()
    
    # Test all feedback (most comprehensive)
    all_feedback_data = tester.test_get_all_feedback(limit=10)
    
    # Test specific feedback if we have video IDs
    if all_feedback_data and all_feedback_data.get('feedback_entries'):
        video_id = all_feedback_data['feedback_entries'][0]['video_id']
        tester.test_get_specific_feedback(video_id)
    
    print("\n" + "="*60)
    print("🎉 Feedback API Tests Completed!")
    print("\n💡 Frontend Integration Tips:")
    print("   - Use /user/all for dashboard with pagination")
    print("   - Use /user/statistics for analytics charts")
    print("   - Use /user/summary for quick overview widgets")
    print("   - Use /{video_id} for detailed feedback views")


if __name__ == "__main__":
    main()
