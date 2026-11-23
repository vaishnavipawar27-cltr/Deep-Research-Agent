from config.settings import get_llm

MAX_EXTRA_ROUNDS = 2


def check_gaps(brief: str, all_findings: list[dict]) -> list[str]:
    if not all_findings:
        print("[supervisor] decision: NO FINDINGS to analyze — stopping.\n")
        return []

    total_papers = sum(len(f["papers"]) for f in all_findings)
    if total_papers == 0:
        print("[supervisor] decision: 0 papers collected — stopping.\n")
        return []

    # If we already have >= 15 papers and >=4 findings, coverage is usually fine.
    if total_papers >= 15 and len(all_findings) >= 4:
        print("[supervisor] decision: ENOUGH (>=15 papers, >=4 findings) — stopping.\n")
        return []

    llm = get_llm()
    findings_block = "\n".join(
        f"- {f['sub_topic']}: {f['answer'][:200]}" for f in all_findings
    )

    prompt = f"""Research brief (short):
{brief[:500]}

Findings:
{findings_block}

If coverage is adequate → reply exactly: ENOUGH
If not → reply GAPS: then up to 2 missing sub-topics (one per line, <10 words).

Answer:"""
    resp = llm.invoke(prompt).content.strip()
    upper = resp.upper()

    if "ENOUGH" in upper and "GAPS" not in upper:
        print("[supervisor] decision: ENOUGH — stopping.\n")
        return []

    gaps = []
    for line in resp.split("\n"):
        line = line.strip("-•* ").strip()
        if not line or "GAPS" in line.upper() or "ENOUGH" in line.upper():
            continue
        if 3 < len(line) < 100:
            gaps.append(line)
    return gaps[:2]