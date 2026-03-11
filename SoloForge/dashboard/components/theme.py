"""SoloForge Gradient Agentic Theme — centralised design tokens & global CSS.

Every dashboard component imports from here so the look-and-feel stays
perfectly consistent across the entire app.
"""
from __future__ import annotations


# ── Colour Palette ──────────────────────────────────────────────────
class C:
    """Colour constants (hex strings)."""

    BG = "#0A0A0F"
    SURFACE = "#16161D"
    SURFACE_HOVER = "#1E1E2A"
    BORDER = "#2A2A3A"
    BORDER_LIGHT = "#3A3A4A"

    TEXT = "#E5E7EB"
    TEXT_MUTED = "#6B7280"
    TEXT_DIM = "#4B5563"

    # Agent gradient end-points
    RESEARCH_A = "#3B82F6"   # blue
    RESEARCH_B = "#8B5CF6"   # violet
    PROPOSAL_A = "#10B981"   # emerald
    PROPOSAL_B = "#06B6D4"   # cyan
    INVOICE_A = "#F59E0B"    # amber
    INVOICE_B = "#EF4444"    # red
    ANALYSIS_A = "#8B5CF6"   # violet
    ANALYSIS_B = "#EC4899"   # pink

    SUCCESS = "#10B981"
    WARNING = "#F59E0B"
    DANGER = "#EF4444"

    # KPI accent
    KPI_GREEN = "#10B981"
    KPI_RED = "#EF4444"


# ── Agent Gradient Definitions ──────────────────────────────────────
AGENT_GRADIENTS: dict[str, dict] = {
    "research": {
        "gradient": f"linear-gradient(135deg, {C.RESEARCH_A}, {C.RESEARCH_B})",
        "color_a": C.RESEARCH_A,
        "color_b": C.RESEARCH_B,
        "icon": "🔍",
        "idle_icon": "🕵️",
        "label": "Lead Researcher",
    },
    "proposal": {
        "gradient": f"linear-gradient(135deg, {C.PROPOSAL_A}, {C.PROPOSAL_B})",
        "color_a": C.PROPOSAL_A,
        "color_b": C.PROPOSAL_B,
        "icon": "✍️",
        "idle_icon": "📝",
        "label": "Proposal Writer",
    },
    "invoice": {
        "gradient": f"linear-gradient(135deg, {C.INVOICE_A}, {C.INVOICE_B})",
        "color_a": C.INVOICE_A,
        "color_b": C.INVOICE_B,
        "icon": "🧾",
        "idle_icon": "💰",
        "label": "Invoicer",
    },
    "analysis": {
        "gradient": f"linear-gradient(135deg, {C.ANALYSIS_A}, {C.ANALYSIS_B})",
        "color_a": C.ANALYSIS_A,
        "color_b": C.ANALYSIS_B,
        "icon": "📊",
        "idle_icon": "🔬",
        "label": "Revenue Analyst",
    },
}


# ── Global CSS (injected once by app.py) ────────────────────────────
GLOBAL_CSS = """
<style>
/* ── Import Google Font ─────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Root variables ─────────────────────────────────────── */
:root {
    --bg: #0A0A0F;
    --surface: #16161D;
    --surface-hover: #1E1E2A;
    --border: #2A2A3A;
    --text: #E5E7EB;
    --text-muted: #6B7280;

    --grad-research: linear-gradient(135deg, #3B82F6, #8B5CF6);
    --grad-proposal: linear-gradient(135deg, #10B981, #06B6D4);
    --grad-invoice: linear-gradient(135deg, #F59E0B, #EF4444);
    --grad-analysis: linear-gradient(135deg, #8B5CF6, #EC4899);

    --radius-sm: 8px;
    --radius-md: 12px;
    --radius-lg: 16px;
}

/* ── Streamlit overrides ────────────────────────────────── */
.stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Hide Streamlit footer + keep header compact with Deploy/Screencast */
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: rgba(10, 10, 15, 0.85) !important;
    backdrop-filter: blur(8px);
    height: 2.5rem !important;
    min-height: 0 !important;
}
.block-container {
    padding-top: 0.5rem !important;
    padding-bottom: 0 !important;
}
div[data-testid="stAppViewBlockContainer"] {
    padding-top: 0.5rem !important;
}
div[data-testid="stAppViewContainer"] {
    padding-top: 0 !important;
}
section[data-testid="stMain"] {
    padding-top: 0 !important;
}

/* Dark scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #4A4A5A; }

/* ── Card base ──────────────────────────────────────────── */
.sf-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    padding: 16px;
    transition: all 0.3s ease;
}
.sf-card:hover {
    background: var(--surface-hover);
    border-color: #3A3A4A;
}

/* ── Gradient border trick (pseudo-element) ─────────────── */
.sf-grad-border {
    position: relative;
    background: var(--surface);
    border-radius: var(--radius-md);
    padding: 16px;
    border: none;
    overflow: hidden;
}
.sf-grad-border::before {
    content: '';
    position: absolute;
    inset: 0;
    border-radius: var(--radius-md);
    padding: 2px;
    background: var(--gradient);
    -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    pointer-events: none;
}

/* ── KPI card ───────────────────────────────────────────── */
.sf-kpi {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    padding: 20px;
    text-align: center;
}
.sf-kpi-value {
    font-size: 1.8rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 4px 0;
}
.sf-kpi-label {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    font-weight: 600;
}
.sf-kpi-delta {
    font-size: 0.8rem;
    font-weight: 500;
    margin-top: 4px;
}

/* ── Gradient text ──────────────────────────────────────── */
.sf-grad-text {
    background: var(--gradient);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

/* ── Pipeline node ──────────────────────────────────────── */
.sf-pipeline-track {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 24px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    gap: 8px;
}
.sf-pipeline-node {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    flex: 1;
}
.sf-pipeline-dot {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    transition: all 0.3s ease;
    border: 2px solid var(--border);
    background: var(--surface);
}
.sf-pipeline-dot.complete {
    border: none;
}
.sf-pipeline-dot.running {
    border: none;
    animation: sf-pulse 2s ease-in-out infinite;
}
.sf-pipeline-connector {
    flex: 1;
    height: 2px;
    background: var(--border);
    min-width: 20px;
}
.sf-pipeline-connector.active {
    background: linear-gradient(90deg, var(--from), var(--to));
}

/* ── Animations for dynamic highlighting ────────────────── */
@keyframes sf-shimmer {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
}
@keyframes sf-pulse {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.05); opacity: 0.9; }
}
@keyframes sf-glow-pulse {
    0%, 100% { box-shadow: 0 0 15px var(--glow-color, rgba(139,92,246,0.3)); }
    50% { box-shadow: 0 0 30px var(--glow-color, rgba(139,92,246,0.5)); }
}

/* ── Spinning activity ring for running agents ──────────── */
@keyframes sf-spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}

/* ── Flow line animations (SVG paths between agent cards) ── */
@keyframes sf-flow-dash {
    0% { stroke-dashoffset: 30; }
    100% { stroke-dashoffset: 0; }
}
@keyframes sf-flow-dash-reverse {
    0% { stroke-dashoffset: 0; }
    100% { stroke-dashoffset: 30; }
}
@keyframes sf-flow-opacity {
    0%, 100% { opacity: 0.5; }
    50% { opacity: 0.85; }
}
.sf-shimmer {
    background: linear-gradient(
        90deg,
        transparent 0%,
        rgba(255,255,255,0.04) 50%,
        transparent 100%
    );
    background-size: 200% 100%;
    animation: sf-shimmer 2.5s ease-in-out infinite;
}

/* ── Terminal / logs ────────────────────────────────────── */
.sf-terminal {
    background: #0D0D12;
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    padding: 16px;
    font-family: 'JetBrains Mono', 'SF Mono', 'Fira Code', monospace;
    font-size: 0.8rem;
    line-height: 1.6;
    max-height: 350px;
    overflow-y: auto;
    color: #9CA3AF;
}
.sf-terminal-entry {
    padding: 2px 0;
}

/* ── Responsive breakpoints ─────────────────────────────── */
/* Tablet: stack to single column, feed below main */
@media (max-width: 1024px) {
    .sf-agent-grid {
        grid-template-columns: repeat(2, 1fr) !important;
    }
    .sf-kpi-grid {
        grid-template-columns: repeat(2, 1fr) !important;
    }
    /* Streamlit columns become stacked on smaller screens automatically */
}
/* Mobile: single column everything */
@media (max-width: 640px) {
    .sf-agent-grid {
        grid-template-columns: 1fr !important;
    }
    .sf-kpi-grid {
        grid-template-columns: 1fr !important;
    }
    .sf-pipeline-track {
        flex-direction: column;
        padding: 12px;
    }
    .sf-pipeline-connector {
        width: 2px;
        height: 20px;
        min-width: unset;
    }
    .sf-kpi-value {
        font-size: 1.4rem;
    }
}

/* ── Activity Feed panel styling ─────────────────────────── */
/* Make the right column (activity feed) feel like a sticky panel */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px;
}

/* ── Streamlit widget tweaks ────────────────────────────── */
/* Style the sidebar */
section[data-testid="stSidebar"] {
    background: #0D0D14 !important;
    border-right: 1px solid #1E1E2A !important;
}
section[data-testid="stSidebar"] .stTextArea textarea {
    background: #16161D !important;
    border: 1px solid #2A2A3A !important;
    color: #E5E7EB !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
}
section[data-testid="stSidebar"] .stTextArea textarea:focus {
    border-color: #8B5CF6 !important;
    box-shadow: 0 0 0 2px rgba(139, 92, 246, 0.2) !important;
}

/* Style buttons */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #8B5CF6, #EC4899) !important;
    border: none !important;
    color: white !important;
    font-weight: 600 !important;
    border-radius: 8px !important;
    transition: all 0.3s ease !important;
}
.stButton > button[kind="primary"]:hover {
    opacity: 0.9 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(139, 92, 246, 0.4) !important;
}

/* Style toggles */
.stCheckbox label span {
    color: #E5E7EB !important;
}

/* Divider styling */
hr {
    border-color: #2A2A3A !important;
    opacity: 0.5 !important;
}

/* Expander styling */
.streamlit-expanderHeader {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--text) !important;
}

/* Metric styling */
[data-testid="stMetricValue"] {
    color: #E5E7EB !important;
}
[data-testid="stMetricDelta"] {
    font-weight: 500 !important;
}
</style>
"""


def inject_global_css():
    """Call once from app.py to inject the global stylesheet."""
    import streamlit as st
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
