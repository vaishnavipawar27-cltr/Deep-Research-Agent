from config.settings import get_llm


def cleanup_findings(result: dict) -> dict:
    """
    One LLM call. Turns raw papers into a clean, cited answer.
    Raw tool output never leaves this function.
    """
    sub_topic = result["sub_topic"]
    papers = result["papers"]

    if not papers:
        return {
            "sub_topic": sub_topic,
            "answer": f"No papers could be retrieved for '{sub_topic}'. Evidence missing.",
            "papers": [],
        }

    paper_block = ""
    for i, p in enumerate(papers, 1):
        authors = ", ".join(p["authors"][:3]) + (" et al." if len(p["authors"]) > 3 else "")
        paper_block += (
            f"[{i}] {p['title']} — {authors} ({p['year']})\n"
            f"    Abstract: {p['abstract'][:400]}...\n"
            f"    Link: {p['link']}\n\n"
        )

    prompt = f"""You are summarizing research findings for sub-topic: "{sub_topic}".

Only use the papers below. Do NOT invent papers, authors, or numbers.
If the papers don't fully answer the question, say so honestly.

PAPERS:
{paper_block}

Write a clean 4-6 sentence summary of what these papers say about the sub-topic.
Cite claims using [1], [2], etc. matching the paper numbers above.
Do NOT paste raw abstracts."""
    answer = get_llm().invoke(prompt).content.strip()

    return {"sub_topic": sub_topic, "answer": answer, "papers": papers}