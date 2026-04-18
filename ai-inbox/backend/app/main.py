"""
Main FastAPI application for AI Inbox
"""




from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import List, Optional
import logging
from datetime import datetime

from app.config import settings
from app.database import engine, Base, get_db
from app.api.endpoints import router as api_router
from app.ai.ollama_processor import create_email_processor
from app.email.imap_client import create_gmail_client

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global processor instances
email_processor = None
gmail_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup/shutdown events.
    """
    # Startup
    logger.info("🚀 Starting AI Inbox API...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database initialized")
    
    # Initialize AI processor
    global email_processor
    try:
        email_processor = create_email_processor(
            ollama_host=settings.ollama_host,
            model=settings.ollama_model
        )
        if email_processor:
            logger.info(f"✅ Ollama processor initialized with model: {settings.ollama_model}")
        else:
            logger.warning("⚠️  Ollama processor initialization failed")
    except Exception as e:
        logger.error(f"❌ Failed to initialize Ollama processor: {e}")
    
    # Initialize Gmail client (lazy initialization)
    logger.info("✅ Gmail client will be initialized on-demand")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down AI Inbox API...")
    if email_processor:
        # Cleanup if needed
        pass

# Create FastAPI app
app = FastAPI(
    title="AI Inbox API",
    description="Local AI-powered email management system",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow ALL origins for testing
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Include API routers
app.include_router(api_router, prefix="/api/v1")

# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "AI Inbox API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "api": "/api/v1"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "database": "connected",
            "ollama": "connected" if email_processor else "disconnected",
            "gmail": "ready"
        }
    }
    return status

# Dependency to get processor
def get_email_processor():
    return email_processor

# Dependency to get Gmail client
def get_gmail_client():
    global gmail_client
    if not gmail_client:
        try:
            gmail_client = create_gmail_client(
                email_address=settings.email_address,
                password=settings.email_password,
                imap_server=settings.imap_server,
                imap_port=settings.imap_port
            )
        except Exception as e:
            logger.error(f"Failed to create Gmail client: {e}")
            raise HTTPException(status_code=500, detail="Failed to connect to Gmail")
    return gmail_client

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
