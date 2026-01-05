from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import logging
from database import init_database, get_db_health, get_database_info, get_db

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Feedback Platform API",
    version="1.0.0",
    description="REST API for collecting and analyzing user feedback with AI-powered insights"
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize database and perform startup checks."""
    logger.info("Starting AI Feedback Platform API...")
    
    # Initialize database
    if not init_database():
        logger.error("Failed to initialize database")
        raise RuntimeError("Database initialization failed")
    
    logger.info("API startup completed successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup tasks on application shutdown."""
    logger.info("Shutting down AI Feedback Platform API...")

@app.get("/")
def root():
    """Root endpoint with API information."""
    return {
        "message": "AI Feedback Platform Backend Running",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
def health_check():
    """
    Comprehensive health check endpoint for monitoring.
    
    Returns:
        dict: Health status with database connectivity and table information
    """
    try:
        health_status = get_db_health()
        
        return {
            "api": "healthy",
            "timestamp": health_status.get("timestamp"),
            "database": health_status
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=503,
            detail={
                "api": "unhealthy",
                "database": {
                    "status": "error",
                    "error": str(e)
                }
            }
        )

@app.get("/health/database")
def database_health(db: Session = Depends(get_db)):
    """
    Detailed database health and configuration information.
    
    Args:
        db: Database session dependency
        
    Returns:
        dict: Detailed database status and configuration
    """
    try:
        health_info = get_db_health()
        db_info = get_database_info()
        
        return {
            "health": health_info,
            "info": db_info,
            "session": "active"
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        raise HTTPException(
            status_code=503,
            detail={
                "status": "error",
                "error": str(e)
            }
        )


@app.get("/health/ready")
def readiness_check():
    """
    Kubernetes-style readiness probe endpoint.
    
    Returns:
        dict: Simple ready/not ready status
    """
    try:
        health_info = get_db_health()
        is_ready = health_info.get("status") == "healthy"
        
        if not is_ready:
            raise HTTPException(
                status_code=503,
                detail={"ready": False, "reason": "Database not healthy"}
            )
        
        return {"ready": True}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=503,
            detail={"ready": False, "reason": str(e)}
        )


@app.get("/health/live")
def liveness_check():
    """
    Kubernetes-style liveness probe endpoint.
    
    Returns:
        dict: Simple alive/not alive status
    """
    return {"alive": True}
