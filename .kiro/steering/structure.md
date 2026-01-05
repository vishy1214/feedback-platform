---
inclusion: always
---

# Project Structure & Code Organization

## Architecture Overview
This is a full-stack AI feedback platform with clear separation between frontend (React) and backend (FastAPI) services.

## Directory Structure
```
├── client/           # React frontend - all UI components and state management
├── server/           # FastAPI backend - API endpoints and AI processing
├── docker-compose.yml # Development environment orchestration
└── README.md         # Project documentation
```

## Frontend Organization (`client/`)
- **Components**: Place all React components in `src/components/` with PascalCase naming
- **Context**: Global state management in `src/context/` using React Context API
- **Entry Points**: `index.jsx` (app bootstrap) and `App.jsx` (main component)

### Frontend Rules
- Use functional components with hooks (no class components)
- Export components as default exports
- One component per file with matching filename
- Context providers must follow the Provider pattern
- All JSX files use `.jsx` extension

## Backend Organization (`server/`)
- **Main API**: `app.py` contains FastAPI application and route definitions
- **Business Logic**: Separate modules for specific functionality (e.g., `feedback_pipeline.py`)
- **Tests**: Mirror source structure in `tests/` directory with `test_` prefix

### Backend Rules
- Use snake_case for all Python files and functions
- Separate API routes from business logic
- Keep AI processing logic in dedicated pipeline modules
- Follow FastAPI conventions for async/await patterns
- Place all dependencies in `requirements.txt`

## File Naming Conventions
- **React Components**: `ComponentName.jsx` (PascalCase)
- **Python Modules**: `module_name.py` (snake_case)
- **Context Files**: `NameContext.jsx` (PascalCase with Context suffix)
- **Test Files**: `test_module_name.py` (snake_case with test_ prefix)

## Code Organization Principles
- Keep components small and focused on single responsibility
- Separate concerns: UI components, state management, and business logic
- Use descriptive names that reflect component/module purpose
- Maintain consistent import/export patterns across the codebase