import time
import uuid
from scope.clarification import clarify_topic, PendingClarification
from scope.brief_generator import generate_brief
from research.supervisor import delegate
from research.sub_agent import run_sub_agent
from research.findings_cleanup import cleanup_findings
from research.iteration import check_gaps, MAX_EXTRA_ROUNDS
from writing.report_writer import write_report
from database import save_session, get_token_summary, token_col

def safe_call(fn, *args, retries=3, label="call", **kwargs):
    for attempt in range(1, retries + 1):
        try:
            return fn(*args, **kwargs)
        except PendingClarification:
            raise
        except Exception as e:
            msg = str(e)
            if "429" in msg or "rate_limit" in msg.lower():
                wait = 5 * attempt
                print(f"  [rate-limit] {label} hit 429 — waiting {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise
    raise RuntimeError(f"{label} failed after {retries} retries.")

def dedupe_findings(findings: list[dict]) -> list[dict]:
    seen = set()
    for f in findings:
        unique = []
        for p in f["papers"]:
            key = p["title"].lower().strip()
            if key not in seen:
                seen.add(key)
                unique.append(p)
        f["papers"] = unique
    return findings

def run_once(topic: str, session_id: str | None = None, ui_answers: list = None, stop_event=None) -> dict:
    if session_id is None:
        session_id = str(uuid.uuid4())

    def check_stop():
        if stop_event and stop_event.is_set():
            raise Exception("Research stopped by user")

    print("\n" + "#" * 60, flush=True)
    print(f"# TOPIC: {topic}", flush=True)
    print("#" * 60 + "\n", flush=True)

    # PHASE 1
    check_stop()
    clar = safe_call(clarify_topic, topic, ui_answers=ui_answers, label="clarify")
    check_stop()
    brief = safe_call(generate_brief, topic, clar, label="brief")

    # PHASE 2
    check_stop()
    sub_topics = safe_call(delegate, brief, label="delegate")
    findings = []
    estimated_research_tokens = 0

    for st in sub_topics:
        check_stop() # Check before each agent
        raw = safe_call(run_sub_agent, st, label=f"sub-agent[{st[:20]}]")
        findings.append(safe_call(cleanup_findings, raw, label="cleanup"))
        estimated_research_tokens += 1500 

    rounds = 0
    while rounds < MAX_EXTRA_ROUNDS:
        check_stop() # Check before gap analysis
        if not findings or sum(len(f["papers"]) for f in findings) == 0:
            break
        gaps = safe_call(check_gaps, brief, findings, label="check_gaps")
        if not gaps:
            break
        for g in gaps:
            check_stop()
            raw = safe_call(run_sub_agent, g, label=f"gap-agent[{g[:20]}]")
            findings.append(safe_call(cleanup_findings, raw, label="cleanup"))
            estimated_research_tokens += 1500
        rounds += 1

    check_stop()
    findings = dedupe_findings(findings)
    total_papers = sum(len(f["papers"]) for f in findings)

    # PHASE 3
    print(f"[research] papers collected: {total_papers}", flush=True)
    print("[writing] generating report...", flush=True)
    
    report = write_report(brief, findings, session_id=session_id)
    
    if estimated_research_tokens > 0:
        token_col.insert_one({
            "session_id": session_id,
            "model": "Groq Research Phase",
            "total_tokens": estimated_research_tokens,
        })

    # SAVE TO MONGODB
    save_session(session_id, topic, brief, sub_topics, findings, report)
    summary = get_token_summary(session_id)
    
    print(f"[db] tokens recorded: {summary['total']}", flush=True)
    print("✅ Research complete and saved to DB!\n", flush=True)
    
    return {
        "session_id": session_id,
        "topic": topic,
        "report": report
    }