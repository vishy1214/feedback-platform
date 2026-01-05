---
inclusion: always
---

# AI Feedback Platform - Product Guidelines

## Core Features & Requirements

### Feedback Collection
- Form must validate comment field is required before submission
- Provide immediate confirmation after successful submission
- Keep UI minimal and intuitive

### AI Analysis Pipeline
- Process feedback for sentiment analysis and topic extraction
- Generate actionable recommendations
- Execute asynchronously after feedback storage
- Cache results to avoid reprocessing identical feedback

### Dashboard & Insights
- Display tabular feedback list with pagination
- Show visual analytics for sentiment patterns and trends
- Aggregate insights across all feedback entries
- Update in real-time as new feedback is processed

## Data Flow Requirements

1. **Submission**: React form → FastAPI validation → SQLite storage
2. **Processing**: Trigger async AI pipeline after storage
3. **Analysis**: Generate sentiment, topics, and recommendations
4. **Storage**: Save analysis results to database
5. **Display**: Frontend retrieves and displays feedback + insights

## Business Rules

### Data Integrity
- Feedback entries are immutable once submitted
- All feedback must pass validation before processing
- System must handle concurrent submissions gracefully

### Performance Standards
- AI processing must be non-blocking
- Form submission should be immediate (< 500ms)
- Dashboard should load within 2 seconds
- Error states must be user-friendly and informative

### Feature Priorities
1. Basic feedback collection and storage
2. Simple AI sentiment analysis
3. Dashboard with feedback list
4. Advanced analytics and insights
5. Complex visualizations and reporting

## Implementation Guidelines

- Build modular, testable components
- Separate UI logic from business logic
- Use async/await patterns for AI processing
- Implement proper error handling at all levels
- Ensure responsive design for all screen sizes
