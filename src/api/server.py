from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import uuid

# Import our core modules
from src.db.supabase_db import SupabaseDB
from src.db.local_db import LocalDB
from src.llm.openai_llm import OpenAILLM
from src.llm.mock_llm import MockLLM
from src.core.workflow import BookGenerationWorkflow
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Book Generation API")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize System
# Logic to select DB/LLM same as main.py
if os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_KEY"):
    try:
        db = SupabaseDB()
        print("API: Connected to Supabase.")
    except:
        db = LocalDB("local_app.db")
        print("API: Fallback to LocalDB.")
else:
    db = LocalDB("local_app.db")
    print("API: Using LocalDB.")

if os.environ.get("OPENAI_API_KEY"):
    llm = OpenAILLM()
    print("API: Using OpenAI LLM.")
else:
    llm = MockLLM()
    print("API: Using Mock LLM.")

workflow = BookGenerationWorkflow(db, llm)

# Pydantic Models
class CreateBookRequest(BaseModel):
    title: str
    notes: Optional[str] = ""

class ReviewOutlineRequest(BaseModel):
    approved: bool
    notes: Optional[str] = ""

class BookResponse(BaseModel):
    id: str
    title: str
    status: str
    outline: Optional[Dict[str, Any]] = None
    chapters: List[Dict[str, Any]] = []

# Endpoints

@app.post("/books", response_model=Dict[str, str])
async def create_book(req: CreateBookRequest, background_tasks: BackgroundTasks):
    """Start a new book and trigger outline generation."""
    try:
        book_id = workflow.start_book_project(req.title)
        # Run outline generation in background to not block UI
        background_tasks.add_task(workflow.process_outline_stage, book_id, req.notes)
        return {"id": book_id, "message": "Book started. Outline generation executing in background."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/books/{book_id}", response_model=BookResponse)
async def get_book(book_id: str):
    """Get full book state."""
    book = db.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    outline = db.get_outline(book_id)
    # Parse outline content if it exists and is a string (Supabase might return dict if JSON type, but we store as text mostly)
    if outline and isinstance(outline.get('content'), str):
        import json
        try:
            outline['parsed_content'] = json.loads(outline['content'])
        except:
            outline['parsed_content'] = outline['content'] # Fallback
            
    chapters = db.get_all_chapters(book_id)
    
    return {
        "id": book['id'],
        "title": book['title'],
        "status": book['status'],
        "outline": outline,
        "chapters": chapters
    }

@app.post("/books/{book_id}/outline/review")
async def review_outline(book_id: str, req: ReviewOutlineRequest):
    """Submit review for outline."""
    workflow.review_outline(book_id, req.approved, req.notes)
    return {"message": "Review submitted."}

@app.post("/books/{book_id}/chapters/generate")
async def generate_chapter(book_id: str, background_tasks: BackgroundTasks):
    """Trigger generation of the next chapter."""
    background_tasks.add_task(workflow.generate_next_chapter, book_id)
    return {"message": "Chapter generation started in background."}

@app.post("/books/{book_id}/chapters/generate-all")
async def generate_all_chapters(book_id: str, background_tasks: BackgroundTasks):
    """Trigger generation of ALL remaining chapters."""
    background_tasks.add_task(workflow.generate_remaining_chapters, book_id)
    return {"message": "Bulk generation started in background."}

class ChapterNotesRequest(BaseModel):
    notes: str

@app.post("/books/{book_id}/chapters/{chapter_number}/notes")
async def update_chapter_notes(book_id: str, chapter_number: int, req: ChapterNotesRequest):
    """Updates notes for a planned chapter."""
    db.update_chapter_notes(book_id, chapter_number, req.notes)
    return {"message": "Notes updated."}

@app.post("/books/{book_id}/chapters/{chapter_number}/regenerate")
async def regenerate_chapter(book_id: str, chapter_number: int, req: ChapterNotesRequest, background_tasks: BackgroundTasks):
    """Regenerates a specific chapter."""
    # 1. Reset Status and Update Notes
    workflow.regenerate_chapter(book_id, chapter_number, req.notes)
    
    # 2. Trigger Generation (Optionally specific chapter, or just next available)
    # The workflow's 'generate_next_chapter' picks the first 'planned' one. 
    # Since we just marked this one 'planned', it (or a lower number) will be picked.
    # To be safe, we call generate_next_chapter.
    background_tasks.add_task(workflow.generate_next_chapter, book_id)
    return {"message": "Chapter queued for regeneration."}

@app.get("/books/{book_id}/compile")
async def compile_book(book_id: str):
    """Get compiled text."""
    text = workflow.compile_book(book_id)
    return {"content": text}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
