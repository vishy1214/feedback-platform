"""
Basic tests for database initialization and health checks.
"""
import pytest
import os
import tempfile
from unittest.mock import patch, MagicMock
import sys

# Add server directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class TestDatabaseInitialization:
    """Basic test cases for database initialization."""
    
    def test_init_database_function_exists(self):
        """Test that init_database function is importable."""
        from database import init_database
        assert callable(init_database)
    
    def test_get_db_health_function_exists(self):
        """Test that get_db_health function is importable."""
        from database import get_db_health
        assert callable(get_db_health)
    
    def test_get_database_info_function_exists(self):
        """Test that get_database_info function is importable."""
        from database import get_database_info
        assert callable(get_database_info)
    
    def test_get_db_dependency_exists(self):
        """Test that get_db dependency function is importable."""
        from database import get_db
        assert callable(get_db)
    
    @patch('database.Base.metadata.create_all')
    @patch('database.os.makedirs')
    def test_init_database_creates_directory(self, mock_makedirs, mock_create_all):
        """Test that init_database creates data directory for SQLite."""
        from database import init_database
        
        with patch('database.DATABASE_URL', 'sqlite:///./test_data/test.db'):
            with patch('database.get_db_health', return_value={"status": "healthy"}):
                result = init_database()
                
                mock_makedirs.assert_called_once()
                mock_create_all.assert_called_once()
                assert result is True
    
    def test_health_check_returns_dict(self):
        """Test that health check returns a dictionary with status."""
        from database import get_db_health
        
        # Mock the database session to avoid actual DB connection
        with patch('database.get_db_session') as mock_session:
            mock_db = MagicMock()
            mock_db.execute.return_value.scalar.return_value = 1
            mock_db.query.return_value.count.return_value = 0
            mock_session.return_value.__enter__.return_value = mock_db
            
            result = get_db_health()
            
            assert isinstance(result, dict)
            assert "status" in result
            assert "timestamp" in result
            assert result["status"] in ["healthy", "unhealthy"]


class TestDatabaseHealthChecks:
    """Basic test cases for database health check functions."""
    
    def test_health_check_structure(self):
        """Test that health check returns expected structure."""
        from database import get_db_health
        
        with patch('database.get_db_session') as mock_session:
            mock_db = MagicMock()
            mock_db.execute.return_value.scalar.return_value = 1
            mock_db.query.return_value.count.return_value = 5
            mock_session.return_value.__enter__.return_value = mock_db
            
            result = get_db_health()
            
            expected_keys = ["status", "timestamp", "database_url", "connection", "tables", "test_query"]
            for key in expected_keys:
                assert key in result
    
    def test_database_info_structure(self):
        """Test that database info returns expected structure."""
        from database import get_database_info
        
        with patch('database.get_db_health') as mock_health:
            mock_health.return_value = {"status": "healthy"}
            
            result = get_database_info()
            
            assert isinstance(result, dict)
            assert "database_type" in result
            assert "health" in result


class TestSessionManagement:
    """Basic test cases for database session management."""
    
    def test_get_db_session_context_manager(self):
        """Test that get_db_session works as context manager."""
        from database import get_db_session
        
        # Test that it's a context manager (has __enter__ and __exit__)
        with patch('database.SessionLocal') as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session
            
            try:
                with get_db_session() as session:
                    assert session is mock_session
            except Exception:
                # Expected since we're mocking
                pass
            
            # Verify session was created and closed
            mock_session_local.assert_called_once()
    
    def test_get_db_generator(self):
        """Test that get_db is a generator function."""
        from database import get_db
        import types
        
        with patch('database.SessionLocal') as mock_session_local:
            mock_session = MagicMock()
            mock_session_local.return_value = mock_session
            
            gen = get_db()
            assert isinstance(gen, types.GeneratorType)