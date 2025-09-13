# Public Speaking Practice App - Backend API

A FastAPI backend for a public speaking practice app that combines AI feedback, social features, and location-based interactions.

## 🎯 Features

- **Video Upload & Storage**: Users can record and upload 1-minute public speaking videos
- **AI-Powered Feedback**: Automated analysis and scoring of speaking performance
- **Location-Based Social**: Connect with nearby users practicing the same prompts
- **Blurred Preview System**: See other videos only after submitting your own
- **RESTful API**: Complete REST API with authentication and data management

## 🛠 Tech Stack

- **Backend**: FastAPI (Python)
- **Database**: MongoDB with Motor (async driver)
- **Authentication**: JWT tokens with bcrypt password hashing
- **Advanced AI Analysis**: 
  - Whisper for speech-to-text transcription
  - MediaPipe for eye contact estimation
  - Computer vision for body language analysis
  - Google Gemini for natural language feedback
- **File Storage**: Local storage (with AWS S3 support ready)
- **Location Services**: Geopy for distance calculations

## 📋 API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `POST /api/auth/token` - OAuth2 compatible token endpoint

### User Management
- `GET /api/users/profile` - Get user profile
- `PUT /api/users/profile` - Update user profile
- `PUT /api/users/location` - Update user location
- `GET /api/users/nearby` - Get nearby users

### Prompts
- `GET /api/prompts/` - Get all available prompts (with filtering)
- `GET /api/prompts/{prompt_id}` - Get specific prompt
- `POST /api/prompts/` - Create new prompt (admin)
- `GET /api/prompts/categories/list` - Get available categories

### Videos
- `POST /api/videos/upload` - Upload video for a prompt
- `GET /api/videos/my-videos` - Get current user's videos
- `GET /api/videos/nearby/{prompt_id}` - Get nearby users' videos (blurred until submission)
- `GET /api/videos/random` - Get randomized videos for presentation/demo (configurable)
- `GET /api/videos/showcase` - Get video showcase with statistics for presentations
- `GET /api/videos/{video_id}` - Get specific video

### AI Feedback
- `GET /api/feedback/{video_id}` - Get AI feedback for a video
- `POST /api/feedback/generate` - Manually trigger feedback generation
- `GET /api/feedback/user/summary` - Get user's feedback summary (recent videos)
- `GET /api/feedback/user/all` - Get ALL user feedback with full details and statistics
- `GET /api/feedback/user/statistics` - Get detailed statistical analysis of feedback data

### Social Features
- `GET /api/social/nearby-users` - Get nearby users with stats
- `GET /api/social/leaderboard` - Get local leaderboard
- `GET /api/social/activity-feed` - Get recent activity from nearby users
- `GET /api/social/stats` - Get social statistics

## 🚀 Setup Instructions

### Prerequisites
- Python 3.8+
- MongoDB (local installation or MongoDB Atlas)
- (Optional) OpenAI API key for real AI feedback

### Installation

1. **Clone and navigate to the project**:
   ```bash
   cd /path/to/HackCMU2025
   ```

2. **Install AI dependencies** (automated):
   ```bash
   python install_ai_dependencies.py
   ```
   
   Or manually:
   ```bash
   # Install system dependencies (macOS)
   brew install ffmpeg
   
   # Install Python packages
   pip install -r requirements.txt
   ```

3. **Setup environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env file with your settings
   ```

4. **Start MongoDB** (if using local installation):
   ```bash
   mongod
   ```

5. **Insert sample data**:
   ```bash
   python sample_data.py
   ```

6. **Run the server**:
   ```bash
   python main.py
   ```

The API will be available at `http://localhost:8000`

### Environment Configuration

Key environment variables in `.env`:

```env
# Database
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=public_speaking_app

# Authentication
SECRET_KEY=your-super-secret-key-change-this
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI Analysis (Optional - uses mock data if not provided)
OPENAI_API_KEY=your-openai-api-key
GEMINI_API_KEY=your-gemini-api-key

# File Storage
USE_LOCAL_STORAGE=true
LOCAL_STORAGE_PATH=./uploads

# AWS S3 (Required for S3 storage AND private S3 video analysis)
AWS_ACCESS_KEY_ID=your-access-key-id
AWS_SECRET_ACCESS_KEY=your-secret-access-key
AWS_REGION=us-east-1
S3_BUCKET_NAME=public-speaking-videos

# Location
LOCATION_RADIUS_KM=10.0
```

## 📖 API Documentation

Once the server is running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## 🎮 Demo Usage

### 1. Register a User
```bash
curl -X POST "http://localhost:8000/api/auth/register" \\
  -H "Content-Type: application/json" \\
  -d '{
    "email": "demo@example.com",
    "password": "password123",
    "name": "Demo User",
    "location": {
      "latitude": 40.7128,
      "longitude": -74.0060,
      "city": "New York",
      "country": "USA"
    }
  }'
```

### 2. Get Available Prompts
```bash
curl -X GET "http://localhost:8000/api/prompts/" \\
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 3. Upload a Video
```bash
curl -X POST "http://localhost:8000/api/videos/upload" \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -F "file=@your_video.mp4" \\
  -F "prompt_id=PROMPT_ID" \\
  -F "title=My Practice Video"
```

## 🏗 Project Structure

```
app/
├── __init__.py
├── config.py              # Application configuration
├── database.py            # MongoDB connection and indexes
├── main.py               # FastAPI application entry point
├── models/               # Pydantic models
│   ├── user.py
│   ├── prompt.py
│   ├── video.py
│   └── feedback.py
├── routers/              # API route handlers
│   ├── auth.py           # Authentication endpoints
│   ├── users.py          # User management
│   ├── prompts.py        # Prompt management
│   ├── videos.py         # Video upload/retrieval
│   ├── feedback.py       # AI feedback
│   └── social.py         # Social features
├── services/             # Business logic services
│   ├── ai_service.py     # AI feedback generation
│   └── location_service.py # Geographic functionality
└── utils/                # Utility functions
    ├── auth.py           # Authentication utilities
    └── storage.py        # File storage handling
```

## 🧪 Key Features Explained

### Blurred Video System
- Users see blurred previews of nearby users' videos for a prompt
- Videos become visible only after the user submits their own version
- Encourages participation while maintaining social proof

### Advanced AI Feedback System
- **Speech Analysis**: Uses Whisper for accurate transcription and filler word detection
- **Eye Contact Estimation**: MediaPipe face mesh analysis for gaze tracking
- **Pacing Analysis**: Calculates words per minute and provides pacing feedback
- **Natural Language Feedback**: Google Gemini generates personalized improvement suggestions
- **Comprehensive Scoring**: Multi-criteria analysis (Eye Contact, Speech Flow, Pacing, Content)
- **Real Metrics**: Actual measurements vs. mock data (filler count, WPM, eye contact %)
- **Private S3 Access**: Secure video download from private S3 buckets using boto3
- **Intelligent Fallbacks**: Graceful degradation to mock data if AI services unavailable

### Location-Based Features
- Find users within configurable radius (default 10km)
- Local leaderboards and activity feeds
- Privacy-conscious location handling

### Authentication & Security
- JWT token-based authentication
- bcrypt password hashing
- Protected routes with user authorization

## 🔧 Hackathon Notes

This backend is designed for hackathon demonstration and includes:
- ✅ Complete RESTful API ready for frontend integration
- ✅ Advanced AI analysis (Whisper + MediaPipe + Gemini) with smart fallbacks
- ✅ Real computer vision and speech analysis capabilities
- ✅ Local file storage (no cloud dependencies for demo)
- ✅ Sample data for immediate testing
- ✅ Comprehensive error handling and graceful degradation
- ✅ Clean, documented, production-ready code structure

## 🚀 Next Steps for Production

To make this production-ready:
- Add rate limiting and security headers
- Implement proper video processing pipeline
- Add real-time notifications
- Set up proper logging and monitoring
- Implement admin dashboard
- Add email verification system
- Deploy with Docker/Kubernetes