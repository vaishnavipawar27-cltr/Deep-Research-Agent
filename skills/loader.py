import os

def load_skill_prompt(skill_name: str) -> str:
    """Reads the SKILL.md files from your folders."""
    path = os.path.join("skills", skill_name, "SKILL.md")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "You are an AI assistant."