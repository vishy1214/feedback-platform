# Design Document

## Overview

This design establishes the foundational data layer and API contract for the AI feedback platform. The solution implements a SQLite-based persistence layer with SQLAlchemy ORM, structured data models for feedback and analysis results, and RESTful API endpoints following FastAPI conventions. The design prioritizes simplicity, data integrity, and seamless integration with the existing feedback pipeline.

## Architecture

### System Components

```mermaid
graph TB
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[SQLAlchemy ORM]
    C --> D[SQLite Database]
    B --> E[Feedback Pipeline]
    E --> C
    
    subgraph "Database Schema"
        F[feedback_entries]
        G[analysis_results]
        F --> G
    end
```

### Data Flow

1. **Feedback Submission**: Frontend POST → API validation → Database storage → Analysis trigger
2. **Analysis Processing**: Pipeline processes feedback → Stores results → Links to original feedback
3. **Data Retrieval**: Frontend GET → API queries → Database fetch → Response formatting

## Components and Interfaces

### Database Models

#### FeedbackEntry Model
```python
class FeedbackEntry(Base):
    id: int (Primary Key, Auto-increment)
    content: str (Required, max 5000 chars)
    submitted_at: datetime (Auto-generated)
    user_metadata: JSON (Optional - IP, user agent, etc.)
    status: str (pending, analyzed, failed)
```

#### AnalysisResult Model
```python
class AnalysisResult(Base):
    id: int (Primary Key, Auto-increment)
    feedback_id: int (Foreign Key to FeedbackEntry)
    sentiment_score: float (-1.0 to 1.0)
    sentiment_confidence: float (0.0 to 1.0)
    topics: JSON (Array of extracted topics)
    recommendations: JSON (Array of actionable insights)
    analyzed_at: datetime (Auto-generated)
    analysis_version: str (Pipeline version tracking)
```

### API Endpoints

#### Feedback Management
- `POST /api/feedback` - Submit new feedback
- `GET /api/feedback` - List feedback entries (paginated)
- `GET /api/feedback/{id}` - Get specific feedback with analysis

#### Analytics & Insights
- `GET /api/insights/summary` - Aggregated analytics
- `GET /api/insights/trends` - Time-based trend data
- `GET /api/insights/topics` - Topic frequency analysis

### Request/Response Schemas

#### Feedback Submission
```json
// POST /api/feedback
{
  "content": "string (required, 1-5000 chars)",
  "metadata": {
    "source": "string (optional)",
    "category": "string (optional)"
  }
}

// Response
{
  "id": 123,
  "status": "received",
  "submitted_at": "2024-01-01T12:00:00Z"
}
```

#### Feedback Retrieval
```json
// GET /api/feedback/{id}
{
  "id": 123,
  "content": "User feedback content",
  "submitted_at": "2024-01-01T12:00:00Z",
  "status": "analyzed",
  "analysis": {
    "sentiment_score": 0.7,
    "sentiment_confidence": 0.85,
    "topics": ["feature request", "usability"],
    "recommendations": ["Improve navigation", "Add tutorial"]
  }
}
```

## Data Models

### Database Schema Design

#### Relationships
- One-to-One: FeedbackEntry → AnalysisResult
- Foreign Key: analysis_results.feedback_id → feedback_entries.id
- Cascade: Delete feedback → Delete associated analysis

#### Indexing Strategy
- Primary indexes on id fields (auto-created)
- Index on feedback_entries.submitted_at for time-based queries
- Index on feedback_entries.status for filtering
- Index on analysis_results.feedback_id for joins

#### Data Constraints
- feedback_entries.content: NOT NULL, LENGTH(1, 5000)
- feedback_entries.status: ENUM('pending', 'analyzed', 'failed')
- analysis_results.sentiment_score: BETWEEN -1.0 AND 1.0
- analysis_results.sentiment_confidence: BETWEEN 0.0 AND 1.0

## Error Handling

### Validation Errors
- Field validation failures return 422 with detailed field errors
- Content length violations return specific character count messages
- Invalid JSON in metadata returns parsing error details

### Database Errors
- Connection failures trigger retry logic with exponential backoff
- Constraint violations return user-friendly error messages
- Transaction failures are rolled back with appropriate error responses

### Analysis Pipeline Integration
- Failed analysis attempts are logged but don't block feedback storage
- Analysis errors are stored in analysis_results with error details
- Retry mechanism for transient analysis failures

### AI Processing Framework

#### Recommended Stack
- **Sentiment Analysis**: VADER Sentiment (vaderSentiment) for rule-based analysis or Transformers (Hugging Face) for model-based
- **Topic Extraction**: spaCy for NLP preprocessing + scikit-learn TF-IDF for topic clustering
- **Pattern Recognition**: Regular expressions for structured patterns + spaCy named entity recognition
- **Recommendations**: Rule-based system using sentiment + topic combinations

#### Processing Pipeline Architecture
```python
# feedback_pipeline.py enhanced structure
def analyze_feedback(message: str) -> dict:
    # 1. Text preprocessing (spaCy)
    # 2. Sentiment analysis (VADER or Transformers)
    # 3. Topic extraction (TF-IDF + clustering)
    # 4. Pattern recognition (regex + NER)
    # 5. Recommendation generation (rule-based)
    return analysis_results
```

#### Dependencies to Add
- `spacy` - NLP preprocessing and named entity recognition
- `vaderSentiment` - Fast, rule-based sentiment analysis
- `scikit-learn` - Topic clustering and TF-IDF vectorization
- `transformers` (optional) - Advanced sentiment models if needed
- `nltk` - Additional text processing utilities

## Testing Strategy

### Unit Tests
- Model validation and constraint testing
- API endpoint request/response validation
- Database operation testing with in-memory SQLite
- Error handling scenario coverage

### Integration Tests
- End-to-end feedback submission and retrieval
- Database transaction integrity testing
- Analysis pipeline integration testing
- Concurrent operation testing

### Performance Tests
- Database query performance with sample data
- API response time benchmarking
- Concurrent user simulation testing
- Memory usage monitoring during bulk operations

### Test Data Management
- Fixture-based test data creation
- Database cleanup between test runs
- Mock analysis pipeline for isolated API testing
- Sample feedback data for realistic testing scenarios