import os
import uuid
from typing import Optional
from fastapi import UploadFile, HTTPException
import boto3
from botocore.exceptions import ClientError
from app.config import settings


class StorageService:
    def __init__(self):
        self.use_local = settings.use_local_storage
        if not self.use_local:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region
            )
        else:
            # Ensure local storage directory exists
            os.makedirs(settings.local_storage_path, exist_ok=True)
    
    async def upload_video(self, file: UploadFile, user_id: str) -> str:
        """Upload video file and return the URL"""
        # Validate file type - accept common video formats
        allowed_types = ['video/mp4', 'video/quicktime', 'video/mov', 'video/avi']
        if not file.content_type.startswith('video/') and file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"File must be a video. Received: {file.content_type}"
            )
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename or 'video.mp4')[1]
        if not file_extension:
            # Default to .mp4 if no extension detected
            file_extension = '.mp4'
        unique_filename = f"{user_id}_{uuid.uuid4()}{file_extension}"
        
        print(f"Uploading video: {file.filename} ({file.content_type}) -> {unique_filename}")
        
        if self.use_local:
            return await self._upload_local(file, unique_filename)
        else:
            return await self._upload_s3(file, unique_filename)
    
    async def _upload_local(self, file: UploadFile, filename: str) -> str:
        """Upload file to local storage"""
        file_path = os.path.join(settings.local_storage_path, filename)
        
        try:
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            # Return local URL (in production, this would be served by nginx or similar)
            return f"/uploads/{filename}"
        
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")
    
    async def _upload_s3(self, file: UploadFile, filename: str) -> str:
        """Upload file to S3"""
        try:
            content = await file.read()
            
            self.s3_client.put_object(
                Bucket=settings.s3_bucket_name,
                Key=filename,
                Body=content,
                ContentType=file.content_type
            )
            
            # Return S3 URL
            return f"https://{settings.s3_bucket_name}.s3.{settings.aws_region}.amazonaws.com/{filename}"
        
        except ClientError as e:
            raise HTTPException(status_code=500, detail=f"Failed to upload to S3: {str(e)}")
    
    async def delete_file(self, file_url: str) -> bool:
        """Delete file from storage"""
        if self.use_local:
            return self._delete_local(file_url)
        else:
            return self._delete_s3(file_url)
    
    def _delete_local(self, file_url: str) -> bool:
        """Delete file from local storage"""
        try:
            # Extract filename from URL
            filename = file_url.split('/')[-1]
            file_path = os.path.join(settings.local_storage_path, filename)
            
            if os.path.exists(file_path):
                os.remove(file_path)
            return True
        
        except Exception:
            return False
    
    def _delete_s3(self, file_url: str) -> bool:
        """Delete file from S3"""
        try:
            # Extract key from URL
            key = file_url.split('/')[-1]
            
            self.s3_client.delete_object(
                Bucket=settings.s3_bucket_name,
                Key=key
            )
            return True
        
        except ClientError:
            return False


# Global storage service instance
storage_service = StorageService()
