# AI Book Generator

An intelligent system for generating structured books using AI, featuring a comprehensive workflow from outline creation to chapter generation and review.

## Features

-   **Outline Generation**: detailed book outlines based on your topic.
-   **Review System**: Accept, reject, or regenerate outlines with specific feedback.
-   **Chapter Generation**: Generates chapters content sequentially, maintaining context.
-   **Inline Editing & Regeneration**: Edit chapter notes and regenerate specific chapters if they don't meet your needs.
-   **Stage-based UI**: visual progress tracking through Outline, Chapter Generation, and Export stages.
-   **Markdown Export**: Download the complete book as a formatted Markdown file.

## Prerequisites

-   Python 3.11+
-   OpenAI API Key
-   Supabase Account (for database)

## Setup

1.  **Clone the repository** https://github.com/Najaf-Zawar/book_generation.git

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **Environment Configuration**:
    Copy `.env.example` to `.env` and fill in your credentials:
    ```bash
    cp .env.example .env
    ```
    -   `OPENAI_API_KEY`: Your OpenAI API key.
    -   `SUPABASE_URL`: Your Supabase project URL.
    -   `SUPABASE_KEY`: Your Supabase public/anon key.

4.  **Database Setup**:
    Initialize your Supabase database with the provided schema:
    -   Run the SQL commands from `schema.sql` in your Supabase SQL Editor.

## Running the Application

1.  **Start the Backend Server**:
    The backend runs on FastAPI. Start it from the root directory:
    ```bash
    python -m src.api.server
    ```
    The API will be available at `http://127.0.0.1:8000`.

2.  **Launch the Frontend**:
    Open `frontend/index.html` in your web browser.
    
    *Note: For the best experience, use a simple HTTP server to serve the frontend, though opening the file directly works in many cases.*
    ```bash
    # Optional: Serve frontend with python
    cd frontend
    python -m http.server 3000
    # Then open http://localhost:3000
    ```

## Usage Workflow

1.  **Create Project**: Enter a book title and optional initial notes.
2.  **Generate Outline**: The AI will propose a structure. Review it, approve it, or request changes.
3.  **Generate Chapters**:
    -   Use the "Generate Next Chapter" button to proceed sequentially.
    -   View status updates (Researching, Writing, Summarizing).
    -   Expand generated chapters to read them formatted in Markdown.
    -   If a chapter needs improvement, add notes in the "Regenerate" section and click the regenerate button.
4.  **Export**: Once satisfied, download the compiled book.

## Project Structure

-   `src/`: Backend source code (API, Workflow logic, LLM integration).
-   `frontend/`: HTML/CSS/JS for the user interface.
-   `schema.sql`: Database schema definitions.
-   `main.py`: Entry point for CLI/testing (optional usage).
