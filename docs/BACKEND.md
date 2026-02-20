# Backend Architecture - Portfolio Features

This document covers the backend implementation for RAG memory, token control, story branching, and autosave features.

## 1) Entry Point

**File**: `backend/app/main.py`

Creates the FastAPI app, configures CORS, and includes essential routers:
- `chapters` - Chapter CRUD and autosave endpoints
- `ai_generation` - Story branching and AI generation
- `memory` - RAG embedding and retrieval
- `stories` - Story management
- `characters` - Character profiles

## 2) Core Router Structure

### Memory Router (`routes/memory.py`)
```python
POST /api/memory/embed-chapter      # Embed single chapter
POST /api/memory/embed-all          # Batch embed all chapters
POST /api/memory/search             # Semantic search
GET  /api/memory/context/{story_id} # Retrieve full context
```

### AI Generation Router (`routes/ai_generation.py`)
```python
POST /api/ai/generate               # Story continuation
POST /api/ai/generate/stream        # SSE streaming generation
POST /api/ai/branches               # Generate story branches
POST /api/ai/rewrite                # Rewrite selected text
POST /api/ai/dialogue               # Generate dialogue
POST /api/ai/brainstorm             # Creative prompts
```

### Chapters Router (`routes/chapters.py`)
```python
GET    /api/chapters/{id}           # Get chapter
PUT    /api/chapters/{id}/content   # Autosave endpoint
PATCH  /api/chapters/{id}           # Partial update
DELETE /api/chapters/{id}           # Delete chapter
```

## 3) Services Layer

Services implement core business logic for the four portfolio features.

### MemoryService (`services/memory_service.py`)
**RAG Implementation - 921 lines**

Core methods:
```python
async def embed_chapter(chapter_id, db)
    # 1. Load chapter content
    # 2. Chunk text using scene breaks and paragraphs
    # 3. Extract metadata (characters, scene type, emotional tone, importance)
    # 4. Generate embeddings via Ollama
    # 5. Store in PostgreSQL + ChromaDB

async def retrieve_context(query, story_id, top_k=5, filters={})
    # 1. Embed query string
    # 2. ChromaDB similarity search
    # 3. Return ranked results with scores

async def retrieve_all_relevant_context(query, story_id, exclude_chapter_id)
    # Multi-source parallel retrieval:
    # - Chapter context (episodic memory)
    # - Character context (profiles/backstory)
    # - Story bible context (world rules)
    # Returns formatted context with source tags
```

**Key Features**:
- Scene-based chunking algorithm with overlap
- Metadata extraction pipeline
- Dual storage (PostgreSQL + ChromaDB)
- Multi-source context assembly
- Cosine similarity ranking

### GeminiService (`services/gemini_service.py`)
**Token Control & AI Generation**

Core methods:
```python
async def generate_text(prompt, max_tokens, temperature, stream=False)
    # 1. Load token limit from config
    # 2. Call Ollama /api/generate
    # 3. Enforce max_tokens cap
    # 4. Return generated text + metadata

async def generate_branches(base_prompt, num_branches, tones, word_target)
    # 1. Build prompts with tone variations
    # 2. Parallel generation using asyncio.gather()
    # 3. Apply token limits per branch
    # 4. Return structured branch objects
```

**Token Management**:
- Per-feature limits loaded from `config.py`
- Dynamic calculation: `tokens = words * 1.3`
- Enforced via `num_predict` parameter to Ollama
- Configurable via environment variables

### PromptBuilder (`services/prompt_builder.py`)
**Context Budget Management**

Core methods:
```python
def build_generation_prompt(story, chapter, characters, context, word_target)
    # Assembles prompt with budget-aware sections:
    # - Story metadata (~200 tokens)
    # - Character profiles (~300 tokens each)
    # - RAG context (~500 tokens)
    # - Recent content (~800 tokens)
    # - User direction (variable)
    
def build_branching_prompt(story, chapter, tone, word_target)
    # Optimized for parallel branch generation
    # Includes tone-specific instructions
    # Budget: ~300 tokens per branch
```

**Context Budgets**:
- Soft limits per prompt section
- Priority-based truncation
- RAG context capped at configured limit

### ChapterService (`services/chapter_service.py`)
**Autosave & CRUD**

Core methods:
```python
async def update_chapter_content(chapter_id, content, db)
    # 1. Update chapter in database
    # 2. Trigger background embedding task
    # 3. Return updated chapter

async def get_chapter(chapter_id, db)
    # Fetch with eager loading of relationships

async def delete_chapter(chapter_id, db)
    # Cascade delete embeddings
```

**Autosave Flow**:
1. Frontend sends PUT to `/chapters/{id}/content`
2. Service updates PostgreSQL record
3. Background task calls `memory_service.embed_chapter()`
4. Non-blocking return to frontend

## 4) Async Database Sessions

Uses **SQLAlchemy async** with dependency injection:

```python
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

**Benefits**:
- Safe concurrent access
- Automatic session cleanup
- Connection pooling

## 5) Background Tasks

Heavy operations run asynchronously to prevent UI blocking:

```python
@router.put("/chapters/{chapter_id}/content")
async def update_chapter_content(
    chapter_id: int,
    request: UpdateContentRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # Update chapter synchronously
    chapter = await chapter_service.update_chapter_content(...)
    
    # Embed asynchronously
    if len(request.content) > 100:
        background_tasks.add_task(
            memory_service.embed_chapter,
            chapter_id,
            db
        )
    
    return chapter
```

**Use Cases**:
- Chapter embedding after save
- Batch embedding operations
- Context updates after edits

## 6) Configuration Management

**File**: `backend/app/config.py`

Token limits and RAG settings:
```python
class Settings(BaseSettings):
    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    
    # RAG
    embedding_model: str = "nomic-embed-text"
    embedding_dimension: int = 768
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # Token Control
    max_tokens_story_generation: int = 800
    max_tokens_branching: int = 300
    max_tokens_recap: int = 800
    max_tokens_rewrite: int = 600
    max_tokens_dialogue: int = 400
    max_tokens_brainstorm: int = 500
    
    class Config:
        env_file = ".env"
```

All settings are environment-variable configurable.

## 7) Error Handling

Standardized error responses:
```python
from fastapi import HTTPException

# Not found
raise HTTPException(status_code=404, detail="Chapter not found")

# Validation error
raise HTTPException(status_code=400, detail="Invalid word target")

# Service error
raise HTTPException(status_code=500, detail="Ollama service unavailable")
```

Logged for debugging with structured logging.

## 8) Data Models

### Core Models

**Chapter** (`models/chapter.py`):
```python
class Chapter(Base):
    id: int
    story_id: int
    title: str
    content: str  # HTML from TipTap
    order: int
    created_at: datetime
    updated_at: datetime
```

**StoryEmbedding** (`models/embedding.py`):
```python
class StoryEmbedding(Base):
    id: int
    chapter_id: int
    content: str  # Chunk text
    embedding: List[float]  # 768-dim vector
    metadata: dict  # JSON: characters, scene_type, tone, importance
    start_offset: int
    end_offset: int
```

**Story** (`models/story.py`):
```python
class Story(Base):
    id: int
    user_id: int
    title: str
    genre: str
    tone: str
    pov: str
    tense: str
    language: str
    target_word_count: int
```

**Character** (`models/character.py`):
```python
class Character(Base):
    id: int
    story_id: int
    name: str
    description: str
    personality: str
    backstory: str
    voice: str
    is_main: bool
```

## 9) Summary

The backend implements four key features through well-structured services:

1. **RAG Memory**: `MemoryService` with dual storage and semantic retrieval
2. **Token Control**: Configurable per-feature limits in `GeminiService` and `config.py`
3. **Story Branching**: Parallel generation in `ai_generation.py` with tone variation
4. **Autosave**: Background embedding via `ChapterService` and FastAPI background tasks

Architecture benefits:
- Clean separation of concerns (routes → services → data)
- Async-first for performance
- Background tasks for heavy operations
- Environment-based configuration
- Type safety with Pydantic models

- SQLAlchemy async sessions
- CRUD services per model

## 4) Background Tasks

- Chapter embedding updates
- Narrative Codex updates after chapter edits

## 5) Error Handling

- HTTP exceptions with explicit status codes
- Logging for API errors and AI failures
