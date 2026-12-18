import arxiv
import requests

def search_arxiv(query: str):
    try:
        client = arxiv.Client(delay_seconds=3.0)
        search = arxiv.Search(query=query, max_results=2)
        return [{"title": r.title, "link": r.entry_id, "source": "arXiv"} for r in client.results(search)]
    except: return []

def search_semantic_scholar(query: str):
    try:
        url = f"https://api.semanticscholar.org/graph/v1/paper/search?query={query}&limit=2&fields=title,url"
        res = requests.get(url, timeout=10)
        return [{"title": p["title"], "link": p["url"], "source": "Semantic Scholar"} for p in res.json().get("data", [])]
    except: return []

def search_openalex(query: str):
    try:
        url = f"https://api.openalex.org/works?search={query}&per-page=2"
        res = requests.get(url, timeout=10)
        return [{"title": p["title"], "link": p["id"], "source": "OpenAlex"} for p in res.json().get("results", [])]
    except: return []

def search_crossref(query: str):
    try:
        url = f"https://api.crossref.org/works?query={query}&rows=2"
        res = requests.get(url, timeout=10)
        return [{"title": p["title"][0], "link": p["URL"], "source": "Crossref"} for p in res.json()["message"]["items"]]
    except: return []

def execute_all_apis(query: str):
    results = []
    results.extend(search_arxiv(query))
    results.extend(search_semantic_scholar(query))
    results.extend(search_openalex(query))
    results.extend(search_crossref(query))
    return results