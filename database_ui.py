from flask import Flask, render_template, request, redirect, url_for, jsonify
from pymongo import MongoClient
from main import run_once
from scope.clarification import PendingClarification
import threading
import markdown
from datetime import timedelta, timezone

app = Flask(__name__)
app.secret_key = "super_secret_key"

client = MongoClient("mongodb://localhost:27017/")
db = client["research_db"]

# Global states
is_researching = False
pending_questions = None
pending_topic = None
stop_event = threading.Event() # NEW: Event to signal stopping

@app.route("/")
def index():
    sessions = list(db.chat_history.find().sort("created_at", -1))
    ist_timezone = timezone(timedelta(hours=5, minutes=30))
    
    for session in sessions:
        if "created_at" in session and session["created_at"]:
            utc_time = session["created_at"].replace(tzinfo=timezone.utc)
            session["created_at"] = utc_time.astimezone(ist_timezone)
        if "report" in session and session["report"]:
            session["report_html"] = markdown.markdown(session["report"], extensions=['tables', 'fenced_code'])
        else:
            session["report_html"] = ""

    total_tokens = list(db.token_usage.aggregate([{"$group": {"_id": None, "total": {"$sum": "$total_tokens"}}}]))
    token_count = total_tokens[0]["total"] if total_tokens else 0

    return render_template("database.html", sessions=sessions, token_count=token_count, is_researching=is_researching)

@app.route("/research", methods=["POST"])
def start_research():
    global is_researching, pending_questions, pending_topic, stop_event
    
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    topic = data.get("topic")
    ui_answers = data.get("answers")
    
    if not topic:
        return jsonify({"error": "No topic provided"}), 400

    if not is_researching:
        is_researching = True
        pending_questions = None
        stop_event.clear() # Reset the stop signal
        
        def background_task():
            global is_researching, pending_questions, pending_topic
            try:
                # Pass stop_event to main.py
                run_once(topic, ui_answers=ui_answers, stop_event=stop_event)
            except PendingClarification as e:
                pending_questions = e.questions
                pending_topic = topic
            except Exception as e:
                print(f"❌ Error: {e}", flush=True)
            finally:
                is_researching = False
        
        threading.Thread(target=background_task).start()
        return jsonify({"status": "started"})
    
    return jsonify({"status": "already_running"}), 429

@app.route("/stop_research", methods=["POST"])
def stop_research():
    global stop_event
    stop_event.set() # Trigger the stop signal
    return jsonify({"status": "stopping"})

@app.route("/check_status", methods=["GET"])
def check_status():
    return jsonify({"is_researching": is_researching})

@app.route("/check_questions", methods=["GET"])
def check_questions():
    global pending_questions, pending_topic
    if pending_questions:
        q = pending_questions
        t = pending_topic
        pending_questions = None
        return jsonify({"questions": q, "topic": t})
    return jsonify({"questions": None})

@app.route("/delete/<session_id>", methods=["POST"])
def delete_session(session_id):
    db.chat_history.delete_one({"session_id": session_id})
    db.token_usage.delete_many({"session_id": session_id})
    return redirect(url_for("index"))

if __name__ == "__main__":
    print("🚀 Starting Final UI at http://127.0.0.1:5001", flush=True)
    app.run(host="127.0.0.1", port=5001, debug=True)