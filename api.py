from flask import Flask, request, jsonify
from flask_cors import CORS
from db.models import (
    save_to_sql, get_all_sessions_json, get_total_tokens, delete_session,
    get_report_content, save_chat_message, get_chat_history
)
from db.session import init_db
from graph.workflow import agent_app
from config.settings import get_llm
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

# Import PDF reader safely
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
    print("⚠️ WARNING: pypdf is not installed. PDF uploads will be disabled.")

import io
import threading
import uuid
import time

app = Flask(__name__)
CORS(app)
is_researching = False
live_logs = []
pending_questions = None
stop_requested = False
last_topic = ""

init_db()

@app.route("/api/data", methods=["GET"])
def get_data():
    return jsonify({
        "sessions": get_all_sessions_json(),
        "token_count": get_total_tokens(),
        "is_researching": is_researching,
        "logs": live_logs,
        "questions": pending_questions
    })

@app.route("/api/research", methods=["POST"])
def start_research():
    global is_researching, live_logs, pending_questions, stop_requested, last_topic
    
    original_topic = request.form.get("topic", "").strip()
    answers = request.form.get("answers") 
    
    uploaded_text = ""
    if "file" in request.files:
        file = request.files["file"]
        if file.filename.endswith(".pdf") and PdfReader:
            try:
                pdf = PdfReader(io.BytesIO(file.read()))
                for page in pdf.pages:
                    uploaded_text += page.extract_text() + "\n"
            except Exception as e:
                print("PDF Error:", e)
        elif file.filename.endswith(".txt"):
            uploaded_text = file.read().decode("utf-8")
            
    if answers:
        answers = answers.split("|||")

    if not is_researching:
        is_researching = True
        stop_requested = False
        live_logs = []
        pending_questions = None
        session_id = str(uuid.uuid4())
        
        def background_task():
            global is_researching, live_logs, pending_questions, stop_requested, last_topic
            try:
                if not answers and not uploaded_text:
                    live_logs.append("Analyzing topic clarity...")
                    llm = get_llm()
                    
                    # FIXED PROMPT: Positive classification (CLEAR vs VAGUE)
                    check_prompt = f"""Classify this research topic.
Reply exactly CLEAR if it is a specific topic suitable for a literature review.
Reply exactly VAGUE if it is a broad, general concept (like 'AI' or 'Machine Learning').

Topic: "{original_topic}"
"""
                    check = llm.invoke(check_prompt).content.upper()
                    
                    # Only ask questions if it explicitly says VAGUE
                    if "VAGUE" in check and "CLEAR" not in check:
                        last_topic = original_topic
                        live_logs.append("Topic is vague. Waiting for user clarification.")
                        q_prompt = f"Generate exactly 2 short clarifying questions to narrow down the broad topic: {original_topic}. Output only the questions, one per line."
                        questions = [q.strip("-123. ") for q in llm.invoke(q_prompt).content.split("\n") if q.strip()][:2]
                        pending_questions = questions
                        is_researching = False 
                        return 
                
                if answers:
                    final_topic = f"{last_topic} (Focus: {answers[0]}, {answers[1]})"
                    display_topic = last_topic
                else:
                    final_topic = original_topic
                    display_topic = original_topic
                
                config = {"configurable": {"thread_id": session_id}}
                initial_state = {
                    "topic": final_topic, 
                    "original_topic": display_topic,
                    "uploaded_text": uploaded_text,
                    "session_id": session_id
                }
                
                final_state = agent_app.invoke(initial_state, config=config)
                
                if not stop_requested:
                    save_to_sql(session_id, display_topic, final_state["brief"], final_state["report"], tokens=4500)
                    live_logs.append("✅ Research complete and saved!")
                
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg or "rate_limit" in error_msg.lower():
                    live_logs.append("❌ Error: Groq API Rate Limit reached. Please wait 1 minute and try again.")
                else:
                    live_logs.append(f"🛑 Error: {error_msg}")
            finally:
                is_researching = False
        
        threading.Thread(target=background_task).start()
        return jsonify({"status": "started"})
    
    return jsonify({"status": "already_running"}), 429

@app.route("/api/stop", methods=["POST"])
def stop_research():
    global stop_requested, live_logs
    stop_requested = True
    live_logs.append("🛑 Stop signal received. Halting agent...")
    return jsonify({"status": "stopping"})

@app.route("/api/delete/<session_id>", methods=["POST"])
def delete_review(session_id):
    delete_session(session_id)
    return jsonify({"status": "deleted"})

@app.route("/api/chat/<session_id>", methods=["GET"])
def fetch_chat(session_id):
    return jsonify(get_chat_history(session_id))

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    session_id = data.get("session_id")
    question = data.get("question")
    
    if not session_id or not question:
        return jsonify({"error": "Missing data"}), 400
        
    save_chat_message(session_id, "user", question)
    report_content = get_report_content(session_id)
    history = get_chat_history(session_id)
    
    messages = [
        SystemMessage(content=f"You are an expert AI assistant. The user wants to chat about a research report you previously generated. Here is the full report context:\n\n{report_content[:8000]}\n\nAnswer the user's follow-up questions accurately based on this report or general knowledge.")
    ]
    
    for msg in history[:-1]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            messages.append(AIMessage(content=msg["content"]))
            
    messages.append(HumanMessage(content=question))
    
    try:
        llm = get_llm(temperature=0.5)
        response = llm.invoke(messages)
        save_chat_message(session_id, "assistant", response.content)
        return jsonify({"answer": response.content})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    print("🚀 API running on http://127.0.0.1:5000")
    # 👇 MUST be 0.0.0.0 for Docker, and debug MUST be False
    app.run(host="0.0.0.0", port=5000, debug=False)