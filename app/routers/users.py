from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime, date

from app.models.user import UserResponse, UserProfile, UserInDB, Location
from app.utils.auth import get_current_active_user
from app.database import get_database
from app.services.location_service import location_service
from bson import ObjectId

router = APIRouter()


def has_recorded_today(last_recorded_date: datetime = None) -> bool:
    """Check if user has recorded today based on last_recorded_date"""
    if not last_recorded_date:
        return False
    
    # Convert to date for comparison (ignore time)
    today = date.today()
    last_recorded = last_recorded_date.date()
    
    return last_recorded == today


@router.get("/profile", response_model=UserResponse)
async def get_user_profile(current_user: UserInDB = Depends(get_current_active_user)):
    """Get current user's profile"""
    database = get_database()
    
    # Get user stats
    video_count = await database.videos.count_documents({"user_id": current_user.id})
    
    # Calculate average score from feedback
    pipeline = [
        {"$match": {"video_id": {"$in": []}}},  # We'll populate this
        {"$group": {"_id": None, "avg_score": {"$avg": "$overall_score"}}}
    ]
    
    # Get all video IDs for this user
    user_videos = await database.videos.find(
        {"user_id": current_user.id}, 
        {"_id": 1}
    ).to_list(length=None)
    
    video_ids = [video["_id"] for video in user_videos]
    
    avg_score = None
    if video_ids:
        pipeline[0]["$match"]["video_id"]["$in"] = video_ids
        result = await database.feedback.aggregate(pipeline).to_list(length=None)
        if result:
            avg_score = round(result[0]["avg_score"], 1)
    
    # Check if user has recorded today
    recorded_today = has_recorded_today(current_user.last_recorded_date)
    
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        bio=current_user.bio,
        location=current_user.location,
        created_at=current_user.created_at,
        total_videos=video_count,
        average_score=avg_score,
        last_recorded_date=current_user.last_recorded_date,
        has_recorded_today=recorded_today
    )


@router.put("/profile", response_model=UserResponse)
async def update_user_profile(
    profile_data: UserProfile,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Update current user's profile"""
    database = get_database()
    
    update_data = {
        "name": profile_data.name,
        "bio": profile_data.bio,
    }
    
    if profile_data.location:
        update_data["location"] = profile_data.location.dict()
    
    await database.users.update_one(
        {"_id": current_user.id},
        {"$set": update_data}
    )
    
    # Return updated profile
    return await get_user_profile(current_user)


@router.put("/location")
async def update_location(
    location: Location,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Update user's location"""
    database = get_database()
    
    await database.users.update_one(
        {"_id": current_user.id},
        {"$set": {"location": location.dict()}}
    )
    
    return {"message": "Location updated successfully"}

@router.get("/recorded",response_model=List[UserResponse])


@router.get("/nearby", response_model=List[UserResponse])
async def get_nearby_users(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = 20
):
    """Get nearby users for social features"""
    if not current_user.location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User location not set"
        )
    
    nearby_users = await location_service.find_nearby_users(
        user_location=current_user.location,
        current_user_id=ObjectId(current_user.id),
        limit=limit
    )
    
    # Convert to UserResponse format
    response_users = []
    for user_doc in nearby_users:
        database = get_database()
        video_count = await database.videos.count_documents({"user_id": user_doc["_id"]})
        
        response_users.append(UserResponse(
            id=str(user_doc["_id"]),
            email=user_doc["email"],
            name=user_doc["name"],
            bio=user_doc.get("bio"),
            location=user_doc.get("location"),
            created_at=user_doc["created_at"],
            total_videos=video_count,
            average_score=None  # Could calculate if needed
        ))
    
    return response_users


@router.get("/recording-status")
async def get_recording_status(current_user: UserInDB = Depends(get_current_active_user)):
    """Check if current user has recorded today"""
    recorded_today = has_recorded_today(current_user.last_recorded_date)
    
    return {
        "has_recorded_today": recorded_today,
        "last_recorded_date": current_user.last_recorded_date,
        "message": "You have recorded today!" if recorded_today else "You haven't recorded today yet."
    }


@router.post("/mark-recorded")
async def mark_user_as_recorded(current_user: UserInDB = Depends(get_current_active_user)):
    """Mark current user as having recorded today (called after successful video upload)"""
    database = get_database()
    
    now = datetime.utcnow()
    
    # Update user's last_recorded_date
    await database.users.update_one(
        {"_id": ObjectId(current_user.id)},
        {"$set": {"last_recorded_date": now}}
    )
    
    return {
        "message": "Successfully marked as recorded today!",
        "recorded_at": now,
        "has_recorded_today": True
    }


@router.delete("/reset-recording-status")
async def reset_recording_status(current_user: UserInDB = Depends(get_current_active_user)):
    """Reset recording status (for testing purposes)"""
    database = get_database()
    
    # Reset user's last_recorded_date to None
    await database.users.update_one(
        {"_id": ObjectId(current_user.id)},
        {"$set": {"last_recorded_date": None}}
    )
    
    return {
        "message": "Recording status has been reset.",
        "has_recorded_today": False,
        "last_recorded_date": None
    }


@router.post("/migrate-users")
async def migrate_existing_users(current_user: UserInDB = Depends(get_current_active_user)):
    """Migration endpoint: Add last_recorded_date field to existing users who don't have it"""
    database = get_database()
    
    # Update all users who don't have the last_recorded_date field
    result = await database.users.update_many(
        {"last_recorded_date": {"$exists": False}},
        {"$set": {"last_recorded_date": None}}
    )
    
    return {
        "message": f"Migration completed. Updated {result.modified_count} users with last_recorded_date field.",
        "modified_count": result.modified_count
    }
