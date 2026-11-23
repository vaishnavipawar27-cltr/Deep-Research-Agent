from config.settings import get_llm

class PendingClarification(Exception):
    """Raised when the UI needs to ask the user questions."""
    def __init__(self, questions):
        self.questions = questions
        super().__init__("Clarification needed")

def clarify_topic(topic: str, ui_answers: list[str] = None) -> dict:
    llm = get_llm()

    # If answers were already provided by the UI, we can skip the questions
    if ui_answers:
        print("[Phase 1] Path taken: VAGUE (Answers provided by UI).\n")
        return {"path": "vague", "questions": [], "answers": ui_answers}

    judge_prompt = f"""You are evaluating whether a research topic is CLEAR or VAGUE.
Topic: "{topic}"
A topic is CLEAR if it names a specific field, method, or technology.
A topic is VAGUE if it is broad (e.g. "AI", "machine learning", "research").
Reply ONLY with one word: CLEAR or VAGUE
"""
    verdict = llm.invoke(judge_prompt).content.strip().upper()

    if "CLEAR" in verdict and "VAGUE" not in verdict:
        print("[Phase 1] Path taken: CLEAR — skipping clarification.\n")
        return {"path": "clear", "questions": [], "answers": []}

    print("[Phase 1] Path taken: VAGUE — asking up to 2 clarifying questions.\n")

    q_prompt = f"""The user's research topic is vague: "{topic}"
Generate exactly 2 short clarifying questions to narrow it down.
Cover (a) scope / subtopic focus, and (b) year range OR survey-vs-method focus.
Output each question on its own line, no numbering, no extra text."""
    raw = llm.invoke(q_prompt).content.strip()
    questions = [q.strip("-• ").strip() for q in raw.split("\n") if q.strip()][:2]

    # If running in the UI, raise an exception to trigger the frontend modal
    import inspect
    if any("database_ui" in frame.filename for frame in inspect.stack()):
        raise PendingClarification(questions)

    # Otherwise, fallback to terminal input (for main.py)
    answers = []
    for q in questions:
        ans = input(f"Q: {q}\nA: ").strip()
        answers.append((q, ans))

    return {"path": "vague", "questions": questions, "answers": answers}