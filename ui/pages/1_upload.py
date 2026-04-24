"""
ui/pages/1_upload.py
Page 1: PDF Upload & Asynchronous Processing.
Polls backend for ingestion progress to avoid timeouts.
"""
import io
import sys
import os
import time

# ── Path fix so pages can import from project root ────────────────────────────
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import httpx
import plotly.express as px
import streamlit as st

from config.settings import get_settings
from ui.components.sidebar import render_sidebar

st.set_page_config(
    page_title="Upload PDFs — QA Generator",
    page_icon="📤",
    layout="wide",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .upload-hero {
        background: linear-gradient(135deg, #059669 0%, #0284c7 100%);
        border-radius: 16px;
        padding: 32px 32px 28px;
        color: white;
        margin-bottom: 28px;
        box-shadow: 0 12px 40px rgba(5, 150, 105, 0.25);
    }
    .upload-hero h1 { font-size: 1.8rem; font-weight: 700; margin: 0 0 8px; }
    .upload-hero p  { font-size: 0.95rem; opacity: 0.9; margin: 0; }

    .stat-card {
        background: white;
        border-radius: 14px;
        border: 1px solid #e2e8f0;
        padding: 20px 20px 16px;
        text-align: center;
        box-shadow: 0 4px 16px rgba(0,0,0,0.05);
    }
    .stat-number { font-size: 2.4rem; font-weight: 700; color: #7c3aed; line-height: 1; }
    .stat-label  { font-size: 0.8rem; color: #64748b; margin-top: 4px; font-weight: 500; }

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
    <div class="upload-hero">
        <h1>📤 Upload & Process PDF</h1>
        <p>Upload school textbooks, notes, or syllabi. The system will extract,
        chunk, classify, and embed them asynchronously for question generation.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── File Uploader ─────────────────────────────────────────────────────────────
uploaded_file = st.file_uploader(
    "Choose a PDF file (max 50MB)",
    type=["pdf"],
    help="Upload Physics, Chemistry, Biology, Maths or any subject PDF.",
)

if uploaded_file is not None:
    file_size_mb = len(uploaded_file.getvalue()) / 1024 / 1024
    st.info(f"📄 **{uploaded_file.name}** — {file_size_mb:.2f} MB")

    col_btn, _ = st.columns([1, 4])
    with col_btn:
        process_btn = st.button("🚀 Process PDF", type="primary", use_container_width=True)

    if process_btn:
        # ── Start Ingestion ───────────────────────────────────────────────────
        try:
            status_container = st.empty()
            progress_bar = st.progress(0, text="Uploading file...")
            
            file_bytes = uploaded_file.getvalue()
            with httpx.Client(timeout=60.0) as client:
                # Trigger the async task
                resp = client.post(
                    f"{API_BASE}/api/v1/ingest",
                    files={"file": (uploaded_file.name, io.BytesIO(file_bytes), "application/pdf")},
                )
            
            if resp.status_code == 200:
                task_id = resp.json().get("task_id")
                
                # ── Polling Loop ──────────────────────────────────────────────
                completed = False
                while not completed:
                    time.sleep(2)
                    with httpx.Client(timeout=10.0) as client:
                        status_resp = client.get(f"{API_BASE}/api/v1/ingest/status/{task_id}")
                    
                    if status_resp.status_code != 200:
                        st.error(f"Failed to poll status: {status_resp.text}")
                        break
                    
                    status_data = status_resp.json()
                    status = status_data.get("status")
                    progress = status_data.get("progress", 0)
                    step = status_data.get("step", "Processing...")
                    
                    progress_bar.progress(progress, text=f"**Status:** {step}")
                    
                    if status == "completed":
                        completed = True
                        data = status_data.get("result", {})
                        status_container.success(
                            f"✅ Successfully processed **{uploaded_file.name}** "
                            f"in {data.get('ingestion_time_ms', 0):,}ms"
                        )
                        
                        # ── Results Visualization ─────────────────────────────
                        st.markdown("### 📊 Ingestion Results")
                        c1, c2, c3 = st.columns(3)
                        with c1:
                            st.markdown(
                                f'<div class="stat-card">'
                                f'<div class="stat-number">{data.get("chunks_created", 0):,}</div>'
                                f'<div class="stat-label">Chunks Created</div></div>',
                                unsafe_allow_html=True,
                            )
                        with c2:
                            dist = data.get("subject_distribution", {})
                            top_subject = max(dist, key=dist.get) if dist else "—"
                            st.markdown(
                                f'<div class="stat-card">'
                                f'<div class="stat-number" style="font-size:1.6rem;">{top_subject}</div>'
                                f'<div class="stat-label">Primary Subject</div></div>',
                                unsafe_allow_html=True,
                            )
                        with c3:
                            time_s = data.get("ingestion_time_ms", 0) / 1000
                            st.markdown(
                                f'<div class="stat-card">'
                                f'<div class="stat-number">{time_s:.1f}s</div>'
                                f'<div class="stat-label">Total Time</div></div>',
                                unsafe_allow_html=True,
                            )

                        # Subject pie chart
                        dist = data.get("subject_distribution", {})
                        if dist:
                            st.markdown("### 🥧 Subject Distribution")
                            fig = px.pie(
                                names=list(dist.keys()),
                                values=list(dist.values()),
                                color_discrete_sequence=px.colors.qualitative.Set3,
                                hole=0.4,
                            )
                            fig.update_layout(height=400, margin=dict(t=20, b=20))
                            st.plotly_chart(fig, use_container_width=True)
                        
                        # Warnings
                        warnings = data.get("warnings", [])
                        if warnings:
                            for w in warnings: st.warning(w)

                    elif status == "failed":
                        completed = True
                        progress_bar.progress(100, text="❌ Failed")
                        status_container.error(f"❌ Ingestion failed: {status_data.get('error_message')}")
            else:
                st.error(f"❌ Initial request failed: {resp.status_code} - {resp.text}")

        except Exception as exc:
            st.error(f"❌ Connection error: {exc}")

# ── Footer ────────────────────────────────────────────────────────────────────
else:
    st.markdown("---")
    st.markdown("### 📘 System Process")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        **1. Structure Extraction**
        PyMuPDF detects font patterns and layouts.
        
        **2. Smart Chunking**
        Splitting by headers to maintain context.
        """)
    with c2:
        st.markdown("""
        **3. Subject AI**
        Zero-shot classification for tagging chunks.
        
        **4. Vector & Lexical**
        Hybrid indexing for perfect retrieval.
        """)
