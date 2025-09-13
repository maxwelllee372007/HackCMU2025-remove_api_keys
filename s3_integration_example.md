# S3 Private Video Access Integration

## Overview

The AI feedback system now supports **private S3 bucket access** for video analysis. This means your videos can be stored securely in private S3 buckets, and the AI system will use AWS credentials to download and analyze them.

## Supported URL Formats

### 1. S3 Protocol URLs
```
s3://my-bucket/videos/user123_video.mp4
s3://public-speaking-videos/uploads/abc123_def456.mov
```

### 2. S3 HTTPS URLs 
```
https://my-bucket.s3.us-east-1.amazonaws.com/videos/user123_video.mp4
https://public-speaking-videos.s3.us-west-2.amazonaws.com/uploads/abc123_def456.mov
```

### 3. Local Files (Development)
```
/uploads/local_video.mp4
./uploads/test_video.mov
```

### 4. Public HTTP URLs (Fallback)
```
https://example.com/public_video.mp4
```

## Configuration

### Required Environment Variables
```env
# AWS Credentials (required for private S3 access)
AWS_ACCESS_KEY_ID=REMOVED_FOR_PROJECT_SUBMISSION
AWS_SECRET_ACCESS_KEY=REMOVED_FOR_PROJECT_SUBMISSION
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-private-bucket

# Optional: Gemini API for better feedback
GEMINI_API_KEY=your-gemini-api-key
```

## How It Works

### 1. Video Upload (Storage Service)
```python
# When USE_LOCAL_STORAGE=false
video_url = await storage_service.upload_video(file, user_id)
# Returns: "https://my-bucket.s3.us-east-1.amazonaws.com/user123_abc.mp4"
```

### 2. AI Analysis Trigger
```python
# Background task after upload
asyncio.create_task(
    generate_ai_feedback_background(video_id, video_url, prompt)
)
```

### 3. Secure S3 Download (AI Service)
```python
# AI service detects S3 URL and uses boto3
s3_info = self._parse_s3_url(video_url)
# {"bucket": "my-bucket", "key": "user123_abc.mp4"}

video_path = await self._download_from_s3(bucket, key)
# Downloads to temporary file for analysis
```

### 4. AI Analysis Pipeline
```python
# Now runs advanced analysis on downloaded video
transcript, filler_count = await self._analyze_speech(video_path)
wpm = self._calculate_wpm(video_path, transcript)  
eye_contact_percent = await self._estimate_eye_contact(video_path)
gemini_feedback = await self._generate_gemini_feedback(...)
```

### 5. Cleanup
```python
# Automatically removes temporary files
self._cleanup_temp_files(video_path)
```

## Security Benefits

### ✅ **Private Storage**
- Videos stored in private S3 buckets
- No public access to sensitive content
- IAM-controlled access permissions

### ✅ **Secure Analysis**
- AI service authenticates with AWS credentials
- Downloads videos temporarily for processing only
- Automatic cleanup of temporary files

### ✅ **Access Control**
- Only authorized applications can access videos
- Fine-grained IAM permissions possible
- No need for pre-signed URLs or public buckets

## Testing

### Test S3 Integration
```bash
# Test URL parsing and download
python test_s3_download.py

# Test full AI analysis pipeline
python test_ai_service.py
```

### Manual Testing Steps
1. **Upload video via API**:
   ```bash
   POST /api/videos/upload
   # Video gets stored in S3 with private access
   ```

2. **Check video record**:
   ```bash
   GET /api/videos/my-videos
   # Returns video_url: "https://bucket.s3.region.amazonaws.com/file.mp4"
   ```

3. **Get AI feedback**:
   ```bash
   GET /api/feedback/{video_id}
   # AI system securely downloads from S3 and analyzes
   ```

## Error Handling

The system gracefully handles various scenarios:

### ❌ **S3 Access Denied**
```
S3 download failed: AccessDenied - Access Denied
→ Falls back to mock feedback
```

### ❌ **Invalid Credentials**
```
S3 client not available
→ Attempts HTTP download, then mock feedback
```

### ❌ **Network Issues**
```
S3 download failed: NetworkingError
→ Falls back to mock feedback
```

### ✅ **Successful Analysis**
```
Downloading from S3: s3://bucket/key
S3 download completed: /tmp/ai_feedback/s3_video_1234.mp4
Analysis completed with real metrics!
```

## Production Considerations

### IAM Permissions
Grant minimal required permissions:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject"
      ],
      "Resource": "arn:aws:s3:::your-bucket/videos/*"
    }
  ]
}
```

### Performance Optimization
- Consider S3 Transfer Acceleration for global access
- Use appropriate EC2 instance types with sufficient storage
- Monitor temporary disk usage during peak analysis times

### Cost Management
- Implement video retention policies
- Use S3 Intelligent Tiering for cost optimization
- Monitor data transfer costs between S3 and compute instances

## Example Implementation

See `app/services/ai_service.py` for the complete implementation with:
- URL parsing for multiple S3 formats
- Secure boto3 integration
- Error handling and fallbacks
- Temporary file management
- Comprehensive logging
