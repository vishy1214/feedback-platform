"""
Database configuration and connection management for the AI Feedback Platform.
"""
import os
import logging
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import SQLAlchemyError

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/feedback_platform.db")

# Set up logging
logger = logging.getLogger(__name__)

# Create SQLAlchemy engine
# For SQLite, we use StaticPool and check_same_thread=False for FastAPI compatibility
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    poolclass=StaticPool if "sqlite" in DATABASE_URL else None,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",  # Enable SQL logging via env var
    pool_pre_ping=True,  # Verify connections before use
    pool_recycle=3600,  # Recycle connections after 1 hour
)

# Create SessionLocal class for database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for declarative models
Base = declarative_base()


def get_db():
    """
    Dependency function to get database session.
    Used with FastAPI's dependency injection system.
    
    Yields:
        Session: SQLAlchemy database session
        
    Raises:
        SQLAlchemyError: If database connection fails
    """
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def get_db_session():
    """
    Context manager for database sessions outside of FastAPI dependency injection.
    
    Yields:
        Session: SQLAlchemy database session
        
    Example:
        with get_db_session() as db:
            user = db.query(User).first()
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        logger.error(f"Database transaction error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def init_database():
    """
    Initialize the database by creating all tables and setting up the schema.
    This function should be called during application startup.
    
    Returns:
        bool: True if initialization was successful, False otherwise
    """
    try:
        logger.info("Initializing database...")
        
        # Ensure data directory exists for SQLite
        if "sqlite" in DATABASE_URL:
            db_path = DATABASE_URL.replace("sqlite:///", "")
            data_dir = os.path.dirname(db_path)
            if data_dir and not os.path.exists(data_dir):
                os.makedirs(data_dir, exist_ok=True)
                logger.info(f"Created data directory: {data_dir}")
        
        # Import models to ensure they are registered with Base
        from models import FeedbackEntry, AnalysisResult
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
        
        # Verify database health
        if not get_db_health():
            logger.error("Database health check failed after initialization")
            return False
        
        logger.info("Database initialization completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False


def create_tables():
    """
    Create all database tables.
    Should be called during application startup.
    
    Deprecated: Use init_database() instead for better error handling and logging.
    """
    logger.warning("create_tables() is deprecated, use init_database() instead")
    return init_database()


def get_db_health():
    """
    Check database connection health.
    
    Returns:
        dict: Health status with details
    """
    try:
        from datetime import datetime
        
        with get_db_session() as db:
            # Test basic connectivity
            result = db.execute(text("SELECT 1")).scalar()
            
            # Test table existence (basic schema validation)
            from models import FeedbackEntry, AnalysisResult
            feedback_count = db.query(FeedbackEntry).count()
            analysis_count = db.query(AnalysisResult).count()
            
            return {
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat(),
                "database_url": DATABASE_URL.split("://")[0] + "://***",  # Hide credentials
                "connection": "ok",
                "tables": {
                    "feedback_entries": feedback_count,
                    "analysis_results": analysis_count
                },
                "test_query": result == 1
            }
            
    except Exception as e:
        from datetime import datetime
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "database_url": DATABASE_URL.split("://")[0] + "://***",
            "connection": "failed",
            "error": str(e),
            "test_query": False
        }


def reset_database():
    """
    Drop all tables and recreate them.
    WARNING: This will delete all data!
    
    Returns:
        bool: True if reset was successful, False otherwise
    """
    try:
        logger.warning("Resetting database - all data will be lost!")
        
        # Import models to ensure they are registered
        from models import FeedbackEntry, AnalysisResult
        
        # Drop all tables
        Base.metadata.drop_all(bind=engine)
        logger.info("All tables dropped")
        
        # Recreate all tables
        Base.metadata.create_all(bind=engine)
        logger.info("All tables recreated")
        
        return True
        
    except Exception as e:
        logger.error(f"Database reset failed: {e}")
        return False


def get_database_info():
    """
    Get information about the database configuration and status.
    
    Returns:
        dict: Database information
    """
    try:
        health = get_db_health()
        
        return {
            "database_type": "sqlite" if "sqlite" in DATABASE_URL else "other",
            "database_url": DATABASE_URL.split("://")[0] + "://***",
            "engine_info": {
                "pool_size": engine.pool.size() if hasattr(engine.pool, 'size') else "N/A",
                "checked_out": engine.pool.checkedout() if hasattr(engine.pool, 'checkedout') else "N/A",
                "overflow": engine.pool.overflow() if hasattr(engine.pool, 'overflow') else "N/A",
            },
            "health": health
        }
        
    except Exception as e:
        logger.error(f"Failed to get database info: {e}")
        return {
            "database_type": "unknown",
            "error": str(e)
        }