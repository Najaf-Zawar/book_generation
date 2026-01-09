from duckduckgo_search import DDGS
import json

class Researcher:
    def __init__(self):
        self.ddgs = DDGS()

    def search_topic(self, query: str, max_results: int = 3) -> str:
        """
        Performs a web search and returns a summarized string of results.
        """
        print(f"Researching: {query}...")
        try:
            results = list(self.ddgs.text(query, max_results=max_results))
            if not results:
                return "No research results found."
            
            summary = "Research Findings:\n"
            for r in results:
                summary += f"- {r['title']}: {r['body']} (Source: {r['href']})\n"
            return summary
        except Exception as e:
            return f"Research failed: {e}"

if __name__ == "__main__":
    # Test
    r = Researcher()
    print(r.search_topic("Latest advancements in Generative AI 2024"))
