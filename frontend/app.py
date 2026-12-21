import streamlit as st
from datetime import datetime

st.set_page_config(page_title="Knowledge Brain — Member 4 Dashboard", layout="wide")

# --- 1. Sample Data (matches Member 2's SQLite schema shape) ---
if "memories" not in st.session_state:
    st.session_state.memories = [
        {
            "id": 1,
            "project_id": "orbit-26",
            "content": "Project uses SQLite as a single-file local database for storing memory cards.",
            "status": "active",
            "confidence": 0.95,
            "source": "chat_12 (Team Kickoff)",
            "timestamp": "2026-12-21 10:15",
            "conflicts_with": None,
            "history": ["Initially considered PostgreSQL (2026-12-20)"],
        },
        {
            "id": 2,
            "project_id": "orbit-26",
            "content": "Hackathon submission deadline is Dec 22, 2:15 PM–3:00 PM.",
            "status": "active",
            "confidence": 0.98,
            "source": "NUCLEUS_Hackathon_Kickoff.pdf",
            "timestamp": "2026-12-21 11:00",
            "conflicts_with": 3,
            "history": ["Updated after kickoff PDF review"],
        },
        {
            "id": 3,
            "project_id": "orbit-26",
            "content": "Hackathon deadline is Dec 20 at 5:00 PM.",
            "status": "superseded",
            "confidence": 0.60,
            "source": "chat_04 (Old note)",
            "timestamp": "2026-12-18 16:40",
            "conflicts_with": 2,
            "history": ["Marked superseded by Memory #2"],
        },
        {
            "id": 4,
            "project_id": "orbit-26",
            "content": "Retriever enforces a token budget so prompts do not overflow the AI context window.",
            "status": "active",
            "confidence": 0.92,
            "source": "design_doc_v2",
            "timestamp": "2026-12-21 14:20",
            "conflicts_with": None,
            "history": [],
        },
        {
            "id": 5,
            "project_id": "orbit-26",
            "content": "Temporary test API key note (do not use in production).",
            "status": "forgotten",
            "confidence": 0.40,
            "source": "chat_02",
            "timestamp": "2026-12-17 09:05",
            "conflicts_with": None,
            "history": ["Deleted via forget() tool"],
        },
        {
            "id": 6,
            "project_id": "orbit-26",
            "content": "Member 1 builds the Python MCP server with remember, recall, and forget tools.",
            "status": "active",
            "confidence": 0.96,
            "source": "role_split.md",
            "timestamp": "2026-12-21 15:10",
            "conflicts_with": None,
            "history": [],
        },
    ]

# --- 2. Retrieval Helpers (Member 4 Core Logic) ---
def estimate_tokens(text: str) -> int:
    # Rough rule: ~1 token per 4 characters
    return max(1, len(text) // 4)

def score_memory(mem: dict, query: str) -> float:
    if not query.strip():
        return mem["confidence"]
    q_words = set(query.lower().split())
    c_words = set(mem["content"].lower().split())
    overlap = len(q_words & c_words)
    return (overlap * 2.0) + mem["confidence"]

# --- 3. Header & Controls ---
st.title("Knowledge Brain — Retrieval & Dashboard")
st.caption("Member 4 • Search, Rank, Token-Budget Filter, Conflicts & History")

col1, col2, col3 = st.columns([3, 2, 1.5])
with col1:
    query = st.text_input("Search memories (keyword)", placeholder="e.g., deadline sqlite token mcp")
with col2:
    token_budget = st.slider("Token Budget (max sent to AI)", min_value=10, max_value=200, value=60, step=5)
with col3:
    show_inactive = st.toggle("Show superseded / forgotten", value=False)

# --- 4. Filter, Rank & Apply Token Budget ---
active_candidates = [m for m in st.session_state.memories if m["status"] == "active"]
ranked_active = sorted(active_candidates, key=lambda m: score_memory(m, query), reverse=True)

selected_for_ai = []
dropped_by_budget = []
used_tokens = 0

for mem in ranked_active:
    t = estimate_tokens(mem["content"])
    if used_tokens + t <= token_budget:
        selected_for_ai.append((mem, t))
        used_tokens += t
    else:
        dropped_by_budget.append((mem, t))

# --- 5. Summary Metrics ---
m1, m2, m3, m4 = st.columns(4)
m1.metric("Active Memories", len(active_candidates))
m2.metric("Sent to AI (in budget)", len(selected_for_ai))
m3.metric("Tokens Used", f"{used_tokens} / {token_budget}")
m4.metric("Dropped by Budget", len(dropped_by_budget))

st.divider()

# --- 6. Display Ranked Active Memories (Within Budget) ---
st.subheader("Top Active Memories Sent to AI")
if not selected_for_ai:
    st.info("No active memories fit inside the current token budget. Try increasing the slider.")

for mem, tok in selected_for_ai:
    with st.container(border=True):
        top_l, top_r = st.columns([4, 1])
        with top_l:
            st.markdown(f"**#{mem['id']} — {mem['content']}**")
            badges = f"Status: `{mem['status']}` • Confidence: `{mem['confidence']:.2f}` • Tokens: `{tok}` • Source: `{mem['source']}` • Updated: `{mem['timestamp']}`"
            st.caption(badges)
            if mem.get("conflicts_with"):
                st.warning(f"Conflict flag: overlaps with older Memory #{mem['conflicts_with']}")
        with top_r:
            if st.button("Forget", key=f"del_{mem['id']}"):
                mem["status"] = "forgotten"
                mem["history"].append(f"Marked forgotten ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
                st.rerun()

        with st.expander("Edit / History"):
            new_text = st.text_input("Edit content", value=mem["content"], key=f"edit_txt_{mem['id']}")
            if st.button("Save Edit", key=f"save_{mem['id']}"):
                mem["history"].append(f"Previous: {mem['content']}")
                mem["content"] = new_text
                mem["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                st.rerun()
            if mem["history"]:
                st.write("**History:**")
                for h in mem["history"]:
                    st.write(f"- {h}")
            else:
                st.caption("No prior edits.")

# --- 7. Dropped by Token Budget ---
if dropped_by_budget:
    with st.expander(f"Hidden by Token Budget ({len(dropped_by_budget)} active memories cut off)"):
        for mem, tok in dropped_by_budget:
            st.write(f"- **#{mem['id']}** ({tok} tokens, conf `{mem['confidence']:.2f}`): {mem['content']}")

# --- 8. Inactive (Superseded / Forgotten) View ---
if show_inactive:
    st.divider()
    st.subheader("Superseded & Forgotten Memories (Hidden from AI)")
    inactive = [m for m in st.session_state.memories if m["status"] != "active"]
    for mem in inactive:
        with st.container(border=True):
            st.markdown(f"~~#{mem['id']} — {mem['content']}~~")
            st.caption(f"Status: `{mem['status']}` • Source: `{mem['source']}` • Updated: `{mem['timestamp']}`")
            if st.button("Restore to Active", key=f"restore_{mem['id']}"):
                mem["status"] = "active"
                mem["history"].append(f"Restored to active ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
                st.rerun()
