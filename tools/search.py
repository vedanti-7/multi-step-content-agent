import os
from dotenv import load_dotenv
from tavily import TavilyClient
from logger import log_tool_call
import cache

load_dotenv()
_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

@log_tool_call
def web_search(query: str, max_results: int = 5, include_domains: list[str] | None = None) -> list[dict]:
    payload = {"q": query, "n": max_results, "d": include_domains}
    cached = cache.get("search", payload)
    if cached is not None:
        return cached

    extra = {"include_domains": include_domains} if include_domains else {}
    response = _client.search(query=query, max_results=max_results, **extra)
    results = [{"title": r["title"], "url": r["url"], "content": r["content"]}
               for r in response["results"]]
    cache.put("search", payload, results)
    return results