from config.settings import get_llm
from research.paper_search import search_arxiv


def run_sub_agent(sub_topic: str) -> dict:
    """
    Isolated context: this agent only knows `sub_topic`.
    Uses the paper search tool, then asks LLM for a search query.
    Returns RAW papers (cleanup happens separately).
    """
    llm = get_llm()

    query_prompt = f"""Turn this research sub-topic into ONE short arXiv search query
(4-8 keywords, English, no boolean operators, no quotes).

Sub-topic: {sub_topic}

Output only the query."""
    query = llm.invoke(query_prompt).content.strip().strip('"')

    print(f"  [sub-agent] topic='{sub_topic}' → arXiv query='{query}'")
    papers = search_arxiv(query, max_results=5)
    print(f"  [sub-agent] found {len(papers)} papers")

    return {"sub_topic": sub_topic, "query": query, "papers": papers}