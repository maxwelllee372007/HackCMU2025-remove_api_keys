from pydantic import BaseModel, Field, HttpUrl
from typing import Optional
from datetime import datetime
from bson import ObjectId


class VideoUpload(BaseModel):
    prompt_id: str
    title: Optional[str] = Field(None, max_length=200)


class VideoResponse(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    prompt_id: str
    title: Optional[str] = None
    video_url: str
    thumbnail_url: Optional[str] = None
    duration_seconds: float
    file_size_bytes: int
    is_processed: bool = False
    is_public: bool = True
    created_at: datetime
    
    # User info for display (populated from joins)
    user_name: Optional[str] = None
    user_location: Optional[dict] = None
    
    # Prompt info for display (populated from joins)
    prompt_title: Optional[str] = None
    prompt_description: Optional[str] = None
    
    # AI analysis status
    has_feedback: bool = False
    has_ai_feedback: Optional[bool] = None  # Alias for has_feedback (backward compatibility)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class VideoInDB(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    prompt_id: str
    title: Optional[str] = None
    video_url: str
    thumbnail_url: Optional[str] = None
    duration_seconds: float
    file_size_bytes: int
    is_processed: bool = False
    is_public: bool = True
    created_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class NearbyVideosResponse(BaseModel):
    videos: list[VideoResponse]
    user_has_submitted: bool
    user_has_recorded_today: bool
    prompt_title: str
    prompt_description: str
