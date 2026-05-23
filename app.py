
from __future__ import annotations

import html
import random
import uuid
from typing import Any

from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

import streamlit as st

import tenant_store

# ── Page config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="SupportAI",
    page_icon=":speech_balloon:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Tenant resolution ────────────────────────────────────────────────────────

def _resolve_tenant() -> dict[str, Any] | None:
    params = st.query_params
    tid = params.get("tenant", "")
    if not tid or not tenant_store.tenant_exists(tid):
        return None
    try:
        return tenant_store.get_tenant_config(tid)
    except Exception:
        return None


TENANT_CFG   = _resolve_tenant()
TENANT_ID    = TENANT_CFG.get("tenant_id", "")  if TENANT_CFG else ""
TENANT_NAME  = TENANT_CFG.get("display_name", "SupportAI") if TENANT_CFG else "SupportAI"
TENANT_PERSONA = TENANT_CFG.get("persona", TENANT_NAME) if TENANT_CFG else "SupportAI"


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

/* ── Background ───────────────────────────────────────────────────── */
.main {
    background: #09090b;
    min-height: 100vh;
}
.block-container {
    max-width: 960px;
    padding: 2rem 2rem 3rem;
}

/* ── Sidebar ──────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #0f0f11 !important;
    border-right: 1px solid #1f1f23 !important;
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.75rem; }

/* ── Sidebar brand ────────────────────────────────────────────────── */
.sb-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0 0.25rem 0 0;
    margin-bottom: 0.15rem;
}
.sb-logo {
    width: 28px; height: 28px;
    background: #6366f1;
    border-radius: 6px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
}
.sb-logo svg { display: block; }
.sb-name {
    font-size: 0.9rem;
    font-weight: 650;
    color: #fafafa;
    letter-spacing: -0.015em;
}
.sb-tenant-id {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    color: #6366f1;
    background: rgba(99,102,241,0.08);
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 4px;
    padding: 1px 6px;
    display: inline-block;
    margin-top: 0.3rem;
    letter-spacing: 0.04em;
}

/* ── Sidebar divider + labels ─────────────────────────────────────── */
.sb-divider {
    border: none;
    border-top: 1px solid #1f1f23;
    margin: 1rem 0;
}
.sb-label {
    font-size: 0.62rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #52525b;
    margin: 0.9rem 0 0.5rem;
}

/* ── Sidebar buttons ──────────────────────────────────────────────── */
[data-testid="stSidebar"] .stButton button {
    background: transparent !important;
    color: #a1a1aa !important;
    border: 1px solid transparent !important;
    border-radius: 6px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 450 !important;
    font-size: 0.82rem !important;
    padding: 0.42rem 0.75rem !important;
    transition: background 0.15s, color 0.15s, border-color 0.15s !important;
    text-align: left !important;
    cursor: pointer !important;
}
[data-testid="stSidebar"] .stButton button:hover {
    background: rgba(99,102,241,0.08) !important;
    border-color: rgba(99,102,241,0.18) !important;
    color: #e4e4e7 !important;
}

/* ── Main page header ─────────────────────────────────────────────── */
.page-header {
    margin: 0.5rem 0 1.5rem;
    padding-bottom: 1.25rem;
    border-bottom: 1px solid #1f1f23;
}
.page-title {
    font-size: 1.2rem;
    font-weight: 650;
    color: #fafafa;
    letter-spacing: -0.025em;
    line-height: 1.2;
}
.page-sub {
    color: #71717a;
    font-size: 0.82rem;
    margin-top: 0.3rem;
    font-weight: 400;
}

/* ── No-tenant banner ─────────────────────────────────────────────── */
.notice-bar {
    background: rgba(234,179,8,0.06);
    border: 1px solid rgba(234,179,8,0.18);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    margin-bottom: 1.25rem;
    font-size: 0.82rem;
    color: #a16207;
    display: flex;
    align-items: center;
    gap: 0.6rem;
}
.notice-bar svg { flex-shrink: 0; }
.notice-bar a { color: #ca8a04; font-weight: 500; }

/* ── Chat shell ───────────────────────────────────────────────────── */
.chat-shell {
    min-height: 56vh;
    max-height: 60vh;
    overflow-y: auto;
    padding: 0.25rem 0.25rem 0.25rem 0;
    scrollbar-width: thin;
    scrollbar-color: #27272a transparent;
}
.chat-shell::-webkit-scrollbar { width: 3px; }
.chat-shell::-webkit-scrollbar-track { background: transparent; }
.chat-shell::-webkit-scrollbar-thumb { background: #27272a; border-radius: 3px; }

/* ── Chat rows ────────────────────────────────────────────────────── */
.chat-row {
    display: flex;
    margin-bottom: 0.85rem;
    animation: msgIn 0.18s ease;
}
@keyframes msgIn {
    from { opacity: 0; transform: translateY(4px); }
    to   { opacity: 1; transform: translateY(0); }
}
.chat-row.user  { justify-content: flex-end; }
.chat-row.agent { justify-content: flex-start; }

/* ── Bubbles ──────────────────────────────────────────────────────── */
.bubble {
    max-width: min(700px, 76%);
    padding: 0.75rem 1rem;
    border-radius: 8px;
    font-size: 0.88rem;
    line-height: 1.65;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}
.bubble.user {
    background: #6366f1;
    color: #fff;
    border-bottom-right-radius: 3px;
    box-shadow: 0 1px 6px rgba(99,102,241,0.25);
}
.bubble.agent {
    background: #18181b;
    color: #d4d4d8;
    border: 1px solid #27272a;
    border-bottom-left-radius: 3px;
}

/* ── Empty state ──────────────────────────────────────────────────── */
.empty-state {
    text-align: center;
    padding-top: 15vh;
    color: #52525b;
}
.empty-icon {
    width: 36px; height: 36px;
    margin: 0 auto 0.85rem;
    background: #18181b;
    border: 1px solid #27272a;
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
}
.empty-title {
    font-size: 0.92rem;
    font-weight: 550;
    color: #a1a1aa;
    margin-bottom: 0.25rem;
}
.empty-text { font-size: 0.78rem; color: #52525b; }

/* ── Composer ─────────────────────────────────────────────────────── */
[data-testid="stForm"] {
    background: transparent !important;
    border: 0 !important;
    padding: 0 !important;
    box-shadow: none !important;
}
[data-testid="stForm"] [data-testid="stHorizontalBlock"] {
    align-items: flex-end;
    gap: 0.5rem;
}
[data-testid="stTextInput"] { margin: 0 !important; }
[data-testid="stTextInput"] > div { min-height: 40px !important; }
[data-testid="stTextInput"] input {
    height: 40px !important;
    min-height: 40px !important;
    background: #18181b !important;
    border: 1px solid #27272a !important;
    border-radius: 7px !important;
    color: #e4e4e7 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.88rem !important;
    padding: 0 0.875rem !important;
    transition: border-color 0.15s !important;
    box-shadow: none !important;
}
[data-testid="stTextInput"] input:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.15) !important;
    outline: none !important;
}
[data-testid="stTextInput"] input::placeholder { color: #52525b !important; }

[data-testid="stFormSubmitButton"] button {
    height: 40px !important;
    min-height: 40px !important;
    border-radius: 7px !important;
    background: #6366f1 !important;
    border: 1px solid #4f46e5 !important;
    color: #fff !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    padding: 0 1.1rem !important;
    transition: background 0.15s !important;
    box-shadow: none !important;
    cursor: pointer !important;
}
[data-testid="stFormSubmitButton"] button:hover {
    background: #4f46e5 !important;
}

/* ── Page link overrides ──────────────────────────────────────────── */
[data-testid="stPageLink"] a {
    color: #a1a1aa !important;
    font-size: 0.82rem !important;
    font-weight: 450 !important;
    text-decoration: none !important;
    transition: color 0.15s !important;
}
[data-testid="stPageLink"] a:hover { color: #e4e4e7 !important; }
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

# ── SVG icon helpers ─────────────────────────────────────────────────────────

def _icon_logo() -> str:
    """Minimalist circuit-node mark — no emoji."""
    return (
        '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="8" cy="8" r="3" fill="#fff"/>'
        '<path d="M8 1v3M8 12v3M1 8h3M12 8h3" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/>'
        '</svg>'
    )

def _icon_chat() -> str:
    return (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#71717a" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>'
        '</svg>'
    )

def _icon_warning() -> str:
    return (
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#ca8a04" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>'
        '</svg>'
    )

# ── Session state ────────────────────────────────────────────────────────────

def _new_chat(title: str = "New chat") -> tuple[str, dict[str, Any]]:
    chat_id = f"chat-{uuid.uuid4().hex[:10]}"
    return chat_id, {
        "id": chat_id,
        "title": title,
        "messages": [],
        "pending_user_text": None,
        "ticket_id": f"TKT-{random.randint(10000, 99999)}",
    }


def _chat_title_from_message(msg: str) -> str:
    t = " ".join(msg.strip().split())
    return t[:40] + ("…" if len(t) > 40 else "") if t else "New chat"


def _init_state() -> None:
    if "chats" not in st.session_state:
        chat_id, chat = _new_chat()
        chat["messages"]          = st.session_state.get("messages", [])
        chat["pending_user_text"] = None
        chat["ticket_id"]         = st.session_state.get("ticket_id") or chat["ticket_id"]

        if chat["messages"]:
            first_user = next(
                (m.get("content", "") for m in chat["messages"] if m.get("role") == "user"), ""
            )
            chat["title"] = _chat_title_from_message(first_user)

        st.session_state.chats          = {chat_id: chat}
        st.session_state.active_chat_id = chat_id

    if (
        "active_chat_id" not in st.session_state
        or st.session_state.active_chat_id not in st.session_state.chats
    ):
        if not st.session_state.chats:
            chat_id, chat = _new_chat()
            st.session_state.chats[chat_id] = chat
        st.session_state.active_chat_id = next(iter(st.session_state.chats))


def _active_chat() -> dict[str, Any]:
    return st.session_state.chats[st.session_state.active_chat_id]


def _start_new_chat() -> None:
    chat_id, chat = _new_chat()
    st.session_state.chats[chat_id] = chat
    st.session_state.active_chat_id = chat_id


def _reset_active_chat() -> None:
    old = st.session_state.active_chat_id
    chat_id, chat = _new_chat()
    st.session_state.chats.pop(old, None)
    st.session_state.chats[chat_id] = chat
    st.session_state.active_chat_id = chat_id

# ── RAG runner ───────────────────────────────────────────────────────────────

def run_rag(user_message: str, chat_id: str, tenant_id: str) -> dict[str, Any]:
    from graph import answer_question

    chat = st.session_state.chats[chat_id]
    return answer_question(
        user_message,
        history=chat["messages"],
        tenant_id=tenant_id,
        assistant_name=TENANT_PERSONA,
    )

# ── Init ─────────────────────────────────────────────────────────────────────

_init_state()
active_chat = _active_chat()

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    tenant_id_html = (
        f'<div class="sb-tenant-id">{html.escape(TENANT_ID)}</div>'
        if TENANT_ID else ""
    )
    st.markdown(
        f"""
        <div class="sb-brand">
            <div class="sb-logo">{_icon_logo()}</div>
            <span class="sb-name">{html.escape(TENANT_PERSONA)}</span>
        </div>
        {tenant_id_html}
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)
    st.markdown('<div class="sb-label">Conversations</div>', unsafe_allow_html=True)

    if st.button("New conversation", use_container_width=True):
        _start_new_chat()
        st.rerun()

    for cid, chat in reversed(list(st.session_state.chats.items())):
        is_active = cid == st.session_state.active_chat_id
        label = ("— " if is_active else "") + chat.get("title", "New chat")
        if st.button(label, key=f"sel-{cid}", use_container_width=True):
            st.session_state.active_chat_id = cid
            st.rerun()

    st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)
    if st.button("Clear conversation", use_container_width=True):
        _reset_active_chat()
        st.rerun()

    st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)
    st.page_link("pages/1_Admin.py", label="Admin portal", use_container_width=True)

# ── Page header ───────────────────────────────────────────────────────────────

subtitle = (
    f"Knowledge base: {html.escape(TENANT_NAME)}"
    if TENANT_ID
    else "General support assistant"
)

st.markdown(
    f"""
    <div class="page-header">
        <div class="page-title">{html.escape(TENANT_PERSONA)}</div>
        <div class="page-sub">{subtitle}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# No-tenant notice
if not TENANT_ID:
    st.markdown(
        f"""
        <div class="notice-bar">
            {_icon_warning()}
            <span>
                No knowledge base selected. Add <code>?tenant=&lt;id&gt;</code> to the URL,
                or <a href="/1_Admin">configure an instance</a> in the admin portal.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Chat display ──────────────────────────────────────────────────────────────

chat_html = '<div class="chat-shell">'

if not active_chat["messages"]:
    chat_html += f"""
    <div class="empty-state">
        <div class="empty-icon">{_icon_chat()}</div>
        <div class="empty-title">Start a conversation</div>
        <div class="empty-text">Messages appear here. Each conversation is saved in the sidebar.</div>
    </div>
    """

for message in active_chat["messages"]:
    role    = message.get("role", "agent")
    content = html.escape(message.get("content", ""))
    cls     = "user" if role == "user" else "agent"
    chat_html += (
        f'<div class="chat-row {cls}">'
        f'<div class="bubble {cls}">{content}</div>'
        f'</div>'
    )

chat_html += "</div>"
st.markdown(chat_html, unsafe_allow_html=True)

st.markdown('<div style="height:0.625rem;"></div>', unsafe_allow_html=True)

# ── Input / graph invocation ──────────────────────────────────────────────────

pending = active_chat.get("pending_user_text")

if pending:
    st.text_input("Message", value="Thinking…", disabled=True, label_visibility="collapsed")

    with st.spinner(""):
        try:
            final_state = run_rag(pending, active_chat["id"], TENANT_ID)
        except Exception as exc:
            active_chat["pending_user_text"] = None
            st.session_state.chats[active_chat["id"]] = active_chat
            st.error(f"Error: {exc}")
            st.stop()

    agent_reply = final_state.get("answer", "Something went wrong. Please try again.")

    active_chat["messages"].append({"role": "agent", "content": agent_reply})
    active_chat["pending_user_text"] = None
    st.session_state.chats[active_chat["id"]] = active_chat
    st.rerun()

else:
    with st.form("message_form", clear_on_submit=True, enter_to_submit=True, border=False):
        in_col, btn_col = st.columns([8, 1], gap="small")
        with in_col:
            user_input = st.text_input(
                "Message",
                placeholder="Type a message…",
                label_visibility="collapsed",
            )
        with btn_col:
            send = st.form_submit_button("Send", use_container_width=True)

    if send and user_input.strip():
        text = user_input.strip()
        if not active_chat["messages"]:
            active_chat["title"] = _chat_title_from_message(text)
        active_chat["messages"].append({"role": "user", "content": text})
        active_chat["pending_user_text"] = text
        st.session_state.chats[active_chat["id"]] = active_chat
        st.rerun()
