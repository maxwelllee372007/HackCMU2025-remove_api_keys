from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from typing import List, Optional
import os
from datetime import datetime, date

from app.models.video import VideoUpload, VideoResponse, VideoInDB, NearbyVideosResponse
from app.models.user import UserInDB, Location
from app.utils.auth import get_current_active_user
from app.utils.storage import storage_service
from app.database import get_database
from app.services.location_service import location_service
from app.services.ai_service import ai_service
from bson import ObjectId
import asyncio

router = APIRouter()


def has_recorded_today(last_recorded_date: datetime = None) -> bool:
    """Check if user has recorded today based on last_recorded_date"""
    if not last_recorded_date:
        return False
    
    # Convert to date for comparison (ignore time)
    today = date.today()
    last_recorded = last_recorded_date.date()
    
    return last_recorded == today


@router.post("/upload", response_model=VideoResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    prompt_id: str = Form(...),
    title: Optional[str] = Form(None),
    current_user: UserInDB = Depends(get_current_active_user)
):

    # print all form data
    """Upload a video for a specific prompt"""
    database = get_database()
    
    # Validate prompt exists
    try:
        prompt_object_id = ObjectId(prompt_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid prompt ID format"
        )
    
    prompt = await database.prompts.find_one({"_id": prompt_object_id, "is_active": True})
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )
    
    # Check if user already submitted for this prompt
    existing_video = await database.videos.find_one({
        "user_id": current_user.id,
        "prompt_id": prompt_object_id
    })
    
    if existing_video:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted a video for this prompt"
        )
    
    # Upload file
    try:
        video_url = await storage_service.upload_video(file, str(current_user.id))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload video: {str(e)}"
        )
    
    # Get file info
    file_size = 0
    if hasattr(file, 'size'):
        file_size = file.size
    elif file.file:
        file.file.seek(0, os.SEEK_END)
        file_size = file.file.tell()
        file.file.seek(0)
    
    # Create video record
    video_doc = {
        "user_id": current_user.id,
        "prompt_id": prompt_object_id,
        "title": title,
        "video_url": video_url,
        "duration_seconds": 60.0,  # Default, could be extracted from video
        "file_size_bytes": file_size,
        "is_processed": False,
        "is_public": True,
        "created_at": datetime.utcnow()
    }
    
    result = await database.videos.insert_one(video_doc)
    video_doc["_id"] = str(result.inserted_id)
    video_doc["user_id"] = str(video_doc["user_id"])
    video_doc["prompt_id"] = str(video_doc["prompt_id"])
    
    # Update user's recording status (mark as recorded today)
    await database.users.update_one(
        {"_id": ObjectId(current_user.id)},
        {"$set": {"last_recorded_date": datetime.utcnow()}}
    )
    
    # Trigger AI analysis in background
    asyncio.create_task(
        generate_ai_feedback_background(ObjectId(video_doc["_id"]), video_url, prompt)
    )
    
    return VideoResponse(
        **video_doc,
        user_name=current_user.name,
        has_feedback=False
    )


async def generate_ai_feedback_background(video_id: ObjectId, video_url: str, prompt: dict):
    """Generate AI feedback in background"""
    try:
        database = get_database()
        
        # Generate feedback
        feedback_data = await ai_service.generate_video_feedback(
            video_url=video_url,
            prompt_title=prompt["title"],
            prompt_description=prompt["description"],
            duration_seconds=60.0
        )
        
        # Save feedback to database
        feedback_doc = {
            "video_id": video_id,
            "overall_score": feedback_data["overall_score"],
            "criteria_scores": feedback_data["criteria_scores"],
            "overall_feedback": feedback_data["overall_feedback"],
            "strengths": feedback_data["strengths"],
            "areas_for_improvement": feedback_data["areas_for_improvement"],
            "transcript": feedback_data.get("transcript"),
            "analysis_metadata": feedback_data.get("analysis_metadata"),
            "created_at": datetime.utcnow()
        }
        
        await database.feedback.insert_one(feedback_doc)
        
        # Mark video as processed
        await database.videos.update_one(
            {"_id": video_id},
            {"$set": {"is_processed": True}}
        )
        
    except Exception as e:
        print(f"Background AI feedback generation failed: {str(e)}")


@router.get("/my-videos", response_model=List[VideoResponse])
async def get_my_videos(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = 20
):
    """Get current user's videos"""
    database = get_database()
    
    videos = await database.videos.find(
        {"user_id": current_user.id}
    ).sort("created_at", -1).limit(limit).to_list(length=None)
    
    # Check which videos have feedback
    response_videos = []
    for video in videos:
        # Convert ObjectId to string for Pydantic compatibility
        video["_id"] = str(video["_id"])
        video["user_id"] = str(video["user_id"])
        video["prompt_id"] = str(video["prompt_id"])
        
        feedback = await database.feedback.find_one({"video_id": ObjectId(video["_id"])})
        
        response_videos.append(VideoResponse(
            **video,
            user_name=current_user.name,
            has_feedback=feedback is not None
        ))
    
    return response_videos


@router.get("/nearby/{prompt_id}", response_model=NearbyVideosResponse)
async def get_nearby_videos(
    prompt_id: str,
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = 20
):
    """Get videos from nearby users for a specific prompt"""
    database = get_database()
    
    if not current_user.location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User location not set"
        )
    
    # Validate prompt
    try:
        prompt_object_id = ObjectId(prompt_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid prompt ID format"
        )
    
    prompt = await database.prompts.find_one({"_id": prompt_object_id})
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )
    
    # Check if user has recorded today
    user_recorded_today = has_recorded_today(current_user.last_recorded_date)
    
    # Get nearby videos and user submission status
    videos, user_has_submitted = await location_service.find_nearby_users_for_prompt(
        user_location=current_user.location,
        current_user_id=ObjectId(current_user.id),
        prompt_id=prompt_object_id,
        limit=limit
    )
    
    # Convert to response format and check for feedback
    response_videos = []
    for video in videos:
        # Convert ObjectId to string for Pydantic compatibility
        video["_id"] = str(video["_id"])
        video["user_id"] = str(video["user_id"])
        video["prompt_id"] = str(video["prompt_id"])
        
        feedback = await database.feedback.find_one({"video_id": ObjectId(video["_id"])})
        
        video_response = VideoResponse(
            **video,
            has_feedback=feedback is not None
        )
        
        # Blur videos if user hasn't recorded today OR hasn't submitted for this specific prompt
        if not user_recorded_today or not user_has_submitted:
            if not user_recorded_today:
                video_response.video_url = "BLURRED_UNTIL_DAILY_RECORDING"
            else:
                video_response.video_url = "BLURRED_UNTIL_PROMPT_SUBMISSION"
        
        response_videos.append(video_response)
    
    return NearbyVideosResponse(
        videos=response_videos,
        user_has_submitted=user_has_submitted,
        user_has_recorded_today=user_recorded_today,
        prompt_title=prompt["title"],
        prompt_description=prompt["description"]
    )


@router.get("/random", response_model=List[VideoResponse])
async def get_random_videos(
    limit: int = 5,
    current_user: UserInDB = Depends(get_current_active_user),
    include_own: bool = True,
    processed_only: bool = True
):
    """Get a randomized set of videos for presentation/demo purposes"""
    database = get_database()
    
    # Build query filter
    query_filter = {}
    
    # Optionally exclude current user's videos
    if not include_own:
        query_filter["user_id"] = {"$ne": current_user.id}
    
    # Optionally only include processed videos (with AI feedback)
    if processed_only:
        query_filter["is_processed"] = True
    
    try:
        # Use MongoDB's $sample aggregation for efficient random sampling
        pipeline = [
            {"$match": query_filter},
            {"$sample": {"size": limit}}
        ]
        
        videos_cursor = database.videos.aggregate(pipeline)
        videos = await videos_cursor.to_list(length=None)
        
        if not videos:
            return []
        
        # Get prompt information for each video
        video_responses = []
        for video in videos:
            # Get prompt info
            prompt = await database.prompts.find_one({"_id": video["prompt_id"]})
            
            # Get user info for display
            user = await database.users.find_one({"_id": ObjectId(video["user_id"])})
            
            # Check if video has feedback
            has_feedback = await database.feedback.find_one({"video_id": video["_id"]}) is not None
            
            # Convert ObjectIds to strings for Pydantic
            video["_id"] = str(video["_id"])
            video["user_id"] = str(video["user_id"])
            video["prompt_id"] = str(video["prompt_id"])
            
            # Add enriched information for presentation
            video_response_data = {
                **video,
                "prompt_title": prompt["title"] if prompt else "Unknown Prompt",
                "prompt_description": prompt["description"] if prompt else "",
                "user_name": user.get("name", "Anonymous User") if user else "Unknown User",
                "has_feedback": has_feedback,
                "has_ai_feedback": has_feedback,  # Alias for backward compatibility
                "created_at": video.get("created_at", datetime.utcnow())
            }
            
            video_responses.append(VideoResponse(**video_response_data))
        
        return video_responses
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch random videos: {str(e)}"
        )


@router.get("/showcase", response_model=dict)
async def get_video_showcase(
    limit: int = 8,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get a showcase of videos with statistics for presentation/demo"""
    database = get_database()
    
    try:
        # Get random processed videos with feedback
        pipeline = [
            {"$match": {"is_processed": True}},
            {"$sample": {"size": limit}}
        ]
        
        videos_cursor = database.videos.aggregate(pipeline)
        videos = await videos_cursor.to_list(length=None)
        
        showcase_videos = []
        total_score_sum = 0
        score_count = 0
        
        for video in videos:
            # Get prompt info
            prompt = await database.prompts.find_one({"_id": video["prompt_id"]})
            
            # Get user info
            user = await database.users.find_one({"_id": ObjectId(video["user_id"])})
            
            # Get feedback with score
            feedback = await database.feedback.find_one({"video_id": video["_id"]})
            
            # Build showcase entry
            showcase_entry = {
                "video_id": str(video["_id"]),
                "title": video.get("title", "Untitled"),
                "video_url": video.get("video_url", ""),
                "thumbnail_url": video.get("thumbnail_url", ""),
                "prompt_title": prompt["title"] if prompt else "Unknown Prompt",
                "user_name": user.get("name", "Anonymous") if user else "Unknown",
                "duration_seconds": video.get("duration_seconds", 0),
                "created_at": video.get("created_at", datetime.utcnow()),
                "overall_score": None,
                "top_strengths": [],
                "analysis_preview": {}
            }
            
            if feedback:
                showcase_entry["overall_score"] = feedback.get("overall_score")
                showcase_entry["top_strengths"] = (feedback.get("strengths") or [])[:2]  # Top 2 strengths
                
                # Add analysis preview
                metadata = feedback.get("analysis_metadata") or {}
                if isinstance(metadata, dict):
                    showcase_entry["analysis_preview"] = {
                        "wpm": metadata.get("words_per_minute"),
                        "eye_contact": metadata.get("eye_contact_percentage"),
                        "filler_count": metadata.get("filler_word_count")
                    }
                
                # Track scores for average
                if showcase_entry["overall_score"]:
                    total_score_sum += showcase_entry["overall_score"]
                    score_count += 1
            
            showcase_videos.append(showcase_entry)
        
        # Calculate showcase statistics
        avg_score = round(total_score_sum / score_count, 1) if score_count > 0 else None
        total_videos_in_db = await database.videos.count_documents({})
        processed_videos_count = await database.videos.count_documents({"is_processed": True})
        
        return {
            "showcase_videos": showcase_videos,
            "statistics": {
                "videos_shown": len(showcase_videos),
                "average_score": avg_score,
                "total_videos_in_system": total_videos_in_db,
                "processed_videos": processed_videos_count,
                "success_rate": f"{round((processed_videos_count / total_videos_in_db) * 100, 1)}%" if total_videos_in_db > 0 else "0%"
            },
            "generated_at": datetime.utcnow()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate video showcase: {str(e)}"
        )


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: str,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get a specific video by ID"""
    database = get_database()
    
    try:
        object_id = ObjectId(video_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid video ID format"
        )
    
    video = await database.videos.find_one({"_id": object_id})
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Check if current user can access this video
    if video["user_id"] != current_user.id and not video.get("is_public", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Convert ObjectId to string for Pydantic compatibility
    video["_id"] = str(video["_id"])
    video["user_id"] = str(video["user_id"])
    video["prompt_id"] = str(video["prompt_id"])
    
    # Get user info
    user = await database.users.find_one({"_id": ObjectId(video["user_id"])})
    
    # Check for feedback
    feedback = await database.feedback.find_one({"video_id": object_id})
    
    return VideoResponse(
        **video,
        user_name=user["name"] if user else "Unknown",
        user_location=user.get("location") if user else None,
        has_feedback=feedback is not None
    )
