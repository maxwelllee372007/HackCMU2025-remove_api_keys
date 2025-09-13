from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from bson import ObjectId


class PromptCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=1000)
    difficulty: str = Field(..., pattern="^(beginner|intermediate|advanced)$")
    duration_seconds: int = Field(60, ge=30, le=180)  # 30 sec to 3 min
    category: str = Field(..., min_length=3, max_length=50)
    tips: Optional[List[str]] = None


class PromptResponse(BaseModel):
    id: str = Field(alias="_id")
    title: str
    description: str
    difficulty: str
    duration_seconds: int
    category: str
    tips: Optional[List[str]] = None
    is_active: bool = True
    created_at: datetime
    total_videos: int = 0

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class PromptInDB(BaseModel):
    id: str = Field(alias="_id")
    title: str
    description: str
    difficulty: str
    duration_seconds: int
    category: str
    tips: Optional[List[str]] = None
    is_active: bool = True
    created_at: datetime

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}
