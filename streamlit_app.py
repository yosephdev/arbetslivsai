import streamlit as st
import pandas as pd
import io
import hashlib
import re
import plotly.express as px
import plotly.graph_objects as go
import os

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

try:
    from openai import OpenAI as _OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic as _anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

def _get_secret(key: str, default: str = "") -> str:
    """Safely read a Streamlit secret — returns default when no secrets file exists."""
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


# ══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="ArbetslivAI – Friskt & Säkert Arbetsliv",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# CSS — professional design system
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ─── Reset & base ─── */
#MainMenu, footer { visibility: hidden; }
[data-testid="stAppViewContainer"] { background: #f0f4f8; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    border-right: 1px solid #334155;
}
[data-testid="stSidebar"] *:not([style]) { color: #cbd5e1 !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #f1f5f9 !important; }
[data-testid="stSidebar"] hr { border-color: #334155 !important; }

/* ─── Hero ─── */
.hero {
    background: linear-gradient(135deg, #1a56db 0%, #0284c7 60%, #0e7490 100%);
    padding: 2.4rem 2.5rem 2rem;
    border-radius: 16px;
    color: white;
    margin-bottom: 1.75rem;
    box-shadow: 0 8px 32px rgba(26,86,219,0.28);
    position: relative;
    overflow: hidden;
}
.hero::after {
    content: "🛡️";
    position: absolute; right: 2rem; top: 50%;
    transform: translateY(-50%);
    font-size: 5rem; opacity: 0.15;
}
.hero h1 { font-size: 2rem; font-weight: 800; margin: 0 0 0.4rem; letter-spacing: -0.5px; }
.hero p  { font-size: 1rem; margin: 0; opacity: 0.88; }
.hero .badge-pill {
    display: inline-block; background: rgba(255,255,255,0.2);
    border-radius: 20px; padding: 3px 14px;
    font-size: 0.78rem; font-weight: 700; margin-top: 0.9rem; letter-spacing: 0.4px;
}

/* ─── KPI cards ─── */
.kpi-grid { display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
.kpi-card {
    flex: 1; min-width: 155px;
    background: white; border-radius: 14px;
    padding: 1.2rem 1.4rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.07);
    border-top: 4px solid #1a56db;
}
.kpi-card.red   { border-top-color: #e02424; }
.kpi-card.amber { border-top-color: #d97706; }
.kpi-card.green { border-top-color: #057a55; }
.kpi-card.blue  { border-top-color: #1a56db; }
.kpi-card .lbl  { font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
                  letter-spacing: 0.6px; color: #6b7280; }
.kpi-card .val  { font-size: 2rem; font-weight: 800; color: #111928; line-height: 1.1; margin: 0.25rem 0 0; }
.kpi-card .sub  { font-size: 0.78rem; margin-top: 0.2rem; color: #6b7280; }
.kpi-up   { color: #e02424; font-weight: 700; }
.kpi-down { color: #057a55; font-weight: 700; }
.kpi-flat { color: #6b7280; }

/* ─── Section cards ─── */
.card {
    background: white; border-radius: 14px;
    padding: 1.5rem; box-shadow: 0 2px 10px rgba(0,0,0,0.06);
    margin-bottom: 1.25rem;
}
.card-title { font-size: 0.95rem; font-weight: 700; color: #374151; margin-bottom: 1rem; }

/* ─── Risk badges ─── */
.badge { display: inline-block; border-radius: 6px; padding: 2px 10px;
         font-size: 0.75rem; font-weight: 700; }
.badge-hog   { background: #fde8e8; color: #c81e1e; }
.badge-medel { background: #fef3c7; color: #92400e; }
.badge-lag   { background: #def7ec; color: #03543f; }

/* ─── AI output box ─── */
.ai-box {
    background: #f8fafc; border-radius: 12px;
    border: 1px solid #e2e8f0; padding: 1.4rem 1.6rem;
    font-size: 0.92rem; line-height: 1.75;
    color: #1e293b;
}

/* ─── Info highlight ─── */
.insight {
    background: linear-gradient(135deg,#eff6ff,#e0f2fe);
    border-left: 4px solid #1a56db;
    border-radius: 0 10px 10px 0;
    padding: 0.9rem 1.2rem;
    font-size: 0.88rem; color: #1e3a5f;
    margin-bottom: 0.75rem;
}

/* ─── Status pill — !important overrides sidebar wildcard ─── */
.pill-ok  { background:#d1fae5 !important; color:#065f46 !important; border-radius:20px !important;
            padding:4px 14px !important; font-size:0.78rem !important; font-weight:700 !important;
            display:inline-block !important; }
.pill-err { background:#ffd6d6 !important; color:#b91c1c !important; border-radius:20px !important;
            padding:4px 14px !important; font-size:0.78rem !important; font-weight:700 !important;
            display:inline-block !important; }

/* ─── Hero image ─── */
[data-testid="stImage"] > img {
    border-radius: 16px;
    box-shadow: 0 8px 32px rgba(26,86,219,0.25);
    margin-bottom: 0.5rem;
    width: 100%;
}

/* ─── Tab tweaks ─── */
[data-testid="stTabs"] [role="tab"] { font-weight: 600; font-size: 0.88rem; }

/* ─── Buttons ─── */
.stButton > button { border-radius: 8px; font-weight: 600; }
[data-testid="stFileUploader"] { border-radius: 12px; }

/* ─── Risk table rows ─── */
.rtable { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
.rtable th { background: #f1f5f9; padding: 8px 12px; text-align: left;
             font-size: 0.72rem; font-weight: 700; text-transform: uppercase;
             letter-spacing: 0.5px; color: #6b7280; }
.rtable td { padding: 8px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; }
.rtable tr:last-child td { border-bottom: none; }
.rtable tr:hover td { background: #f8fafc; }

/* ─── Sidebar nav label ─── */
.side-section { font-size: 0.7rem; font-weight: 700; letter-spacing: 1px;
                text-transform: uppercase; color: #64748b !important;
                margin: 1.2rem 0 0.4rem; padding: 0 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ══════════════════════════════════════════════════════════════════════════════
MODEL = "jobautomation/OpenEuroLLM-Swedish"

RISK_COLORS = {"HÖG": "#e02424", "MEDEL": "#d97706", "LÅG": "#057a55"}
KATEGORI_COLORS = {
    "Olycksfall": "#3b82f6", "Ergonomi": "#8b5cf6", "Buller": "#f59e0b",
    "Kemikalie": "#ef4444", "Brand": "#f97316", "Psykosocial": "#ec4899",
}

# ── Built-in example data ──────────────────────────────────────────────────
EXAMPLE_CSV_DF = pd.DataFrame({
    "avdelning":            ["Lager","Kontor","Produktion","Transport","Vård","IT","Ekonomi","Teknik"],
    "antal_anstallda":      [45, 120, 80, 30, 65, 40, 25, 55],
    "sjukskrivningsgrad":   [22, 5, 15, 28, 12, 3, 4, 18],
    "trend":                [4, -1, 2, 6, -2, -1, 0, 3],
    "vanligaste_orsak":     ["Lyftskador","Utmattning","Bullerrelaterad stress",
                             "Olyckor i trafik","Psykisk påfrestning","Ergonomi","Stress","Olycksfall"],
    "kostnad_tkr":          [1980, 1200, 2400, 1680, 1560, 240, 200, 1980],
    "medelsjukperiod_dagar":[18, 12, 14, 22, 20, 8, 10, 16],
})

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
EXAMPLE_TXT = open(
    os.path.join(_APP_DIR, "risk_reports.txt"), encoding="utf-8"
).read()

# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
_defaults = {
    "last_analysis": "",
    "last_data_type": None,
    "analysis_cache": {},
    "chat_history": [],
    "use_example_csv": True,
    "use_example_txt": True,
    "sick_df": None,
    "risk_obs": None,
    "ai_backend": "🧠 Smart routing",
    "last_routed_to": "",
    "last_route_reason": "",
    "openai_key": "",
    "anthropic_key": "",
    "openai_model": "gpt-4o-mini",
    "claude_model": "claude-haiku-4-5-20251001",
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ══════════════════════════════════════════════════════════════════════════════
# OLLAMA STATUS
# ══════════════════════════════════════════════════════════════════════════════
ollama_ok = False
if OLLAMA_AVAILABLE:
    try:
        ollama.list()
        ollama_ok = True
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def file_hash(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def ask_ollama(prompt: str) -> str:
    if not ollama_ok:
        return "⚠️ Ollama är inte igång. Kör `ollama serve` i terminalen och ladda om sidan."
    try:
        resp = ollama.generate(
            model=MODEL,
            prompt=prompt,
            options={"num_predict": 600, "temperature": 0.2},
        )
        text = (resp.get("response") or "").strip()
        if len(text) < 15:
            return (
                "⚠️ Modellen returnerade ett tomt svar. Försök igen eller starta om Ollama.\n\n"
                "Tips: `ollama pull jobautomation/OpenEuroLLM-Swedish`"
            )
        return text
    except Exception as exc:
        return (
            f"⚠️ Fel: {exc}\n\n"
            "Kontrollera att Ollama körs (`ollama serve`) och att modellen är nedladdad."
        )


def ask_openai(prompt: str) -> str:
    key = st.session_state.openai_key or _get_secret("OPENAI_API_KEY", "")
    if not key:
        return "⚠️ Ingen OpenAI API-nyckel angiven. Ange den i sidopanelen."
    if not OPENAI_AVAILABLE:
        return "⚠️ openai-paketet saknas. Kontrollera requirements.txt."
    try:
        client = _OpenAI(api_key=key)
        resp = client.chat.completions.create(
            model=st.session_state.openai_model,
            messages=[
                {"role": "system", "content": "Du är en expert på svensk arbetsmiljö. Svara alltid på svenska."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=700,
            temperature=0.2,
        )
        text = resp.choices[0].message.content.strip()
        return text if len(text) > 10 else "⚠️ Tomt svar från OpenAI. Försök igen."
    except Exception as exc:
        return f"⚠️ OpenAI-fel: {exc}"


def ask_anthropic(prompt: str) -> str:
    key = st.session_state.anthropic_key or _get_secret("ANTHROPIC_API_KEY", "")
    if not key:
        return "⚠️ Ingen Anthropic API-nyckel angiven. Ange den i sidopanelen."
    if not ANTHROPIC_AVAILABLE:
        return "⚠️ anthropic-paketet saknas. Kontrollera requirements.txt."
    try:
        client = _anthropic.Anthropic(api_key=key)
        resp = client.messages.create(
            model=st.session_state.claude_model,
            max_tokens=700,
            system="Du är en expert på svensk arbetsmiljö. Svara alltid på svenska.",
            messages=[{"role": "user", "content": prompt}],
        )
        text = resp.content[0].text.strip()
        return text if len(text) > 10 else "⚠️ Tomt svar från Claude. Försök igen."
    except Exception as exc:
        return f"⚠️ Anthropic-fel: {exc}"


def _has_anthropic() -> bool:
    return bool(st.session_state.get("anthropic_key") or _get_secret("ANTHROPIC_API_KEY", ""))

def _has_openai() -> bool:
    return bool(st.session_state.get("openai_key") or _get_secret("OPENAI_API_KEY", ""))


def smart_route(task_type: str = "analysis") -> tuple:
    """
    Pick the best available model for the task.
    Returns (backend_key, model_override, reason_sv)

    Routing table
    ─────────────────────────────────────────────────────
    Analysis  | Ollama up           → Ollama  (Swedish-tuned, lokalt & privat)
    Analysis  | Ollama ↓ + Claude   → Claude Sonnet 4.6  (bäst resonemang)
    Analysis  | Ollama ↓ + OpenAI   → GPT-4o  (stark analys)
    Chat      | Claude key          → Claude Haiku  (snabb & billig)
    Chat      | OpenAI key          → GPT-4o-mini  (snabb & billig)
    Chat      | Only Ollama         → Ollama  (fallback)
    ─────────────────────────────────────────────────────
    """
    if task_type == "analysis":
        if ollama_ok:
            return ("ollama", None, "Ollama – svensk modell, lokal & privat")
        elif _has_anthropic():
            return ("anthropic", "claude-sonnet-4-6", "Claude Sonnet 4.6 – bäst för djupanalys")
        elif _has_openai():
            return ("openai", "gpt-4o", "GPT-4o – stark analytisk förmåga")
        else:
            return (None, None, "Ingen AI-motor tillgänglig")
    else:  # chat / quick
        if _has_anthropic():
            return ("anthropic", "claude-haiku-4-5-20251001", "Claude Haiku – snabb chatt")
        elif _has_openai():
            return ("openai", "gpt-4o-mini", "GPT-4o-mini – snabb & kostnadseffektiv")
        elif ollama_ok:
            return ("ollama", None, "Ollama – lokal fallback")
        else:
            return (None, None, "Ingen AI-motor tillgänglig")


def ask_ai(prompt: str, task_type: str = "analysis") -> str:
    """Dispatcher — manual mode or smart routing."""
    backend_setting = st.session_state.get("ai_backend", "Ollama (lokal)")

    if backend_setting == "🧠 Smart routing":
        backend, model_override, reason = smart_route(task_type)
        st.session_state.last_routed_to = model_override or (MODEL if backend == "ollama" else backend or "–")
        st.session_state.last_route_reason = reason
        if backend is None:
            return "⚠️ Ingen AI-motor är tillgänglig. Aktivera Ollama eller ange en API-nyckel i sidopanelen."
        if backend == "anthropic":
            orig = st.session_state.claude_model
            st.session_state.claude_model = model_override
            result = ask_anthropic(prompt)
            st.session_state.claude_model = orig
            return result
        if backend == "openai":
            orig = st.session_state.openai_model
            st.session_state.openai_model = model_override
            result = ask_openai(prompt)
            st.session_state.openai_model = orig
            return result
        return ask_ollama(prompt)

    # Manual mode
    st.session_state.last_routed_to = ""
    st.session_state.last_route_reason = ""
    if backend_setting == "OpenAI":
        return ask_openai(prompt)
    elif backend_setting == "Anthropic Claude":
        return ask_anthropic(prompt)
    else:
        return ask_ollama(prompt)


def parse_risk_txt(text: str) -> pd.DataFrame:
    """Parse structured risk_reports.txt into a DataFrame."""
    blocks = re.split(r"---OBSERVATION\s*\d+---", text)
    rows = []
    for block in blocks[1:]:  # skip header
        def _field(key):
            m = re.search(rf"{key}:\s*(.+)", block)
            return m.group(1).strip() if m else ""
        rows.append({
            "Plats":        _field("Plats"),
            "Risk":         _field("Risk"),
            "Kategori":     _field("Kategori"),
            "Sannolikhet":  int(_field("Sannolikhet") or 3),
            "Allvarlighet": int(_field("Allvarlighet") or 3),
            "Prioritet":    _field("Prioritet").upper() or "MEDEL",
            "Ansvarig":     _field("Ansvarig"),
        })
    return pd.DataFrame(rows) if rows else pd.DataFrame()


def trend_html(val) -> str:
    try:
        v = int(val)
    except (ValueError, TypeError):
        v = 0
    if v > 0:
        return f'<span class="kpi-up">▲ +{v}%</span>'
    elif v < 0:
        return f'<span class="kpi-down">▼ {v}%</span>'
    return '<span class="kpi-flat">─ 0%</span>'


def badge(p: str) -> str:
    cls = {"HÖG": "badge-hog", "MEDEL": "badge-medel", "LÅG": "badge-lag"}.get(p, "badge-lag")
    return f'<span class="badge {cls}">{p}</span>'


# ── Prompts ───────────────────────────────────────────────────────────────────
def sjukskrivnings_prompt(df: pd.DataFrame) -> str:
    return f"""Du är en expert på arbetsmiljö och hälsa i Sverige.

INSTRUKTIONER:
- Svara STRUKTURERAT och KONKRET på svenska
- Använd rubriker med ## och punktlistor med -
- MAX 350 ord
- Inga onödiga inledningsfrasor – gå direkt till sak

SJUKSKRIVNINGSDATA:
{df.to_string(index=False)}

SVARSFORMAT (följ exakt):
## Sammanfattning
[2–3 meningar om de allvarligaste mönstren]

## Åtgärder per avdelning
[Avdelning – konkret åtgärd, en rad per avdelning med högst risk]

## Top 3 prioriterade insatser
1. [Åtgärd]
2. [Åtgärd]
3. [Åtgärd]

## Kostnadsbesparing
[Uppskattning i tkr/år om åtgärderna genomförs]"""


def skyddsrond_prompt(obs_df: pd.DataFrame) -> str:
    data = obs_df[["Plats","Risk","Kategori","Prioritet"]].to_string(index=False)
    return f"""Du är certifierad säkerhetsexpert (AFS-specialist) i Sverige.

INSTRUKTIONER:
- Svara STRUKTURERAT och HANDLINGSORIENTERAT på svenska
- Använd rubriker ## och punktlistor -
- MAX 350 ord – var specifik, inte generell

RISKOBSERVATIONER:
{data}

SVARSFORMAT (följ exakt):
## Kritiska risker (HÖG)
[Punktlista – vad som måste åtgärdas omedelbart och varför]

## Åtgärdsplan
[Konkret åtgärd per risk, med ansvarig och tidsram]

## Systemiska mönster
[Vad orsakerna säger om organisationens säkerhetskultur]

## Omedelbar prioritet
[De 2 absolut viktigaste – motivera]"""


def chat_prompt(history: list, context: str, question: str) -> str:
    hist = ""
    if history:
        pairs = history[-3:]
        hist = "\n".join(f"F: {p['q']}\nS: {p['a']}" for p in pairs)
        hist = f"\nTidigare dialog:\n{hist}\n"
    return f"""Du är AI-assistent för arbetsmiljö. Svara KORT (max 150 ord), konkret, på svenska.
Använd punktlistor om det passar. Ingen onödig inledning.

Kontext – senaste analys:
{context}
{hist}
Ny fråga: {question}"""


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    # Logo
    _logo = os.path.join(_APP_DIR, "arbetslivAI.png")
    if os.path.exists(_logo):
        st.image(_logo, use_container_width=True)
    else:
        st.markdown("## 🛡️ ArbetslivAI")
    st.markdown("---")

    # ── Backend selector ──────────────────────────────────────────────────
    st.markdown(
        "<div style='color:#94a3b8;font-size:0.72rem;font-weight:700;text-transform:uppercase;"
        "letter-spacing:0.6px;margin-bottom:6px'>AI-motor</div>",
        unsafe_allow_html=True,
    )
    backend = st.selectbox(
        "Välj AI-motor",
        ["🧠 Smart routing", "Ollama (lokal)", "OpenAI", "Anthropic Claude"],
        index=["🧠 Smart routing", "Ollama (lokal)", "OpenAI", "Anthropic Claude"].index(
            st.session_state.ai_backend if st.session_state.ai_backend in ["🧠 Smart routing", "Ollama (lokal)", "OpenAI", "Anthropic Claude"] else "🧠 Smart routing"
        ),
        label_visibility="collapsed",
    )
    st.session_state.ai_backend = backend

    # ── Per-backend config ────────────────────────────────────────────────
    if backend == "🧠 Smart routing":
        # Show routing table
        ollama_icon = "🟢" if ollama_ok else "🔴"
        claude_icon = "🟢" if _has_anthropic() else "⚪"
        openai_icon = "🟢" if _has_openai() else "⚪"
        st.markdown(
            f"<div style='background:#0f2942;border-radius:10px;padding:10px 12px;"
            f"margin-top:6px;font-size:0.76rem;line-height:1.9;color:#cbd5e1'>"
            f"{ollama_icon} Ollama&nbsp;&nbsp;<span style='color:#64748b;font-size:0.68rem'>analys (SV)</span><br>"
            f"{claude_icon} Anthropic&nbsp;&nbsp;<span style='color:#64748b;font-size:0.68rem'>analys + chatt</span><br>"
            f"{openai_icon} OpenAI&nbsp;&nbsp;<span style='color:#64748b;font-size:0.68rem'>fallback</span>"
            f"</div>",
            unsafe_allow_html=True,
        )
        if not ollama_ok and not _has_anthropic() and not _has_openai():
            st.markdown(
                "<div style='color:#f87171;font-size:0.75rem;margin-top:6px'>"
                "⚠️ Ingen motor aktiv. Välj Ollama eller ange API-nyckel nedan.</div>",
                unsafe_allow_html=True,
            )
        # Still show API key inputs compactly so user can add them
        with st.expander("➕ Lägg till API-nycklar", expanded=not (_has_anthropic() or _has_openai())):
            st.markdown("<div style='color:#94a3b8;font-size:0.72rem;margin-bottom:2px'>Anthropic</div>", unsafe_allow_html=True)
            ant_k = st.text_input("Anthropic", value=st.session_state.anthropic_key, type="password", placeholder="sk-ant-...", label_visibility="collapsed", key="smart_ant")
            st.session_state.anthropic_key = ant_k
            st.markdown("<div style='color:#94a3b8;font-size:0.72rem;margin-top:4px;margin-bottom:2px'>OpenAI</div>", unsafe_allow_html=True)
            oai_k = st.text_input("OpenAI", value=st.session_state.openai_key, type="password", placeholder="sk-...", label_visibility="collapsed", key="smart_oai")
            st.session_state.openai_key = oai_k
    elif backend == "Ollama (lokal)":
        if ollama_ok:
            st.markdown(
                '<div style="background:#d1fae5;color:#065f46;border-radius:10px;'
                'padding:6px 12px;font-size:0.80rem;font-weight:700;margin-top:6px;'
                'border:2px solid #6ee7b7;">● Ollama aktiv</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f"<div style='color:#94a3b8;font-size:0.72rem;margin-top:4px'>{MODEL}</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="background:#fde8e8;color:#c81e1e;border-radius:10px;'
                'padding:6px 12px;font-size:0.80rem;font-weight:700;margin-top:6px;'
                'border:2px solid #fca5a5;">● Ollama offline</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                "<div style='color:#94a3b8;font-size:0.76rem;margin-top:6px;line-height:1.7'>"
                "Starta Ollama:<br>"
                "<code style='background:#1e3a5f;padding:2px 6px;border-radius:4px'>"
                "ollama serve</code><br><br>"
                "Ladda ner modell:<br>"
                "<code style='background:#1e3a5f;padding:2px 6px;border-radius:4px;"
                "font-size:0.68rem'>ollama pull jobautomation/<br>OpenEuroLLM-Swedish</code>"
                "</div>",
                unsafe_allow_html=True,
            )

    elif backend == "OpenAI":
        st.markdown(
            "<div style='color:#94a3b8;font-size:0.72rem;margin-top:6px;margin-bottom:2px'>API-nyckel</div>",
            unsafe_allow_html=True,
        )
        oai_key = st.text_input(
            "OpenAI API-nyckel",
            value=st.session_state.openai_key or _get_secret("OPENAI_API_KEY", ""),
            type="password",
            placeholder="sk-...",
            label_visibility="collapsed",
        )
        st.session_state.openai_key = oai_key
        st.markdown("<div style='color:#94a3b8;font-size:0.72rem;margin-top:6px;margin-bottom:2px'>Modell</div>", unsafe_allow_html=True)
        oai_model = st.selectbox(
            "Modell",
            ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
            index=["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"].index(
                st.session_state.openai_model
            ),
            label_visibility="collapsed",
        )
        st.session_state.openai_model = oai_model
        if oai_key:
            st.markdown(
                '<div style="background:#d1fae5;color:#065f46;border-radius:10px;'
                'padding:5px 12px;font-size:0.78rem;font-weight:700;margin-top:4px;'
                'border:2px solid #6ee7b7;">● Nyckel inlagd</div>',
                unsafe_allow_html=True,
            )

    elif backend == "Anthropic Claude":
        st.markdown(
            "<div style='color:#94a3b8;font-size:0.72rem;margin-top:6px;margin-bottom:2px'>API-nyckel</div>",
            unsafe_allow_html=True,
        )
        ant_key = st.text_input(
            "Anthropic API-nyckel",
            value=st.session_state.anthropic_key or _get_secret("ANTHROPIC_API_KEY", ""),
            type="password",
            placeholder="sk-ant-...",
            label_visibility="collapsed",
        )
        st.session_state.anthropic_key = ant_key
        st.markdown("<div style='color:#94a3b8;font-size:0.72rem;margin-top:6px;margin-bottom:2px'>Modell</div>", unsafe_allow_html=True)
        claude_model = st.selectbox(
            "Modell",
            ["claude-haiku-4-5-20251001", "claude-sonnet-4-6", "claude-opus-4-6"],
            index=["claude-haiku-4-5-20251001", "claude-sonnet-4-6", "claude-opus-4-6"].index(
                st.session_state.claude_model
            ),
            label_visibility="collapsed",
        )
        st.session_state.claude_model = claude_model
        if ant_key:
            st.markdown(
                '<div style="background:#d1fae5;color:#065f46;border-radius:10px;'
                'padding:5px 12px;font-size:0.78rem;font-weight:700;margin-top:4px;'
                'border:2px solid #6ee7b7;">● Nyckel inlagd</div>',
                unsafe_allow_html=True,
            )

    st.markdown("---")
    st.markdown(
        "<div style='color:#475569;font-size:0.75rem;line-height:1.5'>"
        "🏆 <b>Hackathon 2026</b><br>"
        "Friskt &amp; Säkert Arbetsliv<br>"
        "<span style='color:#64748b'>Projekt av Yoseph Berhane</span>"
        "</div>",
        unsafe_allow_html=True,
    )

# ══════════════════════════════════════════════════════════════════════════════
# HERO IMAGE
# ══════════════════════════════════════════════════════════════════════════════
_hero = os.path.join(_APP_DIR, "arbetslivAI.png")
if os.path.exists(_hero):
    st.image(_hero, use_container_width=True)
else:
    # Fallback text hero if image is missing
    st.markdown("""
    <div class="hero">
      <h1>AI för ett friskt, säkert och hållbart arbetsliv</h1>
      <p>Identifiera risker, analysera sjukskrivningsmönster och få konkreta åtgärdsförslag – med lokal AI.</p>
      <div class="badge-pill">🔒 All data stannar lokalt · Ollama · Ingen molnanslutning</div>
    </div>
    """, unsafe_allow_html=True)
st.markdown("<div style='margin-bottom:1.25rem'></div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════════════════════
tab_dash, tab_sick, tab_safety, tab_chat = st.tabs([
    "🏠 Dashboard",
    "📊 Sjukskrivningar",
    "⚠️ Skyddsronder",
    "💬 AI-Chatt",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
with tab_dash:
    df_d = st.session_state.sick_df if st.session_state.sick_df is not None else EXAMPLE_CSV_DF
    obs_d = st.session_state.risk_obs

    total_anst   = int(df_d["antal_anstallda"].sum())
    avg_sick     = round((df_d["sjukskrivningsgrad"] * df_d["antal_anstallda"]).sum() / total_anst, 1)
    worst_dept   = df_d.loc[df_d["sjukskrivningsgrad"].idxmax(), "avdelning"]
    worst_rate   = int(df_d["sjukskrivningsgrad"].max())
    total_cost   = int(df_d["kostnad_tkr"].sum())
    n_high_risks = len(obs_d[obs_d["Prioritet"] == "HÖG"]) if obs_d is not None and not obs_d.empty else "–"

    st.markdown(f"""
    <div class="kpi-grid">
      <div class="kpi-card blue">
        <div class="lbl">Genomsnittlig sjukskrivning</div>
        <div class="val">{avg_sick}%</div>
        <div class="sub">Viktat över {total_anst} anställda</div>
      </div>
      <div class="kpi-card red">
        <div class="lbl">Högst risk</div>
        <div class="val">{worst_dept}</div>
        <div class="sub">{worst_rate}% sjukskrivningsgrad</div>
      </div>
      <div class="kpi-card amber">
        <div class="lbl">Total kostnad/år</div>
        <div class="val">{total_cost:,} tkr</div>
        <div class="sub">Estimerat produktionsbortfall</div>
      </div>
      <div class="kpi-card {'red' if n_high_risks != '–' and int(str(n_high_risks)) > 3 else 'green'}">
        <div class="lbl">Kritiska risker</div>
        <div class="val">{n_high_risks}</div>
        <div class="sub">HÖG-prioritet från skyddsrond</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_r = st.columns([3, 2])
    with col_l:
        st.markdown('<div class="card"><div class="card-title">📊 Sjukskrivningsgrad per avdelning</div>', unsafe_allow_html=True)
        df_sorted = df_d.sort_values("sjukskrivningsgrad", ascending=False)
        colors = ["#e02424" if v >= 20 else "#d97706" if v >= 10 else "#057a55"
                  for v in df_sorted["sjukskrivningsgrad"]]
        fig1 = go.Figure(go.Bar(
            x=df_sorted["avdelning"],
            y=df_sorted["sjukskrivningsgrad"],
            marker_color=colors,
            text=[f"{v}%" for v in df_sorted["sjukskrivningsgrad"]],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Sjukskrivning: %{y}%<extra></extra>",
        ))
        fig1.update_layout(
            margin=dict(t=10, b=10, l=0, r=0),
            yaxis_title="Sjukskrivningsgrad (%)",
            plot_bgcolor="white", paper_bgcolor="white",
            yaxis=dict(gridcolor="#f1f5f9"),
            height=280,
        )
        st.plotly_chart(fig1, width='stretch')
        st.markdown("</div>", unsafe_allow_html=True)

    with col_r:
        st.markdown('<div class="card"><div class="card-title">💰 Kostnad per avdelning (tkr/år)</div>', unsafe_allow_html=True)
        df_cost = df_d.sort_values("kostnad_tkr", ascending=True)
        fig2 = go.Figure(go.Bar(
            x=df_cost["kostnad_tkr"],
            y=df_cost["avdelning"],
            orientation="h",
            marker_color="#1a56db",
            text=[f"{v:,}" for v in df_cost["kostnad_tkr"]],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>%{x:,} tkr<extra></extra>",
        ))
        fig2.update_layout(
            margin=dict(t=10, b=10, l=0, r=10),
            xaxis_title="Kostnad (tkr)",
            plot_bgcolor="white", paper_bgcolor="white",
            xaxis=dict(gridcolor="#f1f5f9"),
            height=280,
        )
        st.plotly_chart(fig2, width='stretch')
        st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.last_analysis:
        st.markdown(
            f'<div class="insight">💡 <b>Senaste AI-analys</b> ({st.session_state.last_data_type}) finns tillgänglig '
            f'– gå till <b>AI-Chatt</b> för att ställa följdfrågor.</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="insight">👋 Välkommen! Gå till <b>Sjukskrivningar</b> eller <b>Skyddsronder</b> '
            'för att köra en AI-analys.</div>',
            unsafe_allow_html=True,
        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — SJUKSKRIVNINGAR
# ══════════════════════════════════════════════════════════════════════════════
with tab_sick:
    st.markdown("### 📊 Sjukskrivningsanalys")

    c1, c2 = st.columns([3, 1])
    with c1:
        uploaded_csv = st.file_uploader(
            "Ladda upp CSV (kolumner: avdelning, antal_anstallda, sjukskrivningsgrad, trend, "
            "vanligaste_orsak, kostnad_tkr, medelsjukperiod_dagar)",
            type=["csv"], key="csv_upload",
        )
    with c2:
        st.markdown("#### 🧪 Snabbstart")
        if st.button("Testa med exempeldata", width='stretch', key="ex_csv"):
            st.session_state.use_example_csv = True
        if st.button("Rensa", width='stretch', key="clear_csv"):
            st.session_state.use_example_csv = False
            st.session_state.sick_df = None

    df = None
    cache_bytes = None

    if uploaded_csv is not None:
        cache_bytes = uploaded_csv.read()
        df = pd.read_csv(io.BytesIO(cache_bytes))
        st.session_state.use_example_csv = False
        st.session_state.sick_df = df
    elif st.session_state.use_example_csv:
        df = EXAMPLE_CSV_DF.copy()
        cache_bytes = df.to_csv(index=False).encode()
        st.session_state.sick_df = df
        st.info("📌 Exempeldata visas – ladda upp din egen CSV för riktig analys.")

    if df is not None:
        # Normalize
        if df["sjukskrivningsgrad"].dtype == object:
            df["sjukskrivningsgrad"] = (
                df["sjukskrivningsgrad"].astype(str).str.replace("%","").str.strip().astype(float)
            )

        # ── Data table with trend ──────────────────────────────────────────
        st.markdown('<div class="card"><div class="card-title">📋 Data</div>', unsafe_allow_html=True)
        display_df = df.copy()
        if "trend" in display_df.columns:
            display_df["trend"] = display_df["trend"].apply(
                lambda v: f"▲ +{int(v)}%" if int(v) > 0 else (f"▼ {int(v)}%" if int(v) < 0 else "─ 0%")
            )
        st.dataframe(display_df, width='stretch', hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)

        # ── Charts ────────────────────────────────────────────────────────
        ch1, ch2 = st.columns(2)

        with ch1:
            st.markdown('<div class="card"><div class="card-title">📊 Sjukskrivningsgrad & trend</div>', unsafe_allow_html=True)
            df_s = df.sort_values("sjukskrivningsgrad", ascending=False).copy()
            bar_colors = ["#e02424" if v >= 20 else "#d97706" if v >= 10 else "#057a55"
                          for v in df_s["sjukskrivningsgrad"]]
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(
                x=df_s["avdelning"], y=df_s["sjukskrivningsgrad"],
                marker_color=bar_colors,
                text=[f"{v}%" for v in df_s["sjukskrivningsgrad"]],
                textposition="outside", name="Sjukskrivning",
                hovertemplate="<b>%{x}</b><br>Grad: %{y}%<extra></extra>",
            ))
            if "trend" in df_s.columns:
                fig_bar.add_trace(go.Scatter(
                    x=df_s["avdelning"], y=df_s["trend"],
                    mode="markers+lines", name="Trend (pp)",
                    marker=dict(color="#7c3aed", size=9),
                    line=dict(color="#7c3aed", dash="dot"),
                    yaxis="y2",
                    hovertemplate="<b>%{x}</b><br>Trend: %{y:+}pp<extra></extra>",
                ))
            fig_bar.update_layout(
                yaxis=dict(title="Sjukskrivningsgrad (%)", gridcolor="#f1f5f9"),
                yaxis2=dict(title="Trend (procentenheter)", overlaying="y", side="right",
                            zeroline=True, zerolinecolor="#e5e7eb"),
                legend=dict(orientation="h", y=1.1),
                plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(t=20, b=10, l=0, r=0), height=300,
            )
            st.plotly_chart(fig_bar, width='stretch')
            st.markdown("</div>", unsafe_allow_html=True)

        with ch2:
            st.markdown('<div class="card"><div class="card-title">🔵 Anställda vs sjukskrivningsgrad</div>', unsafe_allow_html=True)
            fig_bubble = px.scatter(
                df, x="sjukskrivningsgrad",
                y="medelsjukperiod_dagar" if "medelsjukperiod_dagar" in df.columns else "sjukskrivningsgrad",
                size="antal_anstallda" if "antal_anstallda" in df.columns else None,
                color="vanligaste_orsak" if "vanligaste_orsak" in df.columns else None,
                text="avdelning",
                size_max=60,
                labels={
                    "sjukskrivningsgrad": "Sjukskrivningsgrad (%)",
                    "medelsjukperiod_dagar": "Medelsjukperiod (dagar)",
                    "vanligaste_orsak": "Orsak",
                },
                color_discrete_sequence=px.colors.qualitative.Bold,
            )
            fig_bubble.update_traces(textposition="top center", textfont_size=10)
            fig_bubble.update_layout(
                plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(t=20, b=10, l=0, r=0), height=300,
                legend=dict(orientation="h", y=-0.25, font=dict(size=10)),
            )
            st.plotly_chart(fig_bubble, width='stretch')
            st.markdown("</div>", unsafe_allow_html=True)

        # ── AI Analysis ───────────────────────────────────────────────────
        st.markdown("---")
        cache_key = file_hash(cache_bytes)
        cached_result = st.session_state.analysis_cache.get(cache_key)

        if cached_result:
            st.success("✅ Visar cachad analys för denna datafil.")
            st.markdown('<div class="ai-box">', unsafe_allow_html=True)
            st.markdown(cached_result)
            st.markdown("</div>", unsafe_allow_html=True)
            st.session_state.last_analysis = cached_result
            st.session_state.last_data_type = "sjukskrivning"
        else:
            if st.button("🔍 Kör AI-analys", width='content', key="run_sick_ai"):
                with st.spinner("Analyserar data med AI – kan ta 20–30 sekunder..."):
                    result = ask_ai(sjukskrivnings_prompt(df), task_type="analysis")
                    st.session_state.analysis_cache[cache_key] = result
                    st.session_state.last_analysis = result
                    st.session_state.last_data_type = "sjukskrivning"
                    if st.session_state.get('last_routed_to'):
                        st.markdown(
                            f'<div style="display:inline-flex;align-items:center;gap:6px;'
                            f'background:#f0f9ff;border:1px solid #bae6fd;border-radius:8px;'
                            f'padding:4px 12px;font-size:0.76rem;color:#0369a1;margin-bottom:8px">'
                            f'🧠 <b>Routad till:</b>&nbsp;{st.session_state.last_route_reason}</div>',
                            unsafe_allow_html=True,
                        )
                    st.markdown('<div class="ai-box">', unsafe_allow_html=True)
                    st.markdown(result)
                    st.markdown("</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — SKYDDSRONDER
# ══════════════════════════════════════════════════════════════════════════════
with tab_safety:
    st.markdown("### ⚠️ Skyddsrondsanalys & Riskmatris")

    c1, c2 = st.columns([3, 1])
    with c1:
        uploaded_txt = st.file_uploader(
            "Ladda upp skyddsrondsrapport (.txt) – med fält: Plats, Risk, Kategori, "
            "Sannolikhet (1–5), Allvarlighet (1–5), Prioritet, Ansvarig",
            type=["txt"], key="txt_upload",
        )
    with c2:
        st.markdown("#### 🧪 Snabbstart")
        if st.button("Testa med exempeldata", width='stretch', key="ex_txt"):
            st.session_state.use_example_txt = True
        if st.button("Rensa", width='stretch', key="clear_txt"):
            st.session_state.use_example_txt = False
            st.session_state.risk_obs = None

    raw_txt = None
    cache_bytes_txt = None

    if uploaded_txt is not None:
        cache_bytes_txt = uploaded_txt.read()
        raw_txt = cache_bytes_txt.decode("utf-8")
        st.session_state.use_example_txt = False
    elif st.session_state.use_example_txt:
        try:
            with open(os.path.join(_APP_DIR, "risk_reports.txt"), encoding="utf-8") as f:
                raw_txt = f.read()
        except Exception:
            raw_txt = EXAMPLE_TXT
        cache_bytes_txt = raw_txt.encode()
        st.info("📌 Exempeldata – ladda upp din egen rapport för riktig analys.")

    if raw_txt:
        obs_df = parse_risk_txt(raw_txt)
        st.session_state.risk_obs = obs_df

        if obs_df.empty:
            st.warning("Kunde inte tolka filen. Kontrollera att formatet matchar mallen (se exempelfilen).")
        else:
            # ── Risk table ─────────────────────────────────────────────────
            st.markdown('<div class="card"><div class="card-title">📋 Identifierade risker</div>', unsafe_allow_html=True)
            rows_html = ""
            for _, row in obs_df.sort_values(
                "Prioritet",
                key=lambda s: s.map({"HÖG": 0, "MEDEL": 1, "LÅG": 2}).fillna(1)
            ).iterrows():
                rows_html += (
                    f"<tr><td>{row['Plats']}</td>"
                    f"<td>{row['Risk']}</td>"
                    f"<td>{row['Kategori']}</td>"
                    f"<td style='text-align:center'>{row['Sannolikhet']}</td>"
                    f"<td style='text-align:center'>{row['Allvarlighet']}</td>"
                    f"<td>{badge(row['Prioritet'])}</td>"
                    f"<td>{row['Ansvarig']}</td></tr>"
                )
            st.markdown(f"""
            <table class="rtable">
              <thead><tr>
                <th>Plats</th><th>Risk</th><th>Kategori</th>
                <th>Sannolikhet</th><th>Allvarlighet</th><th>Prioritet</th><th>Ansvarig</th>
              </tr></thead>
              <tbody>{rows_html}</tbody>
            </table>""", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

            # ── Charts ─────────────────────────────────────────────────────
            ch1, ch2 = st.columns([3, 2])

            with ch1:
                st.markdown('<div class="card"><div class="card-title">🎯 Riskmatris (Sannolikhet × Allvarlighet)</div>', unsafe_allow_html=True)
                color_map = {"HÖG": "#e02424", "MEDEL": "#d97706", "LÅG": "#057a55"}
                fig_matrix = go.Figure()

                # Background zones
                fig_matrix.add_shape(type="rect", x0=0.5, y0=0.5, x1=2.5, y1=5.5,
                                     fillcolor="#def7ec", opacity=0.3, line_width=0)
                fig_matrix.add_shape(type="rect", x0=2.5, y0=0.5, x1=4.5, y1=2.5,
                                     fillcolor="#def7ec", opacity=0.3, line_width=0)
                fig_matrix.add_shape(type="rect", x0=2.5, y0=2.5, x1=3.5, y1=4.5,
                                     fillcolor="#fef3c7", opacity=0.4, line_width=0)
                fig_matrix.add_shape(type="rect", x0=3.5, y0=2.5, x1=5.5, y1=5.5,
                                     fillcolor="#fde8e8", opacity=0.35, line_width=0)
                fig_matrix.add_shape(type="rect", x0=2.5, y0=4.5, x1=3.5, y1=5.5,
                                     fillcolor="#fde8e8", opacity=0.35, line_width=0)

                for prio, grp in obs_df.groupby("Prioritet"):
                    fig_matrix.add_trace(go.Scatter(
                        x=grp["Sannolikhet"], y=grp["Allvarlighet"],
                        mode="markers+text",
                        name=prio,
                        text=grp["Kategori"],
                        textposition="top center",
                        textfont=dict(size=9),
                        marker=dict(
                            color=color_map.get(prio, "#94a3b8"),
                            size=16, opacity=0.9,
                            line=dict(width=2, color="white"),
                        ),
                        hovertemplate=(
                            "<b>%{text}</b><br>"
                            "Sannolikhet: %{x}<br>Allvarlighet: %{y}<br>"
                            f"Prioritet: {prio}<extra></extra>"
                        ),
                    ))

                fig_matrix.update_layout(
                    xaxis=dict(title="Sannolikhet", range=[0.3, 5.7],
                               tickvals=[1,2,3,4,5], ticktext=["1 Låg","2","3 Medel","4","5 Hög"],
                               gridcolor="#f1f5f9"),
                    yaxis=dict(title="Allvarlighet", range=[0.3, 5.7],
                               tickvals=[1,2,3,4,5], ticktext=["1 Ringa","2","3 Allvarlig","4","5 Kritisk"],
                               gridcolor="#f1f5f9"),
                    plot_bgcolor="white", paper_bgcolor="white",
                    legend=dict(orientation="h", y=1.12),
                    margin=dict(t=20, b=10, l=0, r=0), height=340,
                )
                st.plotly_chart(fig_matrix, width='stretch')
                st.markdown("</div>", unsafe_allow_html=True)

            with ch2:
                st.markdown('<div class="card"><div class="card-title">📂 Risker per kategori</div>', unsafe_allow_html=True)
                cat_counts = obs_df["Kategori"].value_counts().reset_index()
                cat_counts.columns = ["Kategori", "Antal"]
                cat_colors = [KATEGORI_COLORS.get(k, "#94a3b8") for k in cat_counts["Kategori"]]
                fig_cat = go.Figure(go.Pie(
                    labels=cat_counts["Kategori"],
                    values=cat_counts["Antal"],
                    marker=dict(colors=cat_colors),
                    hole=0.45,
                    textinfo="label+percent",
                    textfont_size=11,
                    hovertemplate="<b>%{label}</b><br>%{value} risker<extra></extra>",
                ))
                fig_cat.update_layout(
                    paper_bgcolor="white",
                    margin=dict(t=10, b=10, l=0, r=0), height=340,
                    showlegend=False,
                )
                st.plotly_chart(fig_cat, width='stretch')
                st.markdown("</div>", unsafe_allow_html=True)

            # ── AI Analysis ───────────────────────────────────────────────
            st.markdown("---")
            cache_key_txt = file_hash(cache_bytes_txt)
            cached_txt = st.session_state.analysis_cache.get(cache_key_txt)

            if cached_txt:
                st.success("✅ Visar cachad analys för denna rapport.")
                st.markdown('<div class="ai-box">', unsafe_allow_html=True)
                st.markdown(cached_txt)
                st.markdown("</div>", unsafe_allow_html=True)
                st.session_state.last_analysis = cached_txt
                st.session_state.last_data_type = "skyddsrond"
            else:
                if st.button("🔍 Kör AI-analys", key="run_safety_ai"):
                    with st.spinner("Analyserar data med AI – kan ta 20–30 sekunder..."):
                        result = ask_ai(skyddsrond_prompt(obs_df), task_type="analysis")
                        st.session_state.analysis_cache[cache_key_txt] = result
                        st.session_state.last_analysis = result
                        st.session_state.last_data_type = "skyddsrond"
                        if st.session_state.get('last_routed_to'):
                            st.markdown(
                                f'<div style="display:inline-flex;align-items:center;gap:6px;'
                                f'background:#f0f9ff;border:1px solid #bae6fd;border-radius:8px;'
                                f'padding:4px 12px;font-size:0.76rem;color:#0369a1;margin-bottom:8px">'
                                f'🧠 <b>Routad till:</b>&nbsp;{st.session_state.last_route_reason}</div>',
                                unsafe_allow_html=True,
                            )
                        st.markdown('<div class="ai-box">', unsafe_allow_html=True)
                        st.markdown(result)
                        st.markdown("</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — CHAT
# ══════════════════════════════════════════════════════════════════════════════
with tab_chat:
    st.markdown("### 💬 Ställ frågor om din analys")

    if not st.session_state.last_analysis:
        st.markdown(
            '<div class="insight">ℹ️ Ingen analys gjord ännu. Kör en analys i '
            '<b>Sjukskrivningar</b> eller <b>Skyddsronder</b> och återvänd hit.</div>',
            unsafe_allow_html=True,
        )
    else:
        col_ctx, col_btn = st.columns([4, 1])
        with col_ctx:
            st.markdown(
                f'<div class="insight">📎 Aktiv kontext: <b>{st.session_state.last_data_type}</b>-analys '
                f'· {len(st.session_state.chat_history)} meddelanden i historik</div>',
                unsafe_allow_html=True,
            )
        with col_btn:
            if st.button("🗑️ Rensa chatt", width='stretch'):
                st.session_state.chat_history = []
                st.rerun()

        with st.expander("Visa senaste analysen"):
            st.markdown(st.session_state.last_analysis)

        for entry in st.session_state.chat_history:
            with st.chat_message("user"):
                st.write(entry["q"])
            with st.chat_message("assistant", avatar="🛡️"):
                st.markdown(entry["a"])

        user_q = st.chat_input("Fråga om analysen, t.ex. 'Vilken avdelning ska prioriteras?'")
        if user_q:
            with st.chat_message("user"):
                st.write(user_q)
            with st.chat_message("assistant", avatar="🛡️"):
                with st.spinner("Analyserar data med AI – kan ta 20–30 sekunder..."):
                    answer = ask_ai(
                        chat_prompt(
                            st.session_state.chat_history,
                            st.session_state.last_analysis,
                            user_q,
                        ),
                        task_type="chat",
                    )
                    if st.session_state.get("last_route_reason"):
                        st.markdown(
                            f'<div style="display:inline-flex;align-items:center;gap:6px;'
                            f'background:#f0f9ff;border:1px solid #bae6fd;border-radius:8px;'
                            f'padding:4px 12px;font-size:0.76rem;color:#0369a1;margin-bottom:8px">'
                            f'🧠 <b>Routad till:</b>&nbsp;{st.session_state.last_route_reason}</div>',
                            unsafe_allow_html=True,
                        )
                    st.markdown(answer)
            chat_history.append({"role": "user", "content": user_q})
            chat_history.append({"role": "assistant", "content": answer})
