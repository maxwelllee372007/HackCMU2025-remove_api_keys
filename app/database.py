from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import IndexModel, ASCENDING, GEO2D
from app.config import settings

client: AsyncIOMotorClient = None
database: AsyncIOMotorDatabase = None


async def init_database():
    """Initialize database connection and create indexes"""
    global client, database
    
    client = AsyncIOMotorClient(settings.mongodb_url)
    database = client[settings.database_name]
    
    # Create indexes for better performance
    await create_indexes()


async def create_indexes():
    """Create necessary database indexes"""
    # User indexes
    await database.users.create_indexes([
        IndexModel([("email", ASCENDING)], unique=True),
        IndexModel([("location", GEO2D)]),  # For geospatial queries
    ])
    
    # Video indexes
    await database.videos.create_indexes([
        IndexModel([("user_id", ASCENDING)]),
        IndexModel([("prompt_id", ASCENDING)]),
        IndexModel([("created_at", ASCENDING)]),
    ])
    
    # Prompt indexes
    await database.prompts.create_indexes([
        IndexModel([("is_active", ASCENDING)]),
        IndexModel([("difficulty", ASCENDING)]),
    ])
    
    # Feedback indexes  
    await database.feedback.create_indexes([
        IndexModel([("video_id", ASCENDING)], unique=True),
    ])


def get_database() -> AsyncIOMotorDatabase:
    """Get database instance"""
    return database


async def close_database():
    """Close database connection"""
    if client:
        client.close()
