# JARVIS AI Assistant - Backend API

## Tech Stack
- **Framework**: FastAPI (Python)
- **Database**: SQLite (dev) / PostgreSQL (prod via Supabase)
- **Auth**: JWT tokens
- **Real-time**: SSE for streaming
- **Cloud**: Supabase (Auth, Storage, Database)

## Setup

```bash
cd api
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

## API Endpoints

### Chat
- `POST /api/v1/chat` - Send message
- `POST /api/v1/chat/stream` - Stream response
- `GET /api/v1/conversations` - List conversations

### Auth
- `POST /api/v1/auth/register` - Register
- `POST /api/v1/auth/token` - Login
- `GET /api/v1/auth/me` - Get user

### Voice
- `POST /api/v1/voice/transcribe` - STT
- `POST /api/v1/voice/synthesize` - TTS
- `POST /api/v1/voice/wake` - Wake word detection

### Storage
- `POST /api/v1/storage/upload` - Upload file
- `GET /api/v1/storage/files` - List files
- `GET /api/v1/storage/files/{id}` - Download

### Analytics
- `GET /api/v1/analytics/stats` - Usage stats
- `GET /api/v1/analytics/insights` - Insights
- `GET /api/v1/analytics/trends` - Trends
