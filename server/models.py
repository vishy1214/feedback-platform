"""
Base model class and common database utilities for the AI Feedback Platform.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, DateTime, String, Text, JSON, Enum, Float, ForeignKey
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import validates, relationship
import enum
from database import Base


class FeedbackStatus(enum.Enum):
    """
    Enumeration for feedback processing status.
    """
    PENDING = "pending"
    ANALYZED = "analyzed"
    FAILED = "failed"


class BaseModel(Base):
    """
    Abstract base model class with common fields and utilities.
    All database models should inherit from this class.
    """
    __abstract__ = True

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    @declared_attr
    def __tablename__(cls):
        """
        Automatically generate table name from class name.
        Converts CamelCase to snake_case and pluralizes.
        """
        import re
        # Convert CamelCase to snake_case
        name = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', cls.__name__)
        name = re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()
        
        # Simple pluralization (add 's' or 'es')
        if name.endswith(('s', 'sh', 'ch', 'x', 'z')):
            return name + 'es'
        elif name.endswith('y') and len(name) > 1 and name[-2] not in 'aeiou':
            return name[:-1] + 'ies'
        else:
            return name + 's'

    def to_dict(self):
        """
        Convert model instance to dictionary.
        Useful for JSON serialization.
        """
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            # Handle datetime serialization
            if isinstance(value, datetime):
                value = value.isoformat()
            result[column.name] = value
        return result

    def update_from_dict(self, data: dict):
        """
        Update model instance from dictionary.
        Only updates fields that exist in the model.
        """
        for key, value in data.items():
            if hasattr(self, key) and key not in ['id', 'created_at']:
                setattr(self, key, value)
        # Update the updated_at timestamp
        self.updated_at = datetime.utcnow()

    def __repr__(self):
        """
        String representation of the model instance.
        """
        return f"<{self.__class__.__name__}(id={self.id})>"


class FeedbackEntry(BaseModel):
    """
    Model for storing user feedback entries.
    
    Attributes:
        content (str): The feedback content (1-5000 characters)
        submitted_at (datetime): When the feedback was submitted
        user_metadata (dict): Optional metadata like IP, user agent, etc.
        status (FeedbackStatus): Processing status of the feedback
        analysis_result (AnalysisResult): Related analysis result (one-to-one)
    """
    __tablename__ = "feedback_entries"
    
    content = Column(Text, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    user_metadata = Column(JSON, nullable=True)
    status = Column(Enum(FeedbackStatus), default=FeedbackStatus.PENDING, nullable=False, index=True)
    
    # One-to-one relationship with AnalysisResult
    analysis_result = relationship("AnalysisResult", back_populates="feedback_entry", uselist=False, cascade="all, delete-orphan")
    
    @validates('content')
    def validate_content(self, key, content):
        """
        Validate feedback content length and format.
        
        Args:
            key: The field name being validated
            content: The content value to validate
            
        Returns:
            str: The validated content
            
        Raises:
            ValueError: If content is invalid
        """
        if not content or not content.strip():
            raise ValueError("Feedback content cannot be empty")
        
        content = content.strip()
        
        if len(content) < 1:
            raise ValueError("Feedback content must be at least 1 character long")
        
        if len(content) > 5000:
            raise ValueError(f"Feedback content cannot exceed 5000 characters (current: {len(content)})")
        
        return content
    
    @validates('user_metadata')
    def validate_user_metadata(self, key, metadata):
        """
        Validate user metadata format.
        
        Args:
            key: The field name being validated
            metadata: The metadata value to validate
            
        Returns:
            dict: The validated metadata
            
        Raises:
            ValueError: If metadata is invalid
        """
        if metadata is None:
            return None
        
        if not isinstance(metadata, dict):
            raise ValueError("User metadata must be a dictionary")
        
        # Validate metadata keys and values
        allowed_keys = {'source', 'category', 'ip_address', 'user_agent', 'session_id'}
        for key_name in metadata.keys():
            if key_name not in allowed_keys:
                raise ValueError(f"Invalid metadata key: {key_name}")
        
        # Validate string values don't exceed reasonable limits
        for key_name, value in metadata.items():
            if isinstance(value, str) and len(value) > 500:
                raise ValueError(f"Metadata value for '{key_name}' cannot exceed 500 characters")
        
        return metadata
    
    def __repr__(self):
        """
        String representation of the feedback entry.
        """
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"<FeedbackEntry(id={self.id}, status={self.status.value}, content='{content_preview}')>"


class AnalysisResult(BaseModel):
    """
    Model for storing AI analysis results linked to feedback entries.
    
    Attributes:
        feedback_id (int): Foreign key to the associated feedback entry
        sentiment_score (float): Sentiment score from -1.0 (negative) to 1.0 (positive)
        sentiment_confidence (float): Confidence level from 0.0 to 1.0
        topics (list): Extracted topics as JSON array
        recommendations (list): Generated recommendations as JSON array
        analyzed_at (datetime): When the analysis was completed
        analysis_version (str): Version of the analysis pipeline used
        error_message (str): Error message if analysis failed
        feedback_entry (FeedbackEntry): Related feedback entry (one-to-one)
    """
    __tablename__ = "analysis_results"
    
    feedback_id = Column(Integer, ForeignKey('feedback_entries.id'), nullable=False, unique=True, index=True)
    sentiment_score = Column(Float, nullable=True)  # -1.0 to 1.0, nullable for failed analysis
    sentiment_confidence = Column(Float, nullable=True)  # 0.0 to 1.0, nullable for failed analysis
    topics = Column(JSON, nullable=True)  # Array of extracted topics
    recommendations = Column(JSON, nullable=True)  # Array of actionable insights
    analyzed_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    analysis_version = Column(String(50), nullable=True)  # Pipeline version tracking
    error_message = Column(Text, nullable=True)  # Error details if analysis failed
    
    # One-to-one relationship with FeedbackEntry
    feedback_entry = relationship("FeedbackEntry", back_populates="analysis_result")
    
    @validates('sentiment_score')
    def validate_sentiment_score(self, key, score):
        """
        Validate sentiment score is within valid range.
        
        Args:
            key: The field name being validated
            score: The sentiment score to validate
            
        Returns:
            float: The validated sentiment score
            
        Raises:
            ValueError: If score is outside valid range
        """
        if score is None:
            return None
        
        if not isinstance(score, (int, float)):
            raise ValueError("Sentiment score must be a number")
        
        if score < -1.0 or score > 1.0:
            raise ValueError(f"Sentiment score must be between -1.0 and 1.0 (current: {score})")
        
        return float(score)
    
    @validates('sentiment_confidence')
    def validate_sentiment_confidence(self, key, confidence):
        """
        Validate sentiment confidence is within valid range.
        
        Args:
            key: The field name being validated
            confidence: The confidence value to validate
            
        Returns:
            float: The validated confidence value
            
        Raises:
            ValueError: If confidence is outside valid range
        """
        if confidence is None:
            return None
        
        if not isinstance(confidence, (int, float)):
            raise ValueError("Sentiment confidence must be a number")
        
        if confidence < 0.0 or confidence > 1.0:
            raise ValueError(f"Sentiment confidence must be between 0.0 and 1.0 (current: {confidence})")
        
        return float(confidence)
    
    @validates('topics')
    def validate_topics(self, key, topics):
        """
        Validate topics format and content.
        
        Args:
            key: The field name being validated
            topics: The topics list to validate
            
        Returns:
            list: The validated topics list
            
        Raises:
            ValueError: If topics format is invalid
        """
        if topics is None:
            return None
        
        if not isinstance(topics, list):
            raise ValueError("Topics must be a list")
        
        # Validate each topic is a string and not too long
        for i, topic in enumerate(topics):
            if not isinstance(topic, str):
                raise ValueError(f"Topic at index {i} must be a string")
            
            if len(topic.strip()) == 0:
                raise ValueError(f"Topic at index {i} cannot be empty")
            
            if len(topic) > 100:
                raise ValueError(f"Topic at index {i} cannot exceed 100 characters")
        
        # Remove duplicates and empty topics, preserve order
        seen = set()
        validated_topics = []
        for topic in topics:
            topic = topic.strip()
            if topic and topic.lower() not in seen:
                seen.add(topic.lower())
                validated_topics.append(topic)
        
        return validated_topics
    
    @validates('recommendations')
    def validate_recommendations(self, key, recommendations):
        """
        Validate recommendations format and content.
        
        Args:
            key: The field name being validated
            recommendations: The recommendations list to validate
            
        Returns:
            list: The validated recommendations list
            
        Raises:
            ValueError: If recommendations format is invalid
        """
        if recommendations is None:
            return None
        
        if not isinstance(recommendations, list):
            raise ValueError("Recommendations must be a list")
        
        # Validate each recommendation is a string and not too long
        for i, recommendation in enumerate(recommendations):
            if not isinstance(recommendation, str):
                raise ValueError(f"Recommendation at index {i} must be a string")
            
            if len(recommendation.strip()) == 0:
                raise ValueError(f"Recommendation at index {i} cannot be empty")
            
            if len(recommendation) > 500:
                raise ValueError(f"Recommendation at index {i} cannot exceed 500 characters")
        
        # Remove duplicates and empty recommendations, preserve order
        seen = set()
        validated_recommendations = []
        for recommendation in recommendations:
            recommendation = recommendation.strip()
            if recommendation and recommendation.lower() not in seen:
                seen.add(recommendation.lower())
                validated_recommendations.append(recommendation)
        
        return validated_recommendations
    
    @validates('analysis_version')
    def validate_analysis_version(self, key, version):
        """
        Validate analysis version format.
        
        Args:
            key: The field name being validated
            version: The version string to validate
            
        Returns:
            str: The validated version string
            
        Raises:
            ValueError: If version format is invalid
        """
        if version is None:
            return None
        
        if not isinstance(version, str):
            raise ValueError("Analysis version must be a string")
        
        version = version.strip()
        if len(version) == 0:
            raise ValueError("Analysis version cannot be empty")
        
        if len(version) > 50:
            raise ValueError("Analysis version cannot exceed 50 characters")
        
        return version
    
    def __repr__(self):
        """
        String representation of the analysis result.
        """
        status = "success" if self.sentiment_score is not None else "failed"
        return f"<AnalysisResult(id={self.id}, feedback_id={self.feedback_id}, status={status})>"