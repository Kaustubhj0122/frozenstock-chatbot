import streamlit as st
import requests
import time

# ── Config ────────────────────────────────────────────────────────────────────
API_URL = "http://127.0.0.1:8000/query"

st.set_page_config(
    page_title="❄️ FrozenIQ — Business Chatbot",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
#MainMenu, footer, header { visibility: hidden; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: #f0f4f8;
    border-right: 1px solid #e2e8f0;
}

/* Header banner */
.app-header {
    background: linear-gradient(135deg, #1a365d 0%, #2a4a7f 60%, #1e6feb 100%);
    border-radius: 16px;
    padding: 1.8rem 2rem;
    margin-bottom: 1.5rem;
    display: flex;
    align-items: center;
    gap: 1rem;
}
.app-header h1 {
    color: white;
    font-size: 1.8rem;
    font-weight: 600;
    margin: 0;
    letter-spacing: -0.3px;
}
.app-header p {
    color: rgba(255,255,255,0.75);
    margin: 0.2rem 0 0 0;
    font-size: 0.88rem;
}

/* Stat cards */
.stat-card {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.stat-num {
    font-size: 1.6rem;
    font-weight: 600;
    color: #1e6feb;
    font-family: 'DM Mono', monospace;
}
.stat-label {
    font-size: 0.72rem;
    color: #718096;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-top: 2px;
}

/* Chat bubbles */
.msg-user {
    display: flex;
    justify-content: flex-end;
    margin: 0.6rem 0;
}
.msg-bot {
    display: flex;
    justify-content: flex-start;
    margin: 0.6rem 0;
    align-items: flex-start;
    gap: 10px;
}
.bubble-user {
    background: #1e6feb;
    color: white;
    padding: 0.7rem 1.1rem;
    border-radius: 18px 18px 4px 18px;
    max-width: 68%;
    font-size: 0.9rem;
    line-height: 1.5;
    box-shadow: 0 2px 8px rgba(30,111,235,0.3);
}
.bubble-bot {
    background: white;
    color: #1a202c;
    padding: 0.7rem 1.1rem;
    border-radius: 4px 18px 18px 18px;
    max-width: 72%;
    font-size: 0.88rem;
    line-height: 1.6;
    border: 1px solid #e2e8f0;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    white-space: pre-wrap;
    font-family: 'DM Mono', monospace;
}
.bot-avatar {
    width: 34px; height: 34px;
    background: linear-gradient(135deg, #1a365d, #1e6feb);
    border-radius: 50%;
    display: flex; align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
    margin-top: 2px;
}

/* Typing animation */
.typing { display: flex; gap: 5px; padding: 0.5rem 0; }
.dot {
    width: 8px; height: 8px;
    background: #1e6feb;
    border-radius: 50%;
    animation: pulse 1.2s infinite;
}
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes pulse {
    0%, 80%, 100% { transform: scale(0.7); opacity: 0.4; }
    40% { transform: scale(1); opacity: 1; }
}

/* Suggestion chips */
.chip-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 0.5rem 0; }

/* Welcome card */
.welcome {
    text-align: center;
    padding: 3rem 1rem;
    color: #a0aec0;
}
.welcome .icon { font-size: 3rem; margin-bottom: 0.5rem; }
.welcome h3 { color: #4a5568; font-weight: 500; margin: 0; }
.welcome p { font-size: 0.85rem; margin-top: 0.4rem; }
</style>
""", unsafe_allow_html=True)

# ── Session State ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "query_count" not in st.session_state:
    st.session_state.query_count = 0

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ❄️ FrozenIQ")
    st.markdown("*Frozen Food Business Intelligence*")
    st.divider()

    # Stats
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-num">{st.session_state.query_count}</div>
            <div class="stat-label">Queries</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""<div class="stat-card">
            <div class="stat-num">{len(st.session_state.messages)//2}</div>
            <div class="stat-label">Turns</div>
        </div>""", unsafe_allow_html=True)

    st.divider()
    st.markdown("**💡 Try asking:**")

    suggestions = [
        "📊 Business overview 2025",
        "🏆 Top 3 profitable products",
        "📦 Category wise summary",
        "📅 Best month in 2025",
        "🚚 Delivery performance 2025",
        "💼 Suggest improvements",
        "💡 Suggest new products",
        "❄️ Total profit for Frozen Rasmalai",
    ]
    for s in suggestions:
        if st.button(s, use_container_width=True, key=f"btn_{s[:10]}"):
            st.session_state["prefill"] = s.split(" ", 1)[1]

    st.divider()
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.query_count = 0
        st.rerun()

    st.markdown("""<div style='font-size:0.72rem;color:#a0aec0;margin-top:1rem'>
    FastAPI · LangChain · Groq LLaMA<br>
    HuggingFace Embeddings · FAISS
    </div>""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
  <div style="font-size:2.5rem">🏪</div>
  <div>
    <h1>FrozenStock🧊 — Business Intelligence Chatbot</h1>
    <p>Ask anything about your frozen food sales data — profits, deliveries, trends & strategy</p>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Chat History ──────────────────────────────────────────────────────────────
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(f"""<div class="msg-user">
            <div class="bubble-user">{msg["content"]}</div>
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="msg-bot">
            <div class="bot-avatar">❄</div>
            <div class="bubble-bot">{msg["content"]}</div>
        </div>""", unsafe_allow_html=True)

# ── Welcome Screen ────────────────────────────────────────────────────────────
if not st.session_state.messages:
    st.markdown("""<div class="welcome">
        <div class="icon">💬</div>
        <h3>Start a conversation</h3>
        <p>Ask about profits, deliveries, products, trends or business strategy</p>
    </div>""", unsafe_allow_html=True)

# ── Input ─────────────────────────────────────────────────────────────────────
prefill = st.session_state.pop("prefill", "")
user_input = st.chat_input("Ask about your frozen food business...") or prefill

if user_input:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    st.markdown(f"""<div class="msg-user">
        <div class="bubble-user">{user_input}</div>
    </div>""", unsafe_allow_html=True)

    # Thinking animation
    thinking = st.empty()
    thinking.markdown("""<div class="msg-bot">
        <div class="bot-avatar">❄</div>
        <div class="bubble-bot">
            <div class="typing">
                <div class="dot"></div>
                <div class="dot"></div>
                <div class="dot"></div>
            </div>
        </div>
    </div>""", unsafe_allow_html=True)

    # Call API
    try:
        res = requests.post(API_URL, json={"text": user_input}, timeout=60)
        res.raise_for_status()
        answer = res.json()["answer"]
    except requests.exceptions.ConnectionError:
        answer = "⚠️ Cannot connect to backend. Please start the FastAPI server:\n\nuvicorn api:app --reload"
    except Exception as e:
        answer = f"⚠️ Error: {str(e)}"

    # Replace thinking with answer
    thinking.empty()
    st.markdown(f"""<div class="msg-bot">
        <div class="bot-avatar">❄</div>
        <div class="bubble-bot">{answer}</div>
    </div>""", unsafe_allow_html=True)

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.query_count += 1
    st.rerun()
