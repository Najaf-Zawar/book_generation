import sys
import argparse
from src.db.supabase_db import SupabaseDB
from src.llm.openai_llm import OpenAILLM
from src.llm.mock_llm import MockLLM
from src.core.workflow import BookGenerationWorkflow
from dotenv import load_dotenv
import os

def main():
    load_dotenv()
    
    # DB Selection
    try:
        db = SupabaseDB()
        print("Connected to Supabase.")
    except Exception as e:
        print(f"DB Error: {e}. (Ensure .env has SUPABASE credentials)")
        return

    # LLM Selection
    if os.environ.get("OPENAI_API_KEY"):
        llm = OpenAILLM()
        print("Using OpenAI LLM.")
    else:
        llm = MockLLM()
        print("Using MOCK LLM (OPENAI_API_KEY not found).")
    
    workflow = BookGenerationWorkflow(db, llm)

    parser = argparse.ArgumentParser(description="Book Generation Automation")
    subparsers = parser.add_subparsers(dest="command")

    # Start Project
    start_parser = subparsers.add_parser("start", help="Start a new book project")
    start_parser.add_argument("title", type=str, help="Book Title")
    start_parser.add_argument("--notes", type=str, default="General notes", help="Initial notes")

    # Review Outline
    review_parser = subparsers.add_parser("review-outline", help="Review generated outline")
    review_parser.add_argument("book_id", type=str)
    review_parser.add_argument("--approve", action="store_true", help="Approve the outline")
    review_parser.add_argument("--notes", type=str, default="", help="Feedback notes")

    # Generate Next Chapter
    gen_parser = subparsers.add_parser("generate-chapter", help="Generate the next chapter")
    gen_parser.add_argument("book_id", type=str)

    # Compile
    compile_parser = subparsers.add_parser("compile", help="Compile final book")
    compile_parser.add_argument("book_id", type=str)

    args = parser.parse_args()

    if args.command == "start":
        book_id = workflow.start_book_project(args.title)
        workflow.process_outline_stage(book_id, args.notes)
        print(f"Book started. ID: {book_id}")

    elif args.command == "review-outline":
        workflow.review_outline(args.book_id, args.approve, args.notes)

    elif args.command == "generate-chapter":
        workflow.generate_next_chapter(args.book_id)

    elif args.command == "compile":
        text = workflow.compile_book(args.book_id)
        filename = f"output_{args.book_id}.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Compiled to {filename}")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
