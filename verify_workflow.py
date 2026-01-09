from src.db.local_db import LocalDB
from src.llm.mock_llm import MockLLM
from src.core.workflow import BookGenerationWorkflow
import os

def run_verification():
    print("Starting Verification Workflow...")
    
    # Setup
    if os.path.exists("local_test.db"):
        os.remove("local_test.db")
        
    db = LocalDB("local_test.db")
    llm = MockLLM()
    workflow = BookGenerationWorkflow(db, llm)
    
    # 1. Start Book
    print("\n--- Step 1: Start Book ---")
    book_id = workflow.start_book_project("The Automation Age")
    
    # 2. Generate Outline
    print("\n--- Step 2: Generate Outline ---")
    workflow.process_outline_stage(book_id, "Focus on AI and future of work.")
    
    # Verify Status
    outline = db.get_outline(book_id)
    assert outline['status'] == 'review_needed'
    print(">> Outline generated successfully.")
    
    # 3. Review Outline (Simulate User Approval)
    print("\n--- Step 3: Approve Outline ---")
    workflow.review_outline(book_id, approved=True)
    outline = db.get_outline(book_id)
    assert outline['status'] == 'approved'
    print(">> Outline approved.")
    
    # 4. Generate Chapter 1
    print("\n--- Step 4: Generate Chapter 1 ---")
    workflow.generate_next_chapter(book_id)
    chapters = db.get_all_chapters(book_id)
    assert len(chapters) == 1
    print(">> Chapter 1 generated.")
    
    # 5. Generate Chapter 2 (checking context)
    print("\n--- Step 5: Generate Chapter 2 ---")
    workflow.generate_next_chapter(book_id)
    chapters = db.get_all_chapters(book_id)
    assert len(chapters) == 2
    print(">> Chapter 2 generated.")
    
    # 6. Compile
    print("\n--- Step 6: Compile ---")
    text = workflow.compile_book(book_id)
    assert "The Automation Age" in text
    assert "Chapter 1" in text
    assert "Chapter 2" in text
    print(">> Compilation successful.")
    
    # Teardown
    db.close() # Ensure connection is closed
    if os.path.exists("local_test.db"):
        os.remove("local_test.db")
        
    print("\nVERIFICATION PASSED!")

if __name__ == "__main__":
    run_verification()
