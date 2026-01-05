# Technology Stack

## Frontend
- **Framework**: React 18
- **Build Tool**: Vite 5.0
- **Runtime**: Node.js 20 (Alpine)
- **Port**: 5173 (development)

## Backend
- **Framework**: FastAPI
- **Runtime**: Python 3.11
- **Server**: Uvicorn ASGI server
- **Port**: 8000

## Database
- **Database**: SQLite
- **ORM**: SQLAlchemy (recommended for FastAPI integration)
- **Location**: Local file-based storage for development

## Development Environment
- **Containerization**: Docker with docker-compose
- **Environment Variables**: 
  - `VITE_API_URL=http://localhost:8000` (client)

## Common Commands

### Development
```bash
# Start entire application
docker-compose up --build

# Frontend only (if running locally)
cd client && npm run dev

# Backend only (if running locally)
cd server && uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Dependencies
```bash
# Install frontend dependencies
cd client && npm install

# Install backend dependencies
cd server && pip install -r requirements.txt

# Backend database dependencies (if not in requirements.txt)
cd server && pip install sqlalchemy sqlite3
```

## Build Configuration
- Frontend uses Vite with `--host` flag for Docker networking
- Backend runs on all interfaces (`0.0.0.0`) for container access
- Both services auto-reload in development mode
- SQLite database file stored in server directory for persistence