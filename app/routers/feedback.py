from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional

from app.models.feedback import FeedbackResponse, FeedbackGenerateRequest
from app.models.user import UserInDB
from app.utils.auth import get_current_active_user
from app.database import get_database
from app.services.ai_service import ai_service
from datetime import datetime
from bson import ObjectId

router = APIRouter()


@router.get("/{video_id}", response_model=FeedbackResponse)
async def get_feedback(
    video_id: str,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get AI feedback for a specific video"""
    database = get_database()
    
    try:
        video_object_id = ObjectId(video_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid video ID format"
        )
    
    # Check if video exists and user has access
    video = await database.videos.find_one({"_id": video_object_id})
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    # Users can only access feedback for their own videos
    if video["user_id"] != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access feedback for your own videos"
        )
    
    # Get feedback
    feedback = await database.feedback.find_one({"video_id": video_object_id})
    if not feedback:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not yet available for this video"
        )
    
    # Convert ObjectId to string for Pydantic compatibility
    feedback["_id"] = str(feedback["_id"])
    feedback["video_id"] = str(feedback["video_id"])
    
    return FeedbackResponse(**feedback)


@router.post("/generate", response_model=FeedbackResponse)
async def generate_feedback(
    request: FeedbackGenerateRequest,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Manually trigger AI feedback generation for a video"""
    database = get_database()
    
    try:
        video_object_id = ObjectId(request.video_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid video ID format"
        )
    
    # Check if video exists and belongs to user
    video = await database.videos.find_one({"_id": video_object_id})
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video not found"
        )
    
    if video["user_id"] != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only generate feedback for your own videos"
        )
    
    # Check if feedback already exists
    existing_feedback = await database.feedback.find_one({"video_id": video_object_id})
    if existing_feedback:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback already exists for this video"
        )
    
    # Get prompt info
    prompt = await database.prompts.find_one({"_id": video["prompt_id"]})
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated prompt not found"
        )
    
    try:
        # Generate feedback
        feedback_data = await ai_service.generate_video_feedback(
            video_url=video["video_url"],
            prompt_title=prompt["title"],
            prompt_description=prompt["description"],
            duration_seconds=video["duration_seconds"]
        )
        
        # Save feedback to database
        feedback_doc = {
            "video_id": video_object_id,
            "overall_score": feedback_data["overall_score"],
            "criteria_scores": feedback_data["criteria_scores"],
            "overall_feedback": feedback_data["overall_feedback"],
            "strengths": feedback_data["strengths"],
            "areas_for_improvement": feedback_data["areas_for_improvement"],
            "transcript": feedback_data.get("transcript"),
            "analysis_metadata": feedback_data.get("analysis_metadata"),
            "created_at": datetime.utcnow()
        }
        
        result = await database.feedback.insert_one(feedback_doc)
        feedback_doc["_id"] = str(result.inserted_id)
        feedback_doc["video_id"] = str(feedback_doc["video_id"])
        
        # Mark video as processed
        await database.videos.update_one(
            {"_id": video_object_id},
            {"$set": {"is_processed": True}}
        )
        
        return FeedbackResponse(**feedback_doc)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate feedback: {str(e)}"
        )


@router.get("/user/all")
async def get_all_user_feedback(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: Optional[int] = None,
    skip: int = 0
):
    """Get all detailed feedback for user's videos with complete information"""
    database = get_database()
    
    # Get user's videos
    user_videos = await database.videos.find(
        {"user_id": current_user.id}
    ).to_list(length=None)
    
    if not user_videos:
        return {
            "feedback_entries": [],
            "total_count": 0,
            "statistics": {
                "total_videos": 0,
                "videos_with_feedback": 0,
                "average_score": None,
                "score_distribution": {},
                "criteria_averages": {}
            }
        }
    
    video_ids = [video["_id"] for video in user_videos]
    
    # Get all feedback for user's videos
    query = database.feedback.find({"video_id": {"$in": video_ids}}).sort("created_at", -1)
    
    if skip > 0:
        query = query.skip(skip)
    if limit:
        query = query.limit(limit)
    
    feedback_docs = await query.to_list(length=None)
    total_feedback_count = await database.feedback.count_documents({"video_id": {"$in": video_ids}})
    
    # Build detailed feedback entries
    feedback_entries = []
    for feedback in feedback_docs:
        # Find corresponding video
        video = next((v for v in user_videos if v["_id"] == feedback["video_id"]), None)
        if not video:
            continue
            
        # Get prompt info
        prompt = await database.prompts.find_one({"_id": video["prompt_id"]})
        
        # Build detailed feedback entry
        feedback_entry = {
            "feedback_id": str(feedback["_id"]),
            "video_id": str(feedback["video_id"]),
            "video_title": video.get("title", "Untitled"),
            "video_url": video.get("video_url", ""),
            "prompt_title": prompt["title"] if prompt else "Unknown Prompt",
            "prompt_description": prompt["description"] if prompt else "",
            "overall_score": feedback["overall_score"],
            "criteria_scores": feedback.get("criteria_scores") or [],
            "overall_feedback": feedback.get("overall_feedback") or "",
            "strengths": feedback.get("strengths") or [],
            "areas_for_improvement": feedback.get("areas_for_improvement") or [],
            "transcript": feedback.get("transcript") or "",
            "analysis_metadata": feedback.get("analysis_metadata") or {},
            "created_at": feedback["created_at"],
            "video_duration": video.get("duration_seconds", 0),
            "is_processed": video.get("is_processed", False)
        }
        feedback_entries.append(feedback_entry)
    
    # Calculate comprehensive statistics
    statistics = _calculate_comprehensive_stats(user_videos, feedback_docs)
    
    return {
        "feedback_entries": feedback_entries,
        "total_count": total_feedback_count,
        "statistics": statistics
    }


@router.get("/user/summary")
async def get_user_feedback_summary(
    current_user: UserInDB = Depends(get_current_active_user),
    limit: int = 10
):
    """Get summary of user's feedback across all videos"""
    database = get_database()
    
    # Get user's videos
    user_videos = await database.videos.find(
        {"user_id": current_user.id}
    ).to_list(length=None)
    
    if not user_videos:
        return {
            "total_videos": 0,
            "videos_with_feedback": 0,
            "average_score": None,
            "recent_feedback": []
        }
    
    video_ids = [video["_id"] for video in user_videos]
    
    # Get feedback for user's videos
    feedback_docs = await database.feedback.find(
        {"video_id": {"$in": video_ids}}
    ).sort("created_at", -1).limit(limit).to_list(length=None)
    
    # Calculate statistics
    total_videos = len(user_videos)
    videos_with_feedback = len(feedback_docs)
    average_score = None
    
    if feedback_docs:
        total_score = sum(feedback["overall_score"] for feedback in feedback_docs)
        average_score = round(total_score / len(feedback_docs), 1)
    
    # Get recent feedback with video info
    recent_feedback = []
    for feedback in feedback_docs:
        video = next((v for v in user_videos if v["_id"] == feedback["video_id"]), None)
        if video:
            # Get prompt info
            prompt = await database.prompts.find_one({"_id": video["prompt_id"]})
            
            recent_feedback.append({
                "video_id": str(feedback["video_id"]),
                "prompt_title": prompt["title"] if prompt else "Unknown",
                "overall_score": feedback["overall_score"],
                "created_at": feedback["created_at"]
            })
    
    return {
        "total_videos": total_videos,
        "videos_with_feedback": videos_with_feedback,
        "average_score": average_score,
        "recent_feedback": recent_feedback
    }


@router.get("/user/statistics")
async def get_detailed_user_statistics(
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get detailed statistical analysis of user's feedback data"""
    database = get_database()
    
    # Get user's videos and feedback
    user_videos = await database.videos.find(
        {"user_id": current_user.id}
    ).to_list(length=None)
    
    if not user_videos:
        return {
            "message": "No videos found",
            "statistics": {}
        }
    
    video_ids = [video["_id"] for video in user_videos]
    feedback_docs = await database.feedback.find(
        {"video_id": {"$in": video_ids}}
    ).to_list(length=None)
    
    statistics = _calculate_comprehensive_stats(user_videos, feedback_docs)
    
    return {
        "message": f"Statistics calculated for {len(feedback_docs)} feedback entries",
        "statistics": statistics
    }


def _calculate_comprehensive_stats(user_videos: List[dict], feedback_docs: List[dict]) -> dict:
    """Calculate comprehensive statistics from feedback data"""
    if not feedback_docs:
        return {
            "total_videos": len(user_videos),
            "videos_with_feedback": 0,
            "average_score": None,
            "score_distribution": {},
            "criteria_averages": {},
            "improvement_trends": {},
            "analysis_metadata_summary": {}
        }
    
    # Basic stats
    total_videos = len(user_videos)
    videos_with_feedback = len(feedback_docs)
    scores = [feedback["overall_score"] for feedback in feedback_docs]
    average_score = round(sum(scores) / len(scores), 1) if scores else None
    
    # Score distribution (0-2, 3-4, 5-6, 7-8, 9-10)
    score_ranges = {"0-2": 0, "3-4": 0, "5-6": 0, "7-8": 0, "9-10": 0}
    for score in scores:
        if score <= 2:
            score_ranges["0-2"] += 1
        elif score <= 4:
            score_ranges["3-4"] += 1
        elif score <= 6:
            score_ranges["5-6"] += 1
        elif score <= 8:
            score_ranges["7-8"] += 1
        else:
            score_ranges["9-10"] += 1
    
    # Criteria averages
    criteria_sums = {}
    criteria_counts = {}
    
    for feedback in feedback_docs:
        criteria_scores = feedback.get("criteria_scores") or []
        for criteria in criteria_scores:
            name = criteria.get("name", "Unknown")
            score = criteria.get("score", 0)
            
            if name not in criteria_sums:
                criteria_sums[name] = 0
                criteria_counts[name] = 0
            
            criteria_sums[name] += score
            criteria_counts[name] += 1
    
    criteria_averages = {}
    for name in criteria_sums:
        if criteria_counts[name] > 0:
            criteria_averages[name] = round(criteria_sums[name] / criteria_counts[name], 1)
    
    # Most common strengths and improvements
    all_strengths = []
    all_improvements = []
    
    for feedback in feedback_docs:
        strengths = feedback.get("strengths") or []
        improvements = feedback.get("areas_for_improvement") or []
        all_strengths.extend(strengths)
        all_improvements.extend(improvements)
    
    from collections import Counter
    common_strengths = dict(Counter(all_strengths).most_common(5))
    common_improvements = dict(Counter(all_improvements).most_common(5))
    
    # Analysis metadata summary
    metadata_summary = {}
    if feedback_docs:
        wpm_values = []
        eye_contact_values = []
        filler_counts = []
        
        for feedback in feedback_docs:
            metadata = feedback.get("analysis_metadata")
            # Ensure metadata is a dictionary, not None
            if not isinstance(metadata, dict):
                metadata = {}
            
            if "words_per_minute" in metadata and metadata["words_per_minute"] is not None:
                wpm_values.append(metadata["words_per_minute"])
            if "eye_contact_percentage" in metadata and metadata["eye_contact_percentage"] is not None:
                eye_contact_values.append(metadata["eye_contact_percentage"])
            if "filler_word_count" in metadata and metadata["filler_word_count"] is not None:
                filler_counts.append(metadata["filler_word_count"])
        
        if wpm_values:
            metadata_summary["average_wpm"] = round(sum(wpm_values) / len(wpm_values), 1)
            metadata_summary["wpm_range"] = [min(wpm_values), max(wpm_values)]
        
        if eye_contact_values:
            metadata_summary["average_eye_contact"] = round(sum(eye_contact_values) / len(eye_contact_values), 1)
            metadata_summary["eye_contact_range"] = [min(eye_contact_values), max(eye_contact_values)]
        
        if filler_counts:
            metadata_summary["average_filler_count"] = round(sum(filler_counts) / len(filler_counts), 1)
            metadata_summary["filler_count_range"] = [min(filler_counts), max(filler_counts)]
    
    return {
        "total_videos": total_videos,
        "videos_with_feedback": videos_with_feedback,
        "average_score": average_score,
        "score_distribution": score_ranges,
        "criteria_averages": criteria_averages,
        "improvement_trends": {
            "common_strengths": common_strengths,
            "common_improvements": common_improvements
        },
        "analysis_metadata_summary": metadata_summary
    }
