import os
import openai
from dotenv import load_dotenv
from .interface import LLMInterface

load_dotenv()

class OpenAILLM(LLMInterface):
    def __init__(self, model: str = "gpt-4o-mini"):
        self.api_key = os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            # We don't raise error immediately to allow class instantiation 
            # (e.g., if checking for key later or just loading module)
            print("Warning: OPENAI_API_KEY not found.")
        else:
            openai.api_key = self.api_key
        self.model = model

    def generate_outline(self, title: str, notes: str) -> str:
        if not self.api_key:
            raise ValueError("OpenAI API Key is missing.")
        
        system_prompt = "You are an expert book editor. Output a JSON object with keys: 'title' (string) and 'chapters' (list of objects with 'number', 'title', 'summary')."
        user_prompt = f"Title: {title}\nNotes/Context: {notes}\n\nCreate a detailed outline."

        response = openai.chat.completions.create(
            model="gpt-4o-mini", # Force model that supports JSON mode if needed, or stick to self.model if capable
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"}
        )
        return response.choices[0].message.content

    def generate_chapter(self, title: str, outline: str, chapter_summaries: str, notes: str = "") -> str:
        if not self.api_key:
            raise ValueError("OpenAI API Key is missing.")

        system_prompt = "You are a best-selling author. Write engaging, high-quality book chapters."
        user_prompt = f"""
        Current Chapter Title: {title}
        
        Book Outline:
        {outline}
        
        Previous Chapter Summaries:
        {chapter_summaries}
        
        Specific Notes for this Chapter:
        {notes}
        
        Write the full content for this chapter now.
        """

        response = openai.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )
        return response.choices[0].message.content

    def summarize_chapter(self, content: str) -> str:
        if not self.api_key:
            raise ValueError("OpenAI API Key is missing.")

        system_prompt = "Summarize the following text concisely, retaining key plot points and facts."
        user_prompt = f"Text to summarize:\n{content}"

        response = openai.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )
        return response.choices[0].message.content
