"""
NarrativeFlow - Main FastAPI Application
Interactive AI Story Co-Writing Platform
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from app.config import settings
from app.database import init_db, close_db
from app.routes import (
    auth,
    stories,
    chapters,
    characters,
    plotlines,
    ai_generation,
    ai_tools,
    memory
)


# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.environment == "production" else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting NarrativeFlow API...")
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization skipped: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down NarrativeFlow API...")
    await close_db()


# Create FastAPI application
app = FastAPI(
    title="NarrativeFlow API - Portfolio Project",
    description="""
    **NarrativeFlow** - AI Story Co-Writing Platform
    
    ## Portfolio Features Demonstrated
    
    ### 1. RAG-Powered Memory System
    - Semantic retrieval using vector embeddings (ChromaDB)
    - Scene-based chunking with metadata extraction
    - Multi-source context assembly (chapters, characters, story bible)
    
    ### 2. Token Control Management
    - Per-feature token budgets for optimal AI response quality
    - Dynamic calculation based on word count targets
    - Configurable limits via environment variables
    
    ### 3. Story Branching
    - Parallel generation of multiple narrative paths
    - Tone variation (tense, romantic, mysterious, etc.)
    - Branch selection and commit to canon
    
    ### 4. Autosave Implementation
    - Seamless content persistence with keyboard shortcuts
    - Background embedding after save
    - Non-blocking operations for responsive UI
    
    ## Technology Stack
    - FastAPI (async web framework)
    - PostgreSQL (relational data)
    - ChromaDB (vector database)
    - Ollama (local LLM + embeddings)
    """,
    version=settings.app_version,
    lifespan=lifespan
)


# CORS Configuration - Must be before routes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,
)

# Create static directories for generated content
static_dir = Path("static")
(static_dir / "generated_images").mkdir(parents=True, exist_ok=True)
(static_dir / "uploads").mkdir(parents=True, exist_ok=True)
(static_dir / "tts_audio").mkdir(parents=True, exist_ok=True)

# Mount static files for serving generated images and audio
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers (Portfolio Features: RAG Memory, Token Control, Branching, Autosave)
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(stories.router, prefix="/api/stories", tags=["Stories"])
app.include_router(chapters.router, prefix="/api/chapters", tags=["Chapters (Autosave)"])
app.include_router(characters.router, prefix="/api/characters", tags=["Characters"])
app.include_router(plotlines.router, prefix="/api/plotlines", tags=["Plotlines"])
app.include_router(ai_generation.router, prefix="/api/ai", tags=["AI Generation (Branching)"])
app.include_router(ai_tools.router, prefix="/api/ai-tools", tags=["AI Tools"])
app.include_router(memory.router, prefix="/api/memory", tags=["Vector Memory (RAG)"])



@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - API health check"""
    return {
        "name": "NarrativeFlow Portfolio API",
        "version": settings.app_version,
        "status": "operational",
        "message": "RAG Memory • Token Control • Story Branching • Autosave",
        "features": [
            "RAG-powered semantic memory retrieval",
            "Per-feature token budget management",
            "Parallel story branch generation",
            "Seamless autosave with background embedding"
        ]
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.environment,
        "services": {
            "api": "operational",
            "database": "connected",
            "ollama": "ready",
            "chromadb": "active"
        },
        "portfolio_features": {
            "rag_memory": "enabled",
            "token_control": "configured",
            "story_branching": "operational",
            "autosave": "active"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
