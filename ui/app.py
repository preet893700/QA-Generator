"""
ui/app.py
Streamlit multi-page entry point.
Renders the home/landing page and shared navigation.
"""
import streamlit as st

st.set_page_config(
    page_title="QA Generator — School Question System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Hero gradient background */
    .hero-card {
        background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 50%, #0ea5e9 100%);
        border-radius: 20px;
        padding: 48px 40px;
        color: white;
        text-align: center;
        margin-bottom: 32px;
        box-shadow: 0 20px 60px rgba(124,58,237,0.3);
    }

    .hero-card h1 {
        font-size: 2.6rem;
        font-weight: 700;
        margin-bottom: 12px;
        letter-spacing: -0.5px;
    }

    .hero-card p {
        font-size: 1.1rem;
        opacity: 0.9;
        max-width: 600px;
        margin: 0 auto;
        line-height: 1.6;
    }

    /* Feature cards */
    .feature-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 28px 24px;
        text-align: center;
        box-shadow: 0 4px 20px rgba(0,0,0,0.06);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        height: 100%;
    }

    .feature-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(0,0,0,0.12);
    }

    .feature-icon {
        font-size: 2.5rem;
        margin-bottom: 16px;
        display: block;
    }

    .feature-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #1e293b;
        margin-bottom: 8px;
    }

    .feature-desc {
        font-size: 0.875rem;
        color: #64748b;
        line-height: 1.5;
    }

    /* Step timeline */
    .step-row {
        display: flex;
        align-items: flex-start;
        gap: 16px;
        margin-bottom: 24px;
    }

    .step-num {
        background: linear-gradient(135deg, #7c3aed, #4f46e5);
        color: white;
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 0.9rem;
        flex-shrink: 0;
    }

    .step-content h4 {
        margin: 0 0 4px;
        font-size: 0.95rem;
        font-weight: 600;
        color: #1e293b;
    }

    .step-content p {
        margin: 0;
        font-size: 0.84rem;
        color: #64748b;
    }

    /* Hide Streamlit default elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

from ui.components.sidebar import render_sidebar
render_sidebar()

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="hero-card">
        <h1>🎓 RAG Question Generator</h1>
        <p>
            AI-powered question generation for schools. Upload your PDFs,
            select subject and difficulty, and generate high-quality MCQ
            and descriptive questions — grounded in your own curriculum content.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Feature Cards ─────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        """
        <div class="feature-card">
            <span class="feature-icon">📤</span>
            <div class="feature-title">Smart PDF Ingestion</div>
            <div class="feature-desc">
                Structure-aware extraction with heading detection,
                zero-shot subject classification, and
                Bloom taxonomy tagging — all automatic.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        """
        <div class="feature-card">
            <span class="feature-icon">⚡</span>
            <div class="feature-title">Hybrid RAG Retrieval</div>
            <div class="feature-desc">
                BM25 + vector search with CrossEncoder reranking.
                Context is always filtered by subject and difficulty
                for maximum relevance.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col3:
    st.markdown(
        """
        <div class="feature-card">
            <span class="feature-icon">📚</span>
            <div class="feature-title">Quality Guardrails</div>
            <div class="feature-desc">
                Every question passes Pydantic validation,
                semantic deduplication, and faithfulness checking
                before reaching teacher review.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── How it Works ──────────────────────────────────────────────────────────────
st.markdown("## How It Works")
st.markdown(
    """
    <div class="step-row">
        <div class="step-num">1</div>
        <div class="step-content">
            <h4>Upload PDF</h4>
            <p>Go to the <strong>Upload</strong> page and upload any school textbook or note PDF.</p>
        </div>
    </div>
    <div class="step-row">
        <div class="step-num">2</div>
        <div class="step-content">
            <h4>Generate Questions</h4>
            <p>On the <strong>Generate</strong> page, pick subject, topic, difficulty and question count.</p>
        </div>
    </div>
    <div class="step-row">
        <div class="step-num">3</div>
        <div class="step-content">
            <h4>Review & Approve</h4>
            <p>Review questions with full context. Approve them to send to the <strong>Question Bank</strong>.</p>
        </div>
    </div>
    <div class="step-row">
        <div class="step-num">4</div>
        <div class="step-content">
            <h4>Export Exam Paper</h4>
            <p>Export any set of approved questions as a formatted PDF exam paper via the <strong>Question Bank</strong>.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")
st.markdown(
    "<p style='text-align:center;color:#94a3b8;font-size:0.8rem;'>"
    "Powered by Groq · ChromaDB · HuggingFace · MongoDB · LangChain"
    "</p>",
    unsafe_allow_html=True,
)
