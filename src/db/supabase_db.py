import os
from typing import Optional, List, Dict, Any
from supabase import create_client, Client
from dotenv import load_dotenv
from .interface import DBInterface

# Load env variables (in case not already loaded)
load_dotenv()

class SupabaseDB(DBInterface):
    def __init__(self):
        url: str = os.environ.get("SUPABASE_URL")
        key: str = os.environ.get("SUPABASE_KEY")
        if not url or not key:
            raise ValueError("Supabase URL and Key must be set in environment variables.")
        self.client: Client = create_client(url, key)

    def create_book(self, title: str) -> Dict[str, Any]:
        data = {"title": title, "status": "planning"}
        response = self.client.table("books").insert(data).execute()
        # Supabase returns a response object with .data
        if response.data:
            return response.data[0]
        raise Exception(f"Failed to create book: {response}")

    def get_book(self, book_id: str) -> Optional[Dict[str, Any]]:
        response = self.client.table("books").select("*").eq("id", book_id).execute()
        if response.data:
            return response.data[0]
        return None

    def update_book_status(self, book_id: str, status: str) -> None:
        self.client.table("books").update({"status": status}).eq("id", book_id).execute()

    def save_outline(self, book_id: str, content: str, notes_before: str) -> Dict[str, Any]:
        # Check if outline exists? 
        # For simplicity, we assume one outline per book. Upsert logic might be better but insert is fine for new.
        data = {
            "book_id": book_id,
            "content": content,
            "notes_before": notes_before,
            "status": "review_needed"
        }
        response = self.client.table("outlines").insert(data).execute()
        if response.data:
            return response.data[0]
        raise Exception(f"Failed to save outline: {response}")

    def get_outline(self, book_id: str) -> Optional[Dict[str, Any]]:
        # Get the latest outline for the book
        response = self.client.table("outlines").select("*").eq("book_id", book_id).order("created_at", desc=True).limit(1).execute()
        if response.data:
            return response.data[0]
        return None

    def update_outline_status(self, outline_id: str, status: str, notes_after: Optional[str] = None) -> None:
        data = {"status": status}
        if notes_after:
            data["notes_after"] = notes_after
        self.client.table("outlines").update(data).eq("id", outline_id).execute()

    def save_chapter(self, book_id: str, chapter_number: int, title: str, content: str, summary: str) -> Dict[str, Any]:
        data = {
            "book_id": book_id,
            "chapter_number": chapter_number,
            "title": title,
            "content": content,
            "summary": summary,
            "status": "generated" 
        }
        response = self.client.table("chapters").upsert(data, on_conflict="book_id, chapter_number").execute()
        if response.data:
            return response.data[0]
        return {}

    def init_chapter(self, book_id: str, chapter_number: int, title: str) -> Dict[str, Any]:
        data = {
            "book_id": book_id,
            "chapter_number": chapter_number,
            "title": title,
            "status": "planned"
        }
        # Ignore if exists
        response = self.client.table("chapters").upsert(data, on_conflict="book_id, chapter_number", ignore_duplicates=True).execute()
        return {}

    def update_chapter_notes(self, book_id: str, chapter_number: int, notes: str) -> None:
        self.client.table("chapters").update({"notes": notes}).eq("book_id", book_id).eq("chapter_number", chapter_number).execute()

    def reset_chapter_status(self, book_id: str, chapter_number: int, status: str) -> None:
        self.client.table("chapters").update({"status": status}).eq("book_id", book_id).eq("chapter_number", chapter_number).execute()

    def get_chapter(self, book_id: str, chapter_number: int) -> Optional[Dict[str, Any]]:
        response = self.client.table("chapters").select("*").eq("book_id", book_id).eq("chapter_number", chapter_number).execute()
        if response.data:
            return response.data[0]
        return None
    
    def get_all_chapters(self, book_id: str) -> List[Dict[str, Any]]:
        response = self.client.table("chapters").select("*").eq("book_id", book_id).order("chapter_number").execute()
        return response.data if response.data else []

    def get_previous_summaries(self, book_id: str, current_chapter_number: int) -> str:
        # Get all chapters with number < current_chapter_number
        response = self.client.table("chapters").select("chapter_number, title, summary")\
            .eq("book_id", book_id)\
            .lt("chapter_number", current_chapter_number)\
            .order("chapter_number")\
            .execute()
        
        summaries = []
        if response.data:
            for ch in response.data:
                summaries.append(f"Chapter {ch['chapter_number']} ({ch['title']}): {ch['summary']}")
        
        return "\n\n".join(summaries)

    def close(self):
        pass # Supabase client is HTTP-based, no persistent connection to close usually
