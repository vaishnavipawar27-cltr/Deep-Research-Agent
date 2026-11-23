import time
from config.settings import get_llm
from research.paper_search import search_arxiv

def run_sub_agent(sub_topic: str) -> dict:
    llm = get_llm()

    query_prompt = f"""Turn this research sub-topic into ONE short arXiv search query.

RULES:
- If the topic uses an acronym (like NLP, CV, RL), expand it to the full term (e.g., "natural language processing").
- Use 3-5 keywords max.
- Do NOT use words like 'survey', 'recent', or 'analysis'.
- Do NOT use quotes or boolean operators.

Sub-topic: {sub_topic}

Output only the search query."""
    
    query = llm.invoke(query_prompt).content.strip().strip('"')

    print(f"  [sub-agent] topic='{sub_topic}' → arXiv query='{query}'", flush=True)
    
    # FIX: Wait 3 seconds before searching to avoid rate limits
    time.sleep(3) 
    
    papers = search_arxiv(query, max_results=5)
    print(f"  [sub-agent] found {len(papers)} papers", flush=True)

    return {"sub_topic": sub_topic, "query": query, "papers": papers}