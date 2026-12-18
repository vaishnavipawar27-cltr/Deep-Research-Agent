from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from graph.checkpointer import checkpointer
from config.settings import get_llm
from skills.tools import execute_all_apis
import __main__

class AgentState(TypedDict):
    topic: str
    original_topic: str
    uploaded_text: str
    language: str
    brief: str
    findings: List[dict]
    report: str
    session_id: str

def check_stop():
    if hasattr(__main__, 'stop_requested') and __main__.stop_requested:
        raise Exception("Stopped by user")

def scope_node(state: AgentState):
    check_stop()
    if hasattr(__main__, 'live_logs'): __main__.live_logs.append("[STEP 1/3] Analyzing prompt and detecting language...")
    llm = get_llm()
    
    context = f"\n\nDocument Context:\n{state['uploaded_text'][:4000]}" if state.get("uploaded_text") else ""
        
    prompt = f"""Detect the language of this query and create a brief plan to answer it.
Query: "{state['topic']}"
{context}

Output exactly like this:
Language: <detected_language>
Brief: <your_brief>
"""
    response = llm.invoke(prompt).content
    language = "English"
    brief = response
    if "Language:" in response and "Brief:" in response:
        parts = response.split("Brief:")
        language = parts[0].replace("Language:", "").strip()
        brief = parts[1].strip()
    return {"language": language, "brief": brief}

def research_node(state: AgentState):
    check_stop()
    if hasattr(__main__, 'live_logs'): __main__.live_logs.append("[STEP 2/3] Supervisor searching for relevant papers...")
    llm = get_llm()
    res = llm.invoke(f"Split this brief into 2 search queries (one per line):\n{state['brief']}").content
    sub_topics = [t.strip("-123. ") for t in res.split("\n") if t.strip()][:2]
    
    findings = []
    for topic in sub_topics:
        check_stop()
        if hasattr(__main__, 'live_logs'): __main__.live_logs.append(f"Searching 4 APIs for: {topic}")
        papers = execute_all_apis(topic)
        findings.append({"sub_topic": topic, "papers": papers})
    return {"findings": findings}

def write_node(state: AgentState):
    check_stop()
    if hasattr(__main__, 'live_logs'): __main__.live_logs.append(f"[STEP 3/3] Generating report in {state.get('language', 'English')}...")
    llm = get_llm()
    
    papers_context = ""
    for f in state["findings"]:
        papers_context += f"\n### {f['sub_topic']}\n"
        for p in f["papers"]:
            papers_context += f"- {p['title']} ({p['source']}): {p['link']}\n"

    doc_context = f"\n\nUser Document:\n{state['uploaded_text'][:4000]}" if state.get("uploaded_text") else ""

    prompt = f"""You are an expert AI.
CRITICAL INSTRUCTION: Write the entire response in this language: {state.get('language', 'English')}.

User Query: "{state.get('original_topic', state['topic'])}"
{doc_context}
Papers: {papers_context}

STRICT FORMATTING RULES:
1. DO NOT use ANY raw HTML tags (e.g., no <a>, <br>, <div>). Use ONLY standard Markdown.
2. For the Table of Contents, use standard Markdown links like: `[1. Introduction](#1-introduction)`.
3. For the Headers, use standard Markdown: `## 1. Introduction`. The React app will automatically link them.
4. For ALL tables, you MUST use standard Markdown table syntax.
5. If the document mentions a diagram, DRAW IT using Mermaid.js inside a ```mermaid code block. (Use quotes for node text: `A["Text (with parens)"]`).

Answer the user's query directly and comprehensively.
"""
    report = llm.invoke(prompt).content
    return {"report": report}

# 👇 THIS WAS MISSING - It builds and compiles the LangGraph
workflow = StateGraph(AgentState)
workflow.add_node("scope", scope_node)
workflow.add_node("research", research_node)
workflow.add_node("write", write_node)

workflow.set_entry_point("scope")
workflow.add_edge("scope", "research")
workflow.add_edge("research", "write")
workflow.add_edge("write", END)

agent_app = workflow.compile(checkpointer=checkpointer)