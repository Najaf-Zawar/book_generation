from abc import ABC, abstractmethod

class LLMInterface(ABC):
    @abstractmethod
    def generate_outline(self, title: str, notes: str) -> str:
        """Generates an outline based on title and user notes."""
        pass

    @abstractmethod
    def generate_chapter(self, title: str, outline: str, chapter_summaries: str, notes: str = "") -> str:
        """Generates a chapter based on context."""
        pass

    @abstractmethod
    def summarize_chapter(self, content: str) -> str:
        """Creates a summary of the chapter provided."""
        pass
