from config.settings import get_llm

def generate_brief(topic: str, clarification: dict) -> str:
    """Convert topic + Q/A into a single focused research brief."""
    llm = get_llm()

    qa_block = ""
    if clarification["path"] == "vague" and clarification.get("answers"):
        # Handle both UI format (list of strings) and terminal format (list of tuples)
        for item in clarification["answers"]:
            if isinstance(item, (tuple, list)) and len(item) == 2:
                # Terminal format: (question, answer)
                q, a = item
                qa_block += f"Q: {q}\nA: {a}\n"
            else:
                # UI format: just the answer string
                qa_block += f"A: {item}\n"
    else:
        qa_block = "(none — topic was already clear)"

    prompt = f"""Create a focused 3–4 sentence research brief for a literature review.

Original topic: {topic}
Clarifying Answers:
{qa_block}

The brief must include:
- the concrete research question
- scope boundaries (what is / is NOT included)
- focus (survey vs method)

Output only the brief text, no headings."""
    brief = llm.invoke(prompt).content.strip()

    print("=" * 60)
    print("[Phase 1] RESEARCH BRIEF")
    print("=" * 60)
    print(brief)
    print("=" * 60 + "\n")
    return brief