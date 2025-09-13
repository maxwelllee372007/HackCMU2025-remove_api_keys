from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from bson import ObjectId


class FeedbackCriteria(BaseModel):
    name: str
    score: float = Field(..., ge=0, le=10)
    feedback: str
    suggestions: Optional[List[str]] = None


class FeedbackResponse(BaseModel):
    id: str = Field(alias="_id")
    video_id: str
    overall_score: float = Field(..., ge=0, le=10)
    criteria_scores: List[FeedbackCriteria]
    overall_feedback: str
    strengths: List[str]
    areas_for_improvement: List[str]
    transcript: Optional[str] = None
    analysis_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class FeedbackInDB(BaseModel):
    id: str = Field(alias="_id")
    video_id: str
    overall_score: float
    criteria_scores: List[FeedbackCriteria]
    overall_feedback: str
    strengths: List[str]
    areas_for_improvement: List[str]
    transcript: Optional[str] = None
    analysis_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class FeedbackGenerateRequest(BaseModel):
    video_id: str
