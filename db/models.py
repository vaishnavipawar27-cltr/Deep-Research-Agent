from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime
from db.session import Base, SessionLocal

class ResearchSession(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    topic = Column(String)
    brief = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    content = Column(Text)

class TokenUsage(Base):
    __tablename__ = "token_usage"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    total_tokens = Column(Integer)

# NEW: Chat History Table
class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    role = Column(String) # 'user' or 'assistant'
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

def save_to_sql(session_id, topic, brief, report_text, tokens):
    db = SessionLocal()
    db.add(ResearchSession(session_id=session_id, topic=topic, brief=brief))
    db.add(Report(session_id=session_id, content=report_text))
    db.add(TokenUsage(session_id=session_id, total_tokens=tokens))
    db.commit()
    db.close()

def get_all_sessions_json():
    db = SessionLocal()
    sessions = db.query(ResearchSession).order_by(ResearchSession.created_at.desc()).all()
    result = []
    for s in sessions:
        rep = db.query(Report).filter(Report.session_id == s.session_id).first()
        result.append({
            "session_id": s.session_id,
            "topic": s.topic,
            "created_at": s.created_at.strftime('%b %d, %Y - %H:%M'),
            "report": rep.content if rep else ""
        })
    db.close()
    return result

def get_total_tokens():
    db = SessionLocal()
    result = db.query(TokenUsage).all()
    total = sum([r.total_tokens for r in result])
    db.close()
    return total

def delete_session(session_id):
    db = SessionLocal()
    db.query(ResearchSession).filter(ResearchSession.session_id == session_id).delete()
    db.query(Report).filter(Report.session_id == session_id).delete()
    db.query(TokenUsage).filter(TokenUsage.session_id == session_id).delete()
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    db.commit()
    db.close()

# NEW: Chat Helpers
def get_report_content(session_id):
    db = SessionLocal()
    rep = db.query(Report).filter(Report.session_id == session_id).first()
    db.close()
    return rep.content if rep else ""

def save_chat_message(session_id, role, content):
    db = SessionLocal()
    db.add(ChatMessage(session_id=session_id, role=role, content=content))
    db.commit()
    db.close()

def get_chat_history(session_id):
    db = SessionLocal()
    msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
    db.close()
    return [{"role": m.role, "content": m.content} for m in msgs]