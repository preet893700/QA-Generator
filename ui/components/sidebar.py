"""
ui/components/sidebar.py
Shared sidebar rendered on every Streamlit page.
Shows API connection status and navigation info.
"""
import streamlit as st
import httpx
from config.settings import get_settings


def render_sidebar() -> None:
    """Render the shared sidebar with system status and branding."""
    settings = get_settings()
    api_base = settings.get_api_base_url()

    with st.sidebar:
        st.markdown(
            """
            <div style="text-align:center;padding:16px 0 8px;">
                <div style="font-size:2rem;">🎓</div>
                <h2 style="margin:4px 0;font-size:1.1rem;color:#7c3aed;">
                    QA Generator
                </h2>
                <p style="font-size:0.75rem;color:#94a3b8;margin:0;">
                    RAG-Powered School Questions
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.markdown("### 📡 System Status")

        # ── API Health Check ──────────────────────────────────────────────────
        try:
            resp = httpx.get(f"{api_base}/api/v1/health", timeout=3.0)
            if resp.status_code == 200:
                data = resp.json()
                mongo_ok = data.get("mongodb") == "ok"
                chroma_ok = data.get("chromadb") == "ok"
                doc_count = data.get("chromadb_doc_count", 0)

                st.markdown(
                    f"{'🟢' if mongo_ok else '🔴'} **MongoDB:** "
                    f"{'Connected' if mongo_ok else 'Unavailable'}"
                )
                st.markdown(
                    f"{'🟢' if chroma_ok else '🔴'} **ChromaDB:** "
                    f"{'OK' if chroma_ok else 'Unavailable'} "
                    f"({doc_count:,} chunks)"
                )
                bm25 = data.get("bm25_index", "not_initialised")
                st.markdown(
                    f"{'🟢' if bm25 == 'loaded' else '🟡'} **BM25 Index:** {bm25}"
                )
                st.markdown(
                    f"🤖 **Model:** `{data.get('embedding_model','').split('/')[-1]}`"
                )
            else:
                st.error("API returned non-200 status.")
        except Exception:
            st.error("⚠️ API unreachable. Start FastAPI first.")
            st.code(f"python main.py", language="bash")

        st.markdown("---")
        st.markdown("### 🗂️ Navigation")
        st.markdown(
            """
            - **📤 Upload** — Ingest PDFs
            - **⚡ Generate** — Create questions
            - **📚 Question Bank** — Review & Export
            """
        )

        st.markdown("---")
        st.caption(f"API: `{api_base}`")
