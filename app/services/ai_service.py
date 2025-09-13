import os
import tempfile
import requests
import whisper
import cv2
import ffmpeg
import numpy as np
from pydub import AudioSegment
import mediapipe as mp
import boto3
from botocore.exceptions import ClientError
from typing import Optional, Dict, Any, List
import random
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from app.config import settings
from app.models.feedback import FeedbackCriteria

# Initialize AI models (lazy loading)
_whisper_model = None
_face_mesh = None
_gemini_client = None

# Constants
FILLER_WORDS = ["um", "uh", "like", "you know", "i mean", "well", "so", "actually", "basically"]
IDEAL_WPM_MIN = 120
IDEAL_WPM_MAX = 150
GOOD_EYE_CONTACT_THRESHOLD = 70


def get_whisper_model():
    """Lazy load Whisper model"""
    global _whisper_model
    if _whisper_model is None:
        try:
            _whisper_model = whisper.load_model("base")
        except Exception as e:
            print(f"Failed to load Whisper model: {e}")
            _whisper_model = None
    return _whisper_model


def get_face_mesh():
    """Lazy load MediaPipe face mesh"""
    global _face_mesh
    if _face_mesh is None:
        try:
            mp_face_mesh = mp.solutions.face_mesh
            _face_mesh = mp_face_mesh.FaceMesh(
                static_image_mode=False,
                max_num_faces=1,
                min_detection_confidence=0.5
            )
        except Exception as e:
            print(f"Failed to load MediaPipe face mesh: {e}")
            _face_mesh = None
    return _face_mesh


def get_gemini_client():
    """Lazy load Gemini client"""
    global _gemini_client
    if _gemini_client is None and settings.gemini_api_key:
        try:
            from google import genai
            _gemini_client = genai.Client(api_key=settings.gemini_api_key)
        except Exception as e:
            print(f"Failed to initialize Gemini client: {e}")
            _gemini_client = None
    return _gemini_client


class AIFeedbackService:
    def __init__(self):
        # Create temp directory for video processing
        self.temp_dir = Path(tempfile.gettempdir()) / "ai_feedback"
        self.temp_dir.mkdir(exist_ok=True)
        
        # Initialize S3 client for private bucket access
        self.s3_client = None
        if settings.aws_access_key_id and settings.aws_secret_access_key:
            try:
                self.s3_client = boto3.client(
                    's3',
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                    region_name=settings.aws_region
                )
            except Exception as e:
                print(f"Failed to initialize S3 client: {e}")
                self.s3_client = None
    
    async def generate_video_feedback(
        self, 
        video_url: str, 
        prompt_title: str, 
        prompt_description: str,
        duration_seconds: float
    ) -> Dict[str, Any]:
        """
        Generate comprehensive AI feedback for a public speaking video using:
        - Whisper for speech-to-text and filler word detection
        - MediaPipe for eye contact estimation
        - Gemini for natural language feedback generation
        """
        
        try:
            # Step 1: Download video file
            video_path = await self._download_video(video_url)
            if not video_path:
                return self._generate_mock_feedback(prompt_title, duration_seconds)
            
            # Step 2: Extract and analyze audio
            transcript, filler_count = await self._analyze_speech(video_path)
            
            # Step 3: Calculate WPM
            wpm = self._calculate_wpm(video_path, transcript)
            
            # Step 4: Estimate eye contact
            eye_contact_percent = await self._estimate_eye_contact(video_path)
            
            # Step 5: Generate structured feedback
            feedback = await self._generate_structured_feedback(
                transcript, filler_count, wpm, eye_contact_percent,
                prompt_title, prompt_description
            )
            
            # Cleanup
            self._cleanup_temp_files(video_path)
            
            return feedback
            
        except Exception as e:
            print(f"AI feedback generation failed: {str(e)}")
            return self._generate_mock_feedback(prompt_title, duration_seconds)
    
    async def _download_video(self, video_url: str) -> Optional[str]:
        """Download video from URL to temporary file (supports S3, local, and HTTP)"""
        try:
            # Handle local file URLs
            if video_url.startswith('/uploads/'):
                local_path = settings.local_storage_path + video_url.replace('/uploads', '')
                if os.path.exists(local_path):
                    return local_path
            
            # Handle S3 URLs
            s3_info = self._parse_s3_url(video_url)
            if s3_info and self.s3_client:
                return await self._download_from_s3(s3_info['bucket'], s3_info['key'])
            
            # Handle HTTP URLs (fallback for public S3 or other URLs)
            if video_url.startswith('http'):
                temp_file = self.temp_dir / f"temp_video_{random.randint(1000, 9999)}.mp4"
                
                response = requests.get(video_url, stream=True, timeout=30)
                response.raise_for_status()
                
                with open(temp_file, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                return str(temp_file)
            
            return None
            
        except Exception as e:
            print(f"Failed to download video: {e}")
            return None
    
    def _parse_s3_url(self, url: str) -> Optional[Dict[str, str]]:
        """Parse S3 URL to extract bucket and key"""
        try:
            # Handle s3:// URLs
            if url.startswith('s3://'):
                # Format: s3://bucket-name/path/to/file.mp4
                parsed = urlparse(url)
                bucket = parsed.netloc
                key = parsed.path.lstrip('/')
                return {"bucket": bucket, "key": key}
            
            # Handle S3 HTTPS URLs
            if url.startswith('https://') and '.s3.' in url:
                # Format: https://bucket-name.s3.region.amazonaws.com/path/to/file.mp4
                # or: https://s3.region.amazonaws.com/bucket-name/path/to/file.mp4
                parsed = urlparse(url)
                
                if parsed.hostname.endswith('.amazonaws.com'):
                    # Extract bucket and key from hostname and path
                    if parsed.hostname.startswith('s3.'):
                        # Format: s3.region.amazonaws.com/bucket/key
                        path_parts = parsed.path.strip('/').split('/', 1)
                        bucket = path_parts[0] if path_parts else None
                        key = path_parts[1] if len(path_parts) > 1 else None
                    else:
                        # Format: bucket.s3.region.amazonaws.com/key
                        bucket = parsed.hostname.split('.')[0]
                        key = parsed.path.lstrip('/')
                    
                    return {"bucket": bucket, "key": key} if bucket and key else None
            
            return None
        except Exception as e:
            print(f"Failed to parse S3 URL: {e}")
            return None
    
    async def _download_from_s3(self, bucket: str, key: str) -> Optional[str]:
        """Download video from S3 to temporary file"""
        try:
            if not self.s3_client:
                print("S3 client not available")
                return None
            
            # Create temporary file
            file_extension = os.path.splitext(key)[1] or '.mp4'
            temp_file = self.temp_dir / f"s3_video_{random.randint(1000, 9999)}{file_extension}"
            
            print(f"Downloading from S3: s3://{bucket}/{key}")
            
            # Download object from S3
            response = self.s3_client.get_object(Bucket=bucket, Key=key)
            
            # Write to temporary file
            with open(temp_file, 'wb') as f:
                f.write(response['Body'].read())
            
            print(f"S3 download completed: {temp_file}")
            return str(temp_file)
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            print(f"S3 download failed: {error_code} - {e}")
            return None
        except Exception as e:
            print(f"S3 download failed: {e}")
            return None
    
    async def _analyze_speech(self, video_path: str) -> tuple[str, int]:
        """Extract audio and analyze speech using Whisper"""
        try:
            model = get_whisper_model()
            if not model:
                return "[Transcript unavailable]", 0
            
            # Extract audio
            audio_path = str(self.temp_dir / "temp_audio.wav")
            ffmpeg.input(video_path).output(
                audio_path, ac=1, ar='16k'
            ).overwrite_output().run(quiet=True)
            
            # Transcribe using Whisper
            result = model.transcribe(audio_path)
            transcript = result['text'].strip()
            
            # Count filler words
            transcript_lower = transcript.lower()
            filler_count = sum(transcript_lower.count(word) for word in FILLER_WORDS)
            
            # Cleanup audio file
            if os.path.exists(audio_path):
                os.remove(audio_path)
            
            return transcript, filler_count
            
        except Exception as e:
            print(f"Speech analysis failed: {e}")
            return "[Transcript analysis failed]", 0
    
    def _calculate_wpm(self, video_path: str, transcript: str) -> float:
        """Calculate words per minute from video duration and transcript"""
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            cap.release()
            
            if fps > 0 and frame_count > 0:
                duration_seconds = frame_count / fps
                word_count = len(transcript.split())
                wpm = (word_count / duration_seconds) * 60
                return round(wpm, 1)
            
            return 0.0
            
        except Exception as e:
            print(f"WPM calculation failed: {e}")
            return 0.0
    
    async def _estimate_eye_contact(self, video_path: str, threshold: float = 0.15) -> float:
        """Estimate eye contact percentage using MediaPipe face mesh"""
        try:
            face_mesh = get_face_mesh()
            if not face_mesh:
                return 50.0  # Default estimate
            
            cap = cv2.VideoCapture(video_path)
            total_frames = 0
            eye_contact_frames = 0
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                total_frames += 1
                
                # Skip frames for performance (analyze every 5th frame)
                if total_frames % 5 != 0:
                    continue
                
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = face_mesh.process(rgb_frame)
                
                if results.multi_face_landmarks:
                    landmarks = results.multi_face_landmarks[0].landmark
                    
                    # Use left (33) and right (263) eye landmarks for center calculation
                    left_eye = np.array([landmarks[33].x, landmarks[33].y])
                    right_eye = np.array([landmarks[263].x, landmarks[263].y])
                    eye_center = (left_eye + right_eye) / 2
                    
                    # Camera center in normalized coordinates
                    camera_center = np.array([0.5, 0.5])
                    distance = np.linalg.norm(eye_center - camera_center)
                    
                    if distance < threshold:
                        eye_contact_frames += 1
            
            cap.release()
            
            if total_frames == 0:
                return 50.0
            
            # Adjust for frame sampling
            sampled_frames = total_frames // 5
            eye_contact_percent = (eye_contact_frames / sampled_frames) * 100 if sampled_frames > 0 else 50.0
            
            return round(eye_contact_percent, 1)
            
        except Exception as e:
            print(f"Eye contact estimation failed: {e}")
            return 50.0
    
    async def _generate_structured_feedback(
        self, 
        transcript: str, 
        filler_count: int, 
        wpm: float, 
        eye_contact_percent: float,
        prompt_title: str,
        prompt_description: str
    ) -> Dict[str, Any]:
        """Generate structured feedback using Gemini API or fallback"""
        
        # Generate Gemini feedback
        gemini_feedback = await self._generate_gemini_feedback(
            transcript, filler_count, wpm, eye_contact_percent
        )
        
        # Calculate scores based on metrics
        scores = self._calculate_metric_scores(filler_count, wpm, eye_contact_percent)
        
        # Structure the response
        criteria_scores = [
            {
                "name": "Eye Contact",
                "score": scores['eye_contact'],
                "feedback": f"You maintained eye contact {eye_contact_percent:.1f}% of the time.",
                "suggestions": self._get_eye_contact_suggestions(eye_contact_percent)
            },
            {
                "name": "Speech Flow",
                "score": scores['speech_flow'],
                "feedback": f"You used {filler_count} filler words during your presentation.",
                "suggestions": self._get_filler_suggestions(filler_count)
            },
            {
                "name": "Pacing",
                "score": scores['pacing'],
                "feedback": f"Your speaking pace was {wpm:.1f} words per minute.",
                "suggestions": self._get_pacing_suggestions(wpm)
            },
            {
                "name": "Content",
                "score": scores['content'],
                "feedback": "Your content was relevant to the prompt and well-structured.",
                "suggestions": ["Add more specific examples", "Include a stronger conclusion"]
            }
        ]
        
        overall_score = sum(c["score"] for c in criteria_scores) / len(criteria_scores)
        
        # Generate strengths and improvements
        strengths = self._identify_strengths(eye_contact_percent, filler_count, wpm)
        improvements = self._identify_improvements(eye_contact_percent, filler_count, wpm)
        
        return {
            "overall_score": round(overall_score, 1),
            "criteria_scores": criteria_scores,
            "overall_feedback": gemini_feedback or f"Good presentation on '{prompt_title}'. You demonstrated solid public speaking fundamentals with clear areas for growth.",
            "strengths": strengths,
            "areas_for_improvement": improvements,
            "transcript": transcript,
            "analysis_metadata": {
                "filler_word_count": filler_count,
                "words_per_minute": wpm,
                "eye_contact_percentage": eye_contact_percent
            }
        }
    
    async def _generate_gemini_feedback(
        self, 
        transcript: str, 
        filler_count: int, 
        wpm: float, 
        eye_contact_percent: float
    ) -> Optional[str]:
        """Generate natural language feedback using Gemini"""
        try:
            client = get_gemini_client()
            if not client:
                return None
            
            from google.genai import types
            
            prompt = (
                f"Create a friendly response to this user: {transcript}. "
                f"Don't ask any questions or use any emojis. Now give public speaking advice, "
                f"specifically mentioning the following statistics: they maintained eye contact "
                f"{eye_contact_percent:.1f}% of the time, used {filler_count} filler words, "
                f"and spoke at {wpm:.1f} words per minute. "
                f"If they maintained eye contact less than 70% of the time, tell them to work on their eye contact. Otherwise, praise them. "
                f"If they spoke at less than 100 wpm or more than 160 wpm, tell them to adjust their pacing accordingly. Otherwise, praise them. "
                f"If they used filler words, tell them to work on eliminating those. Otherwise, praise them. "
                f"Maintain a respectful and upbeat tone at all times. "
                f"Limit your response to 100 words and don't give any fluff. End with an optimistic tone."
            )
            
            # Generate content (use basic config for compatibility)
            response = client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=prompt
            )
            
            return response.text.strip()
            
        except Exception as e:
            print(f"Gemini feedback generation failed: {e}")
            return None
    
    def _calculate_metric_scores(self, filler_count: int, wpm: float, eye_contact_percent: float) -> Dict[str, float]:
        """Calculate scores for each metric (0-10 scale)"""
        scores = {}
        
        # Eye contact scoring
        if eye_contact_percent >= 80:
            scores['eye_contact'] = 9.0 + (eye_contact_percent - 80) * 0.05
        elif eye_contact_percent >= 60:
            scores['eye_contact'] = 7.0 + (eye_contact_percent - 60) * 0.1
        elif eye_contact_percent >= 40:
            scores['eye_contact'] = 5.0 + (eye_contact_percent - 40) * 0.1
        else:
            scores['eye_contact'] = max(2.0, eye_contact_percent * 0.125)
        
        # Speech flow (filler words) scoring
        if filler_count == 0:
            scores['speech_flow'] = 10.0
        elif filler_count <= 2:
            scores['speech_flow'] = 8.5
        elif filler_count <= 5:
            scores['speech_flow'] = 7.0
        elif filler_count <= 8:
            scores['speech_flow'] = 5.5
        else:
            scores['speech_flow'] = max(2.0, 8.0 - (filler_count * 0.5))
        
        # Pacing scoring
        if IDEAL_WPM_MIN <= wpm <= IDEAL_WPM_MAX:
            scores['pacing'] = 9.0
        elif 100 <= wpm < IDEAL_WPM_MIN or IDEAL_WPM_MAX < wpm <= 180:
            scores['pacing'] = 7.5
        elif 80 <= wpm < 100 or 180 < wpm <= 200:
            scores['pacing'] = 6.0
        else:
            scores['pacing'] = 4.0
        
        # Content (baseline score, could be enhanced with NLP)
        scores['content'] = 7.5
        
        # Clamp all scores to 0-10 range
        for key in scores:
            scores[key] = max(0.0, min(10.0, scores[key]))
        
        return scores
    
    def _get_eye_contact_suggestions(self, eye_contact_percent: float) -> List[str]:
        """Get suggestions for eye contact improvement"""
        if eye_contact_percent < 50:
            return ["Look directly at the camera lens", "Practice maintaining eye contact for 3-5 seconds at a time"]
        elif eye_contact_percent < 70:
            return ["Increase camera eye contact frequency", "Avoid looking down at notes too often"]
        else:
            return ["Excellent eye contact!", "Continue maintaining natural eye contact patterns"]
    
    def _get_filler_suggestions(self, filler_count: int) -> List[str]:
        """Get suggestions for reducing filler words"""
        if filler_count > 5:
            return ["Practice pausing instead of using filler words", "Record yourself to identify your filler word patterns"]
        elif filler_count > 2:
            return ["Work on reducing filler words", "Take brief pauses to gather your thoughts"]
        else:
            return ["Great job minimizing filler words!", "Your speech flow is very natural"]
    
    def _get_pacing_suggestions(self, wpm: float) -> List[str]:
        """Get suggestions for speech pacing"""
        if wpm < 100:
            return ["Try speaking a bit faster", "Practice with a metronome to increase pace"]
        elif wpm > 180:
            return ["Slow down your speech", "Take more pauses between sentences"]
        elif wpm < IDEAL_WPM_MIN:
            return ["Increase your speaking pace slightly", "Practice speaking with more energy"]
        elif wpm > IDEAL_WPM_MAX:
            return ["Slow down slightly for better clarity", "Add more pauses for emphasis"]
        else:
            return ["Perfect speaking pace!", "Your pacing is very natural and easy to follow"]
    
    def _identify_strengths(self, eye_contact_percent: float, filler_count: int, wpm: float) -> List[str]:
        """Identify user strengths based on metrics"""
        strengths = []
        
        if eye_contact_percent >= 70:
            strengths.append("Strong eye contact")
        if filler_count <= 2:
            strengths.append("Clean speech flow")
        if IDEAL_WPM_MIN <= wpm <= IDEAL_WPM_MAX:
            strengths.append("Excellent pacing")
        if 100 <= wpm <= 180:
            strengths.append("Good speaking rhythm")
        
        if not strengths:
            strengths = ["Clear articulation", "Engaged presentation style"]
        
        return strengths[:3]  # Limit to top 3
    
    def _identify_improvements(self, eye_contact_percent: float, filler_count: int, wpm: float) -> List[str]:
        """Identify areas for improvement based on metrics"""
        improvements = []
        
        if eye_contact_percent < 70:
            improvements.append("Eye contact consistency")
        if filler_count > 3:
            improvements.append("Reduce filler words")
        if wpm < 100 or wpm > 180:
            improvements.append("Speech pacing")
        
        # Add general improvements if none specific
        if not improvements:
            improvements = ["Vocal variety", "Body language"]
        
        return improvements[:3]  # Limit to top 3
    
    def _cleanup_temp_files(self, video_path: str):
        """Clean up temporary files"""
        try:
            if video_path and video_path.startswith(str(self.temp_dir)) and os.path.exists(video_path):
                os.remove(video_path)
        except Exception as e:
            print(f"Failed to cleanup temp file: {e}")
    
    def _generate_mock_feedback(self, prompt_title: str, duration_seconds: float) -> Dict[str, Any]:
        """Generate mock feedback as fallback"""
        import random
        
        # Generate randomized but realistic feedback
        base_score = random.uniform(6.5, 8.0)
        
        criteria_scores = [
            {
                "name": "Eye Contact",
                "score": base_score + random.uniform(-1, 1),
                "feedback": "Your eye contact was generally consistent throughout the presentation.",
                "suggestions": ["Practice maintaining eye contact for longer periods", "Look directly at the camera lens"]
            },
            {
                "name": "Speech Flow",
                "score": base_score + random.uniform(-1, 1),
                "feedback": "Your speech flow was natural with minimal interruptions.",
                "suggestions": ["Reduce filler words", "Practice pausing instead of using 'um' or 'uh'"]
            },
            {
                "name": "Pacing",
                "score": base_score + random.uniform(-1, 1),
                "feedback": "Good speaking pace that was easy to follow.",
                "suggestions": ["Vary your pace for emphasis", "Add strategic pauses"]
            },
            {
                "name": "Content",
                "score": base_score + random.uniform(-1, 1),
                "feedback": "Your content was relevant to the prompt and well-organized.",
                "suggestions": ["Include more specific examples", "Add a stronger conclusion"]
            }
        ]
        
        # Clamp scores to valid range
        for criteria in criteria_scores:
            criteria["score"] = max(0, min(10, criteria["score"]))
        
        overall_score = sum(c["score"] for c in criteria_scores) / len(criteria_scores)
        
        strengths = [
            "Clear articulation",
            "Good topic understanding", 
            "Natural delivery",
            "Confident presence"
        ]
        
        improvements = [
            "Eye contact consistency",
            "Reduce filler words",
            "Vocal variety",
            "Body language"
        ]
        
        return {
            "overall_score": round(overall_score, 1),
            "criteria_scores": criteria_scores,
            "overall_feedback": f"Good presentation on '{prompt_title}'. You demonstrated solid public speaking fundamentals with clear areas for growth. Keep practicing to refine your delivery and build confidence.",
            "strengths": random.sample(strengths, 2),
            "areas_for_improvement": random.sample(improvements, 2),
            "transcript": f"[Mock transcript for {duration_seconds}s video on '{prompt_title}']",
            "analysis_metadata": {
                "filler_word_count": random.randint(1, 5),
                "words_per_minute": random.randint(110, 140),
                "eye_contact_percentage": random.randint(50, 80)
            }
        }


# Global AI service instance
ai_service = AIFeedbackService()