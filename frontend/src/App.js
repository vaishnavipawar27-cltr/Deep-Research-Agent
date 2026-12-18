import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import mermaid from 'mermaid';
import './App.css';

const API_BASE = 'http://127.0.0.1:5000/api';

const ALL_SUGGESTIONS = [
  "Vision transformers for medical imaging",
  "Parameter-efficient fine-tuning (LoRA)",
  "Retrieval-Augmented Generation (RAG)",
  "Graph neural networks for drug discovery",
  "Reinforcement learning from human feedback",
  "AI", "Machine Learning", "Natural Language Processing"
];

const Mermaid = ({ chart }) => {
  const ref = useRef(null);
  useEffect(() => {
    if (ref.current && chart) {
      mermaid.initialize({ startOnLoad: false, theme: 'default' });
      ref.current.innerHTML = '';
      mermaid.render(`mermaid-${Math.random().toString(36).substr(2, 9)}`, chart)
        .then(({ svg }) => { if (ref.current) ref.current.innerHTML = svg; })
        .catch(err => {
          console.error(err);
          if (ref.current) ref.current.innerHTML = `<div style="padding: 15px; background: #fef2f2; color: #991b1b; border-radius: 8px;">⚠️ Diagram could not be rendered due to syntax error.</div>`;
        });
    }
  }, [chart]);
  return <div ref={ref} className="mermaid-container"></div>;
};

// 🛠️ IMPROVED SLUGIFY: Keeps numbers so "1. Introduction" -> "1-introduction"
const slugify = (text) => {
  return String(text)
    .toLowerCase()
    .trim()
    .replace(/[^\w\s-]/g, '') // Remove special characters
    .replace(/\s+/g, '-');    // Replace spaces with hyphens
};

const Heading = ({ level, children }) => {
  // Strip out any HTML tags the AI might have accidentally generated
  const cleanText = String(children).replace(/<[^>]*>?/gm, '');
  const id = slugify(cleanText);
  const Tag = `h${level}`;
  return <Tag id={id}>{cleanText}</Tag>;
};

const CustomLink = ({ href, children }) => {
  const handleClick = (e) => {
    if (href && href.startsWith('#')) {
      e.preventDefault();
      const targetId = href.substring(1);
      const element = document.getElementById(targetId);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else {
        // Fallback: try finding by slugified text
        const fallbackId = slugify(targetId);
        const fallbackEl = document.getElementById(fallbackId);
        if (fallbackEl) fallbackEl.scrollIntoView({ behavior: 'smooth' });
      }
    }
  };
  return <a href={href} onClick={handleClick}>{children}</a>;
};

function App() {
  const [sessions, setSessions] = useState([]);
  const [tokenCount, setTokenCount] = useState(0);
  const [topic, setTopic] = useState('');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeSession, setActiveSession] = useState(null); 
  
  const [chatHistory, setChatHistory] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [isChatting, setIsChatting] = useState(false);
  const chatEndRef = useRef(null);

  const [logs, setLogs] = useState([]);
  const [questions, setQuestions] = useState(null);
  const [answer1, setAnswer1] = useState('');
  const [answer2, setAnswer2] = useState('');
  const [pendingTopic, setPendingTopic] = useState(''); 
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [filteredSuggestions, setFilteredSuggestions] = useState([]);
  const [theme, setTheme] = useState('light');
  
  const [toast, setToast] = useState({ show: false, message: '' });
  const prevLoading = useRef(false);
  const fileInputRef = useRef(null);

  const fetchData = async () => {
    try {
      const res = await axios.get(`${API_BASE}/data`);
      setSessions(res.data.sessions);
      setTokenCount(res.data.token_count);
      setLoading(res.data.is_researching);
      setLogs(res.data.logs || []);
      setQuestions(res.data.questions);
    } catch (err) {
      console.error("Failed to connect to backend. Is api.py running?", err);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (prevLoading.current === true && loading === false) {
      setToast({ show: true, message: '🎉 Your research is ready! Click here to view.' });
      setTimeout(() => setToast({ show: false, message: '' }), 8000);
    }
    prevLoading.current = loading;
  }, [loading]);

  useEffect(() => {
    if (activeSession) {
      axios.get(`${API_BASE}/chat/${activeSession.session_id}`)
        .then(res => setChatHistory(res.data))
        .catch(err => console.error(err));
    }
  }, [activeSession]);

  useEffect(() => {
    if (chatEndRef.current) chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory]);

  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || !activeSession) return;

    const newMsg = { role: 'user', content: chatInput };
    setChatHistory(prev => [...prev, newMsg]);
    setChatInput('');
    setIsChatting(true);

    try {
      const res = await axios.post(`${API_BASE}/chat`, { 
        session_id: activeSession.session_id, 
        question: newMsg.content 
      });
      setChatHistory(prev => [...prev, { role: 'assistant', content: res.data.answer }]);
    } catch (err) {
      setChatHistory(prev => [...prev, { role: 'assistant', content: "❌ Error connecting to AI." }]);
    }
    setIsChatting(false);
  };

  const handleTopicChange = (e) => {
    const value = e.target.value;
    setTopic(value);
    if (value.trim().length > 0) {
      const matches = ALL_SUGGESTIONS.filter(s => s.toLowerCase().includes(value.toLowerCase()));
      setFilteredSuggestions(matches);
      setShowSuggestions(true);
    } else { setShowSuggestions(false); }
  };

  const selectSuggestion = (suggestion) => {
    setTopic(suggestion);
    setShowSuggestions(false);
  };

  const handleFileChange = (e) => { if (e.target.files && e.target.files[0]) setFile(e.target.files[0]); };

  const handleResearch = async (e, directTopic = null) => {
    if (e) e.preventDefault();
    const finalTopic = directTopic || topic;
    if (!finalTopic && !file) return;
    
    setLoading(true);
    setActiveSession(null);
    setLogs([]);
    setShowSuggestions(false);
    setPendingTopic(finalTopic); 
    setTopic(''); 
    
    const formData = new FormData();
    formData.append("topic", finalTopic || "Uploaded Document Analysis");
    if (file) formData.append("file", file);
    
    try {
      await axios.post(`${API_BASE}/research`, formData, { headers: { 'Content-Type': 'multipart/form-data' } });
      setFile(null); fetchData();
    } catch (err) { 
      setLoading(false); 
      alert("Error starting research. Make sure the backend (api.py) is running in your terminal!");
    }
  };

  const handleClarificationSubmit = async (e) => {
    e.preventDefault(); setQuestions(null); setLoading(true);
    const formData = new FormData();
    formData.append("topic", pendingTopic); 
    formData.append("answers", `${answer1}|||${answer2}`);
    try {
      await axios.post(`${API_BASE}/research`, formData, { headers: { 'Content-Type': 'multipart/form-data' } });
      setAnswer1(''); setAnswer2(''); fetchData();
    } catch (err) {}
  };

  const handleDelete = async (e, sessionId) => {
    e.stopPropagation();
    if (window.confirm("Delete this review?")) {
      await axios.post(`${API_BASE}/delete/${sessionId}`);
      if (activeSession && activeSession.session_id === sessionId) setActiveSession(null);
      fetchData();
    }
  };

  const getStepStatus = (stepNumber) => {
    const isComplete = logs.some(log => log.includes("[STEP " + (stepNumber + 1)) || log.includes("✅"));
    const isActive = logs.some(log => log.includes(`[STEP ${stepNumber}/3]`));
    if (isComplete) return "completed";
    if (isActive) return "active";
    return "pending";
  };

  return (
    <div className={`app-container ${theme}`}>
      {toast.show && (
        <div className="toast-notification" onClick={() => { setActiveSession(sessions[0]); setToast({ show: false, message: '' }); }}>
          <div className="toast-content">{toast.message}</div>
        </div>
      )}

      {questions && (
        <div className="modal-overlay">
          <div className="modal-content">
            <h2>Topic Clarification</h2>
            <form onSubmit={handleClarificationSubmit}>
              <div className="question-block"><label>1. {questions[0]}</label><input type="text" value={answer1} onChange={e => setAnswer1(e.target.value)} required /></div>
              <div className="question-block"><label>2. {questions[1]}</label><input type="text" value={answer2} onChange={e => setAnswer2(e.target.value)} required /></div>
              <button type="submit" className="submit-btn">Submit & Start</button>
            </form>
          </div>
        </div>
      )}

      <div className="sidebar">
        <div className="sidebar-header">
          <h2>Deep Research</h2>
          <div className="header-actions">
            <span className="badge">{tokenCount}</span>
            <button className="theme-toggle" onClick={() => setTheme(prev => prev === 'light' ? 'dark' : 'light')}>{theme === 'light' ? '🌙' : '☀️'}</button>
          </div>
        </div>
        <button className="new-chat-btn" onClick={() => { setActiveSession(null); setLogs([]); }}>+ New Research</button>
        <div className="history-list">
          <p className="section-title">Past Research</p>
          {sessions.map((s) => (
            <div key={s.session_id} className={`history-item ${activeSession?.session_id === s.session_id ? 'active' : ''}`} onClick={() => setActiveSession(s)}>
              <div className="history-content">
                <p className="history-topic">{s.topic}</p>
                <p className="history-date">{s.created_at}</p>
              </div>
              <button className="delete-btn" onClick={(e) => handleDelete(e, s.session_id)}>🗑️</button>
            </div>
          ))}
        </div>
      </div>

      <div className="main-content">
        {activeSession ? (
          <div className="active-session-view">
            <div className="report-view">
              <div className="markdown-body">
                <ReactMarkdown 
                  remarkPlugins={[remarkGfm]}
                  components={{
                    h1: (props) => <Heading level={1} {...props} />,
                    h2: (props) => <Heading level={2} {...props} />,
                    h3: (props) => <Heading level={3} {...props} />,
                    a: CustomLink,
                    code({node, inline, className, children, ...props}) {
                      const match = /language-(\w+)/.exec(className || '')
                      return !inline && match && match[1] === 'mermaid' ? (
                        <Mermaid chart={String(children).replace(/\n$/, '')} />
                      ) : (
                        <code className={className} {...props}>{children}</code>
                      )
                    }
                  }}
                >
                  {activeSession.report}
                </ReactMarkdown>
              </div>
            </div>

            <div className="chat-section">
              <div className="chat-messages">
                {chatHistory.map((msg, i) => (
                  <div key={i} className={`chat-bubble ${msg.role}`}>
                    <div className="chat-text">{msg.content}</div>
                  </div>
                ))}
                {isChatting && <div className="chat-bubble assistant"><div className="chat-text">Thinking...</div></div>}
                <div ref={chatEndRef} />
              </div>
              <form className="chat-input-form" onSubmit={handleSendChat}>
                <input 
                  type="text" placeholder="Ask a follow-up question about this report..." 
                  value={chatInput} onChange={e => setChatInput(e.target.value)} 
                />
                <button type="submit" disabled={isChatting || !chatInput.trim()}>Send</button>
              </form>
            </div>
          </div>
        ) : (
          <div className="chat-view">
            {logs.length === 0 && (
              <div className="empty-state">
                <h1>What do you want to research?</h1>
                <p>Type a topic, attach a PDF, or try a vague one like "AI".</p>
              </div>
            )}
            {logs.length > 0 && (
              <div className="step-tracker-container">
                <div className="step-tracker">
                  <div className={`step ${getStepStatus(1)}`}><div className="step-circle">1</div><span>Scope</span></div>
                  <div className={`step-line ${getStepStatus(1) === 'completed' ? 'completed' : ''}`}></div>
                  <div className={`step ${getStepStatus(2)}`}><div className="step-circle">2</div><span>Research</span></div>
                  <div className={`step-line ${getStepStatus(2) === 'completed' ? 'completed' : ''}`}></div>
                  <div className={`step ${getStepStatus(3)}`}><div className="step-circle">3</div><span>Write</span></div>
                </div>
                <div className="logs-container">
                  {logs.map((log, index) => (<div key={index} className="log-item">{log}</div>))}
                </div>
              </div>
            )}
          </div>
        )}

        {!activeSession && (
          <div className="input-container">
            <form onSubmit={(e) => handleResearch(e)} className="input-form">
              <button type="button" className="attach-btn" onClick={() => fileInputRef.current.click()}>📎</button>
              <input type="file" ref={fileInputRef} onChange={handleFileChange} accept=".pdf,.txt" style={{ display: 'none' }} />
              <div className="input-wrapper">
                <input 
                  type="text" placeholder={file ? `Attached: ${file.name}` : "Enter a research topic..."} 
                  value={topic} onChange={handleTopicChange}
                  onFocus={() => { if(topic) setShowSuggestions(true) }}
                  onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
                  disabled={loading || questions}
                />
                {showSuggestions && filteredSuggestions.length > 0 && (
                  <ul className="autocomplete-list">
                    {filteredSuggestions.map((s, i) => (
                      <li key={i} onMouseDown={(e) => { e.preventDefault(); selectSuggestion(s); }}>
                        🔍 {s}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              {loading ? (
                <button type="button" className="stop-btn" onClick={() => axios.post(`${API_BASE}/stop`)}>⏹ Stop</button>
              ) : (
                <button type="submit" disabled={(!topic && !file) || questions}>Research</button>
              )}
            </form>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;