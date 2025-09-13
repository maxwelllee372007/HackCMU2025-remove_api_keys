# !pip install git+https://github.com/openai/whisper.git
# !apt update
# !apt install -y ffmpeg
# !pip install mediapipe opencv-python ffmpeg-python
# !pip install pydub

import whisper
import cv2
import ffmpeg
import numpy as np
from pydub import AudioSegment

# -----------------------------
# 1. Speech Analysis (Whisper)
# -----------------------------
model = whisper.load_model("base")

FILLER_WORDS = ["um", "uh", "like", "you know", "i mean", "well"]

def extract_audio_from_video(video_path, audio_path="audio.wav"):
    ffmpeg.input(video_path).output(audio_path, ac=1, ar='16k').overwrite_output().run()
    return audio_path

def analyze_speech(audio_path, pause_threshold=0.5):
    result = model.transcribe(audio_path)
    segments = result['segments']
    transcript = result['text']
    filler_count = sum(transcript.lower().count(word) for word in FILLER_WORDS)
    audio = AudioSegment.from_wav("audio.wav")
    return transcript, filler_count

# -----------------------------
# 2. Eye Contact Estimation (MediaPipe)
# -----------------------------
import mediapipe as mp
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False,
                                  max_num_faces=1,
                                  min_detection_confidence=0.5)

def estimate_eye_contact(video_path, threshold=0.15):
    cap = cv2.VideoCapture(video_path)
    total_frames = 0
    eye_contact_frames = 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        total_frames += 1
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb_frame)
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0].landmark
            # Approximate eye center using left (33) and right (263) eye landmarks
            left_eye = np.array([landmarks[33].x, landmarks[33].y])
            right_eye = np.array([landmarks[263].x, landmarks[263].y])
            eye_center = (left_eye + right_eye) / 2
            # Camera center normalized coordinates
            camera_center = np.array([0.5, 0.5])
            distance = np.linalg.norm(eye_center - camera_center)
            if distance < threshold:
                eye_contact_frames += 1
    cap.release()
    if total_frames == 0:
        return 0.0
    return (eye_contact_frames / total_frames) * 100
# -----------------------------
# 3. WPM calculator
# -----------------------------
def WPM(video_path, transcript):
  cap = cv2.VideoCapture(video_path)

  fps = cap.get(cv2.CAP_PROP_FPS)
  frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)

  duration_seconds = frame_count / fps
  words = len(transcript.split())
  return (words / duration_seconds) * 60
# -----------------------------
# 4. Main Pipeline
# -----------------------------
#def analyze_presentation(video_path):


# -----------------------------
# 5. Run on your video
# -----------------------------
video_file = "a.mov"  # Replace with your path
#analyze_presentation(video_file)
audio_path = extract_audio_from_video(video_file)
transcript, filler_count  = analyze_speech(audio_path)
eye_contact_percent = estimate_eye_contact(video_file)
wpm= WPM(video_file, transcript)

print("\n=== Presentation Analysis ===")
print(f"Transcript: {transcript}")
print(f"Words per minute:{wpm}") #want 120-150
print(f"Filler words count: {filler_count}")
print(f"Eye contact percentage: {eye_contact_percent:.2f}%")

from google import genai
from google.genai import types
import random
import numpy as np

# The client gets the API key from the environment variable `GEMINI_API_KEY`.
import os
api_key = os.getenv('GEMINI_API_KEY', 'your-gemini-api-key-here')
client = genai.Client(api_key=api_key)
response = client.models.generate_content(
    model="gemini-2.0-flash-exp",
    contents=(f"Create a friendly response to this user: {transcript}. Don't ask any questions or use any emojis. Now give public speaking advice, specifically mentioning the following statistics: they maintained eye contact {eye_contact_percent:.2f}% of the time, used {filler_count} filler words, and spoke at {wpm} words per minute. If they maintained eye contact less than 70% of the time, tell them to work on their eye contact. Otherwise, praise them. if they spoke at less than 100 wpm or more than 160 wpm, tell them to adjust their pacing accordingly. Otherwise, praise them. if they used filler words, tell them to work eliminating those. Otherwise, praise them. maintain a respectful and upbeat tone at all times. Limit your response to 100 words and don't give any fluff. End with an optimistic tone.")
)
print(response.text)

"""Create a friendly response to this user: {transcript}. Don't ask any questions or use any emojis. Now give public speaking advice, specifically mentioning the following statistics: they maintained eye contact {eye_contact_percent:.2f}% of the time, used {filler_count} filler words, and spoke at {wpm} words per minute. If they maintained eye contact less than 70% of the time, tell them to work on their eye contact. Otherwise, praise them. if they spoke at less than 100 wpm or more than 160 wpm, tell them to adjust their pacing accordingly. Otherwise, praise them. if they used filler words, tell them to work eliminating those. Otherwise, praise them. maintain a respectful and upbeat tone at all times. Limit your response to 100 words, don't give any fluff, and try to avoid semicolons. End with an optimistic tone."""