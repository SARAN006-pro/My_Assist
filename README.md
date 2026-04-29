# JARVIS AI Assistant - Production Architecture

> A comprehensive AI assistant for mobile and desktop with premium UI, voice interaction, and intelligent automation.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Flutter Frontend                          │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐           │
│  │   iOS   │  │ Android │  │   Web   │  │ Desktop │           │
│  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘           │
└───────┼────────────┼────────────┼────────────┼─────────────────┘
        │            │            │            │
        └────────────┴─────┬──────┴────────────┘
                           │ HTTPS
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                             │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │   Chat   │ │   Auth   │ │  Voice   │ │ Storage  │           │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘           │
│       │            │            │            │                   │
│  ┌────┴────────────┴────────────┴────────────┴─────┐           │
│  │              Services Layer                       │           │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌───────┐ │           │
│  │  │  Groq   │ │  RAG    │ │ Learning│ │ Sync  │ │           │
│  │  └─────────┘ └─────────┘ └─────────┘ └───────┘ │           │
│  └─────────────────────┬───────────────────────────┘           │
│                        │                                          │
│  ┌─────────────────────┴───────────────────────────┐           │
│  │              Supabase (PostgreSQL)              │           │
│  │  Auth │ Database │ Storage │ Realtime │ Vector │           │
│  └────────────────────────────────────────────────┘           │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Frontend** | Flutter | Cross-platform mobile/desktop |
| **Backend** | FastAPI | High-performance Python API |
| **Database** | Supabase | PostgreSQL + Auth + Storage |
| **AI/ML** | Groq | Ultra-fast LLM inference |
| **Embedding** | Sentence Transformers | RAG embeddings |

## Project Structure

```
jarvis/
├── api/                          # FastAPI Backend
│   ├── app/
│   │   ├── core/                 # Core modules
│   │   │   ├── config.py         # Settings
│   │   │   ├── database.py       # SQLAlchemy models
│   │   │   └── supabase.py       # Supabase client
│   │   ├── routers/              # API endpoints
│   │   │   ├── chat.py           # Chat endpoints
│   │   │   ├── auth.py           # Authentication
│   │   │   ├── voice.py          # STT/TTS
│   │   │   ├── storage.py        # File management
│   │   │   ├── sync.py           # Cross-device sync
│   │   │   └── analytics.py      # Usage analytics
│   │   ├── services/             # Business logic
│   │   │   ├── chat_service.py  # Chat orchestration
│   │   │   ├── groq_service.py  # Groq API client
│   │   │   ├── intent_service.py # Intent classification
│   │   │   ├── rag_service.py   # RAG pipeline
│   │   │   └── learning_service.py # ML learning
│   │   └── main.py              # FastAPI app
│   └── requirements.txt
│
├── flutter_app/                  # Flutter Frontend
│   ├── lib/
│   │   ├── core/
│   │   │   ├── theme.dart       # Premium dark/light themes
│   │   │   └── constants.dart    # App constants
│   │   ├── screens/
│   │   │   ├── splash_screen.dart
│   │   │   ├── home_screen.dart
│   │   │   ├── chat_screen.dart
│   │   │   ├── voice_screen.dart
│   │   │   ├── analytics_screen.dart
│   │   │   └── settings_screen.dart
│   │   ├── services/
│   │   │   ├── api_service.dart
│   │   │   ├── auth_service.dart
│   │   │   └── sync_service.dart
│   │   ├── models/
│   │   │   └── models.dart
│   │   ├── widgets/
│   │   │   └── assistant_bubble.dart
│   │   └── main.dart
│   └── pubspec.yaml
│
├── backend/                      # Python Backend (legacy/standalone)
│   ├── core/
│   │   ├── agent.py             # Main agent
│   │   ├── llm_factory.py       # Multi-provider LLM
│   │   ├── context.py           # Conversation context
│   │   ├── execution.py         # Tool execution
│   │   ├── routing.py           # Model routing
│   │   └── verification.py      # Response verification
│   ├── ml/
│   │   ├── intent_classifier.py # ML intent detection
│   │   └── feedback_learner.py  # Continuous learning
│   ├── rag/
│   │   ├── vector_store.py      # Vector DB
│   │   └── knowledge_base.py    # RAG knowledge
│   └── voice/
│
├── config/                       # Configuration
│   └── __init__.py              # Centralized config
│
└── original_jarvis/             # Original Python JARVIS
    ├── tools/                   # Tool implementations
    ├── voice/                   # Voice I/O
    ├── memory/                  # Memory management
    └── main.py                  # Standalone entry
```

## Quick Start

### 1. Backend Setup

```bash
cd api
pip install -r requirements.txt

# Set environment variables
export GROQ_API_KEY=your_key_here
export SUPABASE_URL=your_supabase_url
export SUPABASE_KEY=your_supabase_key

# Run server
uvicorn app.main:app --reload --port 8000
```

### 2. Flutter Setup

```bash
cd flutter_app

# Get dependencies
flutter pub get

# Run on device
flutter run

# Build for production
flutter build apk --release
flutter build ios --release
```

### 3. Connect to API

Update `lib/core/constants.dart`:
```dart
static const String baseUrl = 'http://YOUR_SERVER:8000/api/v1';
```

## Features Implemented

### Phase 1: Core Architecture ✅
- [x] FastAPI backend with modular structure
- [x] Multi-provider LLM support (Groq, OpenAI, Ollama, LM Studio)
- [x] Model routing for speed/cost optimization
- [x] Context management with conversation history
- [x] Verification pipeline for response validation

### Phase 2: ML & Learning ✅
- [x] Intent classification (rule-based + extensible to ML)
- [x] Feedback learning system
- [x] User preference tracking
- [x] Response quality scoring

### Phase 3: RAG ✅
- [x] Vector store for embeddings
- [x] Knowledge base with document ingestion
- [x] Query processing and retrieval
- [x] Offline knowledge support

### Phase 4: Voice (Ready for Integration)
- [x] STT/TTS endpoints defined
- [x] Wake word detection endpoint
- [x] Voice command processing

### Phase 5: Frontend ✅
- [x] Premium dark/light themes
- [x] Animated splash screen
- [x] Home dashboard with quick actions
- [x] Chat interface with message bubbles
- [x] Voice mode with visual feedback
- [x] Analytics dashboard
- [x] Settings screen

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/chat` | POST | Send message, get response |
| `/api/v1/chat/stream` | POST | Stream response (SSE) |
| `/api/v1/intent` | POST | Classify intent |
| `/api/v1/conversations` | GET | List conversations |
| `/api/v1/auth/register` | POST | Register user |
| `/api/v1/auth/token` | POST | Login |
| `/api/v1/voice/transcribe` | POST | Speech to text |
| `/api/v1/voice/synthesize` | POST | Text to speech |
| `/api/v1/storage/upload` | POST | Upload file |
| `/api/v1/analytics/stats` | GET | Usage statistics |

## Configuration

### Environment Variables

```bash
# API
GROQ_API_KEY=                    # Groq API key
OPENAI_API_KEY=                 # OpenAI API key (optional)
SUPABASE_URL=                   # Supabase project URL
SUPABASE_KEY=                   # Supabase anon key

# Storage
STORAGE_PATH=./storage           # Local file storage

# Voice (optional)
ELEVENLABS_API_KEY=             # For premium TTS
```

### Model Selection

The system automatically routes requests to optimal models:

| Task Type | Best Model | Provider |
|-----------|------------|----------|
| Fast/Voice | llama-3.1-8b-instant | Groq |
| Code | llama3.2 | Ollama (local) |
| Reasoning | claude-sonnet-4-6 | Anthropic |
| Analysis | gpt-4o | OpenAI |

## Development Roadmap

### ✅ Completed MVP
- Core architecture
- LLM integration with Groq
- Basic RAG
- Flutter frontend with premium UI

### 🚧 Next Steps
1. **Integration Testing** - Connect Flutter to FastAPI backend
2. **Supabase Setup** - Configure auth, database, storage
3. **Voice Pipeline** - Integrate Whisper/STT
4. **Local LLM** - Add Ollama support for privacy

### 📋 Future Enhancements
1. **ML Model Training** - Fine-tune intent classifier
2. **Multi-modal** - Image understanding
3. **Plugin System** - Extensible tools
4. **Advanced Automation** - Browser/desktop control

## Deployment

### Backend (Railway/Render/Fly.io)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0"]
```

### Frontend (Vercel/Netlify)

```bash
flutter build web
# Deploy flutter_app/build/web/ to Vercel
```

## License

MIT License - See LICENSE file for details.

---

Built with ❤️ using Flutter, FastAPI, and Groq.
