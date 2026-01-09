import sqlite3
import json
import uuid
from typing import Optional, List, Dict, Any
from .interface import DBInterface
import datetime

class LocalDB(DBInterface):
    def __init__(self, db_path="local.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id TEXT PRIMARY KEY,
                title TEXT,
                status TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS outlines (
                id TEXT PRIMARY KEY,
                book_id TEXT,
                content TEXT,
                notes_before TEXT,
                notes_after TEXT,
                status TEXT,
                created_at TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chapters (
                id TEXT PRIMARY KEY,
                book_id TEXT,
                chapter_number INTEGER,
                title TEXT,
                content TEXT,
                summary TEXT,
                status TEXT,
                UNIQUE(book_id, chapter_number)
            )
        """)
        self.conn.commit()

    def create_book(self, title: str) -> Dict[str, Any]:
        book_id = str(uuid.uuid4())
        self.conn.execute("INSERT INTO books (id, title, status) VALUES (?, ?, ?)", (book_id, title, "planning"))
        self.conn.commit()
        return {"id": book_id, "title": title, "status": "planning"}

    def get_book(self, book_id: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM books WHERE id = ?", (book_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def update_book_status(self, book_id: str, status: str) -> None:
        self.conn.execute("UPDATE books SET status = ? WHERE id = ?", (status, book_id))
        self.conn.commit()

    def save_outline(self, book_id: str, content: str, notes_before: str) -> Dict[str, Any]:
        outline_id = str(uuid.uuid4())
        self.conn.execute("""
            INSERT INTO outlines (id, book_id, content, notes_before, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (outline_id, book_id, content, notes_before, "review_needed", datetime.datetime.now()))
        self.conn.commit()
        return {"id": outline_id, "book_id": book_id, "content": content}

    def get_outline(self, book_id: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM outlines WHERE book_id = ? ORDER BY created_at DESC LIMIT 1", (book_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def update_outline_status(self, outline_id: str, status: str, notes_after: Optional[str] = None) -> None:
        if notes_after:
            self.conn.execute("UPDATE outlines SET status = ?, notes_after = ? WHERE id = ?", (status, notes_after, outline_id))
        else:
            self.conn.execute("UPDATE outlines SET status = ? WHERE id = ?", (status, outline_id))
        self.conn.commit()

    def save_chapter(self, book_id: str, chapter_number: int, title: str, content: str, summary: str) -> Dict[str, Any]:
        # Handle both insert (if not initialized) and update (if planned)
        try:
            # Check if exists
            cur = self.conn.execute("SELECT id FROM chapters WHERE book_id=? AND chapter_number=?", (book_id, chapter_number))
            row = cur.fetchone()
            if row:
                self.conn.execute("""
                    UPDATE chapters SET title=?, content=?, summary=?, status=? WHERE book_id=? AND chapter_number=?
                """, (title, content, summary, "generated", book_id, chapter_number))
                return {"id": row['id']}
            else:
                chapter_id = str(uuid.uuid4())
                self.conn.execute("""
                    INSERT INTO chapters (id, book_id, chapter_number, title, content, summary, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (chapter_id, book_id, chapter_number, title, content, summary, "generated"))
                return {"id": chapter_id}
        except Exception as e:
            print(f"DB Error: {e}")
            return {}
        self.conn.commit()

    def init_chapter(self, book_id: str, chapter_number: int, title: str) -> Dict[str, Any]:
        chapter_id = str(uuid.uuid4())
        try:
            self.conn.execute("""
                INSERT INTO chapters (id, book_id, chapter_number, title, status)
                VALUES (?, ?, ?, ?, ?)
            """, (chapter_id, book_id, chapter_number, title, "planned"))
            self.conn.commit()
            return {"id": chapter_id}
        except sqlite3.IntegrityError:
             return {} # Already exists

    def update_chapter_notes(self, book_id: str, chapter_number: int, notes: str) -> None:
        self.conn.execute("UPDATE chapters SET notes = ? WHERE book_id = ? AND chapter_number = ?", 
                          (notes, book_id, chapter_number))
        self.conn.commit()

    def reset_chapter_status(self, book_id: str, chapter_number: int, status: str) -> None:
         self.conn.execute("UPDATE chapters SET status = ? WHERE book_id = ? AND chapter_number = ?", 
                          (status, book_id, chapter_number))
         self.conn.commit()

    def get_chapter(self, book_id: str, chapter_number: int) -> Optional[Dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM chapters WHERE book_id = ? AND chapter_number = ?", (book_id, chapter_number))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_all_chapters(self, book_id: str) -> List[Dict[str, Any]]:
        cur = self.conn.execute("SELECT * FROM chapters WHERE book_id = ? ORDER BY chapter_number", (book_id,))
        return [dict(row) for row in cur.fetchall()]

    def get_previous_summaries(self, book_id: str, current_chapter_number: int) -> str:
        cur = self.conn.execute("""
            SELECT chapter_number, title, summary FROM chapters 
            WHERE book_id = ? AND chapter_number < ? ORDER BY chapter_number
        """, (book_id, current_chapter_number))
        summaries = []
        for row in cur.fetchall():
            summaries.append(f"Chapter {row['chapter_number']} ({row['title']}): {row['summary']}")
        return "\n\n".join(summaries)

    def close(self):
        if self.conn:
            self.conn.close()
