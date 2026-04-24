"""
ui/components/question_card.py
Reusable Streamlit component to display a single question
(MCQ or Descriptive) as an expandable styled card.
"""
import streamlit as st
from typing import Any, Dict


DIFFICULTY_COLOR = {
    "easy": "#22c55e",
    "medium": "#f59e0b",
    "hard": "#ef4444",
}

BLOOM_COLOR = {
    "Remember": "#6366f1",
    "Understand": "#0ea5e9",
    "Apply": "#10b981",
    "Analyze": "#f97316",
}


def _badge(label: str, color: str) -> str:
    return (
        f'<span style="background:{color};color:#fff;padding:2px 10px;'
        f'border-radius:12px;font-size:0.75rem;font-weight:600;">{label}</span>'
    )


def render_question_card(
    question: Dict[str, Any],
    index: int,
    show_approve_reject: bool = False,
    on_approve=None,
    on_reject=None,
) -> None:
    """
    Render a single question inside a styled Streamlit expander.

    Args:
        question:            Question dict from MongoDB / API.
        index:               Display index (for label).
        show_approve_reject: Whether to render Approve/Reject buttons.
        on_approve:          Callback(question_id) called on approve click.
        on_reject:           Callback(question_id) called on reject click.
    """
    q_type = question.get("type", "MCQ")
    q_text = question.get("question_text", question.get("question", "—"))
    difficulty = question.get("difficulty", "medium").lower()
    bloom = question.get("bloom_level", "Understand")
    subject = question.get("subject", "")
    topic = question.get("topic", "")
    tags = question.get("tags", [])
    status = question.get("review_status", "pending")
    q_id = question.get("_id", "")

    diff_color = DIFFICULTY_COLOR.get(difficulty, "#94a3b8")
    bloom_color = BLOOM_COLOR.get(bloom, "#64748b")

    label = f"Q{index}. {q_text[:90]}{'...' if len(q_text) > 90 else ''}"

    with st.expander(label, expanded=False):
        # ── Header badges ─────────────────────────────────────────────────────
        st.markdown(
            " &nbsp; ".join([
                _badge(q_type, "#7c3aed"),
                _badge(difficulty.capitalize(), diff_color),
                _badge(bloom, bloom_color),
                _badge(subject, "#0284c7") if subject else "",
            ]),
            unsafe_allow_html=True,
        )
        st.markdown("")

        # ── Question text ─────────────────────────────────────────────────────
        st.markdown(f"**{q_text}**")
        st.markdown("")

        # ── MCQ Options ───────────────────────────────────────────────────────
        if q_type == "MCQ":
            options = question.get("options", {}) or {}
            correct = question.get("answer", "")
            for opt_key in ["A", "B", "C", "D"]:
                opt_text = options.get(opt_key, "")
                if not opt_text:
                    continue
                if opt_key == correct:
                    st.markdown(
                        f'<div style="background:#d1fae5;padding:6px 12px;'
                        f'border-radius:6px;margin:3px 0;border-left:3px solid #22c55e;">'
                        f'✅ <strong>{opt_key}.</strong> {opt_text}</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div style="padding:6px 12px;border-radius:6px;margin:3px 0;'
                        f'background:#f8fafc;border-left:3px solid #e2e8f0;">'
                        f'<strong>{opt_key}.</strong> {opt_text}</div>',
                        unsafe_allow_html=True,
                    )

            explanation = question.get("explanation", "")
            if explanation:
                st.markdown("")
                st.info(f"💡 **Explanation:** {explanation}")

        # ── Descriptive ───────────────────────────────────────────────────────
        elif q_type == "descriptive":
            points = question.get("expected_answer_points", []) or []
            model_answer = question.get("model_answer", "")
            marks = question.get("marks", 5)

            st.markdown(f"**Marks:** {marks}")

            if points:
                st.markdown("**Expected Answer Points:**")
                for p in points:
                    st.markdown(f"  - {p}")

            if model_answer:
                st.markdown(
                    f'<div style="background:#f1f5f9;padding:12px 16px;border-radius:8px;'
                    f'margin-top:10px;border:1px solid #e2e8f0;">'
                    f'<strong>📄 Model Answer:</strong><br/>{model_answer}</div>',
                    unsafe_allow_html=True,
                )

        # ── Meta info ─────────────────────────────────────────────────────────
        st.markdown("")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.caption(f"📚 Topic: {topic}")
        with col2:
            src = question.get("source_document", "")
            if src:
                st.caption(f"📄 Source: {src[:30]}")
        with col3:
            if tags:
                st.caption(f"🏷️ {', '.join(tags[:3])}")

        # ── Status badge ──────────────────────────────────────────────────────
        status_colors = {"pending": "#f59e0b", "approved": "#22c55e", "rejected": "#ef4444"}
        st.markdown(
            _badge(status.upper(), status_colors.get(status, "#94a3b8")),
            unsafe_allow_html=True,
        )

        # ── Approve / Reject buttons ──────────────────────────────────────────
        if show_approve_reject and status == "pending":
            st.markdown("")
            btn_col1, btn_col2, _ = st.columns([1, 1, 4])
            with btn_col1:
                if st.button("✅ Approve", key=f"approve_{q_id}_{index}"):
                    if on_approve and q_id:
                        on_approve(q_id)
            with btn_col2:
                if st.button("❌ Reject", key=f"reject_{q_id}_{index}"):
                    if on_reject and q_id:
                        on_reject(q_id)
