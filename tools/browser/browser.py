import webbrowser
import urllib.parse
import re
import logging
from typing import Dict, Any, List, Optional
import requests
from bs4 import BeautifulSoup
from tools.registry import registry
from permissions.manager import PermissionLevel, permission_manager

logger = logging.getLogger("MAGNUS.Browser")

@registry.register(
    name="open_url",
    description="Open a website URL in the user's default or specified web browser (e.g. 'https://youtube.com', 'https://github.com').",
    parameters={
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "The URL to open"},
            "browser": {"type": "string", "description": "Optional browser preference (e.g. 'chrome', 'edge')", "default": "default"}
        },
        "required": ["url"]
    },
    permission_level=PermissionLevel.SAFE
)
def open_url(url: str, browser: str = "default") -> Dict[str, Any]:
    target_url = url.strip()
    if not target_url.startswith(("http://", "https://")):
        target_url = f"https://{target_url}"

    try:
        webbrowser.open(target_url)
        return {"status": "success", "url": target_url}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@registry.register(
    name="search_web",
    description="Search the web for current information, news, weather, flight data, coding documentation, etc.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The search query, e.g. 'NVIDIA latest news', 'Python 3.14 features'"},
            "num_results": {"type": "integer", "description": "Number of results to retrieve", "default": 5}
        },
        "required": ["query"]
    },
    permission_level=PermissionLevel.SAFE
)
def search_web(query: str, num_results: int = 5) -> Dict[str, Any]:
    # Use DuckDuckGo HTML / Instant Search API for clean, keyless, fast results
    encoded_query = urllib.parse.quote_plus(query)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    results = []
    
    # 1. DuckDuckGo HTML search
    try:
        ddg_url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
        resp = requests.get(ddg_url, headers=headers, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            for result in soup.select(".result"):
                title_elem = result.select_one(".result__title a")
                snippet_elem = result.select_one(".result__snippet")
                url_elem = result.select_one(".result__url")

                if title_elem and snippet_elem:
                    title = title_elem.get_text(strip=True)
                    snippet = snippet_elem.get_text(strip=True)
                    link = title_elem.get("href", "")
                    # Extract raw URL from DDG redirect if necessary
                    if "uddg=" in link:
                        parsed_link = urllib.parse.unquote(link.split("uddg=")[-1].split("&")[0])
                    else:
                        parsed_link = link

                    results.append({
                        "title": title,
                        "snippet": snippet,
                        "url": parsed_link
                    })
                if len(results) >= num_results:
                    break
    except Exception as e:
        logger.warning(f"DuckDuckGo search error: {e}")

    # If no results found, fallback to Google Instant Query link
    if not results:
        results.append({
            "title": f"Search Query: {query}",
            "snippet": f"Web results for query '{query}' available via browser.",
            "url": f"https://www.google.com/search?q={encoded_query}"
        })

    return {
        "status": "success",
        "query": query,
        "results_count": len(results),
        "results": results
    }

@registry.register(
    name="read_webpage",
    description="Fetch and extract readable text from a webpage URL for summarization or analysis.",
    parameters={
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "Webpage URL to read"},
            "max_characters": {"type": "integer", "description": "Maximum characters to return", "default": 8000}
        },
        "required": ["url"]
    },
    permission_level=PermissionLevel.SAFE
)
def read_webpage(url: str, max_characters: int = 8000) -> Dict[str, Any]:
    target_url = url.strip()
    if not target_url.startswith(("http://", "https://")):
        target_url = f"https://{target_url}"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        resp = requests.get(target_url, headers=headers, timeout=15)
        if resp.status_code != 200:
            return {"status": "error", "message": f"HTTP error {resp.status_code} fetching webpage."}

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove scripts, styles, navigations
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()

        # Extract title and text
        title = soup.title.string.strip() if soup.title else ""
        text = soup.get_text(separator=" ", strip=True)
        # Collapse extra spaces
        text = re.sub(r"\s+", " ", text).strip()
        trimmed = text[:max_characters]

        # Wrap in untrusted container for security
        sanitized_content = permission_manager.sanitize_untrusted_input(trimmed, source="webpage")

        return {
            "status": "success",
            "url": target_url,
            "title": title,
            "length": len(trimmed),
            "content": sanitized_content
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
