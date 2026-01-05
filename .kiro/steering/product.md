---
inclusion: always
---

# AI Feedback Platform - Product Rules

## Core Feature Requirements

### Feedback Form (`FeedbackForm.jsx`)
- MUST validate comment field as required before submission
- MUST show loading state during submission
- MUST display success confirmation after submission
- MUST clear form after successful submission
- MUST handle and display validation errors

### AI Processing Pipeline (`feedback_pipeline.py`)
- MUST process feedback asynchronously (non-blocking)
- MUST generate: sentiment score, topic tags, actionable recommendations
- MUST cache results by feedback content hash to avoid reprocessing
- MUST handle processing failures gracefully without breaking storage

### Dashboard Display (`FeedbackList.jsx`, `InsightsPanel.jsx`)
- MUST show feedback in reverse chronological order (newest first)
- MUST implement pagination for performance (10 items per page)
- MUST display processing status for each feedback entry
- MUST update insights in real-time when new analysis completes

## Data Flow Architecture

**Required Flow**: Form Submission → Validation → Storage → Async AI Processing → Results Storage → UI Update

1. Frontend validates and submits to `/api/feedback` POST endpoint
2. Backend validates, stores in SQLite, returns immediate success
3. Background task triggers AI pipeline processing
4. Analysis results stored with foreign key to original feedback
5. Frontend polls or receives updates for new insights

## Business Logic Rules

### Data Integrity
- Feedback entries are immutable once stored (no updates/deletes)
- AI analysis results are versioned (allow reprocessing with improved models)
- All database operations must use transactions for consistency

### Performance Requirements
- Form submission response: < 500ms
- Dashboard initial load: < 2 seconds
- AI processing: async, no user blocking
- Error states: user-friendly messages, no technical details exposed

### State Management Patterns
- Use React Context for global feedback state
- Separate loading states for submission vs. analysis
- Implement optimistic updates for better UX
- Cache API responses to minimize database queries

## Implementation Standards

### Error Handling
- Frontend: Display user-friendly error messages
- Backend: Log detailed errors, return generic messages
- AI Pipeline: Retry failed processing up to 3 times
- Database: Handle connection failures with exponential backoff

### Code Patterns
- Components must be pure functions with clear prop interfaces
- API endpoints must validate input with Pydantic models
- Database queries must use parameterized statements
- Async operations must include proper timeout handling

### Feature Development Priority
1. Basic CRUD operations for feedback
2. Simple sentiment analysis (positive/negative/neutral)
3. Topic extraction using keyword analysis
4. Advanced analytics and trend visualization
5. Real-time updates and notifications
