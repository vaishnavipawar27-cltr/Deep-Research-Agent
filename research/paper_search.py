import arxiv
import re


# arXiv categories that make sense for ML / CV / NLP / AI research
ALLOWED_CATEGORIES = {"cs.CV", "cs.LG", "cs.CL", "cs.AI", "cs.NE", "stat.ML"}

# Words too generic to judge relevance
STOPWORDS = {
    "a", "an", "the", "of", "for", "in", "on", "and", "or", "to", "with",
    "using", "via", "based", "toward", "towards", "from", "by", "at",
    "new", "novel", "study", "analysis", "approach", "method", "methods",
    "review", "survey", "paper", "papers",
}


def _keywords(text: str) -> set[str]:
    """Extract meaningful keywords from text."""
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9\-]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def _is_relevant(paper: dict, query_keywords: set[str]) -> bool:
    """
    Keep a paper only if:
      (1) it belongs to an allowed arXiv category, AND
      (2) at least 30% of query keywords appear in its title+abstract.
    """
    cats = paper.get("categories", [])
    if cats and not (set(cats) & ALLOWED_CATEGORIES):
        return False

    if not query_keywords:
        return True

    text = f"{paper['title']} {paper['abstract']}"
    paper_kw = _keywords(text)
    overlap = len(query_keywords & paper_kw) / len(query_keywords)
    return overlap >= 0.30


def search_arxiv(query: str, max_results: int = 5) -> list[dict]:
    """Search arXiv and return ONLY relevant ML/CV/NLP papers."""
    try:
        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results * 4,   # fetch extra, filter down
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

        # Relax filter if too strict (still empty after filtering)
        if not papers:
            print(f"  [tool] strict filter returned 0 for '{query}' — relaxing…")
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
        print(f"  [tool error] arXiv search failed for '{query}': {e}")
        return []