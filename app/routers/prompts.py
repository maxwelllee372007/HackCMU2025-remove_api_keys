from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional

from app.models.prompt import PromptCreate, PromptResponse, PromptInDB
from app.models.user import UserInDB
from app.utils.auth import get_current_active_user
from app.database import get_database
from datetime import datetime
from bson import ObjectId

router = APIRouter()


@router.get("/", response_model=List[PromptResponse])
async def get_prompts(
    difficulty: Optional[str] = Query(None, regex="^(beginner|intermediate|advanced)$"),
    category: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get available prompts with optional filtering"""
    database = get_database()
    
    # Build query
    query = {"is_active": True}
    if difficulty:
        query["difficulty"] = difficulty
    if category:
        query["category"] = {"$regex": category, "$options": "i"}
    
    # Get prompts
    prompts = await database.prompts.find(query).limit(limit).to_list(length=None)
    
    # Add video count for each prompt
    response_prompts = []
    for prompt in prompts:
        # Convert ObjectId to string for Pydantic compatibility
        prompt["_id"] = str(prompt["_id"])
        
        video_count = await database.videos.count_documents({"prompt_id": prompt["_id"]})
        
        prompt_response = PromptResponse(
            **prompt,
            total_videos=video_count
        )
        response_prompts.append(prompt_response)
    
    return response_prompts


@router.get("/{prompt_id}", response_model=PromptResponse)
async def get_prompt(
    prompt_id: str,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get a specific prompt by ID"""
    database = get_database()
    
    try:
        object_id = ObjectId(prompt_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid prompt ID format"
        )
    
    prompt = await database.prompts.find_one({"_id": object_id, "is_active": True})
    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )
    
    # Convert ObjectId to string for Pydantic compatibility
    prompt["_id"] = str(prompt["_id"])
    
    # Get video count
    video_count = await database.videos.count_documents({"prompt_id": ObjectId(prompt["_id"])})
    
    return PromptResponse(
        **prompt,
        total_videos=video_count
    )


@router.post("/", response_model=PromptResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt(
    prompt_data: PromptCreate,
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Create a new prompt (for admin/demo purposes)"""
    database = get_database()
    
    prompt_doc = {
        **prompt_data.dict(),
        "is_active": True,
        "created_at": datetime.utcnow()
    }
    
    result = await database.prompts.insert_one(prompt_doc)
    prompt_doc["_id"] = str(result.inserted_id)
    
    return PromptResponse(
        **prompt_doc,
        total_videos=0
    )


@router.get("/categories/list")
async def get_prompt_categories(
    current_user: UserInDB = Depends(get_current_active_user)
):
    """Get all available prompt categories"""
    database = get_database()
    
    categories = await database.prompts.distinct("category", {"is_active": True})
    return {"categories": sorted(categories)}
