"""
Unit tests for database models.
"""
import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
import sys
import os

# Add server directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from database import Base
from models import BaseModel, FeedbackEntry, FeedbackStatus, AnalysisResult


@pytest.fixture
def db_session():
    """
    Create an in-memory SQLite database for testing.
    """
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    yield session
    
    session.close()


class TestBaseModel:
    """Test cases for the BaseModel class."""
    
    def test_base_model_fields(self, db_session):
        """Test that BaseModel has required common fields."""
        # Create a simple model for testing
        class TestModel(BaseModel):
            __tablename__ = "test_models"
        
        # Create the table
        TestModel.__table__.create(db_session.bind, checkfirst=True)
        
        # Create an instance
        instance = TestModel()
        db_session.add(instance)
        db_session.commit()
        
        # Check that common fields are present
        assert instance.id is not None
        assert isinstance(instance.created_at, datetime)
        assert isinstance(instance.updated_at, datetime)
        assert instance.created_at == instance.updated_at
    
    def test_to_dict_method(self, db_session):
        """Test the to_dict method converts model to dictionary."""
        class TestModel(BaseModel):
            __tablename__ = "test_models_dict"
        
        TestModel.__table__.create(db_session.bind, checkfirst=True)
        
        instance = TestModel()
        db_session.add(instance)
        db_session.commit()
        
        result = instance.to_dict()
        
        assert isinstance(result, dict)
        assert 'id' in result
        assert 'created_at' in result
        assert 'updated_at' in result
        assert isinstance(result['created_at'], str)  # Should be ISO format
        assert isinstance(result['updated_at'], str)


class TestFeedbackEntry:
    """Test cases for the FeedbackEntry model."""
    
    def test_create_valid_feedback_entry(self, db_session):
        """Test creating a valid feedback entry."""
        feedback = FeedbackEntry(
            content="This is a test feedback message",
            user_metadata={"source": "web", "category": "feature_request"}
        )
        
        db_session.add(feedback)
        db_session.commit()
        
        assert feedback.id is not None
        assert feedback.content == "This is a test feedback message"
        assert feedback.status == FeedbackStatus.PENDING
        assert isinstance(feedback.submitted_at, datetime)
        assert feedback.user_metadata == {"source": "web", "category": "feature_request"}
    
    def test_feedback_entry_without_metadata(self, db_session):
        """Test creating feedback entry without metadata."""
        feedback = FeedbackEntry(content="Simple feedback without metadata")
        
        db_session.add(feedback)
        db_session.commit()
        
        assert feedback.id is not None
        assert feedback.content == "Simple feedback without metadata"
        assert feedback.user_metadata is None
        assert feedback.status == FeedbackStatus.PENDING
    
    def test_content_validation_empty_content(self, db_session):
        """Test that empty content raises validation error."""
        with pytest.raises(ValueError, match="Feedback content cannot be empty"):
            FeedbackEntry(content="")
        
        with pytest.raises(ValueError, match="Feedback content cannot be empty"):
            FeedbackEntry(content="   ")  # Only whitespace
        
        with pytest.raises(ValueError, match="Feedback content cannot be empty"):
            FeedbackEntry(content=None)
    
    def test_content_validation_too_long(self, db_session):
        """Test that content exceeding 5000 characters raises validation error."""
        long_content = "x" * 5001
        
        with pytest.raises(ValueError, match="Feedback content cannot exceed 5000 characters"):
            FeedbackEntry(content=long_content)
    
    def test_content_validation_max_length(self, db_session):
        """Test that content at exactly 5000 characters is valid."""
        max_content = "x" * 5000
        
        feedback = FeedbackEntry(content=max_content)
        db_session.add(feedback)
        db_session.commit()
        
        assert len(feedback.content) == 5000
        assert feedback.id is not None
    
    def test_content_validation_strips_whitespace(self, db_session):
        """Test that content whitespace is stripped during validation."""
        feedback = FeedbackEntry(content="  Test content with whitespace  ")
        
        assert feedback.content == "Test content with whitespace"
    
    def test_user_metadata_validation_invalid_type(self, db_session):
        """Test that non-dict metadata raises validation error."""
        with pytest.raises(ValueError, match="User metadata must be a dictionary"):
            FeedbackEntry(content="Test", user_metadata="invalid")
        
        with pytest.raises(ValueError, match="User metadata must be a dictionary"):
            FeedbackEntry(content="Test", user_metadata=123)
    
    def test_user_metadata_validation_invalid_keys(self, db_session):
        """Test that invalid metadata keys raise validation error."""
        with pytest.raises(ValueError, match="Invalid metadata key: invalid_key"):
            FeedbackEntry(
                content="Test",
                user_metadata={"invalid_key": "value"}
            )
    
    def test_user_metadata_validation_valid_keys(self, db_session):
        """Test that all valid metadata keys are accepted."""
        valid_metadata = {
            "source": "web",
            "category": "bug_report",
            "ip_address": "192.168.1.1",
            "user_agent": "Mozilla/5.0",
            "session_id": "abc123"
        }
        
        feedback = FeedbackEntry(content="Test", user_metadata=valid_metadata)
        db_session.add(feedback)
        db_session.commit()
        
        assert feedback.user_metadata == valid_metadata
    
    def test_user_metadata_validation_value_too_long(self, db_session):
        """Test that metadata values exceeding 500 characters raise validation error."""
        long_value = "x" * 501
        
        with pytest.raises(ValueError, match="Metadata value for 'source' cannot exceed 500 characters"):
            FeedbackEntry(
                content="Test",
                user_metadata={"source": long_value}
            )
    
    def test_status_enum_values(self, db_session):
        """Test that status can be set to all valid enum values."""
        feedback = FeedbackEntry(content="Test feedback")
        
        # Test default status
        assert feedback.status == FeedbackStatus.PENDING
        
        # Test setting different status values
        feedback.status = FeedbackStatus.ANALYZED
        db_session.add(feedback)
        db_session.commit()
        assert feedback.status == FeedbackStatus.ANALYZED
        
        feedback.status = FeedbackStatus.FAILED
        db_session.commit()
        assert feedback.status == FeedbackStatus.FAILED
    
    def test_feedback_entry_repr(self, db_session):
        """Test the string representation of FeedbackEntry."""
        feedback = FeedbackEntry(content="This is a test feedback message")
        db_session.add(feedback)
        db_session.commit()
        
        repr_str = repr(feedback)
        
        assert "FeedbackEntry" in repr_str
        assert str(feedback.id) in repr_str
        assert feedback.status.value in repr_str
        assert "This is a test feedback message" in repr_str
    
    def test_feedback_entry_repr_long_content(self, db_session):
        """Test repr with content longer than 50 characters."""
        long_content = "This is a very long feedback message that exceeds fifty characters"
        feedback = FeedbackEntry(content=long_content)
        db_session.add(feedback)
        db_session.commit()
        
        repr_str = repr(feedback)
        
        # Should truncate content and add ellipsis
        assert "..." in repr_str
        assert len(repr_str) < len(long_content) + 100  # Reasonable upper bound
    
    def test_database_constraints(self, db_session):
        """Test database-level constraints."""
        # Test that content cannot be null
        with pytest.raises(IntegrityError):
            feedback = FeedbackEntry.__new__(FeedbackEntry)
            BaseModel.__init__(feedback)
            # Skip validation by setting directly
            feedback.content = None
            feedback.status = FeedbackStatus.PENDING
            feedback.submitted_at = datetime.utcnow()
            db_session.add(feedback)
            db_session.commit()
    
    def test_indexes_exist(self, db_session):
        """Test that required indexes are created."""
        # Get table info
        table = FeedbackEntry.__table__
        
        # Check that submitted_at and status columns have indexes
        indexed_columns = []
        for index in table.indexes:
            indexed_columns.extend([col.name for col in index.columns])
        
        assert 'submitted_at' in indexed_columns
        assert 'status' in indexed_columns
    
    def test_tablename_generation(self):
        """Test that table name is correctly generated."""
        assert FeedbackEntry.__tablename__ == "feedback_entries"


class TestFeedbackStatus:
    """Test cases for the FeedbackStatus enum."""
    
    def test_enum_values(self):
        """Test that enum has correct values."""
        assert FeedbackStatus.PENDING.value == "pending"
        assert FeedbackStatus.ANALYZED.value == "analyzed"
        assert FeedbackStatus.FAILED.value == "failed"
    
    def test_enum_comparison(self):
        """Test enum value comparisons."""
        status1 = FeedbackStatus.PENDING
        status2 = FeedbackStatus.PENDING
        status3 = FeedbackStatus.ANALYZED
        
        assert status1 == status2
        assert status1 != status3


class TestAnalysisResult:
    """Test cases for the AnalysisResult model."""
    
    def test_create_valid_analysis_result(self, db_session):
        """Test creating a valid analysis result."""
        # First create a feedback entry
        feedback = FeedbackEntry(content="Test feedback for analysis")
        db_session.add(feedback)
        db_session.commit()
        
        # Create analysis result
        analysis = AnalysisResult(
            feedback_id=feedback.id,
            sentiment_score=0.7,
            sentiment_confidence=0.85,
            topics=["feature request", "usability"],
            recommendations=["Improve navigation", "Add tutorial"],
            analysis_version="v1.0.0"
        )
        
        db_session.add(analysis)
        db_session.commit()
        
        assert analysis.id is not None
        assert analysis.feedback_id == feedback.id
        assert analysis.sentiment_score == 0.7
        assert analysis.sentiment_confidence == 0.85
        assert analysis.topics == ["feature request", "usability"]
        assert analysis.recommendations == ["Improve navigation", "Add tutorial"]
        assert analysis.analysis_version == "v1.0.0"
        assert isinstance(analysis.analyzed_at, datetime)
        assert analysis.error_message is None
    
    def test_analysis_result_with_minimal_data(self, db_session):
        """Test creating analysis result with only required fields."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        analysis = AnalysisResult(feedback_id=feedback.id)
        db_session.add(analysis)
        db_session.commit()
        
        assert analysis.id is not None
        assert analysis.feedback_id == feedback.id
        assert analysis.sentiment_score is None
        assert analysis.sentiment_confidence is None
        assert analysis.topics is None
        assert analysis.recommendations is None
        assert analysis.analysis_version is None
        assert analysis.error_message is None
    
    def test_analysis_result_with_error(self, db_session):
        """Test creating analysis result with error information."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        analysis = AnalysisResult(
            feedback_id=feedback.id,
            error_message="Analysis pipeline failed due to network timeout"
        )
        db_session.add(analysis)
        db_session.commit()
        
        assert analysis.error_message == "Analysis pipeline failed due to network timeout"
        assert analysis.sentiment_score is None
        assert analysis.sentiment_confidence is None
    
    def test_sentiment_score_validation_valid_range(self, db_session):
        """Test that sentiment scores within valid range are accepted."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Test boundary values
        test_scores = [-1.0, -0.5, 0.0, 0.5, 1.0]
        
        for i, score in enumerate(test_scores):
            analysis = AnalysisResult(
                feedback_id=feedback.id,
                sentiment_score=score
            )
            # Create new feedback for each test to avoid unique constraint
            if i > 0:
                new_feedback = FeedbackEntry(content=f"Test feedback {i}")
                db_session.add(new_feedback)
                db_session.commit()
                analysis.feedback_id = new_feedback.id
            
            db_session.add(analysis)
            db_session.commit()
            assert analysis.sentiment_score == score
    
    def test_sentiment_score_validation_invalid_range(self, db_session):
        """Test that sentiment scores outside valid range raise validation error."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Test values outside valid range
        invalid_scores = [-1.1, -2.0, 1.1, 2.0, 5.0]
        
        for score in invalid_scores:
            with pytest.raises(ValueError, match="Sentiment score must be between -1.0 and 1.0"):
                AnalysisResult(
                    feedback_id=feedback.id,
                    sentiment_score=score
                )
    
    def test_sentiment_score_validation_invalid_type(self, db_session):
        """Test that non-numeric sentiment scores raise validation error."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        with pytest.raises(ValueError, match="Sentiment score must be a number"):
            AnalysisResult(
                feedback_id=feedback.id,
                sentiment_score="invalid"
            )
    
    def test_sentiment_confidence_validation_valid_range(self, db_session):
        """Test that confidence values within valid range are accepted."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Test boundary values
        test_confidences = [0.0, 0.25, 0.5, 0.75, 1.0]
        
        for i, confidence in enumerate(test_confidences):
            analysis = AnalysisResult(
                feedback_id=feedback.id,
                sentiment_confidence=confidence
            )
            # Create new feedback for each test to avoid unique constraint
            if i > 0:
                new_feedback = FeedbackEntry(content=f"Test feedback {i}")
                db_session.add(new_feedback)
                db_session.commit()
                analysis.feedback_id = new_feedback.id
            
            db_session.add(analysis)
            db_session.commit()
            assert analysis.sentiment_confidence == confidence
    
    def test_sentiment_confidence_validation_invalid_range(self, db_session):
        """Test that confidence values outside valid range raise validation error."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        invalid_confidences = [-0.1, -1.0, 1.1, 2.0]
        
        for confidence in invalid_confidences:
            with pytest.raises(ValueError, match="Sentiment confidence must be between 0.0 and 1.0"):
                AnalysisResult(
                    feedback_id=feedback.id,
                    sentiment_confidence=confidence
                )
    
    def test_topics_validation_valid_format(self, db_session):
        """Test that valid topics lists are accepted."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        valid_topics = [
            ["feature request"],
            ["bug", "ui", "performance"],
            ["Feature Request", "Bug Report"],  # Case handling
            []  # Empty list is valid
        ]
        
        for i, topics in enumerate(valid_topics):
            analysis = AnalysisResult(
                feedback_id=feedback.id,
                topics=topics
            )
            # Create new feedback for each test
            if i > 0:
                new_feedback = FeedbackEntry(content=f"Test feedback {i}")
                db_session.add(new_feedback)
                db_session.commit()
                analysis.feedback_id = new_feedback.id
            
            db_session.add(analysis)
            db_session.commit()
            assert isinstance(analysis.topics, list)
    
    def test_topics_validation_removes_duplicates(self, db_session):
        """Test that duplicate topics are removed."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        analysis = AnalysisResult(
            feedback_id=feedback.id,
            topics=["bug", "Bug", "BUG", "feature", "bug"]  # Duplicates with different cases
        )
        
        # The validation should remove case-insensitive duplicates
        expected_topics = ["bug", "feature"]  # First occurrence preserved
        assert len(analysis.topics) == 2
        assert "bug" in analysis.topics
        assert "feature" in analysis.topics
    
    def test_topics_validation_invalid_format(self, db_session):
        """Test that invalid topics format raises validation error."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Test non-list topics
        with pytest.raises(ValueError, match="Topics must be a list"):
            AnalysisResult(
                feedback_id=feedback.id,
                topics="not a list"
            )
        
        # Test non-string topic items
        with pytest.raises(ValueError, match="Topic at index 0 must be a string"):
            AnalysisResult(
                feedback_id=feedback.id,
                topics=[123, "valid topic"]
            )
        
        # Test empty topic strings
        with pytest.raises(ValueError, match="Topic at index 1 cannot be empty"):
            AnalysisResult(
                feedback_id=feedback.id,
                topics=["valid", ""]
            )
        
        # Test topic too long
        with pytest.raises(ValueError, match="Topic at index 0 cannot exceed 100 characters"):
            AnalysisResult(
                feedback_id=feedback.id,
                topics=["x" * 101]
            )
    
    def test_recommendations_validation_valid_format(self, db_session):
        """Test that valid recommendations lists are accepted."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        valid_recommendations = [
            ["Improve the user interface"],
            ["Fix the bug", "Add more tests", "Update documentation"],
            []  # Empty list is valid
        ]
        
        for i, recommendations in enumerate(valid_recommendations):
            analysis = AnalysisResult(
                feedback_id=feedback.id,
                recommendations=recommendations
            )
            # Create new feedback for each test
            if i > 0:
                new_feedback = FeedbackEntry(content=f"Test feedback {i}")
                db_session.add(new_feedback)
                db_session.commit()
                analysis.feedback_id = new_feedback.id
            
            db_session.add(analysis)
            db_session.commit()
            assert isinstance(analysis.recommendations, list)
    
    def test_recommendations_validation_removes_duplicates(self, db_session):
        """Test that duplicate recommendations are removed."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        analysis = AnalysisResult(
            feedback_id=feedback.id,
            recommendations=["Fix bug", "fix bug", "Add feature", "Fix bug"]
        )
        
        # Should remove case-insensitive duplicates
        assert len(analysis.recommendations) == 2
        assert "Fix bug" in analysis.recommendations
        assert "Add feature" in analysis.recommendations
    
    def test_recommendations_validation_invalid_format(self, db_session):
        """Test that invalid recommendations format raises validation error."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Test non-list recommendations
        with pytest.raises(ValueError, match="Recommendations must be a list"):
            AnalysisResult(
                feedback_id=feedback.id,
                recommendations="not a list"
            )
        
        # Test non-string recommendation items
        with pytest.raises(ValueError, match="Recommendation at index 0 must be a string"):
            AnalysisResult(
                feedback_id=feedback.id,
                recommendations=[123]
            )
        
        # Test empty recommendation strings
        with pytest.raises(ValueError, match="Recommendation at index 0 cannot be empty"):
            AnalysisResult(
                feedback_id=feedback.id,
                recommendations=[""]
            )
        
        # Test recommendation too long
        with pytest.raises(ValueError, match="Recommendation at index 0 cannot exceed 500 characters"):
            AnalysisResult(
                feedback_id=feedback.id,
                recommendations=["x" * 501]
            )
    
    def test_analysis_version_validation(self, db_session):
        """Test analysis version validation."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Valid versions
        valid_versions = ["v1.0.0", "1.2.3", "pipeline-v2", "beta-1"]
        
        for i, version in enumerate(valid_versions):
            analysis = AnalysisResult(
                feedback_id=feedback.id,
                analysis_version=version
            )
            if i > 0:
                new_feedback = FeedbackEntry(content=f"Test feedback {i}")
                db_session.add(new_feedback)
                db_session.commit()
                analysis.feedback_id = new_feedback.id
            
            db_session.add(analysis)
            db_session.commit()
            assert analysis.analysis_version == version
        
        # Invalid versions
        with pytest.raises(ValueError, match="Analysis version must be a string"):
            AnalysisResult(
                feedback_id=feedback.id,
                analysis_version=123
            )
        
        with pytest.raises(ValueError, match="Analysis version cannot be empty"):
            AnalysisResult(
                feedback_id=feedback.id,
                analysis_version=""
            )
        
        with pytest.raises(ValueError, match="Analysis version cannot exceed 50 characters"):
            AnalysisResult(
                feedback_id=feedback.id,
                analysis_version="x" * 51
            )
    
    def test_foreign_key_relationship(self, db_session):
        """Test foreign key relationship with FeedbackEntry."""
        feedback = FeedbackEntry(content="Test feedback for relationship")
        db_session.add(feedback)
        db_session.commit()
        
        analysis = AnalysisResult(
            feedback_id=feedback.id,
            sentiment_score=0.5
        )
        db_session.add(analysis)
        db_session.commit()
        
        # Test relationship access
        assert analysis.feedback_entry.id == feedback.id
        assert analysis.feedback_entry.content == "Test feedback for relationship"
        assert feedback.analysis_result.id == analysis.id
    
    def test_unique_constraint_on_feedback_id(self, db_session):
        """Test that only one analysis result can exist per feedback entry."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # First analysis result should work
        analysis1 = AnalysisResult(feedback_id=feedback.id, sentiment_score=0.5)
        db_session.add(analysis1)
        db_session.commit()
        
        # Second analysis result for same feedback should fail
        analysis2 = AnalysisResult(feedback_id=feedback.id, sentiment_score=0.7)
        db_session.add(analysis2)
        
        with pytest.raises(IntegrityError):
            db_session.commit()
    
    def test_cascade_delete(self, db_session):
        """Test that deleting feedback entry cascades to analysis result."""
        feedback = FeedbackEntry(content="Test feedback for cascade")
        db_session.add(feedback)
        db_session.commit()
        
        analysis = AnalysisResult(feedback_id=feedback.id, sentiment_score=0.8)
        db_session.add(analysis)
        db_session.commit()
        
        feedback_id = feedback.id
        analysis_id = analysis.id
        
        # Delete feedback entry
        db_session.delete(feedback)
        db_session.commit()
        
        # Analysis result should be automatically deleted
        deleted_analysis = db_session.query(AnalysisResult).filter_by(id=analysis_id).first()
        assert deleted_analysis is None
    
    def test_analysis_result_repr(self, db_session):
        """Test the string representation of AnalysisResult."""
        feedback = FeedbackEntry(content="Test feedback")
        db_session.add(feedback)
        db_session.commit()
        
        # Test successful analysis
        analysis_success = AnalysisResult(
            feedback_id=feedback.id,
            sentiment_score=0.7
        )
        db_session.add(analysis_success)
        db_session.commit()
        
        repr_str = repr(analysis_success)
        assert "AnalysisResult" in repr_str
        assert str(analysis_success.id) in repr_str
        assert str(feedback.id) in repr_str
        assert "success" in repr_str
        
        # Test failed analysis
        feedback2 = FeedbackEntry(content="Test feedback 2")
        db_session.add(feedback2)
        db_session.commit()
        
        analysis_failed = AnalysisResult(
            feedback_id=feedback2.id,
            error_message="Analysis failed"
        )
        db_session.add(analysis_failed)
        db_session.commit()
        
        repr_str_failed = repr(analysis_failed)
        assert "failed" in repr_str_failed
    
    def test_tablename_generation(self):
        """Test that table name is correctly generated."""
        assert AnalysisResult.__tablename__ == "analysis_results"
    
    def test_indexes_exist(self, db_session):
        """Test that required indexes are created."""
        table = AnalysisResult.__table__
        
        # Check that feedback_id and analyzed_at columns have indexes
        indexed_columns = []
        for index in table.indexes:
            indexed_columns.extend([col.name for col in index.columns])
        
        assert 'feedback_id' in indexed_columns
        assert 'analyzed_at' in indexed_columns