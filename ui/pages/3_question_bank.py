"""
ui/pages/3_question_bank.py
Page 3: Question Bank — filter, view, approve, and export approved questions.
Includes bar charts, donut chart, paginated table, and PDF export via reportlab.
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import io
from datetime import datetime
from typing import Any, Dict, List

import httpx
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)

from config.settings import get_settings
from ui.components.question_card import render_question_card
from ui.components.sidebar import render_sidebar

st.set_page_config(
    page_title="Question Bank — QA Generator",
    page_icon="📚",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .bank-hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0284c7 100%);
        border-radius: 16px;
        padding: 28px 32px;
        color: white;
        margin-bottom: 28px;
        box-shadow: 0 12px 40px rgba(0,0,0,0.3);
    }
    .bank-hero h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 6px; }
    .bank-hero p  { font-size: 0.9rem; opacity: 0.85; margin: 0; }

    .stat-card {
        background: white;
        border-radius: 14px;
        border: 1px solid #e2e8f0;
        padding: 18px 20px 14px;
        text-align: center;
        box-shadow: 0 4px 16px rgba(0,0,0,0.05);
    }
    .stat-number { font-size: 2.2rem; font-weight: 700; color: #0284c7; line-height: 1; }
    .stat-label  { font-size: 0.78rem; color: #64748b; margin-top: 4px; font-weight: 500; }

    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

render_sidebar()
settings = get_settings()
API_BASE = settings.get_api_base_url()

SUBJECTS = ["All", "Physics", "Chemistry", "Biology", "Mathematics",
            "History", "Geography", "Computer Science", "Economics"]
DIFFICULTIES = ["All", "easy", "medium", "hard"]
BLOOM_LEVELS = ["All", "Remember", "Understand", "Apply", "Analyze"]
TYPES = ["All", "MCQ", "descriptive"]


# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="bank-hero">
        <h1>📚 Question Bank</h1>
        <p>Browse, filter and export all teacher-approved questions.
        Export a formatted PDF exam paper at any time.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ── Fetch stats ───────────────────────────────────────────────────────────────
@st.cache_data(ttl=30)
def fetch_stats() -> Dict[str, Any]:
    try:
        with httpx.Client(timeout=10.0) as client:
            r = client.get(f"{API_BASE}/api/v1/questions/bank/stats")
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"total": 0, "by_subject": {}, "by_difficulty": {}, "by_type": {}}


@st.cache_data(ttl=15)
def fetch_bank_questions(
    subject: str, difficulty: str, bloom: str, q_type: str, page: int, page_size: int
) -> Dict[str, Any]:
    params: Dict[str, Any] = {"page": page, "page_size": page_size}
    if subject != "All":
        params["subject"] = subject
    if difficulty != "All":
        params["difficulty"] = difficulty
    if bloom != "All":
        params["bloom_level"] = bloom
    if q_type != "All":
        params["question_type"] = q_type
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(f"{API_BASE}/api/v1/questions/bank", params=params)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"questions": [], "total": 0, "page": 1, "page_size": page_size, "total_pages": 1}


# ── Stats Dashboard ───────────────────────────────────────────────────────────
stats = fetch_stats()
total = stats.get("total", 0)
by_subject = stats.get("by_subject", {})
by_difficulty = stats.get("by_difficulty", {})
by_type = stats.get("by_type", {})

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f'<div class="stat-card"><div class="stat-number">{total:,}</div>'
        f'<div class="stat-label">Total Approved</div></div>',
        unsafe_allow_html=True,
    )
with c2:
    mcq_count = by_type.get("MCQ", 0)
    st.markdown(
        f'<div class="stat-card"><div class="stat-number">{mcq_count:,}</div>'
        f'<div class="stat-label">MCQ Questions</div></div>',
        unsafe_allow_html=True,
    )
with c3:
    desc_count = by_type.get("descriptive", 0)
    st.markdown(
        f'<div class="stat-card"><div class="stat-number">{desc_count:,}</div>'
        f'<div class="stat-label">Descriptive Questions</div></div>',
        unsafe_allow_html=True,
    )
with c4:
    subject_count = len([s for s in by_subject if by_subject[s] > 0])
    st.markdown(
        f'<div class="stat-card"><div class="stat-number">{subject_count}</div>'
        f'<div class="stat-label">Subjects Covered</div></div>',
        unsafe_allow_html=True,
    )

# ── Charts ────────────────────────────────────────────────────────────────────
if by_subject or by_difficulty:
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        if by_subject:
            st.markdown("#### By Subject")
            fig_bar = px.bar(
                x=list(by_subject.keys()),
                y=list(by_subject.values()),
                color=list(by_subject.values()),
                color_continuous_scale="Purples",
                labels={"x": "Subject", "y": "Questions"},
            )
            fig_bar.update_layout(
                showlegend=False,
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_bar, use_container_width=True)

    with chart_col2:
        if by_difficulty:
            st.markdown("#### Difficulty Distribution")
            diff_colors = {"easy": "#22c55e", "medium": "#f59e0b", "hard": "#ef4444"}
            colors_list = [diff_colors.get(k, "#94a3b8") for k in by_difficulty]
            fig_donut = go.Figure(data=[go.Pie(
                labels=list(by_difficulty.keys()),
                values=list(by_difficulty.values()),
                hole=0.55,
                marker_colors=colors_list,
                textinfo="label+percent",
            )])
            fig_donut.update_layout(
                showlegend=False,
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
            )
            st.plotly_chart(fig_donut, use_container_width=True)

st.markdown("---")

# ── Sidebar Filters ───────────────────────────────────────────────────────────
st.markdown("### 🔎 Filter & Browse")
f_col1, f_col2, f_col3, f_col4 = st.columns(4)
with f_col1:
    filter_subject = st.selectbox("Subject", SUBJECTS, key="bank_subject")
with f_col2:
    filter_diff = st.selectbox("Difficulty", DIFFICULTIES, key="bank_diff")
with f_col3:
    filter_bloom = st.selectbox("Bloom Level", BLOOM_LEVELS, key="bank_bloom")
with f_col4:
    filter_type = st.selectbox("Type", TYPES, key="bank_type")

page_size = 10
if "bank_page" not in st.session_state:
    st.session_state["bank_page"] = 1

result = fetch_bank_questions(
    subject=filter_subject,
    difficulty=filter_diff,
    bloom=filter_bloom,
    q_type=filter_type,
    page=st.session_state["bank_page"],
    page_size=page_size,
)

questions: List[Dict[str, Any]] = result.get("questions", [])
total_q = result.get("total", 0)
total_pages = result.get("total_pages", 1)

st.markdown(f"**{total_q:,} questions** found.")

# ── Export button ─────────────────────────────────────────────────────────────
if questions:
    def generate_pdf_exam(qs: List[Dict[str, Any]]) -> bytes:
        """Generate a formatted exam paper PDF using reportlab."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2.5 * cm,
            bottomMargin=2 * cm,
        )
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle(
            "Title",
            parent=styles["Title"],
            fontSize=18,
            textColor=colors.HexColor("#1e293b"),
            fontName="Helvetica-Bold",
        )
        subject_label = filter_subject if filter_subject != "All" else "Multi-Subject"
        story.append(Paragraph(f"{subject_label} — Exam Paper", title_style))
        story.append(Spacer(1, 0.3 * cm))

        subtitle_style = ParagraphStyle(
            "Subtitle", parent=styles["Normal"],
            fontSize=10, textColor=colors.HexColor("#64748b"),
        )
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%d %B %Y')} | "
            f"Total Questions: {len(qs)} | Difficulty: {filter_diff.capitalize()}",
            subtitle_style,
        ))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e2e8f0")))
        story.append(Spacer(1, 0.5 * cm))

        # Instructions
        story.append(Paragraph("<b>Instructions:</b> Answer all questions. "
                                "All questions carry equal marks unless stated otherwise.",
                                styles["Normal"]))
        story.append(Spacer(1, 0.5 * cm))

        # Questions
        q_style = ParagraphStyle(
            "QStyle", parent=styles["Normal"],
            fontSize=11, spaceAfter=4, leading=16,
        )
        opt_style = ParagraphStyle(
            "OptStyle", parent=styles["Normal"],
            fontSize=10, leftIndent=20, spaceAfter=2, leading=14,
        )
        ans_style = ParagraphStyle(
            "AnsStyle", parent=styles["Normal"],
            fontSize=9, textColor=colors.HexColor("#22c55e"),
            leftIndent=20,
        )

        mcq_qs = [q for q in qs if q.get("type") == "MCQ"]
        desc_qs = [q for q in qs if q.get("type") == "descriptive"]

        # MCQ Section
        if mcq_qs:
            story.append(Paragraph("<b>SECTION A — Multiple Choice Questions</b>",
                                    styles["Heading2"]))
            story.append(Spacer(1, 0.3 * cm))
            for i, q in enumerate(mcq_qs, 1):
                story.append(Paragraph(f"<b>Q{i}.</b> {q.get('question_text', '')}", q_style))
                options = q.get("options") or {}
                for key in ["A", "B", "C", "D"]:
                    val = options.get(key, "")
                    if val:
                        story.append(Paragraph(f"({key}) {val}", opt_style))
                story.append(Spacer(1, 0.3 * cm))

        # Descriptive Section
        if desc_qs:
            story.append(PageBreak())
            story.append(Paragraph("<b>SECTION B — Descriptive Questions</b>",
                                    styles["Heading2"]))
            story.append(Spacer(1, 0.3 * cm))
            for i, q in enumerate(desc_qs, 1):
                marks = q.get("marks", 5)
                story.append(Paragraph(
                    f"<b>Q{i}.</b> {q.get('question_text', '')} "
                    f"<font color='#0284c7'>[{marks} marks]</font>",
                    q_style,
                ))
                story.append(Spacer(1, 2.0 * cm))  # Space for student answer

        # Answer Key (MCQ) on final page
        if mcq_qs:
            story.append(PageBreak())
            story.append(Paragraph("<b>Answer Key — Section A</b>", styles["Heading2"]))
            story.append(Spacer(1, 0.3 * cm))
            ans_data = [["Q#", "Answer", "Explanation"]]
            for i, q in enumerate(mcq_qs, 1):
                ans_data.append([
                    str(i),
                    q.get("answer", ""),
                    (q.get("explanation") or "")[:80],
                ])
            tbl = Table(ans_data, colWidths=[1.5 * cm, 2 * cm, 13 * cm])
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7c3aed")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(tbl)

        doc.build(story)
        return buffer.getvalue()

    export_col, _ = st.columns([1, 3])
    with export_col:
        if st.button("📥 Export as PDF Exam Paper", type="primary", use_container_width=True):
            with st.spinner("Generating PDF..."):
                # Fetch all matching questions (up to 100) for export
                export_result = fetch_bank_questions(
                    subject=filter_subject, difficulty=filter_diff,
                    bloom=filter_bloom, q_type=filter_type,
                    page=1, page_size=100,
                )
                export_qs = export_result.get("questions", [])
                pdf_bytes = generate_pdf_exam(export_qs)

            fname = f"exam_{filter_subject.lower()}_{filter_diff}_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            st.download_button(
                label="📥 Download PDF",
                data=pdf_bytes,
                file_name=fname,
                mime="application/pdf",
            )

# ── Question Cards ────────────────────────────────────────────────────────────
st.markdown(f"#### Questions — Page {st.session_state['bank_page']} of {total_pages}")

if not questions:
    st.info("No questions found in the Question Bank matching these filters. "
            "Generate and approve questions first!")
else:
    for i, q in enumerate(questions, start=(st.session_state["bank_page"] - 1) * page_size + 1):
        render_question_card(q, index=i, show_approve_reject=False)

# ── Pagination ────────────────────────────────────────────────────────────────
if total_pages > 1:
    st.markdown("")
    pg_col1, pg_col2, pg_col3 = st.columns([1, 2, 1])
    with pg_col1:
        if st.button("⬅️ Previous", disabled=st.session_state["bank_page"] <= 1):
            st.session_state["bank_page"] -= 1
            st.cache_data.clear()
            st.rerun()
    with pg_col2:
        st.markdown(
            f"<p style='text-align:center;color:#64748b;'>"
            f"Page {st.session_state['bank_page']} of {total_pages}</p>",
            unsafe_allow_html=True,
        )
    with pg_col3:
        if st.button("Next ➡️", disabled=st.session_state["bank_page"] >= total_pages):
            st.session_state["bank_page"] += 1
            st.cache_data.clear()
            st.rerun()
