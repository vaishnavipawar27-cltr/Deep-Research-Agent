import arxiv
import re
import time

ALLOWED_CATEGORIES = {"cs.CV", "cs.LG", "cs.CL", "cs.AI", "cs.NE", "stat.ML", "cs.IR", "cs.CY"}

STOPWORDS = {
    "a", "an", "the", "of", "for", "in", "on", "and", "or", "to", "with",
    "using", "via", "based", "toward", "towards", "from", "by", "at",
    "new", "novel", "study", "analysis", "approach", "method", "methods",
    "review", "survey", "paper", "papers", "recent", "current", "advancements"
}

def _keywords(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9\-]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}

def _is_relevant(paper: dict, query_keywords: set[str]) -> bool:
    cats = paper.get("categories", [])
    if cats and not (set(cats) & ALLOWED_CATEGORIES):
        return False
    if not query_keywords:
        return True
    
    text = f"{paper['title']} {paper['abstract']}"
    paper_kw = _keywords(text)
    
    overlap = len(query_keywords & paper_kw) / len(query_keywords)
    return overlap >= 0.15 

def search_arxiv(query: str, max_results: int = 5) -> list[dict]:
    try:
        # FIX: Add delay_seconds and num_retries to respect arXiv's rate limit
        client = arxiv.Client(
            delay_seconds=3.0,   # arXiv requires 3 seconds between requests
            num_retries=5        # Retry up to 5 times if we hit a 429
        )
        
        clean_query = query.replace('"', '').replace("'", "")
        
        search = arxiv.Search(
            query=clean_query,
            max_results=max_results * 4,
            sort_by=arxiv.SortCriterion.Relevance,
        )
        
        query_kw = _keywords(query)
        papers = []
        
        for r in client.results(search):
            paper = {
                "title": r.title,
                "authors": [a.name for a in r.authors],
                "year": r.published.year,
                "abstract": r.summary,
                "link": r.entry_id,
                "categories": list(r.categories),
            }
            
            if _is_relevant(paper, query_kw):
                papers.append(paper)
                
            if len(papers) >= max_results:
                break

        if not papers:
            for r in client.results(search):
                papers.append({
                    "title": r.title,
                    "authors": [a.name for a in r.authors],
                    "year": r.published.year,
                    "abstract": r.summary,
                    "link": r.entry_id,
                    "categories": list(r.categories),
                })
                if len(papers) >= max_results:
                    break
                    
        return papers
    except Exception as e:
        print(f"  [tool error] arXiv search failed for '{query}': {e}", flush=True)
        return []