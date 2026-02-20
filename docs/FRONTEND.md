# Frontend Architecture - Portfolio Features

This document covers the frontend implementation for RAG memory, token control, story branching, and autosave features.

## 1) App Router Structure

**Root**: `frontend/src/app`

Key routes for portfolio features:
- `/stories/[id]` - Main story editor with autosave
- `/stories/[id]/characters` - Character management (RAG source)
- `/stories/new` - Story creation

## 2) State Management

Uses **Zustand** for centralized state:

```typescript
// Auth state
interface AuthStore {
  user: User | null;
  isAuthenticated: boolean;
  login: (credentials) => Promise<void>;
  logout: () => void;
}

// Editor state
interface EditorStore {
  currentChapter: Chapter | null;
  unsavedChanges: boolean;
  isSaving: boolean;
  lastSaved: Date | null;
  setUnsavedChanges: (value: boolean) => void;
  setSaving: (value: boolean) => void;
}

// UI state
interface UIStore {
  rightPanelOpen: boolean;
  branchingModalOpen: boolean;
  toggleRightPanel: () => void;
}
```

## 3) API Client

**File**: `frontend/src/lib/api.ts`

Centralized HTTP client with typed methods:

```typescript
// Chapter operations (autosave)
export const api = {
  // Autosave endpoint
  updateChapter: async (chapterId: number, data: {content: string}) => {
    return axios.put(`/api/chapters/${chapterId}/content`, data);
  },
  
  // RAG operations
  embedChapter: async (chapterId: number) => {
    return axios.post('/api/memory/embed-chapter', {chapter_id: chapterId});
  },
  
  searchMemory: async (storyId: number, query: string, topK: number = 5) => {
    return axios.post('/api/memory/search', {
      story_id: storyId,
      query,
      top_k: topK
    });
  },
  
  // Story branching
  generateBranches: async (data: {
    story_id: number;
    chapter_id: number;
    num_branches: number;
    word_target: number;
  }) => {
    return axios.post('/api/ai/branches', data);
  },
  
  selectBranch: async (chapterId: number, preview: string) => {
    return axios.post('/api/ai/branches/select', {
      chapter_id: chapterId,
      selected_preview: preview
    });
  }
};
```

## 4) Story Editor Page

**File**: `frontend/src/app/stories/[id]/page.tsx`

### Autosave Implementation

```typescript
const StoryEditorPage = () => {
  const [unsavedChanges, setUnsavedChanges] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [lastSaved, setLastSaved] = useState<Date | null>(null);
  
  // Manual save handler
  const handleSave = async () => {
    if (!chapter || !editor) return;
    
    setIsSaving(true);
    try {
      const content = editor.getHTML();
      await api.updateChapter(chapter.id, {content});
      
      setUnsavedChanges(false);
      setLastSaved(new Date());
    } catch (error) {
      console.error('Save failed:', error);
    } finally {
      setIsSaving(false);
    }
  };
  
  // Keyboard shortcut (Ctrl/Cmd+S)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        handleSave();
      }
    };
    
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleSave]);
  
  // Auto-save after generation
  const handleGenerate = async () => {
    try {
      const result = await api.generateText({...params});
      editor.commands.insertContent(result.text);
      
      // Automatic save
      await handleSave();
    } catch (error) {
      console.error('Generation failed:', error);
    }
  };
  
  return (
    <div>
      {/* Save indicator */}
      <div className="save-status">
        {isSaving && <span>Saving...</span>}
        {unsavedChanges && <span>Unsaved changes</span>}
        {lastSaved && <span>Last saved: {formatTime(lastSaved)}</span>}
      </div>
      
      {/* Editor component */}
      <StoryEditor
        content={chapter?.content}
        onChange={() => setUnsavedChanges(true)}
      />
      
      {/* Branching modal */}
      <BranchingChoices
        isOpen={branchingModalOpen}
        onClose={() => setBranchingModalOpen(false)}
        storyId={story.id}
        chapterId={chapter?.id}
      />
    </div>
  );
};
```

## 5) TipTap Editor Component

**File**: `frontend/src/components/editor/StoryEditor.tsx`

```typescript
const StoryEditor = ({content, onChange}) => {
  const editor = useEditor({
    extensions: [
      StarterKit,
      Placeholder,
      CharacterCount,
      Typography,
      Highlight,
      TextStyle,
      FontFamily,
      ResizableImage
    ],
    content,
    onUpdate: ({editor}) => {
      const html = editor.getHTML();
      onChange(html);  // Triggers unsaved changes flag
    }
  });
  
  return (
    <div className="editor-container">
      <EditorToolbar editor={editor} />
      <EditorContent editor={editor} />
      <div className="editor-footer">
        <span>{editor?.storage.characterCount.words()} words</span>
      </div>
    </div>
  );
};
```

## 6) Branching Choices Component

**File**: `frontend/src/components/features/BranchingChoices.tsx` (233 lines)

### Implementation

```typescript
interface Branch {
  title: string;
  description: string;
  tone: string;
  preview: string;  // Actual story prose
}

const BranchingChoices = ({isOpen, onClose, storyId, chapterId}) => {
  const [branches, setBranches] = useState<Branch[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedBranch, setSelectedBranch] = useState<Branch | null>(null);
  
  // Generate branches
  const handleGenerate = async () => {
    setLoading(true);
    try {
      const response = await api.generateBranches({
        story_id: storyId,
        chapter_id: chapterId,
        num_branches: 3,
        word_target: 150
      });
      
      setBranches(response.data.branches);
    } catch (error) {
      console.error('Branch generation failed:', error);
    } finally {
      setLoading(false);
    }
  };
  
  // Select and commit branch
  const handleSelect = async (branch: Branch) => {
    try {
      await api.selectBranch(chapterId, branch.preview);
      
      // Refresh chapter content
      // Trigger re-embedding in background
      onClose();
    } catch (error) {
      console.error('Branch selection failed:', error);
    }
  };
  
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent>
        <h2>Choose Your Story Path</h2>
        
        {!branches.length && (
          <Button onClick={handleGenerate} disabled={loading}>
            {loading ? 'Generating...' : 'Generate Branches'}
          </Button>
        )}
        
        <div className="branches-grid">
          {branches.map((branch, index) => (
            <div
              key={index}
              className={`branch-card ${selectedBranch === branch ? 'selected' : ''}`}
              onClick={() => setSelectedBranch(branch)}
            >
              <div className="branch-tone">{branch.tone}</div>
              <h3>{branch.title}</h3>
              <p className="branch-description">{branch.description}</p>
              <div className="branch-preview">{branch.preview}</div>
            </div>
          ))}
        </div>
        
        {selectedBranch && (
          <Button onClick={() => handleSelect(selectedBranch)}>
            Choose This Path
          </Button>
        )}
      </DialogContent>
    </Dialog>
  );
};
```

### UI/UX Features
- **Visual differentiation**: Each branch card shows tone badge
- **Preview display**: Full prose preview, not just summary
- **Selection state**: Highlighted card on selection
- **Loading states**: Spinner during generation
- **Responsive grid**: 2-3 columns depending on viewport

## 7) RAG Integration (Background)

RAG operates transparently in the backend, but frontend can:

1. **Trigger embedding** after major edits:
```typescript
const handleMajorEdit = async () => {
  await api.updateChapter(chapterId, {content});
  // Optionally trigger immediate embedding
  await api.embedChapter(chapterId);
};
```

2. **Display context sources** (future enhancement):
```typescript
const [ragContext, setRagContext] = useState(null);

const fetchContext = async () => {
  const context = await api.getContext(storyId);
  setRagContext(context);
};

// Show in side panel what RAG retrieved
<div className="rag-context">
  <h3>Retrieved Context</h3>
  {ragContext?.chapter_chunks.map(chunk => (
    <div key={chunk.id}>
      <span className="source">[Previous Scene]</span>
      <p>{chunk.content}</p>
      <span className="score">Relevance: {chunk.score}</span>
    </div>
  ))}
</div>
```

## 8) Token Control Display

Token limits can be shown to users for transparency:

```typescript
const TokenBudget = ({feature}: {feature: string}) => {
  const limits = {
    'story_generation': 800,
    'branching': 300,
    'recap': 800,
    'rewrite': 600,
    'dialogue': 400
  };
  
  return (
    <div className="token-info">
      <InfoIcon />
      <span>Max response: ~{limits[feature]} tokens</span>
    </div>
  );
};
```

## 9) Layout Components

### Sidebar (`components/layout/Sidebar.tsx`)
- Story navigation
- Chapter list
- Character list
- Quick access to features

### RightPanel (`components/layout/RightPanel.tsx`)
- AI generation controls
- Branch generation trigger
- RAG search (optional)
- Quick actions

### TopBar (`components/layout/TopBar.tsx`)
- Save button (manual trigger)
- Save status indicator
- Story settings
- Preview mode toggle

## 10) Summary

The frontend implements four portfolio features through:

1. **Autosave**: Keyboard shortcuts + post-generation saves + change detection
2. **Branching**: Modal component with parallel branch display and selection
3. **RAG**: Transparent backend integration with optional frontend visibility
4. **Token Control**: Backend-enforced limits with optional UI display

**Architecture Benefits**:
- Centralized API client for all HTTP calls
- Zustand for predictable state management
- Component-based modular structure
- Type safety with TypeScript
- Responsive and accessible UI components
