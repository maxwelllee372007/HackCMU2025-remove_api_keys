#!/usr/bin/env python3
"""
Quick test script for the fixed feedback API endpoint
"""

import requests
import json


def test_fixed_endpoint(base_url="http://localhost:8000", token=None):
    """Test the fixed /api/feedback/user/all endpoint"""
    
    if not token:
        print("❌ Please provide an authentication token")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    
    print("🧪 Testing Fixed Feedback API Endpoint")
    print("=" * 50)
    
    try:
        print("🔄 Calling GET /api/feedback/user/all...")
        response = requests.get(
            f"{base_url}/api/feedback/user/all",
            headers=headers,
            timeout=30
        )
        
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            print("✅ SUCCESS! API call completed without errors")
            print(f"📈 Statistics:")
            print(f"   - Total feedback entries: {data.get('total_count', 0)}")
            print(f"   - Entries returned: {len(data.get('feedback_entries', []))}")
            
            stats = data.get('statistics', {})
            print(f"   - Total videos: {stats.get('total_videos', 0)}")
            print(f"   - Videos with feedback: {stats.get('videos_with_feedback', 0)}")
            print(f"   - Average score: {stats.get('average_score', 'N/A')}")
            
            # Test that metadata summary works
            metadata_summary = stats.get('analysis_metadata_summary', {})
            if metadata_summary:
                print(f"   - Analysis metadata successfully processed:")
                if 'average_wpm' in metadata_summary:
                    print(f"     * Average WPM: {metadata_summary['average_wpm']}")
                if 'average_eye_contact' in metadata_summary:
                    print(f"     * Average Eye Contact: {metadata_summary['average_eye_contact']}%")
                if 'average_filler_count' in metadata_summary:
                    print(f"     * Average Filler Count: {metadata_summary['average_filler_count']}")
            else:
                print(f"   - No analysis metadata found (this is normal for mock data)")
            
            print(f"\n🎉 The TypeError has been fixed!")
            
        elif response.status_code == 401:
            print("❌ AUTHENTICATION ERROR: Invalid or expired token")
            print("   Please login again to get a new token")
            
        elif response.status_code == 404:
            print("❌ ENDPOINT NOT FOUND: Make sure your server is running")
            print("   Expected endpoint: GET /api/feedback/user/all")
            
        else:
            print(f"❌ ERROR: {response.status_code}")
            try:
                error_data = response.json()
                print(f"   Error details: {error_data}")
            except:
                print(f"   Error text: {response.text}")
    
    except requests.exceptions.ConnectionError:
        print("❌ CONNECTION ERROR: Cannot connect to the server")
        print(f"   Make sure the server is running at {base_url}")
        
    except requests.exceptions.Timeout:
        print("❌ TIMEOUT ERROR: Request took too long")
        print("   The server might be processing a large dataset")
        
    except Exception as e:
        print(f"❌ UNEXPECTED ERROR: {str(e)}")


def main():
    """Main function"""
    print("🚀 Quick Test: Fixed Feedback API")
    print("=" * 40)
    
    base_url = input("🌐 Enter API base URL (default: http://localhost:8000): ").strip()
    if not base_url:
        base_url = "http://localhost:8000"
    
    token = input("🔑 Enter your authentication token: ").strip()
    
    if not token:
        print("\n💡 To get a token:")
        print("   1. POST /api/auth/login with your email/password")
        print("   2. Copy the 'access_token' from the response")
        print("   3. Run this script again with the token")
        return
    
    test_fixed_endpoint(base_url, token)
    
    print("\n" + "=" * 50)
    print("✨ Test completed!")


if __name__ == "__main__":
    main()
