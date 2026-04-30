# JARVIS API

FastAPI backend deployed on Railway, backed by Supabase PostgreSQL.

## Railway Environment Variables

Set these in your Railway service → Variables:

| Variable | Value |
|---|---|
| `GROQ_API_KEY` | From https://console.groq.com |
| `DATABASE_URL` | `postgresql+asyncpg://postgres.[ref]:[pass]@aws-0-[region].pooler.supabase.com:6543/postgres` |
| `SECRET_KEY` | Run: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `SUPABASE_URL` | Your Supabase project URL (optional) |
| `SUPABASE_KEY` | Your Supabase anon key (optional) |

### Getting the Supabase DATABASE_URL

1. Go to Supabase → Project Settings → Database
2. Copy the **Transaction pooler** connection string (port 6543)
3. Replace `postgresql://` with `postgresql+asyncpg://`

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/check` | Health check |
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/token` | Login (returns JWT) |
| GET | `/api/v1/auth/me` | Current user |
| POST | `/api/v1/chat/chat` | Send message |
| POST | `/api/v1/chat/stream` | Streaming response |
| GET | `/api/v1/chat/conversations` | List conversations |
| GET | `/api/v1/analytics/stats` | Usage stats |
| GET | `/api/v1/analytics/dashboard` | Dashboard data |

## Local Development

```bash
cd api
pip install -r requirements.txt
# Create .env from .env.example
uvicorn app.main:app --reload --port 8000
```

Docs available at http://localhost:8000/docs
