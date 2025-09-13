from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import init_database
from app.routers import auth, users, prompts, videos, feedback, social


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_database()
    yield
    # Shutdown
    pass


app = FastAPI(
    title="Public Speaking Practice API",
    description="API for a public speaking practice app with AI feedback and social features",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS - Allow all origins for development (mobile access)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:19006","http://localhost:8081"],  # React and React Native dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["prompts"])
app.include_router(videos.router, prefix="/api/videos", tags=["videos"])
app.include_router(feedback.router, prefix="/api/feedback", tags=["feedback"])
app.include_router(social.router, prefix="/api/social", tags=["social"])


@app.get("/")
async def root():
    return {"message": "Public Speaking Practice API is running!"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    # Use 0.0.0.0 to accept connections from any network interface (mobile devices)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
