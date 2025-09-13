from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from bson import ObjectId


class Location(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    city: Optional[str] = None
    country: Optional[str] = None


class UserRegistration(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    name: str = Field(..., min_length=1, max_length=100)
    location: Optional[Location] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserProfile(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    location: Optional[Location] = None


class UserResponse(BaseModel):
    id: str = Field(alias="_id")
    email: EmailStr
    name: str
    bio: Optional[str] = None
    location: Optional[Location] = None
    created_at: datetime
    total_videos: int = 0
    average_score: Optional[float] = None
    last_recorded_date: Optional[datetime] = None
    has_recorded_today: bool = False

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class UserInDB(BaseModel):
    id: str = Field(alias="_id")
    email: EmailStr
    name: str
    hashed_password: str
    bio: Optional[str] = None
    location: Optional[Location] = None
    created_at: datetime
    is_active: bool = True
    last_recorded_date: Optional[datetime] = None

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
