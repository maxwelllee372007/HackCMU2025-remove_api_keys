# Random Videos API Guide

## 🎯 **Purpose**
These endpoints were specifically designed for **presentation and demo purposes**, allowing you to showcase randomized content from your public speaking practice app without manual curation.

## 🚀 **New API Endpoints**

### **1. `GET /api/videos/random` - Randomized Video Selection**

**Purpose**: Get a configurable set of randomized videos for display

**Parameters**:
- `limit` (int, default: 5) - Number of videos to return
- `include_own` (bool, default: true) - Include current user's videos
- `processed_only` (bool, default: true) - Only return videos with AI feedback

**Example Requests**:
```bash
# Get 5 random processed videos (including own)
GET /api/videos/random?limit=5

# Get 3 random videos from other users only  
GET /api/videos/random?limit=3&include_own=false

# Get 8 random videos (any processing status)
GET /api/videos/random?limit=8&processed_only=false
```

**Response Format**:
```json
[
  {
    "id": "507f1f77bcf86cd799439011",
    "user_id": "507f1f77bcf86cd799439012",
    "prompt_id": "507f1f77bcf86cd799439013",
    "title": "My Introduction Video",
    "video_url": "https://s3.bucket.com/video.mp4",
    "thumbnail_url": "https://s3.bucket.com/thumb.jpg",
    "duration_seconds": 62.5,
    "file_size_bytes": 15728640,
    "is_processed": true,
    "is_public": true,
    "created_at": "2024-01-15T10:30:00Z",
    "user_name": "John Doe",
    "prompt_title": "Introduce Yourself",
    "prompt_description": "Tell us about yourself and your goals",
    "has_feedback": true,
    "has_ai_feedback": true
  }
]
```

### **2. `GET /api/videos/showcase` - Presentation Showcase**

**Purpose**: Get a curated showcase with statistics, perfect for presentations

**Parameters**:
- `limit` (int, default: 8) - Number of videos to include

**Example Request**:
```bash
# Get showcase with 8 videos and system statistics
GET /api/videos/showcase?limit=8
```

**Response Format**:
```json
{
  "showcase_videos": [
    {
      "video_id": "507f1f77bcf86cd799439011",
      "title": "My Introduction Video",
      "video_url": "https://s3.bucket.com/video.mp4",
      "thumbnail_url": "https://s3.bucket.com/thumb.jpg",
      "prompt_title": "Introduce Yourself",
      "user_name": "John Doe",
      "duration_seconds": 62.5,
      "created_at": "2024-01-15T10:30:00Z",
      "overall_score": 7.8,
      "top_strengths": ["Strong eye contact", "Clear articulation"],
      "analysis_preview": {
        "wpm": 134,
        "eye_contact": 73.2,
        "filler_count": 3
      }
    }
  ],
  "statistics": {
    "videos_shown": 8,
    "average_score": 7.2,
    "total_videos_in_system": 150,
    "processed_videos": 142,
    "success_rate": "94.7%"
  },
  "generated_at": "2024-01-15T14:30:00Z"
}
```

## 🎪 **Presentation Use Cases**

### **1. Demo Dashboard**
```javascript
// Show variety of user content
const randomVideos = await fetch('/api/videos/random?limit=6&processed_only=true');
// Display video cards with AI feedback previews
```

### **2. System Overview Presentation**
```javascript
// Get comprehensive showcase with statistics
const showcase = await fetch('/api/videos/showcase?limit=10');
// Show: system statistics, sample videos, AI analysis results
```

### **3. Mobile App Preview**
```javascript
// Quick browsing experience
const videos = await fetch('/api/videos/random?limit=3&include_own=false');
// Show discovery feed with other users' content
```

### **4. Hackathon Judge Demo**
```javascript
// Reliable demo with processed content
const demo = await fetch('/api/videos/random?limit=5&processed_only=true');
// Guaranteed to show AI feedback and analysis
```

## 🔧 **Technical Features**

### **Efficient Randomization**
- Uses MongoDB's `$sample` aggregation for true randomization
- Performance optimized for large datasets
- No duplicate results in single request

### **Flexible Filtering**  
- **User Filtering**: Include/exclude current user's content
- **Processing Status**: Show only videos with AI analysis
- **Configurable Limits**: 1-50 videos per request

### **Rich Metadata**
- **User Information**: Names for personalization
- **Prompt Context**: Video prompt and description  
- **AI Analysis Status**: Processing and feedback availability
- **Performance Metrics**: WPM, eye contact, filler words

### **Error Handling**
- Graceful handling of empty datasets
- Fallback for missing related data
- Consistent response format

## 💡 **Frontend Integration Tips**

### **Caching Strategy**
```javascript
// Cache results for better UX
const cacheKey = `random_videos_${limit}_${Date.now()}`;
localStorage.setItem(cacheKey, JSON.stringify(videos));

// Refresh every 30-60 seconds for variety
setTimeout(fetchNewRandomVideos, 30000);
```

### **Loading States**
```javascript
// Show loading while fetching
setLoading(true);
const videos = await fetchRandomVideos();
setLoading(false);

// Handle empty results
if (!videos.length) {
  showMessage("No videos available with current filters");
}
```

### **Error Fallbacks**
```javascript
try {
  const videos = await fetch('/api/videos/random');
} catch (error) {
  // Fallback to user's own videos
  const fallback = await fetch('/api/videos/my-videos?limit=5');
}
```

## 🎯 **Best Practices**

### **For Presentations**
- Use `processed_only=true` for reliable demos
- Set reasonable limits (3-8 videos) for attention span
- Cache results to avoid different content during presentation

### **For Discovery Features**
- Use `include_own=false` to show other users' work
- Implement refresh/shuffle functionality
- Add filters based on prompts or scores

### **For Performance**
- Use smaller limits (3-5) for mobile devices
- Implement pagination for larger datasets
- Consider real-time updates for active systems

The randomized videos API makes your app presentation-ready with minimal setup! 🚀🎬
