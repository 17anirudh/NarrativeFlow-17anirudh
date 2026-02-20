# System Architecture - Portfolio Features

This document explains the full system architecture focusing on RAG memory, token control, story branching, and autosave features.

## 1) System Overview

NarrativeFlow demonstrates advanced AI integration for creative writing through four core features:

1. **RAG Memory** - Semantic context retrieval using vector embeddings
2. **Token Control** - Per-feature budget management for AI responses
3. **Story Branching** - Parallel narrative path generation
4. **Autosave** - Seamless persistence with background embedding

## 2) High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                  Browser (Next.js UI)                       │
│  ┌──────────────┐  ┌─────────────┐  ┌──────────────────┐  │
│  │ Story Editor │  │  Branching  │  │  Autosave Hook   │  │
│  │   (TipTap)   │  │   Modal     │  │   (Ctrl+S)       │  │
│  └──────┬───────┘  └──────┬──────┘  └────────┬─────────┘  │
└─────────┼──────────────────┼──────────────────┼────────────┘
          │                  │                  │
          │ REST API         │                  │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│               Backend (FastAPI)                             │
│  ┌──────────────┐  ┌─────────────┐  ┌──────────────────┐  │
│  │   Memory     │  │   Gemini    │  │    Chapter       │  │
│  │   Service    │  │   Service   │  │    Service       │  │
│  │   (RAG)      │  │ (Token Mgr) │  │  (Autosave)      │  │
│  └──────┬───────┘  └──────┬──────┘  └────────┬─────────┘  │
│         │                  │                  │             │
│  ┌──────┴──────────────────┴──────────────────┴─────────┐  │
│  │              PromptBuilder                            │  │
│  │         (Context Budget Management)                   │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────┼──────────────────┼──────────────────┼────────────┘
          │                  │                  │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                    Data & AI Layer                          │
│  ┌──────────────┐  ┌─────────────┐  ┌──────────────────┐  │
│  │  ChromaDB    │  │ PostgreSQL  │  │     Ollama       │  │
│  │  (Vectors)   │  │ (Stories)   │  │ (Text+Embeddings)│  │
│  │   HNSW       │  │  Chapters   │  │  nomic-embed     │  │
│  │  Cosine      │  │  Embeddings │  │  qwen2.5:7b      │  │
│  └──────────────┘  └─────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 3) Data Flow Examples

### 3.1 Story Continuation with RAG

```
User clicks "Generate" in editor
          ↓
Frontend: POST /api/ai/generate
          {story_id, chapter_id, prompt, word_target}
          ↓
Backend: ai_generation.py
          ↓
1. Load story metadata (genre, tone, POV, tense)
          ↓
2. Load characters, recent chapter content
          ↓
3. RAG Retrieval (MemoryService)
   ├─ Embed user prompt
   ├─ Query ChromaDB for similar chunks
   ├─ Retrieve character context
   └─ Retrieve story bible context
          ↓
4. PromptBuilder assembles context
   ├─ Story metadata (~200 tokens)
   ├─ Character profiles (~300 tokens)
   ├─ RAG context (~500 tokens)
   ├─ Recent content (~800 tokens)
   └─ User direction (variable)
          ↓
5. GeminiService generates with token limit
   ├─ Calculate: tokens = word_target * 1.3
   ├─ Cap at MAX_TOKENS_STORY_GENERATION (800)
   └─ Call Ollama with num_predict limit
          ↓
6. Return generated text to frontend
          ↓
7. Frontend inserts into TipTap editor
          ↓
8. Auto-save triggers (see 3.4)
```

### 3.2 Story Branching Flow

```
User clicks "Branch Story"
          ↓
Frontend: BranchingChoices modal opens
          ↓
User: Clicks "Generate Branches"
          ↓
POST /api/ai/branches
     {story_id, chapter_id, num_branches: 3, word_target: 150}
          ↓
Backend: ai_generation.py
          ↓
1. Load story + chapter context
          ↓
2. RAG retrieval for current context
          ↓
3. Define tone variations
   [tense, romantic, mysterious, action, emotional, dark, hopeful]
          ↓
4. Build prompts for each branch
   PromptBuilder.build_branching_prompt(tone)
          ↓
5. Parallel generation via asyncio.gather()
   ├─ Branch 1: GeminiService.generate(prompt_tense, max_tokens=300)
   ├─ Branch 2: GeminiService.generate(prompt_romantic, max_tokens=300)
   └─ Branch 3: GeminiService.generate(prompt_mysterious, max_tokens=300)
          ↓
6. Return structured branches
   [{title, description, tone, preview}, ...]
          ↓
Frontend: Display branch cards in modal
          ↓
User: Selects branch
          ↓
POST /api/ai/branches/select
     {chapter_id, selected_preview}
          ↓
Backend:
1. Append preview to chapter content
2. Save chapter
3. Trigger background embedding
          ↓
Frontend: Refresh editor with new content
```

### 3.3 RAG Embedding Lifecycle

```
Chapter saved (autosave or manual)
          ↓
PUT /api/chapters/{id}/content
    {content: "<p>Updated text...</p>"}
          ↓
Backend: chapters.py
          ↓
1. ChapterService.update_chapter_content()
   └─ Update PostgreSQL record
          ↓
2. Check content length > 100 chars
          ↓
3. Background task added:
   background_tasks.add_task(
     memory_service.embed_chapter,
     chapter_id, db
   )
          ↓
MemoryService.embed_chapter() [async background]
          ↓
1. Load chapter content from DB
          ↓
2. Chunking algorithm
   ├─ Split by scene breaks (***,  ---, ___, ###)
   ├─ Merge paragraphs up to 1000 chars
   └─ Overlap 200 chars between chunks
          ↓
3. For each chunk:
   ├─ Extract metadata
   │  ├─ Character mentions (string match)
   │  ├─ Scene type (dialogue/action/description)
   │  ├─ Emotional tone (keyword heuristics)
   │  ├─ Importance score (1-10)
   │  └─ Key events (pattern matching)
   │
   ├─ Generate embedding
   │  └─ POST to Ollama /api/embeddings
   │      {model: "nomic-embed-text", prompt: chunk_text}
   │      Returns: 768-dim vector
   │
   └─ Store embedding
      ├─ PostgreSQL: story_embeddings table
      │  {chapter_id, content, embedding, metadata, offsets}
      └─ ChromaDB: story_{story_id} collection
         {id, embedding, metadata}
          ↓
Embedding complete (non-blocking)
```

### 3.4 Autosave Flow

```
User types in TipTap editor
          ↓
TipTap: onUpdate event fires
        editor.getHTML()
          ↓
Frontend: setUnsavedChanges(true)
          ↓
User presses Ctrl/Cmd+S
   OR generation completes
   OR explicit save button clicked
          ↓
Frontend: handleSave()
          ↓
1. setIsSaving(true)
          ↓
2. PUT /api/chapters/{id}/content
   {content: editor.getHTML()}
          ↓
Backend: ChapterService
          ↓
1. Update chapter in PostgreSQL
          ↓
2. Add background task:
   if len(content) > 100:
     embed_chapter(chapter_id)
          ↓
3. Return updated chapter
          ↓
Frontend:
1. setUnsavedChanges(false)
2. setLastSaved(new Date())
3. setIsSaving(false)
          ↓
UI shows: "Last saved: 2:34 PM"
```

## 4) Component Responsibilities

### Backend Components

**MemoryService** (`services/memory_service.py`)
- Chunking algorithm implementation
- Metadata extraction pipeline
- Ollama embedding API integration
- Dual storage management (PostgreSQL + ChromaDB)
- Semantic search with cosine similarity
- Multi-source context assembly

**GeminiService** (`services/gemini_service.py`)
- Ollama text generation wrapper
- Token limit enforcement
- Parallel generation coordination (for branching)
- Streaming response handling (SSE)
- Temperature/top-p/top-k configuration

**PromptBuilder** (`services/prompt_builder.py`)
- Context budget management
- Prompt assembly from multiple sources
- Section prioritization and truncation
- Tone-specific prompt variations (for branching)
- Soft limits per prompt section

**ChapterService** (`services/chapter_service.py`)
- CRUD operations for chapters
- Background embedding triggering
- Content validation
- Relationship management (story, characters)

**Config** (`app/config.py`)
- Environment variable loading
- Per-feature token limits
- RAG parameters (chunk size, overlap, model)
- Ollama configuration
- ChromaDB settings

### Frontend Components

**StoryEditor** (`components/editor/StoryEditor.tsx`)
- TipTap editor instantiation
- Extension configuration
- Change detection (onUpdate)
- Content serialization (HTML)
- Word count display

**BranchingChoices** (`components/features/BranchingChoices.tsx`)
- Branch generation trigger
- Parallel branch display
- Selection interface
- Branch commit handling
- Loading states

**Autosave Hooks**
- Keyboard shortcut listener (Ctrl/Cmd+S)
- Change tracking (unsavedChanges flag)
- Save status indicator
- Post-generation save trigger

**API Client** (`lib/api.ts`)
- HTTP request wrapper
- Type-safe method definitions
- Error handling
- Request/response transformation

## 5) Technology Stack

### Backend
- **FastAPI** - Async web framework
- **SQLAlchemy 2.0** - Async ORM
- **PostgreSQL** - Relational database
- **ChromaDB** - Vector database (HNSW index)
- **Pydantic** - Data validation
- **Uvicorn** - ASGI server

### Frontend
- **Next.js 14** - React framework (App Router)
- **TipTap** - Rich text editor
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Zustand** - State management
- **Axios** - HTTP client

### AI/ML
- **Ollama** - Local LLM inference
  - `qwen2.5:7b` - Text generation
  - `nomic-embed-text` - 768-dim embeddings
- **ChromaDB** - Vector similarity search
  - HNSW algorithm
  - Cosine distance metric

## 6) Database Schema

### Core Tables

**stories**
```sql
id SERIAL PRIMARY KEY
user_id INTEGER
title VARCHAR
genre VARCHAR
tone VARCHAR
pov VARCHAR
tense VARCHAR
language VARCHAR
target_word_count INTEGER
created_at TIMESTAMP
updated_at TIMESTAMP
```

**chapters**
```sql
id SERIAL PRIMARY KEY
story_id INTEGER REFERENCES stories(id)
title VARCHAR
content TEXT  -- HTML from TipTap
order INTEGER
created_at TIMESTAMP
updated_at TIMESTAMP
```

**characters**
```sql
id SERIAL PRIMARY KEY
story_id INTEGER REFERENCES stories(id)
name VARCHAR
description TEXT
personality TEXT
backstory TEXT
voice TEXT
is_main BOOLEAN
```

**story_embeddings**
```sql
id SERIAL PRIMARY KEY
chapter_id INTEGER REFERENCES chapters(id)
content TEXT  -- Chunk text
embedding FLOAT[]  -- 768-dim array
metadata JSONB  -- {characters, scene_type, tone, importance, events}
start_offset INTEGER
end_offset INTEGER
created_at TIMESTAMP
```

### ChromaDB Collections

**story_{story_id}**
- Chapter chunk embeddings
- Metadata: chapter_id, chunk_index, scene_type, tone, importance
- Distance metric: cosine

**story_{story_id}_characters**
- Character profile embeddings
- Metadata: character_id, character_name, section (description/personality/backstory)

**story_{story_id}_bible**
- Story bible/world rules embeddings
- Metadata: entry_type (rule/location/glossary), importance

## 7) Performance Optimizations

### Backend
1. **Async operations** - Non-blocking I/O for DB and API calls
2. **Background tasks** - Embedding runs after response returned
3. **Parallel generation** - `asyncio.gather()` for branches
4. **Connection pooling** - SQLAlchemy async pool
5. **Vector indexing** - ChromaDB HNSW for fast similarity search

### Frontend
1. **Code splitting** - Next.js automatic page-level splitting
2. **Optimistic updates** - UI updates before server confirmation
3. **Debounced saves** - Can be added to reduce API calls
4. **Lazy loading** - Modals and heavy components loaded on demand

### RAG
1. **Dual storage** - PostgreSQL for persistence, ChromaDB for speed
2. **Metadata filtering** - Narrow search space before vector comparison
3. **Top-K limiting** - Return only most relevant chunks
4. **Importance scoring** - Prioritize critical story moments

## 8) Security Considerations

1. **SQL Injection** - Prevented by SQLAlchemy ORM
2. **XSS** - TipTap sanitizes HTML input
3. **CORS** - Configured in FastAPI for frontend origin
4. **Authentication** - JWT tokens (if implemented)
5. **Input validation** - Pydantic models validate all requests

## 9) Scalability Considerations

### Current Architecture (Single Machine)
- Ollama runs locally
- PostgreSQL on same server
- ChromaDB embedded mode
- Single FastAPI instance

### Future Scaling Options
1. **Horizontal scaling**
   - Multiple FastAPI instances behind load balancer
   - Shared PostgreSQL and ChromaDB

2. **Cloud AI services**
   - Replace Ollama with OpenAI/Anthropic APIs
   - Managed vector databases (Pinecone, Weaviate)

3. **Caching layer**
   - Redis for frequent queries
   - Cached embeddings for common prompts

4. **Message queues**
   - Celery for background embedding tasks
   - RabbitMQ/Redis as broker

## 10) Development Workflow

### Local Development
```bash
# Terminal 1: Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend
npm install
npm run dev

# Terminal 3: Ollama
ollama serve
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

### Testing Strategy
1. **Unit tests** - Service layer logic
2. **Integration tests** - API endpoint tests
3. **E2E tests** - Frontend user flows
4. **RAG evaluation** - Retrieval relevance metrics

## 11) Summary

NarrativeFlow demonstrates production-ready patterns for AI-integrated web applications:

- **Clean architecture** - Separation of concerns (routes → services → data)
- **Async-first** - Non-blocking operations throughout
- **Type safety** - Pydantic (backend) + TypeScript (frontend)
- **Scalable RAG** - Dual storage with vector indexing
- **Smart token management** - Per-feature budgets
- **Responsive UI** - Optimistic updates and background tasks

The architecture balances developer experience (clear patterns, type safety) with user experience (fast responses, seamless autosave) while maintaining cost efficiency through local AI models and intelligent token control.

### 2.1 FastAPI App

- App entry: backend/app/main.py
- Routers grouped by domain: stories, chapters, characters, plotlines, story_bible, ai_generation, ai_tools, memory, export, images
- Static files served from /static (generated images and TTS audio)

### 2.2 Services Layer

Key services:

- GeminiService: Ollama wrapper for text generation, summaries, Narrative Codex, character extraction
- MemoryService: chunking, embedding, Chroma storage, retrieval
- ConsistencyEngine: rule-based checks + AI analysis
- ImageGenerationService: Stable Diffusion WebUI integration
- GhibliImageService: SD-Turbo diffusers pipeline with style presets
- TTSService: Kokoro ONNX + Edge fallback
- StoryService / ChapterService / CharacterService: core CRUD and helpers

### 2.3 Persistence

- PostgreSQL stores primary entities and embedding arrays
- ChromaDB stores vector indexes per story
- Static files stored in backend/static:
  - generated_images
  - uploads
  - tts_audio

## 3) Frontend Architecture

### 3.1 Editor Page

- Route: frontend/src/app/stories/[id]/page.tsx
- Composition:
  - Sidebar navigation
  - StoryEditor (TipTap) + EditorToolbar
  - RightPanel for AI tools
  - Feature modals (Branching, Story-to-Image, Image-to-Story, TTS)

### 3.2 TipTap Editor

- Extensions: StarterKit, Typography, Highlight, TextStyle, FontFamily, ResizableImage
- Content stored as HTML and sent to backend
- Selection state supports rewrite and quick actions

### 3.3 Reader and Preview

- BookReader uses HTMLFlipBook for page turning
- Preview renders the same HTML content
- Print uses an iframe and waits for image loads

## 4) AI Data Flow

### 4.1 Text Generation

1. Frontend collects user direction and word target
2. Backend loads story, chapter, characters, plotlines, Narrative Codex
3. MemoryService retrieves RAG context
4. PromptBuilder assembles system + context + user prompts
5. GeminiService sends prompt to Ollama
6. Response appended to chapter, embeddings updated

### 4.2 Streaming Generation

- SSE endpoint streams tokens as they arrive
- Client appends text live
- Chapter saved after generation completes

### 4.3 Recap and Tools

- Recap builds a summary prompt from story state
- Grammar check expects JSON output and parses responses
- Summarize uses a targeted system prompt

## 5) RAG Pipeline (Summary)

- Chunking by scenes and paragraphs
- Metadata extraction (characters, scene type, tone, importance)
- Embeddings via Ollama (nomic-embed-text, 768 dims)
- Storage in Postgres and Chroma
- Retrieval with cosine similarity and filters
- Prompt injection with source tags

(See docs/RAG.md for full details.)

## 6) Image Generation Pipeline

### 6.1 Story-to-Image

1. Backend builds a detailed visual prompt
2. If image generation enabled, Stable Diffusion WebUI is called
3. Image saved to static/generated_images
4. Response includes base64 and file path

### 6.2 Character Portraits

- Uses character attributes to build prompts
- Stores and reuses seeds for visual consistency

### 6.3 Ghibli / Styled Generation

- Uses diffusers SD-Turbo pipeline
- Style presets add prompt and negative prompt modifiers
- Optimized for low VRAM with 4 steps and guidance 0

## 7) Export Pipeline

- HTML cleaned via BeautifulSoup
- Images resolved to /static and embedded
- DOCX uses python-docx
- PDF uses ReportLab
- EPUB uses ebooklib
- Markdown/Text strip HTML

## 8) Auth and Security

- JWT-based auth
- Per-story authorization checks on all protected endpoints
- CORS configured for local development

## 9) Configuration and Environments

- Backend .env config via Pydantic Settings
- Per-feature token limits for all AI actions
- Frontend uses NEXT_PUBLIC_API_URL for API base

## 10) Scaling Considerations

- Ollama and SD are local services; scale by separating into their own hosts
- ChromaDB persistence can be moved to shared storage
- Large generations should use streaming to reduce latency
- Embedding refresh can be moved to background tasks
