from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any

class DBInterface(ABC):
    """
    Abstract Base Class for Database operations.
    Allows switching between Supabase, Local DB, or Mock DB.
    """

    @abstractmethod
    def create_book(self, title: str) -> Dict[str, Any]:
        """Creates a new book entry."""
        pass

    @abstractmethod
    def get_book(self, book_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves book metadata."""
        pass

    @abstractmethod
    def update_book_status(self, book_id: str, status: str) -> None:
        """Updates the status of a book."""
        pass

    @abstractmethod
    def save_outline(self, book_id: str, content: str, notes_before: str) -> Dict[str, Any]:
        """Saves a generated outline."""
        pass

    @abstractmethod
    def get_outline(self, book_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves the outline for a book."""
        pass

    @abstractmethod
    def update_outline_status(self, outline_id: str, status: str, notes_after: Optional[str] = None) -> None:
        """Updates outline status and adds feedback notes."""
        pass

    @abstractmethod
    def save_chapter(self, book_id: str, chapter_number: int, title: str, content: str, summary: str) -> Dict[str, Any]:
        """Saves a generated chapter (Legacy/Update)."""
        pass

    @abstractmethod
    def init_chapter(self, book_id: str, chapter_number: int, title: str) -> Dict[str, Any]:
        """Initializes a chapter placeholder in 'planned' status."""
        pass

    @abstractmethod
    def update_chapter_notes(self, book_id: str, chapter_number: int, notes: str) -> None:
        """Updates notes for a chapter."""
        pass

    @abstractmethod
    def reset_chapter_status(self, book_id: str, chapter_number: int, status: str) -> None:
        """Resets chapter status (e.g. to 'planned')."""
        pass

    @abstractmethod
    def get_chapter(self, book_id: str, chapter_number: int) -> Optional[Dict[str, Any]]:
        """Retrieves a specific chapter."""
        pass
    
    @abstractmethod
    def get_all_chapters(self, book_id: str) -> List[Dict[str, Any]]:
        """Retrieves all chapters for a book, ordered by number."""
        pass

    @abstractmethod
    def get_previous_summaries(self, book_id: str, current_chapter_number: int) -> str:
        """Retrieves summaries of all chapters preceding the current one."""
        pass

    @abstractmethod
    def close(self):
        """Closes any underlying connections."""
        pass
