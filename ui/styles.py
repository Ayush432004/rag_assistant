"""
Custom CSS — Dark-themed glassmorphic Streamlit styling.
"""

CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1.5rem;
        max-width: 1550px;
    }

    /* ============ HEADER ============ */
    .app-header {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        border-radius: 16px;
        padding: 20px 28px;
        margin-bottom: 12px;
        border: 1px solid rgba(102, 126, 234, 0.25);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
        position: relative;
        overflow: hidden;
    }

    .app-header::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle at 30% 50%, rgba(102, 126, 234, 0.08) 0%, transparent 50%);
        pointer-events: none;
    }

    .app-header h1 {
        font-size: 24px;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #a78bfa 50%, #ec4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin: 0;
        letter-spacing: -0.5px;
    }

    .app-header p {
        color: #94a3b8;
        font-size: 13px;
        margin: 4px 0 0 0;
        font-weight: 400;
    }

    /* ============ STATUS BAR ============ */
    .status-bar {
        background: rgba(22, 33, 62, 0.65);
        backdrop-filter: blur(12px);
        border-radius: 10px;
        padding: 8px 18px;
        display: flex;
        gap: 16px;
        align-items: center;
        flex-wrap: wrap;
        border: 1px solid rgba(102, 126, 234, 0.14);
        margin-bottom: 12px;
        font-size: 12px;
        color: #94a3b8;
    }

    .status-dot {
        display: inline-block;
        width: 7px;
        height: 7px;
        border-radius: 50%;
        margin-right: 5px;
        animation: pulse 2s infinite;
    }

    .status-dot.green { background: #48bb78; box-shadow: 0 0 6px rgba(72, 187, 120, 0.5); }
    .status-dot.yellow { background: #ecc94b; box-shadow: 0 0 6px rgba(236, 201, 75, 0.45); }
    .status-dot.red { background: #fc8181; box-shadow: 0 0 6px rgba(252, 129, 129, 0.5); }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }

    /* ============ COMPACT METRICS ============ */
    [data-testid="stMetric"] {
        background: rgba(26, 26, 46, 0.55);
        border: 1px solid rgba(102, 126, 234, 0.15);
        border-radius: 10px;
        padding: 10px 14px;
        text-align: center;
    }

    [data-testid="stMetric"] label {
        font-size: 11px !important;
        color: #94a3b8 !important;
        font-weight: 600 !important;
        letter-spacing: 0.4px;
    }

    [data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 22px !important;
        font-weight: 800 !important;
        color: #e2e8f0 !important;
    }

    /* ============ SIDEBAR ============ */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29 0%, #1a1a2e 45%, #16213e 100%);
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #e0e0e0;
    }

    [data-testid="stSidebar"] .stSlider label {
        color: #94a3b8 !important;
        font-size: 13px;
    }

    [data-testid="stSidebar"] hr {
        border-color: rgba(102, 126, 234, 0.14);
        margin: 12px 0;
    }

    /* ============ BUTTONS ============ */
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
        font-size: 13px;
        transition: all 0.2s ease;
        border: 1px solid rgba(102, 126, 234, 0.18);
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.2);
    }

    /* ============ CHAT & CITATIONS ============ */
    [data-testid="stChatMessage"] {
        border-radius: 12px;
        margin: 4px 0;
        border: 1px solid rgba(255, 255, 255, 0.05);
    }

    .section-header {
        font-size: 13px;
        font-weight: 700;
        color: #a78bfa;
        margin: 12px 0 8px 0;
        letter-spacing: 0.4px;
    }

    .citation-card {
        background: rgba(30, 41, 59, 0.55);
        border-radius: 10px;
        padding: 10px 14px;
        margin: 6px 0;
        border-left: 3px solid #4299e1;
        font-size: 12px;
    }

    .citation-card.type-text { border-left-color: #4299e1; }
    .citation-card.type-image { border-left-color: #48bb78; }
    .citation-card.type-table { border-left-color: #ed8936; }

    /* ============ FILE UPLOAD ============ */
    [data-testid="stFileUploader"] {
        border: 2px dashed rgba(102, 126, 234, 0.25) !important;
        border-radius: 12px;
        transition: border-color 0.3s ease;
    }

    [data-testid="stFileUploader"]:hover {
        border-color: rgba(102, 126, 234, 0.5) !important;
    }

    /* Keep sidebar collapse control visible while hiding Streamlit chrome */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    header[data-testid="stHeader"] { background: transparent; }

    [data-testid="stChatInput"] { border-radius: 12px; }
    [data-testid="stChatInput"] textarea { border-radius: 12px; }

    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #0e1117; }
    ::-webkit-scrollbar-thumb { background: #2d3748; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #4a5568; }

    hr {
        border-color: rgba(102, 126, 234, 0.1) !important;
        margin: 12px 0 !important;
    }

    /* ============ NOTEBOOK PANEL ============ */
    .notebook-pdf-item {
        background: rgba(102, 126, 234, 0.06);
        border: 1px solid rgba(102, 126, 234, 0.14);
        border-radius: 8px;
        padding: 8px 10px;
        display: flex;
        flex-direction: column;
        gap: 2px;
    }

    .notebook-pdf-item .pdf-name {
        font-size: 12px;
        font-weight: 600;
        color: #e2e8f0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    .notebook-pdf-item .pdf-stats {
        font-size: 10px;
        color: #94a3b8;
    }

    .notebook-empty {
        background: rgba(15, 12, 41, 0.25);
        border: 1px dashed rgba(102, 126, 234, 0.18);
        border-radius: 10px;
        padding: 14px;
        text-align: center;
        color: #94a3b8;
        font-size: 12px;
        margin: 8px 0;
    }

    .notebook-info-badge {
        background: rgba(102, 126, 234, 0.08);
        border: 1px solid rgba(102, 126, 234, 0.15);
        border-radius: 10px;
        padding: 8px 12px;
        text-align: center;
        font-size: 11px;
        color: #94a3b8;
    }

    .notebook-info-badge strong {
        color: #a78bfa;
        font-size: 12px;
    }

    .stTabs [data-baseweb="tab-list"] { gap: 6px; }
    .stTabs [data-baseweb="tab"] { border-radius: 8px; padding: 6px 14px; }
</style>
"""
