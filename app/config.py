from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "public_speaking_app"
    
    # JWT Settings
    secret_key: str = "your-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # AI Service
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    
    # File Storage (AWS S3 or local for demo)
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"
    s3_bucket_name: str = "public-speaking-videos"
    use_local_storage: bool = True
    local_storage_path: str = "./uploads"
    
    # Location settings
    location_radius_km: float = 10.0  # Radius to find nearby users
    
    class Config:
        env_file = ".env"


settings = Settings()
