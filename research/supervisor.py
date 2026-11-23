from config.settings import get_llm

def delegate(brief: str) -> list[str]:
    prompt = f"""You are a research supervisor.
Research brief:
{brief}

Split this brief into EXACTLY 3 independent sub-topics.
Rules:
- Each must stand on its own
- Each is ONE short phrase
- Return one sub-topic per line, no numbering, no extra text"""
    
    raw = get_llm().invoke(prompt).content.strip()
    topics = []
    for line in raw.split("\n"):
        clean = line.strip("-•*1234567890. ").strip()
        if clean and len(clean) > 3:
            topics.append(clean)
    
    # Force exactly 3 topics
    topics = topics[:3]
    if not topics:
        topics = [brief[:80]]

    print("=" * 60)
    print("[Phase 2] SUPERVISOR DELEGATION")
    print("=" * 60)
    for i, t in enumerate(topics, 1):
        print(f"  Sub-agent {i}: {t}")
    print("=" * 60 + "\n")
    return topics