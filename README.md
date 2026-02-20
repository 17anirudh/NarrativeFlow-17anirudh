# NarrativeFlow - AI Story Co-Writing Platform

## My Contributions

This repo showcases my work on four core features that make the AI-assisted writing experience fast, consistent, and cost-aware.

### 1. Backend
- Suggested usage of asynchronous backend framework - FastAPI
- Built and organised backend in a robust architecture dividing tasks into route hanndlers, service functions, static file serving (including background tasks)
- Also implemented usage of SQLAlchemy's async service for better non-blocking backend sync fr smooth frontend web UI
- Also handled CORS routing to make the backend recieve and send required services to and from the frontend

### 2. Architecture
- Implemented a secure and robust three-way architecture (frontend, backend and data + ai)
- Frontend uses NextJS framework which consists TipTap Editor with Zustland and React Query for overall state management
- Backend uses FastAPI that is further split into routing and services
- Data and AI consists of 2 databases - PostgreSQL, ChromaDB with image paths stored in a static folder

### 3. Database
- Implemented 8 entities and 2 embedding structures using two powerful databases - PostgreSQL and ChromaDB
- PostgreSQL can be understood as the persistent layer whereas ChromaDB can be understood as real-time memory
- Image files will be temporarily stored in static folder and file path will be saved in postgreSQL
- SQLAlchemy is the main ORM whose async service is used as the main interface to asynchronously interact with database

### 4. Frontend
- Used a modern React based NextJS as the primary frontend framework because of it's versitality
- Implemented secure authentication and asynchronous authorization with history restoration
- For every server side and API based communication we used React Query - an asynchronous state management library
- To handle smooth use of features from various componenets and detect user preferences we used client state management library - Zustland
- Along with React Query we used axios - a powerful and configuration HTTP client
- Used an open source editor TipTap that provides all necessary text editor functionalities

### 5. Security
- Followed very strict and safe security standards
- Implemented modern JSON Web Token (JWT) rather traditional session security for authentication
- Used OAuth (external auth server), Bcrypt (password hashing + salting) and JavaScript Object Signing and Encryption (JOSE for creating JWT) technologies.
- Used FastAPI's native timedelta for creating temporary JWT tokens.
- This project uses completely offline models for a full data privacy (except for TTS Fallback)

**Tech Stack:** FastAPI • PostgreSQL • ChromaDB • Ollama • Next.js • TipTap • TypeScript

---

## Project Overview

NarrativeFlow is an AI story co-writing platform with:
- RAG-based long-term memory over chapters, characters, and world rules
- Token-aware prompt building for multiple AI tools
- Branching story generation with different tones
- Rich text editor with autosave and background embeddings

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Ollama with models like `qwen2.5:7b` and `nomic-embed-text`

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # then fill in values
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local  # set API URL
npm run dev
```
ollama pull nomic-embed-text

# Verify Ollama is running
curl http://localhost:11434/api/tags
```

### Database Setup

```sql
-- Create database
CREATE DATABASE narrativeflow;

-- Tables are created automatically via SQLAlchemy
-- on first run, or run migrations if provided
```

### Environment Variables

**Backend `.env`:**
```bash
DATABASE_URL=postgresql://user:password@localhost/narrativeflow
SECRET_KEY=your-secret-key-here

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b

CHROMA_PERSIST_DIRECTORY=./chroma_db
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIMENSION=768

CHUNK_SIZE=1000
CHUNK_OVERLAP=200

# Token limits
MAX_TOKENS_STORY_GENERATION=800
MAX_TOKENS_BRANCHING=300
MAX_TOKENS_RECAP=800
# ... (see config.py for full list)
```

**Frontend `.env.local`:**
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

### Verify Installation

```bash
# Backend health check
curl http://localhost:8000/api/health

# Test embedding generation
curl -X POST http://localhost:8000/api/memory/embed-chapter \
  -H "Content-Type: application/json" \
  -d '{"chapter_id": 1}'

# Test branching
curl -X POST http://localhost:8000/api/ai/branches \
  -H "Content-Type: application/json" \
  -d '{"story_id": 1, "chapter_id": 1, "num_branches": 2}'
```

---

## API Documentation

### Core Endpoints

#### RAG/Memory
```
POST /api/memory/embed-chapter        # Embed single chapter
POST /api/memory/embed-all            # Embed all chapters
POST /api/memory/search               # Semantic search
GET  /api/memory/context/{story_id}   # Get full context
```

#### Story Branching
```
POST /api/ai/branches                 # Generate branches
POST /api/ai/branches/select          # Select and commit branch
```

#### Chapters (Autosave)
```
GET    /api/chapters/{id}             # Get chapter
PUT    /api/chapters/{id}/content     # Update content (autosave)
PATCH  /api/chapters/{id}             # Partial update
DELETE /api/chapters/{id}             # Delete chapter
```

#### AI Generation
```
POST /api/ai/generate                 # Standard generation
POST /api/ai/generate/stream          # Streaming generation (SSE)
POST /api/ai/rewrite                  # Rewrite selected text
POST /api/ai/dialogue                 # Generate dialogue
POST /api/ai/brainstorm               # Creative prompts
```

### Request Examples

#### Generate Branches
```json
POST /api/ai/branches
{
  "story_id": 1,
  "chapter_id": 5,
  "num_branches": 3,
  "word_target": 200
}
```

#### Search RAG Memory
```json
POST /api/memory/search
{
  "story_id": 1,
  "query": "Sarah's relationship with her mentor",
  "top_k": 5,
  "min_importance": 6
}
```

#### Save Chapter Content
```json
PUT /api/chapters/5/content
{
  "content": "<p>Updated chapter content...</p>"
}
```

---

## Technical Documentation

### Detailed Guides
- **[docs/RAG.md](docs/RAG.md)** - Deep dive into RAG implementation
- **[docs/RAG_QUICKSTART.md](docs/RAG_QUICKSTART.md)** - Quick RAG setup guide
- **[docs/BRANCHING.md](docs/BRANCHING.md)** - Story branching system
- **[docs/CONFIG.md](docs/CONFIG.md)** - Configuration reference
- **[docs/BACKEND.md](docs/BACKEND.md)** - Backend architecture
- **[docs/FRONTEND.md](docs/FRONTEND.md)** - Frontend architecture
- **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** - System architecture
- **[docs/DATABASE.md](docs/DATABASE.md)** - Database schema
- **[docs/EDITOR.md](docs/EDITOR.md)** - TipTap editor details

### Key Technologies

**Backend:**
- FastAPI - High-performance async web framework
- SQLAlchemy - ORM and database management
- PostgreSQL - Relational data storage
- ChromaDB - Vector database for embeddings
- Ollama - Local LLM inference
- Pydantic - Data validation

**Frontend:**
- Next.js 14 - React framework
- TipTap - Rich text editor
- TypeScript - Type safety
- Tailwind CSS - Styling
- Zustand - State management (likely)

### Architecture Highlights

1. **Async-First Design**: All I/O operations use async/await
2. **Parallel Processing**: Concurrent embedding and generation
3. **Background Tasks**: Non-blocking embedding updates
4. **Token Optimization**: Per-feature budgets prevent overuse
5. **Modular Services**: Clean separation of concerns

---

## Contributing

This is a portfolio project showcasing specific features I developed. If you'd like to discuss the implementation or have questions:

- Open an issue for technical questions
- Submit PRs for bug fixes or improvements
- Reach out for collaboration opportunities

---

## Acknowledgments

- **Ollama** - Local LLM infrastructure
- **ChromaDB** - Fast vector similarity search
- **TipTap** - Extensible editor framework
- **FastAPI** - Modern Python web framework

# NarrativeFlow-17anirudh
