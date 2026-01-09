from typing import List, Dict, Any, Optional
from ..db.interface import DBInterface
from ..llm.interface import LLMInterface
import json

class BookGenerationWorkflow:
    def __init__(self, db: DBInterface, llm: LLMInterface):
        self.db = db
        self.llm = llm

    def start_book_project(self, title: str) -> str:
        """Starts a new book project."""
        book = self.db.create_book(title)
        print(f"Created book: {book['title']} (ID: {book['id']})")
        return book['id']

    def process_outline_stage(self, book_id: str, notes_before: str):
        """Generates or Regenerates the outline."""
        book = self.db.get_book(book_id)
        if not book:
            raise ValueError("Book not found")
        
        print(f"Generating outline for '{book['title']}' with notes: {notes_before}...")
        
        # Generator
        outline_content = self.llm.generate_outline(book['title'], notes_before)
        
        # Save
        self.db.save_outline(book_id, outline_content, notes_before)
        self.db.update_book_status(book_id, "outline_generated")
        print("Outline generated and saved. Status: Review Needed.")

    def review_outline(self, book_id: str, approved: bool, notes_feedback: str = ""):
        """
        Handles the review of an outline.
        """
        outline = self.db.get_outline(book_id)
        if not outline: return

        if approved:
            print("Outline approved. Initializing chapters...")
            self.db.update_outline_status(outline['id'], "approved", notes_feedback)
            self.db.update_book_status(book_id, "writing")
            
            # Initialize chapters in DB
            parsed_chapters = self.parse_outline_chapters(outline['content'])
            for ch in parsed_chapters:
                self.db.init_chapter(book_id, ch['number'], ch['title'])
                
        else:
            print(f"Outline received feedback: {notes_feedback}. Needs regeneration.")
            self.db.update_outline_status(outline['id'], "needs_regenerating", notes_feedback)
            self.process_outline_stage(book_id, notes_feedback)

    def parse_outline_chapters(self, outline_content: str) -> List[Dict[str, Any]]:
        # ... (Same as before, omitted for brevity if no change needed, but tool replaces contiguous block)
        # Re-including function for context if easier, or just assume it's there. 
        # Since I need to replace 'review_outline' and 'generate_next_chapter', and 'parse' is between them, I should include it or start a new block.
        # I'll effectively skip 'parse' change, just `review_outline` change handled above, now `generate`.
        pass 

    # Oops, tool requires one contiguous block or multiple chunks. 
    # I will split this into two chunks for `review_outline` and `generate_next_chapter`.

    def parse_outline_chapters(self, outline_content: str) -> List[Dict[str, Any]]:
        """
        Parses the JSON outline to extract chapters.
        """
        try:
            data = json.loads(outline_content)
            chapters = data.get("chapters", [])
            # Normalize keys just in case
            parsed_chapters = []
            for ch in chapters:
                parsed_chapters.append({
                    "number": ch.get("number"),
                    "title": ch.get("title", f"Chapter {ch.get('number')}")
                })
            return parsed_chapters
        except json.JSONDecodeError:
            print("Error: Outline is not valid JSON. Fallback to raw text logic?")
            return []

    def generate_next_chapter(self, book_id: str):
        """
        Finds the next 'planned' chapter and generates it.
        """
        outline = self.db.get_outline(book_id)
        if not outline or outline.get('status') != 'approved':
            print("Outline not ready/approved.")
            return False

        # Finds the first chapter with status 'planned'
        all_chapters = self.db.get_all_chapters(book_id)
        target_chapter = None
        for ch in all_chapters:
            if ch.get('status') == 'planned':
                target_chapter = ch
                break
        
        if not target_chapter:
            print("No pending chapters found.")
            # Verify if all completed or just none planned (e.g. if pre-population failed)
            if all_chapters and all_chapters[-1]['status'] in ('generated', 'completed'):
                 self.db.update_book_status(book_id, "completed")
            return False

        next_number = target_chapter['chapter_number']
        title = target_chapter['title']
        user_notes = target_chapter.get('notes', "")
        
        print(f"Generating Chapter {next_number}: {title}...")
        
        # 1. Researching
        self.db.reset_chapter_status(book_id, next_number, "researching")
        print(f"  [1/4] Researching topic: {title}")
        
        research_context = ""
        try:
            from ..utils.researcher import Researcher
            book = self.db.get_book(book_id) # Fetch book for title context
            researcher = Researcher()
            query = f"{book['title']} {title} facts details"
            research_context = researcher.search_topic(query)
            print(f"  > Found {len(research_context)} chars of research data.")
        except Exception as e:
            print(f"  ! Research warning: {e}")

        # Gather Context
        previous_summaries = self.db.get_previous_summaries(book_id, next_number)
        
        # Combine summaries + research + user notes
        full_context_for_llm = f"{previous_summaries}\n\n[RESEARCH DATA]:\n{research_context}\n\n[USER NOTES]:\n{user_notes}"
        
        # 2. Writing
        self.db.reset_chapter_status(book_id, next_number, "writing")
        print(f"  [2/4] Sending prompt to LLM (Writing)...")
        
        # LLM Generation
        content = self.llm.generate_chapter(title, outline['content'], full_context_for_llm)
        print(f"  > content generated ({len(content)} chars).")

        # 3. Summarizing
        self.db.reset_chapter_status(book_id, next_number, "summarizing")
        print(f"  [3/4] Summarizing chapter...")
        
        summary = self.llm.summarize_chapter(content)
        
        # 4. Saving
        # Save (Update existing row)
        self.db.save_chapter(book_id, next_number, title, content, summary)
        print(f"  [4/4] Chapter {next_number} saved and marked generated.")
        return True

    def regenerate_chapter(self, book_id: str, chapter_number: int, notes: str):
        """
        Resets a chapter's status to 'planned' and updates notes, triggering re-generation next time 'generate' is called.
        """
        print(f"Flagging Chapter {chapter_number} for regeneration with notes: {notes}")
        self.db.update_chapter_notes(book_id, chapter_number, notes)
        self.db.reset_chapter_status(book_id, chapter_number, "planned")
        
        # Optionally, we could immediately call generate_next_chapter here if we wanted auto-start.
        # But user might want to queue updates. Let's let the frontend call 'generate' after this API return.

    def generate_remaining_chapters(self, book_id: str):
        """Continuously generates chapters until completion."""
        print(f"Starting bulk generation for book {book_id}...")
        while True:
            generated = self.generate_next_chapter(book_id)
            if not generated:
                break

    # def compile_book(self, book_id: str) -> str:
    #     """Compiles all chapters into a single text block (simulating file)."""
    #     book = self.db.get_book(book_id)
    #     chapters = self.db.get_all_chapters(book_id)
        
    #     full_text = f"# {book['title']}\n\n"
    #     for ch in chapters:
    #         # full_text += f"\n\n## Chapter {ch['chapter_number']}: {ch['title']}\n\n"
    #         full_text += ch['content']
            
    #     return full_text
    def compile_book(self, book_id: str) -> str:
        """Compiles all chapters into a single text block (simulating file)."""
        book = self.db.get_book(book_id)
        chapters = self.db.get_all_chapters(book_id)
    
        full_text = f"# {book['title']}\n\n"
        compilation_count = 0
        for ch in chapters:
            if compilation_count > 0:
                full_text += f"\n\n## Chapter {ch['chapter_number']}: {ch['title']}\n\n"
            full_text += ch['content']
            compilation_count += 1
        
        return full_text
