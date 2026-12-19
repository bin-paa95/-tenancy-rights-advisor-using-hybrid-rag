
import streamlit as st
import json
import uuid
import inspect
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from app.rag_engine import answer_question
from app.agreement_analyzer import analyze_agreement

load_dotenv()

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Tenancy Rights AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 2. LOCAL DATA STORAGE
# ==================================================

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

CHAT_FILE = DATA_DIR / "chat_history.json"
SAVED_FILE = DATA_DIR / "saved_answers.json"

ASSET_DIR = Path("assets")
HERO_IMAGE = ASSET_DIR / "tenancy_hero.png"


def load_json(file_path, default):
    if not file_path.exists():
        return default

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return default


def save_json(file_path, data):
    try:
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )
        return True
    except (TypeError, OSError) as exc:
        st.error(f"Could not save data: {exc}")
        return False


# ==================================================
# 3. SESSION STATE
# ==================================================

defaults = {
    "messages": [],
    "saved_answers": load_json(SAVED_FILE, []),
    "conversations": load_json(CHAT_FILE, []),
    "pending_question": None,
    "page": "Home",
    "nav_page": "Home",
    "user_role": "Tenant",
    "language": "English",
    "conversation_id": str(uuid.uuid4()),
    "conversation_title": "New Conversation",
    "agreement_result": None,
    "agreement_filename": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# 4. ROLE-BASED QUESTIONS
# ==================================================

ROLE_QUESTIONS = {
    "Tenant": [
        "What are my rights as a tenant?",
        "How much security deposit can a landlord collect?",
        "Under what conditions can my landlord evict me?"
    ],

    "Landlord": [
        "What are my responsibilities as a landlord?",
        "What are the rules for collecting a security deposit?",
        "When can I legally terminate a tenancy?"
    ],

    "Property Manager": [
        "What are my responsibilities as a property manager?",
        "How should I manage rent collection?",
        "How should I handle tenant complaints and maintenance?"
    ]
}


# ==================================================
# 5. NAVIGATION
# ==================================================

def navigate_to(page, question=None):
    st.session_state.nav_page = page
    st.session_state.page = page

    if question is not None:
        st.session_state.pending_question = question


def sync_navigation():
    st.session_state.page = st.session_state.nav_page
    if st.session_state.page not in pages:
        st.session_state.nav_page = "Home"
        st.session_state.page = "Home"


def set_pending_question(question):
    st.session_state.pending_question = question


# ==================================================
# 6. SOURCE NORMALIZATION
# ==================================================

def normalize_sources(sources):

    normalized = []

    if not sources:
        return normalized

    if not isinstance(sources, (list, tuple)):
        sources = [sources]

    for source in sources:

        if isinstance(source, dict):

            metadata = source.get("metadata", source)

            content = (
                source.get("preview")
                or source.get("page_content")
                or source.get("content")
                or ""
            )

        elif hasattr(source, "page_content"):

            content = source.page_content or ""
            metadata = getattr(source, "metadata", {}) or {}

        else:

            content = str(source)
            metadata = {}

        if not isinstance(metadata, dict):
            metadata = {}

        normalized.append({
            "source_file": (
                metadata.get("source_file")
                or metadata.get("source")
                or metadata.get("file_name")
                or metadata.get("filename")
                or "Source document"
            ),

            "section": (
                metadata.get("section")
                or metadata.get("section_title")
                or metadata.get("heading")
                or "Not specified"
            ),

            "preview": str(content)[:1200]
        })

    return normalized


def display_sources(sources):

    sources = normalize_sources(sources)

    if not sources:
        st.info("No supporting passages were retrieved.")
        return

    with st.expander(
        f"📚 View retrieved passages ({len(sources)})"
    ):

        for i, source in enumerate(sources, 1):

            st.markdown(
                f"**Passage {i} · {source['source_file']}**"
            )

            st.write("**Section:**", source["section"])
            st.write(source["preview"])
            st.divider()


# ==================================================
# 7. CONVERSATION MANAGEMENT
# ==================================================

def save_current_conversation():

    if not st.session_state.messages:
        return False

    conversation = {
        "id": st.session_state.conversation_id,
        "title": st.session_state.conversation_title,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "role": st.session_state.user_role,
        "messages": st.session_state.messages
    }

    conversations = st.session_state.conversations

    existing_index = next(
        (
            i for i, item in enumerate(conversations)
            if item.get("id") == conversation["id"]
        ),
        None
    )

    if existing_index is not None:
        conversations[existing_index] = conversation
    else:
        conversations.append(conversation)

    st.session_state.conversations = conversations

    return save_json(CHAT_FILE, conversations)


def start_new_conversation():

    save_current_conversation()

    st.session_state.messages = []
    st.session_state.pending_question = None

    st.session_state.conversation_id = str(uuid.uuid4())
    st.session_state.conversation_title = "New Conversation"

    navigate_to("Legal AI Chatbot")


# ==================================================
# 8. LEGAL NOTICE
# ==================================================

def show_legal_notice():

    st.markdown("""
    <div class="notice">
        <strong>Important legal note:</strong>
        This application provides legal information based on
        documents supplied to its RAG system. It is not legal advice.
        The Model Tenancy Act, 2021 is a model framework for States
        and Union Territories to adopt or adapt. Its provisions
        should not be assumed to apply automatically in every state.
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# 9. CUSTOM CSS
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root {
  --plum:#452B4D;
  --plum-dark:#321F38;
  --plum-mid:#704B76;
  --rose:#C18C9C;
  --rose-soft:#F5EDF2;
  --bg:#F5EDF2;
  --surface:#FFFAFC;
  --ink:#302633;
  --muted:#665B68;
  --line:#E5D7E1;
  --white:#FFFFFF;
}
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background:var(--bg); color:var(--ink); }
.block-container { max-width:1360px; padding:2rem 2.2rem 3rem; }
h1,h2,h3,h4 { font-family:'Manrope',sans-serif !important; color:var(--plum-dark); letter-spacing:-.25px; }
p, li, label, .stMarkdown, [data-testid="stCaptionContainer"] { color:var(--ink); }
[data-testid="stHeader"] { background:rgba(245,237,242,.96); }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#321F38 0%,#452B4D 58%,#704B76 100%) !important; border-right:1px solid #806488; }
.home-brand-heading { width:100%; text-align:left; padding:8px 0 18px; }
.home-brand-title { color:#452B4D; font-family:'Manrope',sans-serif; font-size:clamp(36px,4.5vw,52px); line-height:1.08; font-weight:800; letter-spacing:-1.2px; }
.home-brand-subtitle { color:#704B76; font-size:15px; line-height:1.45; font-weight:800; letter-spacing:2px; margin-top:10px; }
.sidebar-brand { width:100%; text-align:left; padding:18px 10px 16px; }
.sidebar-brand-title { color:#FFFFFF; font-family:'Manrope',sans-serif; font-size:32px; line-height:1.12; font-weight:800; letter-spacing:-.8px; max-width:245px; }
.sidebar-brand-subtitle { color:#F0DDE6; font-size:12px; line-height:1.4; font-weight:700; letter-spacing:1.25px; margin-top:8px; }
.sidebar-brand-icon { color:#FFFFFF; font-size:48px; line-height:1; margin-top:17px; text-align:left; }
[data-testid="stSidebar"] * { font-family:'DM Sans',sans-serif; }
[data-testid="stSidebar"] .stMarkdown p,
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3,
[data-testid="stSidebar"] .stMarkdown h4,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:#FFF9FC !important; }
[data-testid="stSidebar"] [data-testid="stRadio"] > div { gap:5px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { padding:9px 12px; border-radius:10px; border:1px solid rgba(255,255,255,.12); background:rgba(255,255,255,.06); transition:.18s ease; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:rgba(193,140,156,.24); border-color:#D8B4C0; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) { background:rgba(193,140,156,.25); border-color:#D8B4C0; box-shadow:inset 3px 0 0 #D8B4C0; }
[data-testid="stSidebar"] [data-baseweb="select"] > div { background:#513957; border:1px solid #A98BAE; border-radius:9px; }
[data-testid="stSidebar"] [data-baseweb="select"] span { color:#FFFFFF !important; }
[data-testid="stSidebar"] .stButton button { background:#C18C9C !important; color:#321F38 !important; border:1px solid #D9B2BF !important; }
div[data-baseweb="popover"] { background:#452B4D !important; }
div[data-baseweb="popover"] [role="option"],div[data-baseweb="popover"] [role="option"] * { color:#FFFFFF !important; }
.hero { position:relative; overflow:hidden; padding:2.7rem 3rem; border-radius:20px; color:#FFFFFF; background:radial-gradient(circle at 88% 15%,rgba(193,140,156,.28),transparent 25%),linear-gradient(115deg,#321F38 0%,#452B4D 58%,#704B76 100%); border:1px solid rgba(255,255,255,.16); box-shadow:0 14px 34px rgba(50,31,56,.16); }
.hero:after { content:'§'; position:absolute; right:34px; top:-58px; font:230px Georgia,serif; color:rgba(255,255,255,.07); pointer-events:none; }
.hero .eyebrow { color:#F0DDE6; text-transform:uppercase; letter-spacing:1.8px; font-size:11px; font-weight:700; }
.hero h1 { color:#FFFFFF !important; font-size:clamp(29px,4vw,44px); line-height:1.13; margin:.55rem 0 .7rem; font-weight:800; }
.hero p { color:#F9EFF4; max-width:760px; font-size:15px; line-height:1.65; }
.pill { display:inline-block; margin-top:1rem; padding:7px 12px; border:1px solid rgba(232,194,208,.8); border-radius:999px; font-size:12px; color:#FFFFFF; background:rgba(193,140,156,.2); }
.section-kicker { color:var(--plum-mid); font-size:11px; letter-spacing:1.5px; font-weight:700; text-transform:uppercase; margin:1.5rem 0 .65rem; }
.feature-card { background:var(--surface); border:1px solid var(--line); border-top:3px solid var(--rose); border-radius:16px; padding:21px; min-height:150px; box-shadow:0 6px 20px rgba(50,31,56,.05); }
.feature-icon { display:inline-flex; align-items:center; justify-content:center; width:45px; height:45px; border-radius:13px; background:var(--rose-soft); font-size:24px; margin-bottom:12px; }
.feature-title { color:var(--plum-dark); font:700 15px Manrope,sans-serif; }
.feature-desc { color:var(--muted); font-size:12px; line-height:1.55; margin-top:5px; }
.dashboard-intro { margin:1.1rem 0; color:var(--muted); font-size:14px; }
.dashboard-stat,.service-panel,.report-card { background:var(--surface); border:1px solid var(--line); border-radius:15px; box-shadow:0 6px 20px rgba(50,31,56,.045); }
.dashboard-stat { padding:17px 18px; min-height:108px; }
.dashboard-stat-label { color:var(--muted); font-size:11px; font-weight:700; letter-spacing:1px; }
.dashboard-stat-value { color:var(--plum-dark); font:800 26px Manrope,sans-serif; margin-top:7px; }
.dashboard-stat-note { color:var(--plum-mid); font-size:11px; margin-top:2px; }
.dashboard-section-title { color:var(--plum-dark); font:800 19px Manrope,sans-serif; margin:1.5rem 0 .8rem; }
.service-panel { padding:18px; min-height:116px; }
.service-panel h4 { margin:0 0 6px; font-size:15px; color:var(--plum-dark); }
.service-panel p { color:var(--muted); font-size:12px; line-height:1.55; margin:0; }
.notice { background:#F7EEF3; border:1px solid #E5D2DE; border-left:4px solid var(--rose); border-radius:11px; padding:14px 16px; color:#49394B; font-size:13px; margin-top:24px; }
.stButton button,.stDownloadButton button,.stFormSubmitButton button { border-radius:10px !important; min-height:42px; font-weight:600; transition:.18s ease; }
.stButton button[kind="primary"],.stFormSubmitButton button { background:var(--plum) !important; border:1px solid var(--plum) !important; color:#FFFFFF !important; }
.stButton button[kind="primary"]:hover,.stFormSubmitButton button:hover { background:var(--plum-dark) !important; border-color:var(--plum-dark) !important; color:#FFFFFF !important; }
.stButton button:not([kind="primary"]),.stDownloadButton button { background:var(--plum) !important; border:1px solid var(--plum) !important; color:#FFFFFF !important; }
.stButton button:not([kind="primary"]):hover,.stDownloadButton button:hover { background:var(--plum-dark) !important; border-color:var(--plum-dark) !important; color:#FFFFFF !important; transform:translateY(-1px); }
.stButton button p,.stDownloadButton button p,.stFormSubmitButton button p { color:inherit !important; }
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stNumberInput"] input,
[data-baseweb="input"] input,[data-baseweb="textarea"] textarea { color:#302633 !important; background:#FFFAFC !important; }
[data-testid="stSelectbox"] [data-baseweb="select"] span,
[data-testid="stMultiSelect"] [data-baseweb="select"] span { color:#302633 !important; }
[data-testid="stRadio"] label,[data-testid="stCheckbox"] label { color:#302633 !important; }
div[data-testid="stMetric"] { background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:13px; box-shadow:0 5px 16px rgba(50,31,56,.04); }
div[data-testid="stMetric"] label,div[data-testid="stMetric"] [data-testid="stMetricValue"] { color:var(--plum-dark) !important; }
div[data-testid="stExpander"] { background:var(--surface); border:1px solid var(--line); border-radius:12px; }
div[data-testid="stExpander"] summary,div[data-testid="stExpander"] summary p { color:var(--plum-dark) !important; }
.stChatMessage { background:var(--surface); border:1px solid var(--line); border-radius:15px; padding:1rem; }
.stChatInput textarea { border-radius:12px !important; color:#302633 !important; }
[data-testid="stFileUploader"] { background:var(--surface); border:1px dashed #B99EAF; border-radius:13px; padding:12px; }
.report-card { padding:20px; margin:12px 0; }
.report-label { color:var(--plum-mid); font-size:12px; font-weight:700; letter-spacing:1px; text-transform:uppercase; }
hr { border-color:var(--line) !important; }
footer { visibility:hidden; }
@media(max-width:768px) { .block-container { padding:1rem 1rem 2rem; } .hero { padding:1.6rem; border-radius:16px; } .hero:after { right:4px; font-size:145px; } }
</style>
""", unsafe_allow_html=True)


# ==================================================
# 10. COMMON DISPLAY FUNCTIONS
# ==================================================

def show_hero_image(width=None):
    """Display the optional branded hero image when it is installed."""
    if HERO_IMAGE.exists():
        st.image(str(HERO_IMAGE), use_container_width=True)

def show_hero(title, description, label="TENANCY RIGHTS AI"):

    st.markdown(f"""
    <div class="hero">
        <div class="eyebrow">{label}</div>
        <h1>{title}</h1>
        <p>{description}</p>
        <span class="pill">
            ✦ AI-powered · Document-grounded assistance
        </span>
    </div>
    """, unsafe_allow_html=True)


# ==================================================
# 11. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    # Sidebar brand: title and subtitle first, scales-of-justice icon below.
    st.markdown("""
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">Tenancy Rights AI</div>
            <div class="sidebar-brand-subtitle">LEGAL INFORMATION PLATFORM</div>
            <div class="sidebar-brand-icon">⚖️</div>
        </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("### Navigation")

    pages = [
        "Home",
        "Legal AI Chatbot",
        "Agreement Analyzer",
        "Explore the Act",
        "Saved Answers",
        "Chat History",
        "Rent & Deposit Calculator"
    ]

    st.radio(
        "Go to",
        pages,
        key="nav_page",
        label_visibility="collapsed",
        on_change=sync_navigation
    )

    st.session_state.page = st.session_state.nav_page

    st.divider()

    st.markdown("### User Profile")

    roles = [
        "Tenant",
        "Landlord",
        "Property Manager"
    ]

    st.session_state.user_role = st.selectbox(
        "Choose your role",
        roles,
        key="role_selector"
    )

    st.markdown("### Language")

    languages = [
        "English",
        "Telugu",
        "Hindi"
    ]

    st.session_state.language = st.selectbox(
        "Response language",
        languages,
        key="language_selector"
    )

    st.divider()

    st.button(
        "＋ Start New Conversation",
        use_container_width=True,
        on_click=start_new_conversation
    )

    st.caption("Powered by Gemini and Hybrid RAG")


# ==================================================
# 12. HOME DASHBOARD
# ==================================================

if st.session_state.page == "Home":

    show_hero(
        "Your tenancy. Your rights. Clear answers.",
        "A smarter way to understand rental agreements, explore tenancy law "
        "and get document-grounded information for your role.",
        "TENANCY RIGHTS AI · LEGAL INFORMATION HUB"
    )

    st.markdown("""
        <div class="home-brand-heading">
            <div class="home-brand-title">Tenancy Rights AI</div>
            <div class="home-brand-subtitle">LEGAL INFORMATION PLATFORM</div>
        </div>
    """, unsafe_allow_html=True)

    show_hero_image()

    st.markdown(
        '<div class="dashboard-intro">Welcome to your legal information workspace. '
        'Choose a service below to get started.</div>',
        unsafe_allow_html=True
    )

    # At-a-glance activity cards. These are calculated from the existing data.
    stat1, stat2, stat3 = st.columns(3)
    stats = [
        ("SAVED CONVERSATIONS", len(st.session_state.conversations), "Your previous discussions"),
        ("BOOKMARKED ANSWERS", len(st.session_state.saved_answers), "Useful answers in your library"),
        ("ACTIVE PROFILE", st.session_state.user_role, f"Response language: {st.session_state.language}")
    ]
    for col, (label, value, note) in zip((stat1, stat2, stat3), stats):
        with col:
            st.markdown(
                f'<div class="dashboard-stat"><div class="dashboard-stat-label">{label}</div>'
                f'<div class="dashboard-stat-value">{value}</div>'
                f'<div class="dashboard-stat-note">{note}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown(
        '<div class="dashboard-section-title">Your legal toolkit</div>',
        unsafe_allow_html=True
    )

    cards = [
        ("💬", "Legal AI Chatbot", "Ask questions about rent, deposits, eviction and tenancy responsibilities."),
        ("📄", "Agreement Analyzer", "Upload a rental agreement and review its important clauses and risks."),
        ("📚", "Explore the Act", "Browse key tenancy topics and ask the assistant for explanations."),
        ("🌐", "Multilingual Support", "Use the assistant in English, Telugu or Hindi."),
    ]
    cols = st.columns(4)
    for col, (icon, title, desc) in zip(cols, cards):
        with col:
            st.markdown(
                f'<div class="feature-card"><div class="feature-icon">{icon}</div>'
                f'<div class="feature-title">{title}</div>'
                f'<div class="feature-desc">{desc}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown(
        '<div class="dashboard-section-title">Continue with a service</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3)
    with a:
        st.markdown(
            '<div class="service-panel"><h4>💬 Ask a legal question</h4>'
            '<p>Get a focused explanation based on the selected user role.</p></div>',
            unsafe_allow_html=True
        )
        st.button(
            "Open Legal AI Chatbot", use_container_width=True,
            type="primary", on_click=navigate_to, args=("Legal AI Chatbot",)
        )
    with b:
        st.markdown(
            '<div class="service-panel"><h4>📄 Review an agreement</h4>'
            '<p>Understand key terms, obligations and clauses in a PDF agreement.</p></div>',
            unsafe_allow_html=True
        )
        st.button(
            "Analyze Agreement", use_container_width=True,
            type="primary", on_click=navigate_to,
            args=("Agreement Analyzer",)
        )
    with c:
        st.markdown(
            '<div class="service-panel"><h4>📚 Learn about tenancy law</h4>'
            '<p>Explore important topics from the Model Tenancy Act, 2021.</p></div>',
            unsafe_allow_html=True
        )
        st.button(
            "Explore the Act", use_container_width=True,
            type="primary", on_click=navigate_to,
            args=("Explore the Act",)
        )

    st.markdown(
        '<div class="dashboard-section-title">Your workspace</div>',
        unsafe_allow_html=True
    )
    left, right = st.columns(2)
    with left:
        st.info(
            f"**Current perspective:** {st.session_state.user_role}\n\n"
            f"**Preferred language:** {st.session_state.language}"
        )
    with right:
        st.markdown(
            '<div class="service-panel"><h4>🔐 Your saved workspace</h4>'
            '<p>Your conversations and bookmarked answers remain available through '
            'the Saved Answers and Chat History sections.</p></div>',
            unsafe_allow_html=True
        )

    show_legal_notice()


# ==================================================
# 13. LEGAL AI CHATBOT
# ==================================================

elif st.session_state.page == "Legal AI Chatbot":

    show_hero(
        "Your Legal AI Assistant.",
        "Ask questions about rent, security deposits, "
        "rental agreements, tenant rights and landlord responsibilities.",
        "AI LEGAL CHATBOT"
    )

    st.markdown(
        '<div class="section-kicker">Ask your question</div>',
        unsafe_allow_html=True
    )

    role = st.session_state.user_role
    language = st.session_state.language

    st.caption(f"Role: {role} | Language: {language}")

    # ROLE-SPECIFIC QUESTIONS

    st.markdown("### Suggested questions")

    examples = ROLE_QUESTIONS.get(
        role,
        ROLE_QUESTIONS["Tenant"]
    )

    cols = st.columns(3)

    for index, prompt in enumerate(examples):

        with cols[index]:

            st.button(
                prompt,
                use_container_width=True,
                key=f"sample_question_{role}_{index}",
                on_click=set_pending_question,
                args=(prompt,)
            )

    # DISPLAY PREVIOUS MESSAGES

    for i, msg in enumerate(st.session_state.messages):

        with st.chat_message(
            msg["role"],
            avatar="🧑‍💼" if msg["role"] == "user" else "⚖️"
        ):

            st.markdown(msg["content"])

            if msg.get("sources"):
                display_sources(msg["sources"])

            if msg["role"] == "assistant":

                if st.button(
                    "⭐ Save this answer",
                    key=f"save_answer_{i}"
                ):

                    saved_item = {
                        "question": msg.get("question", ""),
                        "answer": msg["content"],
                        "sources": normalize_sources(
                            msg.get("sources", [])
                        ),
                        "date": datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        )
                    }

                    st.session_state.saved_answers.append(saved_item)

                    save_json(
                        SAVED_FILE,
                        st.session_state.saved_answers
                    )

                    st.success("Answer saved successfully!")

    # CHAT INPUT

    question = st.chat_input(
        "Ask about rent, deposits, agreements or eviction..."
    )

    if st.session_state.pending_question:

        question = st.session_state.pending_question
        st.session_state.pending_question = None

    # PROCESS QUESTION

    if question:

        role = st.session_state.user_role
        language = st.session_state.language

        if not st.session_state.messages:
            st.session_state.conversation_title = question[:70]

        user_message = {
            "role": "user",
            "content": question,
            "language": language,
            "role_type": role
        }

        st.session_state.messages.append(user_message)

        with st.chat_message("user", avatar="🧑‍💼"):
            st.markdown(question)

        role_instruction = {
            "Tenant": (
                "Explain from the tenant's perspective. "
                "Focus on tenant rights, protections and responsibilities."
            ),

            "Landlord": (
                "Explain from the landlord's perspective. "
                "Focus on landlord rights, duties and legal responsibilities."
            ),

            "Property Manager": (
                "Explain from the property manager's perspective. "
                "Focus on property administration, rent collection, "
                "maintenance and tenant communication."
            )
        }

        enhanced_question = f"""
You are a legal information assistant specializing in
the Model Tenancy Act, 2021.

USER ROLE: {role}

ROLE-SPECIFIC INSTRUCTION:
{role_instruction[role]}

USER QUESTION:
{question}

ANSWER REQUIREMENTS:

1. Give a medium-length answer.
2. Use simple and understandable language.
3. Answer specifically for the selected role.
4. Use retrieved Model Tenancy Act documents as the primary source.
5. Include section numbers and titles only when supported by retrieved documents.
6. Never invent legal provisions or section numbers.
7. Explain practical implications.
8. If information is unavailable in the retrieved context, mention it.
9. Distinguish the Model Tenancy Act from state-specific laws.
10. Do not claim the Act automatically applies in every Indian state.
11. Respond in {language}.

USE THESE HEADINGS:

### 1. Relevant Section(s)
Mention relevant section numbers and titles if available.

### 2. Explanation
Explain the applicable provision simply.

### 3. What This Means for You
Explain what the selected role should understand or do.

### 4. Important Note
Mention legal limitations and state-specific considerations.

Keep the answer focused and medium-length.
"""

        with st.chat_message("assistant", avatar="⚖️"):

            with st.spinner(
                "Searching the Act and preparing your answer..."
            ):

                try:

                    result = answer_question(
                        enhanced_question,
                        language=language
                    )

                    if isinstance(result, dict):

                        answer = (
                            result.get("answer")
                            or result.get("result")
                            or ""
                        )

                        if not answer:
                            raise ValueError(
                                f"Backend returned no answer: {result}"
                            )

                        sources = normalize_sources(
                            result.get("sources", [])
                        )

                    else:

                        answer = str(result) if result is not None else ""

                        if not answer.strip():
                            raise ValueError(
                                "Backend returned an empty answer."
                            )

                        sources = []

                    st.markdown(answer)

                    display_sources(sources)

                    assistant_message = {
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "language": language,
                        "question": question
                    }

                    st.session_state.messages.append(
                        assistant_message
                    )

                    # AUTOMATICALLY SAVE CONVERSATION

                    save_current_conversation()

                except Exception as exc:

                    st.error("Unable to generate an answer.")

                    st.error(
                        f"Error Type: {type(exc).__name__}"
                    )

                    st.code(str(exc))

                    with st.expander("Full Error Details"):
                        st.exception(exc)

    # CONVERSATION CONTROLS

    if st.session_state.messages:

        st.divider()

        st.markdown("### Conversation controls")

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "💾 Save Conversation",
                use_container_width=True
            ):

                if save_current_conversation():
                    st.success("Conversation saved successfully!")

        with col2:

            conversation_text = "\n\n".join(
                [
                    f"{'You' if msg['role'] == 'user' else 'AI'}:\n"
                    f"{msg['content']}"
                    for msg in st.session_state.messages
                ]
            )

            st.download_button(
                "⬇️ Download Conversation",
                data=conversation_text,
                file_name="tenancy_conversation.txt",
                mime="text/plain",
                use_container_width=True
            )

    show_legal_notice()


# ==================================================
# 14. AGREEMENT ANALYZER
# ==================================================

elif st.session_state.page == "Agreement Analyzer":

    show_hero(
        "Rental Agreement Analyzer.",
        "Upload your rental agreement and receive a clear "
        "summary of important clauses, responsibilities, "
        "potential risks and recommended actions.",
        "DOCUMENT ANALYSIS"
    )

    if HERO_IMAGE.exists():
        with st.expander("About this legal document service", expanded=False):
            st.image(str(HERO_IMAGE), use_container_width=True)

    st.markdown(
        '<div class="section-kicker">'
        'Upload your rental agreement</div>',
        unsafe_allow_html=True
    )

    language = st.session_state.language

    st.caption(f"Analysis language: {language}")

    uploaded_file = st.file_uploader(
        "Choose a PDF rental agreement",
        type=["pdf"],
        key="agreement_upload"
    )

    if uploaded_file:

        st.success("Agreement uploaded successfully!")

        st.write(f"**File name:** {uploaded_file.name}")

        if st.button(
            "🔍 Analyze Rental Agreement",
            use_container_width=True,
            type="primary"
        ):

            with st.spinner(
                "Reading your agreement and identifying important clauses..."
            ):

                try:

                    uploaded_file.seek(0)

                    # Check whether the backend accepts language.
                    # This supports both old and updated backend versions.

                    parameters = inspect.signature(
                        analyze_agreement
                    ).parameters

                    accepts_language = (
                        "language" in parameters
                        or any(
                            p.kind == inspect.Parameter.VAR_KEYWORD
                            for p in parameters.values()
                        )
                    )

                    if accepts_language:

                        analysis = analyze_agreement(
                            uploaded_file,
                            language=language
                        )

                    else:

                        analysis = analyze_agreement(
                            uploaded_file
                        )

                    # Extract backend response

                    if isinstance(analysis, dict):

                        analysis_text = (
                            analysis.get("analysis")
                            or analysis.get("answer")
                            or analysis.get("result")
                            or analysis.get("summary")
                            or ""
                        )

                        if not analysis_text:
                            analysis_text = json.dumps(
                                analysis,
                                indent=4,
                                ensure_ascii=False
                            )

                    else:

                        analysis_text = str(analysis)

                    if not analysis_text.strip():
                        raise ValueError(
                            "The analyzer returned an empty response."
                        )

                    # Store report in session state

                    st.session_state.agreement_result = analysis_text
                    st.session_state.agreement_filename = uploaded_file.name

                    st.success("Agreement analysis completed!")

                except Exception as exc:

                    st.session_state.agreement_result = None

                    st.error("Could not analyze this agreement.")

                    st.error(
                        f"Error Type: {type(exc).__name__}"
                    )

                    st.code(str(exc))

                    with st.expander("Full Error Details"):
                        st.exception(exc)

    else:

        st.info(
            "Upload a PDF file to begin agreement analysis."
        )

    # DISPLAY ANALYSIS REPORT

    if st.session_state.agreement_result:

        st.divider()

        st.markdown("## 📋 Agreement Analysis Report")

        st.caption(
            f"Document: {st.session_state.agreement_filename}"
        )

        st.markdown(
            st.session_state.agreement_result
        )

        st.divider()

        st.markdown("### ⚖️ Important Legal Reminder")

        st.info(
            "This report is an AI-generated explanation of the uploaded "
            "document. A flagged clause is not automatically illegal or "
            "unenforceable. Verify the relevant state law and consult "
            "a qualified legal professional before making important "
            "decisions."
        )

        # DOWNLOAD REPORT

        st.download_button(
            "⬇️ Download Agreement Report",
            data=st.session_state.agreement_result,
            file_name="rental_agreement_report.md",
            mime="text/markdown",
            use_container_width=True
        )

        if st.button(
            "🗑️ Clear Analysis",
            use_container_width=True
        ):

            st.session_state.agreement_result = None
            st.session_state.agreement_filename = None

            st.rerun()

    show_legal_notice()


# ==================================================
# 15. EXPLORE MODEL TENANCY ACT
# ==================================================

elif st.session_state.page == "Explore the Act":

    show_hero(
        "Explore the Model Tenancy Act.",
        "Learn about important tenancy topics and ask the AI assistant "
        "to explain provisions in simple language.",
        "ACT EXPLORER"
    )

    st.markdown("### Explore important tenancy topics")

    topics = {

        "Rental Agreement": (
            "Explain rental agreements and their importance "
            "under the Model Tenancy Act, 2021."
        ),

        "Security Deposit": (
            "Explain the security deposit provisions "
            "under the Model Tenancy Act, 2021."
        ),

        "Landlord Responsibilities": (
            "Explain landlord responsibilities under "
            "the Model Tenancy Act, 2021."
        ),

        "Tenant Responsibilities": (
            "Explain tenant responsibilities under "
            "the Model Tenancy Act, 2021."
        ),

        "Rent and Revision": (
            "Explain rent and rent revision provisions "
            "under the Model Tenancy Act, 2021."
        ),

        "Eviction": (
            "Explain the grounds and process for eviction "
            "under the Model Tenancy Act, 2021."
        )
    }

    for title, question_text in topics.items():

        with st.expander(f"📖 {title}"):

            st.write(
                f"Learn about {title.lower()} "
                "under the Model Tenancy Act, 2021."
            )

            st.caption(
                "Click below to ask the Legal AI Assistant "
                "for an explanation."
            )

            st.button(
                f"💬 Ask AI about {title}",
                key=f"topic_{title}",
                use_container_width=True,
                on_click=navigate_to,
                args=("Legal AI Chatbot", question_text)
            )

    show_legal_notice()


# ==================================================
# 16. SAVED ANSWERS
# ==================================================

elif st.session_state.page == "Saved Answers":

    show_hero(
        "Your Saved Answers.",
        "Access your bookmarked legal information and useful answers.",
        "PERSONAL LIBRARY"
    )

    if not st.session_state.saved_answers:

        st.info(
            "You have not saved any answers yet. "
            "Use the Save button in the Legal AI Chatbot."
        )

    else:

        for i, item in enumerate(
            st.session_state.saved_answers
        ):

            with st.expander(
                f"Saved Question {i + 1}: "
                f"{item.get('question', 'Saved answer')}"
            ):

                st.markdown(item.get("answer", ""))

                if item.get("sources"):
                    display_sources(item["sources"])

                if item.get("date"):
                    st.caption(f"Saved on: {item['date']}")

                if st.button(
                    "Remove saved answer",
                    key=f"remove_saved_{i}"
                ):

                    st.session_state.saved_answers.pop(i)

                    save_json(
                        SAVED_FILE,
                        st.session_state.saved_answers
                    )

                    st.rerun()

    show_legal_notice()


# ==================================================
# 17. CHAT HISTORY
# ==================================================

elif st.session_state.page == "Chat History":

    show_hero(
        "Your Conversation History.",
        "Review your previously saved questions and AI-generated answers.",
        "CHAT HISTORY"
    )

    conversations = st.session_state.conversations

    if not conversations:

        st.info(
            "No saved conversations yet. "
            "Open Legal AI Chatbot and click Save Conversation."
        )

    else:

        st.write(
            f"**Total saved conversations:** {len(conversations)}"
        )

        for i, conversation in enumerate(
            reversed(conversations)
        ):

            title = conversation.get(
                "title",
                f"Conversation {i + 1}"
            )

            date = conversation.get(
                "date",
                "Date unavailable"
            )

            with st.expander(
                f"💬 {title} — {date}"
            ):

                st.caption(
                    f"User role: {conversation.get('role', 'Not specified')}"
                )

                for msg in conversation.get("messages", []):

                    if msg["role"] == "user":

                        st.markdown(
                            f"**🧑‍💼 You:** {msg['content']}"
                        )

                    else:

                        st.markdown(
                            f"**⚖️ AI Assistant:** {msg['content']}"
                        )

                        if msg.get("sources"):
                            display_sources(msg["sources"])

                st.divider()

                col1, col2 = st.columns(2)

                with col1:

                    history_text = "\n\n".join(
                        [
                            f"{'You' if msg['role'] == 'user' else 'AI'}:\n"
                            f"{msg['content']}"
                            for msg in conversation.get("messages", [])
                        ]
                    )

                    st.download_button(
                        "⬇️ Download",
                        data=history_text,
                        file_name=f"conversation_{i + 1}.txt",
                        mime="text/plain",
                        key=f"download_history_{i}"
                    )

                with col2:

                    if st.button(
                        "🗑️ Delete",
                        key=f"delete_history_{i}"
                    ):

                        conversation_id = conversation.get("id")

                        st.session_state.conversations = [
                            item for item in st.session_state.conversations
                            if item.get("id") != conversation_id
                        ]

                        save_json(
                            CHAT_FILE,
                            st.session_state.conversations
                        )

                        st.rerun()

    show_legal_notice()


# ==================================================
# 19. RENT AND DEPOSIT CALCULATOR (NEW FEATURE)
# ==================================================

elif st.session_state.page == "Rent & Deposit Calculator":

    show_hero(
        "Rent & Deposit Calculator.",
        "Estimate rental costs and organize payment figures before entering a tenancy.",
        "RENTAL COST PLANNER"
    )

    left, right = st.columns(2)

    with left:
        monthly_rent = st.number_input(
            "Monthly rent (₹)", min_value=0.0, value=15000.0,
            step=500.0, key="calc_monthly_rent"
        )
        deposit_months = st.number_input(
            "Deposit equivalent (number of months)",
            min_value=0.0, value=2.0, step=0.5,
            key="calc_deposit_months"
        )
        maintenance = st.number_input(
            "Monthly maintenance / other charges (₹)",
            min_value=0.0, value=0.0, step=100.0,
            key="calc_maintenance"
        )

    with right:
        annual_increase = st.number_input(
            "Illustrative annual rent increase (%)",
            min_value=0.0, max_value=100.0, value=5.0,
            step=0.5, key="calc_annual_increase"
        )
        months_to_project = st.number_input(
            "Projection period (months)", min_value=1, max_value=120,
            value=12, step=1, key="calc_projection_months"
        )
        other_one_time = st.number_input(
            "Other one-time charges (₹)", min_value=0.0,
            value=0.0, step=500.0, key="calc_other_charges"
        )

    estimated_deposit = monthly_rent * deposit_months
    monthly_total = monthly_rent + maintenance
    first_month_outlay = monthly_total + estimated_deposit + other_one_time
    projected_rent = monthly_rent * ((1 + annual_increase / 100) ** (months_to_project / 12))
    projected_total = monthly_total * months_to_project

    st.markdown("### Your estimate")
    c1, c2, c3 = st.columns(3)
    c1.metric("Estimated security deposit", f"₹{estimated_deposit:,.2f}")
    c2.metric("Monthly rent + charges", f"₹{monthly_total:,.2f}")
    c3.metric("Illustrative first-month outlay", f"₹{first_month_outlay:,.2f}")

    c4, c5 = st.columns(2)
    c4.metric(f"Total recurring cost over {months_to_project} months", f"₹{projected_total:,.2f}")
    c5.metric("Illustrative rent after projection", f"₹{projected_rent:,.2f}")

    calculator_summary = (
        "RENT AND DEPOSIT ESTIMATE\n"
        f"Monthly rent: ₹{monthly_rent:,.2f}\n"
        f"Deposit estimate: ₹{estimated_deposit:,.2f}\n"
        f"Monthly maintenance/charges: ₹{maintenance:,.2f}\n"
        f"Monthly total: ₹{monthly_total:,.2f}\n"
        f"Other one-time charges: ₹{other_one_time:,.2f}\n"
        f"Illustrative first-month outlay: ₹{first_month_outlay:,.2f}\n"
        f"Projection period: {months_to_project} months\n"
        f"Recurring cost over projection: ₹{projected_total:,.2f}\n"
        f"Illustrative rent after projection: ₹{projected_rent:,.2f}\n"
        f"Assumed annual increase: {annual_increase:.2f}%\n"
    )

    st.download_button(
        "⬇️ Download cost estimate",
        data=calculator_summary,
        file_name="rent_deposit_estimate.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.caption("These are user-entered estimates, not a statement of legally permitted deposit limits or rent increases. Check the applicable agreement and local law.")
    show_legal_notice()
