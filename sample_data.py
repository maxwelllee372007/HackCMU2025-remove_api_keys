"""
Sample data insertion script for the Public Speaking Practice App
Run this script to populate the database with sample data for demo purposes
"""

import asyncio
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

# Sample prompts
SAMPLE_PROMPTS = [
    {
        "title": "Introduce Yourself",
        "description": "Give a 1-minute introduction about yourself, including your name, background, and one interesting fact.",
        "difficulty": "beginner",
        "duration_seconds": 60,
        "category": "Personal",
        "tips": [
            "Make eye contact with the camera",
            "Speak clearly and at a moderate pace",
            "Include a memorable detail about yourself"
        ],
        "is_active": True,
        "created_at": datetime.utcnow()
    },
    {
        "title": "Describe Your Dream Job",
        "description": "Talk about your ideal career, what makes it appealing, and how you plan to achieve it.",
        "difficulty": "intermediate",
        "duration_seconds": 60,
        "category": "Career",
        "tips": [
            "Be specific about the role and industry",
            "Explain your motivation clearly",
            "Use enthusiastic body language"
        ],
        "is_active": True,
        "created_at": datetime.utcnow()
    },
    {
        "title": "Explain a Complex Concept",
        "description": "Choose a complex topic you understand well and explain it in simple terms to a general audience.",
        "difficulty": "advanced",
        "duration_seconds": 90,
        "category": "Education",
        "tips": [
            "Use analogies and examples",
            "Break down complex ideas into steps",
            "Check your pace - don't rush"
        ],
        "is_active": True,
        "created_at": datetime.utcnow()
    },
    {
        "title": "Persuade Your Audience",
        "description": "Pick a topic you're passionate about and try to convince the audience to agree with your viewpoint.",
        "difficulty": "intermediate",
        "duration_seconds": 90,
        "category": "Persuasion",
        "tips": [
            "Start with a strong hook",
            "Use evidence to support your claims",
            "End with a clear call to action"
        ],
        "is_active": True,
        "created_at": datetime.utcnow()
    },
    {
        "title": "Tell a Memorable Story",
        "description": "Share a personal story that taught you an important lesson or changed your perspective.",
        "difficulty": "beginner",
        "duration_seconds": 75,
        "category": "Storytelling",
        "tips": [
            "Include vivid details to paint a picture",
            "Build up to a climax or turning point",
            "Connect the story to a broader message"
        ],
        "is_active": True,
        "created_at": datetime.utcnow()
    },
    {
        "title": "Present a Business Idea",
        "description": "Pitch a business idea or product as if you're presenting to potential investors.",
        "difficulty": "advanced",
        "duration_seconds": 90,
        "category": "Business",
        "tips": [
            "Clearly define the problem you're solving",
            "Explain your solution and its benefits",
            "Show confidence in your idea"
        ],
        "is_active": True,
        "created_at": datetime.utcnow()
    }
]

async def insert_sample_data():
    """Insert sample prompts into the database"""
    client = AsyncIOMotorClient(settings.mongodb_url)
    database = client[settings.database_name]
    
    try:
        # Check if data already exists
        existing_prompts = await database.prompts.count_documents({})
        if existing_prompts > 0:
            print(f"Database already contains {existing_prompts} prompts. Skipping data insertion.")
            return
        
        # Insert sample prompts
        result = await database.prompts.insert_many(SAMPLE_PROMPTS)
        print(f"Successfully inserted {len(result.inserted_ids)} sample prompts!")
        
        # List the inserted prompts
        print("\nInserted prompts:")
        for i, prompt in enumerate(SAMPLE_PROMPTS, 1):
            print(f"{i}. {prompt['title']} ({prompt['difficulty']}) - {prompt['category']}")
    
    except Exception as e:
        print(f"Error inserting sample data: {str(e)}")
    
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(insert_sample_data())
