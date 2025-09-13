from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional

from app.models.user import UserInDB, UserResponse
from app.models.video import VideoResponse
from app.utils.auth import get_current_active_user
from app.database import get_database
from app.services.location_service import location_service
from app.models.user import Location
from bson import ObjectId

router = APIRouter()


@router.get("/nearby-users", response_model=List[UserResponse])
async def get_nearby_users(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = Query(20, ge=1, le=50)
):
    """Get nearby users for social interaction"""
    if not current_user.location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User location not set. Please update your location to find nearby users."
        )
    
    nearby_users = await location_service.find_nearby_users(
        user_location=current_user.location,
        current_user_id=ObjectId(current_user.id),
        limit=limit
    )
    
    # Convert to UserResponse format with additional stats
    database = get_database()
    response_users = []
    
    for user_doc in nearby_users:
        # Get user statistics
        video_count = await database.videos.count_documents({"user_id": user_doc["_id"]})
        
        # Get average score from feedback
        user_videos = await database.videos.find(
            {"user_id": user_doc["_id"]}, 
            {"_id": 1}
        ).to_list(length=None)
        
        avg_score = None
        if user_videos:
            video_ids = [video["_id"] for video in user_videos]
            pipeline = [
                {"$match": {"video_id": {"$in": video_ids}}},
                {"$group": {"_id": None, "avg_score": {"$avg": "$overall_score"}}}
            ]
            
            result = await database.feedback.aggregate(pipeline).to_list(length=None)
            if result:
                avg_score = round(result[0]["avg_score"], 1)
        
        response_users.append(UserResponse(
            id=str(user_doc["_id"]),
            email=user_doc["email"],
            name=user_doc["name"],
            bio=user_doc.get("bio"),
            location=user_doc.get("location"),
            created_at=user_doc["created_at"],
            total_videos=video_count,
            average_score=avg_score
        ))
    
    return response_users


@router.get("/leaderboard")
async def get_local_leaderboard(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = Query(10, ge=5, le=20)
):
    """Get local leaderboard based on nearby users' performance"""
    if not current_user.location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User location not set"
        )
    
    # Get nearby users (including current user by using a larger radius search)
    nearby_users = await location_service.find_nearby_users(
        user_location=current_user.location,
        current_user_id=ObjectId("000000000000000000000000"),  # Dummy ID to include all
        limit=50
    )
    
    database = get_database()
    leaderboard_data = []
    
    # Include current user in the search
    current_user_dict = {
        "_id": current_user.id,
        "name": current_user.name,
        "location": current_user.location,
        "distance_km": 0
    }
    nearby_users.insert(0, current_user_dict)
    
    for user_doc in nearby_users:
        # Get user statistics
        video_count = await database.videos.count_documents({"user_id": user_doc["_id"]})
        
        if video_count == 0:
            continue
        
        # Get average score from feedback
        user_videos = await database.videos.find(
            {"user_id": user_doc["_id"]}, 
            {"_id": 1}
        ).to_list(length=None)
        
        avg_score = None
        if user_videos:
            video_ids = [video["_id"] for video in user_videos]
            pipeline = [
                {"$match": {"video_id": {"$in": video_ids}}},
                {"$group": {"_id": None, "avg_score": {"$avg": "$overall_score"}}}
            ]
            
            result = await database.feedback.aggregate(pipeline).to_list(length=None)
            if result and len(result) > 0:
                avg_score = round(result[0]["avg_score"], 1)
        
        if avg_score is not None:
            leaderboard_data.append({
                "user_id": str(user_doc["_id"]),
                "name": user_doc["name"],
                "total_videos": video_count,
                "average_score": avg_score,
                "distance_km": user_doc.get("distance_km", 0),
                "is_current_user": user_doc["_id"] == current_user.id
            })
    
    # Sort by average score (descending) and limit results
    leaderboard_data.sort(key=lambda x: x["average_score"], reverse=True)
    
    return {
        "leaderboard": leaderboard_data[:limit],
        "user_rank": next(
            (i + 1 for i, user in enumerate(leaderboard_data) if user["is_current_user"]),
            None
        ),
        "total_participants": len(leaderboard_data)
    }


@router.get("/activity-feed")
async def get_activity_feed(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = Query(20, ge=1, le=50)
):
    """Get recent activity from nearby users"""
    if not current_user.location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User location not set"
        )
    
    # Get nearby users
    nearby_users = await location_service.find_nearby_users(
        user_location=current_user.location,
        current_user_id=ObjectId(current_user.id),
        limit=50
    )
    
    if not nearby_users:
        return {"activities": []}
    
    nearby_user_ids = [ObjectId(user["_id"]) for user in nearby_users]
    
    database = get_database()
    
    # Get recent videos from nearby users
    recent_videos = await database.videos.find({
        "user_id": {"$in": nearby_user_ids},
        "is_public": True
    }).sort("created_at", -1).limit(limit).to_list(length=None)
    
    # Build activity feed
    activities = []
    user_map = {ObjectId(user["_id"]): user for user in nearby_users}
    
    for video in recent_videos:
        user_info = user_map.get(video["user_id"])
        if not user_info:
            continue
        
        # Get prompt info
        prompt = await database.prompts.find_one({"_id": video["prompt_id"]})
        
        # Check if there's feedback
        feedback = await database.feedback.find_one({"video_id": video["_id"]})
        
        activities.append({
            "type": "video_uploaded",
            "user_name": user_info["name"],
            "user_id": str(video["user_id"]),
            "video_id": str(video["_id"]),
            "prompt_title": prompt["title"] if prompt else "Unknown Prompt",
            "created_at": video["created_at"],
            "has_feedback": feedback is not None,
            "score": feedback.get("overall_score") if feedback else None,
            "distance_km": user_info.get("distance_km")
        })
    
    return {"activities": activities}


@router.get("/stats")
async def get_social_stats(
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get social statistics for the current user's area"""
    if not current_user.location:
        return {
            "nearby_users": 0,
            "active_users_today": 0,
            "total_videos_today": 0,
            "average_local_score": None
        }
    
    database = get_database()
    
    # Get nearby users count
    nearby_users = await location_service.find_nearby_users(
        user_location=current_user.location,
        current_user_id=ObjectId(current_user.id),
        limit=100
    )
    
    nearby_user_ids = [ObjectId(user["_id"]) for user in nearby_users]
    
    from datetime import datetime, timedelta
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Get today's statistics
    videos_today = await database.videos.count_documents({
        "user_id": {"$in": nearby_user_ids},
        "created_at": {"$gte": today}
    })
    
    active_users_today = len(await database.videos.distinct(
        "user_id", 
        {
            "user_id": {"$in": nearby_user_ids},
            "created_at": {"$gte": today}
        }
    ))
    
    # Get average local score
    if nearby_user_ids:
        pipeline = [
            {"$match": {
                "video_id": {"$in": []},  # We'll populate this
                "created_at": {"$gte": today - timedelta(days=7)}  # Last week
            }},
            {"$group": {"_id": None, "avg_score": {"$avg": "$overall_score"}}}
        ]
        
        # Get video IDs from nearby users
        recent_videos = await database.videos.find(
            {"user_id": {"$in": nearby_user_ids}},
            {"_id": 1}
        ).to_list(length=None)
        
        video_ids = [video["_id"] for video in recent_videos]
        
        avg_score = None
        if video_ids:
            pipeline[0]["$match"]["video_id"]["$in"] = video_ids
            result = await database.feedback.aggregate(pipeline).to_list(length=None)
            if result:
                avg_score = round(result[0]["avg_score"], 1)
    else:
        avg_score = None
    
    return {
        "nearby_users": len(nearby_users),
        "active_users_today": active_users_today,
        "total_videos_today": videos_today,
        "average_local_score": avg_score
    }
