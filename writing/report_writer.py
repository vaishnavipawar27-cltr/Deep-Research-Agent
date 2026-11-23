import uuid

def write_report(brief: str, findings: list[dict], session_id: str | None = None) -> str:
    if session_id is None:
        session_id = str(uuid.uuid4())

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
            
            # Format the reference as a proper Markdown link
            ref_text = f"[{ref_index}] {p['title']} — {authors} ({p['year']}). [View Paper]({p['link']})"
            references.append(ref_text)
            ref_index += 1
            
    report += "\n## References\n"
    report += "\n".join(references)
    
    print(f"✅ Report assembled successfully! Length: {len(report)} chars", flush=True)
    return report