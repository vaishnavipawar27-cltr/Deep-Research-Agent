import uuid
from database import log_token_usage

def write_report(brief: str, findings: list[dict], session_id: str | None = None) -> str:
    if session_id is None:
        session_id = str(uuid.uuid4())

    # Build report directly from the sub-agent data using Python
    report = f"# Literature Review\n\n## Summary\n{brief}\n\n## Themes\n"
    
    ref_index = 1
    references = []
    
    for f in findings:
        report += f"\n### {f['sub_topic']}\n"
        report += f"{f['answer']}\n\n"
        
        for p in f["papers"]:
            authors = ", ".join(p["authors"][:3])
            if len(p["authors"]) > 3:
                authors += " et al."
            references.append(f"[{ref_index}] {p['title']} — {authors} ({p['year']}) — {p['link']}")
            ref_index += 1
            
    report += "\n## References\n"
    report += "\n".join(references)
    
    print(f"✅ Report assembled successfully! Length: {len(report)} chars", flush=True)
    return report