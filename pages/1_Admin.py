"""
pages/1_Admin.py — Tenant management portal.
Run with: streamlit run app.py  (auto-discovered via pages/)
"""

from __future__ import annotations

import time

import streamlit as st

import tenant_store

# ── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Admin — SupportAI",
    page_icon=":gear:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Design system (matches app.py — Tech & SaaS, dark, no emojis) ────────────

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
.main { background: #09090b; min-height: 100vh; }
.block-container { max-width: 1020px; padding: 2rem 2rem 3rem; }

/* ── Sidebar ──────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #0f0f11 !important;
    border-right: 1px solid #1f1f23 !important;
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.75rem; }

.sb-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 0.15rem; }
.sb-logo {
    width: 28px; height: 28px;
    background: #6366f1;
    border-radius: 6px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
}
.sb-name { font-size: 0.9rem; font-weight: 650; color: #fafafa; letter-spacing: -0.015em; }
.sb-badge {
    display: inline-block;
    font-size: 0.58rem; font-weight: 700; letter-spacing: 0.1em;
    text-transform: uppercase;
    background: rgba(99,102,241,0.1);
    color: #818cf8;
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 4px;
    padding: 1px 6px;
    margin-left: 2px;
}
.sb-divider { border: none; border-top: 1px solid #1f1f23; margin: 1rem 0; }
.sb-label {
    font-size: 0.62rem; font-weight: 600; letter-spacing: 0.1em;
    text-transform: uppercase; color: #52525b; margin: 0.9rem 0 0.5rem;
}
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

/* ── Page header ──────────────────────────────────────────────────── */
.page-header {
    margin: 0.5rem 0 2rem;
    padding-bottom: 1.25rem;
    border-bottom: 1px solid #1f1f23;
}
.page-title { font-size: 1.2rem; font-weight: 650; color: #fafafa; letter-spacing: -0.025em; }
.page-sub { color: #71717a; font-size: 0.82rem; margin-top: 0.3rem; }

/* ── Section heading ──────────────────────────────────────────────── */
.section-title {
    font-size: 0.78rem;
    font-weight: 600;
    color: #a1a1aa;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-bottom: 1rem;
}

/* ── Create form card ─────────────────────────────────────────────── */
[data-testid="stForm"] {
    background: #0f0f11 !important;
    border: 1px solid #1f1f23 !important;
    border-radius: 10px !important;
    padding: 1.5rem !important;
    box-shadow: none !important;
}

/* ── Inputs & textareas ───────────────────────────────────────────── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: #09090b !important;
    border: 1px solid #27272a !important;
    border-radius: 7px !important;
    color: #e4e4e7 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.88rem !important;
    transition: border-color 0.15s !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.15) !important;
    outline: none !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder { color: #52525b !important; }

/* ── Radio buttons ────────────────────────────────────────────────── */
[data-testid="stRadio"] label { color: #a1a1aa !important; font-size: 0.84rem !important; }

/* ── File uploader ────────────────────────────────────────────────── */
[data-testid="stFileUploader"] {
    background: #09090b !important;
    border: 1px dashed #27272a !important;
    border-radius: 8px !important;
}

/* ── Primary submit button ────────────────────────────────────────── */
[data-testid="stFormSubmitButton"] button {
    background: #6366f1 !important;
    border: 1px solid #4f46e5 !important;
    border-radius: 7px !important;
    color: #fff !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    padding: 0.55rem 1.4rem !important;
    transition: background 0.15s !important;
    cursor: pointer !important;
    box-shadow: none !important;
}
[data-testid="stFormSubmitButton"] button:hover { background: #4f46e5 !important; }
[data-testid="stFormSubmitButton"] button[kind="secondary"] {
    background: transparent !important;
    border: 1px solid #27272a !important;
    color: #a1a1aa !important;
}
[data-testid="stFormSubmitButton"] button[kind="secondary"]:hover {
    border-color: #ef4444 !important;
    color: #ef4444 !important;
    background: rgba(239,68,68,0.06) !important;
}

/* ── Tenant card ──────────────────────────────────────────────────── */
.tenant-card {
    background: #0f0f11;
    border: 1px solid #1f1f23;
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 0.75rem;
    transition: border-color 0.15s;
    cursor: default;
}
.tenant-card:hover { border-color: #27272a; }
.tenant-card-name { font-size: 0.92rem; font-weight: 600; color: #fafafa; }
.tenant-card-id {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #6366f1;
    background: rgba(99,102,241,0.08);
    border: 1px solid rgba(99,102,241,0.18);
    border-radius: 4px;
    padding: 1px 7px;
    display: inline-block;
    margin-top: 0.3rem;
}
.tenant-card-meta { font-size: 0.75rem; color: #52525b; margin-top: 0.4rem; }
.tenant-card-url {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    color: #71717a;
    margin-top: 0.5rem;
    word-break: break-all;
}

/* ── URL result box ───────────────────────────────────────────────── */
.result-box {
    background: rgba(99,102,241,0.06);
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 8px;
    padding: 1rem 1.2rem;
    margin-top: 1rem;
}
.result-label {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #6366f1;
    margin-bottom: 0.5rem;
}
.result-url {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    color: #e4e4e7;
    word-break: break-all;
}
.result-id {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    color: #71717a;
    margin-top: 0.5rem;
}

/* ── Divider ──────────────────────────────────────────────────────── */
hr, [data-testid="stHorizontalBlock"] + hr {
    border: none !important;
    border-top: 1px solid #1f1f23 !important;
    margin: 1.5rem 0 !important;
}

/* ── Page link ────────────────────────────────────────────────────── */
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

# ── SVG icons ────────────────────────────────────────────────────────────────

def _icon_logo() -> str:
    return (
        '<svg width="16" height="16" viewBox="0 0 16 16" fill="none">'
        '<circle cx="8" cy="8" r="3" fill="#fff"/>'
        '<path d="M8 1v3M8 12v3M1 8h3M12 8h3" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/>'
        '</svg>'
    )

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        f"""
        <div class="sb-brand">
            <div class="sb-logo">{_icon_logo()}</div>
            <span class="sb-name">SupportAI <span class="sb-badge">admin</span></span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<hr class="sb-divider">', unsafe_allow_html=True)
    st.markdown('<div class="sb-label">Navigation</div>', unsafe_allow_html=True)
    st.page_link("app.py", label="Chatbot", use_container_width=True)
    st.page_link("pages/1_Admin.py", label="Admin portal", use_container_width=True)

# ── Page header ───────────────────────────────────────────────────────────────

st.markdown(
    """
    <div class="page-header">
        <div class="page-title">Admin portal</div>
        <div class="page-sub">
            Manage knowledge-base instances. Each instance gets a unique URL and isolated knowledge base.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _chatbot_url(tenant_id: str) -> str:
    base = st.get_option("browser.serverAddress") or "localhost"
    port = st.get_option("browser.serverPort") or 8501
    return f"http://{base}:{port}/?tenant={tenant_id}"

# ── Create form ───────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">New instance</div>', unsafe_allow_html=True)

with st.form("create_tenant_form", clear_on_submit=True):
    col1, col2, col3 = st.columns([3, 2, 2], gap="medium")
    with col1:
        display_name = st.text_input(
            "Instance name",
            placeholder="e.g. Acme Corp Support",
        )
    with col2:
        bot_persona = st.text_input(
            "Bot persona (optional)",
            placeholder="e.g. AcmeBot",
        )
    with col3:
        escalation_email = st.text_input(
            "Escalation email (optional)",
            placeholder="e.g. leads@acme.com",
        )

    kb_method = st.radio(
        "Knowledge base source",
        ["Upload text file", "Paste text"],
        horizontal=True,
    )

    kb_text = ""
    if kb_method == "Upload text file":
        uploaded = st.file_uploader("Knowledge base file", type=["txt", "md", "csv"], label_visibility="collapsed")
        if uploaded:
            kb_text = uploaded.read().decode("utf-8", errors="replace")
    else:
        kb_text = st.text_area(
            "Knowledge base content",
            placeholder="Paste your FAQ, product documentation, pricing details…",
            height=180,
            label_visibility="collapsed",
        )

    submitted = st.form_submit_button("Create instance", use_container_width=True)

if submitted:
    if not display_name.strip():
        st.error("Instance name is required.")
    elif not kb_text.strip():
        st.error("Knowledge base content cannot be empty.")
    else:
        with st.spinner("Creating…"):
            extra = {}
            if bot_persona.strip():
                extra["persona"] = bot_persona.strip()
            if escalation_email.strip():
                extra["escalation_email"] = escalation_email.strip()
                
            tenant_id = tenant_store.create_tenant(
                display_name=display_name.strip(),
                knowledge_text=kb_text.strip(),
                extra_config=extra or None,
            )
            import graph as _graph
            _graph.rebuild_tenant_index(tenant_id)

        url = _chatbot_url(tenant_id)
        st.success(f"Instance created: {display_name.strip()}")
        st.markdown(
            f"""
            <div class="result-box">
                <div class="result-label">Chatbot URL</div>
                <div class="result-url">{url}</div>
                <div class="result-id">Tenant ID: {tenant_id}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        time.sleep(0.3)
        st.rerun()

# ── Instance list ─────────────────────────────────────────────────────────────

st.markdown("---")

tenants = tenant_store.list_tenants()

st.markdown(
    f'<div class="section-title">Instances &nbsp;<span style="color:#52525b;font-weight:400;">{len(tenants)}</span></div>',
    unsafe_allow_html=True,
)

if not tenants:
    st.markdown(
        '<p style="color:#52525b;font-size:0.84rem;">No instances yet. Create one above.</p>',
        unsafe_allow_html=True,
    )

for tenant in tenants:
    tid     = tenant.get("tenant_id", "")
    name    = tenant.get("display_name", "Unnamed")
    created = tenant.get("created_at", "")[:10]
    persona = tenant.get("persona", "")
    url     = _chatbot_url(tid)

    persona_str = f" · Persona: {persona}" if persona else ""

    with st.expander(name, expanded=False):
        st.markdown(
            f"""
            <div class="tenant-card">
                <div class="tenant-card-name">{name}</div>
                <div class="tenant-card-id">{tid}</div>
                <div class="tenant-card-meta">Created {created}{persona_str}</div>
                <div class="tenant-card-url">{url}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form(f"update_{tid}"):
            new_name = st.text_input("Display name", value=name, key=f"nm_{tid}")
            new_email = st.text_input("Escalation email", value=tenant.get("escalation_email", ""), key=f"em_{tid}")
            new_file = st.file_uploader(
                "Replace knowledge base (.txt, .md, .csv) — leave blank to keep current",
                type=["txt", "md", "csv"],
                key=f"kb_{tid}",
            )
            c1, c2 = st.columns([2, 1])
            with c1:
                do_update = st.form_submit_button("Save changes", use_container_width=True)
            with c2:
                do_delete = st.form_submit_button(
                    "Delete", use_container_width=True, type="secondary"
                )

        if do_update:
            new_kb = new_file.read().decode("utf-8", errors="replace") if new_file else None
            tenant_store.update_tenant(
                tid,
                display_name=new_name.strip() or name,
                knowledge_text=new_kb,
                extra_config={"escalation_email": new_email.strip() if new_email.strip() else ""}
            )
            import graph as _graph
            if new_kb is not None:
                _graph.rebuild_tenant_index(tid)
            else:
                _graph.clear_caches(tid)
            st.success("Saved.")
            time.sleep(0.25)
            st.rerun()

        if do_delete:
            import graph as _graph
            _graph.delete_tenant_index(tid)
            tenant_store.delete_tenant(tid)
            st.warning(f"Instance '{name}' deleted.")
            time.sleep(0.25)
            st.rerun()
