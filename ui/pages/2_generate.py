"""
ui/pages/2_generate.py
Page 2: Generate Questions via RAG.
Form inputs → API call → display question cards → approve/reject.
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import httpx
import streamlit as st

from config.settings import get_settings
from ui.components.question_card import render_question_card
from ui.components.sidebar import render_sidebar

st.set_page_config(
    page_title="Generate Questions — QA Generator",
    page_icon="⚡",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .gen-hero {
        background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%);
        border-radius: 16px;
        padding: 28px 32px;
        color: white;
        margin-bottom: 28px;
        box-shadow: 0 12px 40px rgba(124, 58, 237, 0.25);
    }
    .gen-hero h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 6px; }
    .gen-hero p  { font-size: 0.9rem; opacity: 0.9; margin: 0; }

    .meta-box {
        background: #f0f9ff;
        border: 1px solid #bae6fd;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 16px;
    }
    .meta-box h4 { margin: 0 0 10px; font-size: 0.9rem; color: #0284c7; font-weight: 600; }

    .retrieval-chunk {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 10px 14px;
        margin: 6px 0;
        font-size: 0.83rem;
        color: #475569;
    }

    .summary-bar {
        background: linear-gradient(90deg, #d1fae5, #e0f2fe);
        border-radius: 10px;
        padding: 14px 20px;
        margin: 16px 0;
        display: flex;
        gap: 32px;
        align-items: center;
    }

    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

render_sidebar()
settings = get_settings()
API_BASE = settings.get_api_base_url()

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="gen-hero">
        <h1>⚡ Generate Questions</h1>
        <p>Select subject, topic, difficulty and question type.
        The RAG pipeline retrieves relevant context and generates grounded questions.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Form ──────────────────────────────────────────────────────────────────────
with st.form("generate_form", clear_on_submit=False):
    col1, col2 = st.columns(2)

    with col1:
        subject = st.selectbox(
            "📚 Subject",
            ["Physics", "Chemistry", "Biology", "Mathematics",
             "History", "Geography", "Computer Science", "Economics"],
            index=0,
        )
        topic = st.text_input(
            "📝 Topic Focus",
            placeholder="e.g. Newton's Laws of Motion",
            help="Be specific — this drives both retrieval and generation.",
        )
        difficulty = st.radio(
            "📊 Difficulty",
            ["easy", "medium", "hard"],
            index=1,
            horizontal=True,
        )

    with col2:
        num_questions = st.slider(
            "🔢 Number of Questions",
            min_value=1,
            max_value=20,
            value=5,
            step=1,
        )
        question_type = st.radio(
            "📋 Question Type",
            ["MCQ", "descriptive", "mixed"],
            index=0,
            horizontal=True,
            help="'mixed' splits evenly between MCQ and descriptive.",
        )
        st.markdown("")
        st.markdown(
            f"<small>Will generate <strong>{num_questions}</strong> "
            f"<strong>{question_type}</strong> questions at "
            f"<strong>{difficulty}</strong> difficulty.</small>",
            unsafe_allow_html=True,
        )

    submitted = st.form_submit_button("🚀 Generate Questions", type="primary", use_container_width=True)

# ── Generation ────────────────────────────────────────────────────────────────
if submitted:
    if not topic.strip():
        st.error("Please enter a topic.")
        st.stop()

    status_messages = [
        "🔍 Running hybrid retrieval (BM25 + vector)...",
        "📐 CrossEncoder reranking top chunks...",
        "🧠 Calling Groq LLM (llama-3.1-8b-instant)...",
        "✅ Validating JSON output...",
        "🔄 Deduplication check...",
        "🔒 Faithfulness verification...",
        "💾 Saving to MongoDB...",
    ]

    with st.spinner(""):
        placeholder = st.empty()
        import time
        for i, msg in enumerate(status_messages[:-3]):
            placeholder.info(msg)
            time.sleep(0.4)

        try:
            with httpx.Client(timeout=180.0) as client:
                placeholder.info("🧠 Calling Groq LLM — this may take 15-30s...")
                resp = client.post(
                    f"{API_BASE}/api/v1/generate",
                    json={
                        "subject": subject,
                        "topic": topic,
                        "difficulty": difficulty,
                        "num_questions": num_questions,
                        "question_type": question_type,
                    },
                )

            placeholder.empty()

            if resp.status_code == 200:
                data = resp.json()
                questions = data.get("questions", [])
                retrieval_meta = data.get("retrieval_metadata", {})

                # Store in session state for approve/reject actions
                st.session_state["generated_questions"] = questions
                st.session_state["retrieval_meta"] = retrieval_meta
                st.session_state["gen_stats"] = {
                    "total_generated": data.get("total_generated", 0),
                    "total_saved": data.get("total_saved", 0),
                    "dedup_rejected": data.get("dedup_rejected", 0),
                    "faithfulness_rejected": data.get("faithfulness_rejected", 0),
                }
                st.session_state["generation_id"] = data.get("generation_id", "")

            elif resp.status_code == 422:
                st.error(f"❌ {resp.json().get('detail', 'Retrieval failed — insufficient context.')}")
                st.info("💡 Make sure you have uploaded PDFs for this subject before generating.")
                st.stop()
            else:
                st.error(f"API error {resp.status_code}: {resp.text[:300]}")
                st.stop()

        except httpx.ConnectError:
            st.error("❌ Cannot connect to FastAPI. Run: `python main.py`")
            st.stop()
        except Exception as exc:
            st.error(f"❌ {exc}")
            st.stop()

# ── Display Generated Questions ───────────────────────────────────────────────
if "generated_questions" in st.session_state and st.session_state["generated_questions"]:
    questions = st.session_state["generated_questions"]
    stats = st.session_state.get("gen_stats", {})
    retrieval_meta = st.session_state.get("retrieval_meta", {})

    # ── Summary bar ──────────────────────────────────────────────────────────
    st.markdown("---")
    s_col1, s_col2, s_col3, s_col4 = st.columns(4)
    s_col1.metric("Generated", stats.get("total_generated", 0))
    s_col2.metric("Saved (pending review)", stats.get("total_saved", 0))
    s_col3.metric("Dedup Rejected", stats.get("dedup_rejected", 0))
    s_col4.metric("Faithfulness Rejected", stats.get("faithfulness_rejected", 0))

    # ── Retrieval metadata expander ───────────────────────────────────────────
    with st.expander("🔍 Retrieval Metadata", expanded=False):
        for q_type_key, meta in retrieval_meta.items():
            st.markdown(f"**{q_type_key}** — Query: `{meta.get('query_used', '')}`")
            chunks = meta.get("chunks", [])
            for chunk in chunks:
                st.markdown(
                    f'<div class="retrieval-chunk">'
                    f'📄 <strong>{chunk.get("source", "")}</strong> · '
                    f'{chunk.get("heading", "")} · '
                    f'pp.{chunk.get("page_range", "")} · '
                    f'Rerank: <strong>{chunk.get("rerank_score", 0):.3f}</strong>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    # ── Bulk approve buttons ──────────────────────────────────────────────────
    st.markdown(f"### 📋 {len(questions)} Questions (Pending Review)")
    bulk_col1, bulk_col2, _ = st.columns([1, 1, 4])

    def _approve_all():
        api_base = f"http://{settings.fastapi_host}:{settings.fastapi_port}"
        approved_count = 0
        with httpx.Client(timeout=30.0) as client:
            for q in st.session_state.get("generated_questions", []):
                qid = q.get("_id", "")
                if qid:
                    r = client.patch(f"{api_base}/api/v1/questions/{qid}/approve")
                    if r.status_code == 200:
                        approved_count += 1
        st.success(f"✅ {approved_count} questions approved and moved to Question Bank!")
        st.session_state.pop("generated_questions", None)

    with bulk_col1:
        if st.button("✅ Approve All", use_container_width=True, type="primary"):
            _approve_all()
            st.rerun()

    with bulk_col2:
        if st.button("🗑️ Clear Results", use_container_width=True):
            st.session_state.pop("generated_questions", None)
            st.rerun()

    # ── Individual question cards ─────────────────────────────────────────────
    def _on_approve(qid: str):
        with httpx.Client(timeout=30.0) as client:
            r = client.patch(f"{API_BASE}/api/v1/questions/{qid}/approve")
        if r.status_code == 200:
            st.toast(f"✅ Question approved!", icon="✅")
        else:
            st.toast("❌ Failed to approve.", icon="❌")

    def _on_reject(qid: str):
        with httpx.Client(timeout=30.0) as client:
            r = client.patch(f"{API_BASE}/api/v1/questions/{qid}/reject")
        if r.status_code == 200:
            st.toast("🗑️ Question rejected.", icon="🗑️")
        else:
            st.toast("❌ Failed to reject.", icon="❌")

    for i, q in enumerate(questions, start=1):
        render_question_card(
            question=q,
            index=i,
            show_approve_reject=True,
            on_approve=_on_approve,
            on_reject=_on_reject,
        )

elif "generated_questions" not in st.session_state:
    st.markdown("---")
    st.info("👆 Fill in the form above and click **Generate Questions** to begin.")
