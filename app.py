import html
import importlib.metadata
import re
import time
from collections import Counter
from datetime import datetime

import pandas as pd
import requests
import streamlit as st
import yfinance as yf
from bs4 import BeautifulSoup
from finvizfinance import screener
from finvizfinance.quote import finvizfinance
from finvizfinance.screener.overview import Overview

# Seitenkonfiguration
st.set_page_config(
    page_title="AI Stock Screener 2026",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto",
)


class _TransientFetchError(Exception):
    """Wird bei temporären Yahoo/Netzwerk-Fehlern geworfen, damit Streamlit Fehler nicht cached."""


def inject_mobile_css():
    css = """
    <style>
    /* Kompaktere Raender am Smartphone */
    @media (max-width: 768px) {
        .block-container {
            padding-top: 1.1rem !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-bottom: 2rem !important;
        }
        h1 { font-size: 1.45rem !important; line-height: 1.25 !important; }
        h3 { font-size: 1.15rem !important; }
    }

    /* Disclaimer Banner */
    .disclaimer-box {
        background: rgba(255, 77, 77, 0.10);
        border: 1px solid rgba(255, 77, 77, 0.35);
        border-left: 5px solid #ff4d4d;
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 14px;
    }
    .disclaimer-text {
        color: #d93025;
        font-style: italic;
        font-weight: 700;
        font-size: 0.85rem;
        line-height: 1.35;
        margin: 0;
    }

    /* Filter-Pills Header */
    .filter-summary {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 14px;
    }
    .filter-pill {
        background: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 999px;
        padding: 3px 10px;
        font-size: 0.75rem;
        opacity: 0.9;
    }

    /* Responsive 4er -> 2x2 KPI Grid */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin: 12px 0 16px 0;
    }
    @media (max-width: 768px) {
        .kpi-grid {
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
        }
    }
    .kpi-box {
        background: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 14px;
        padding: 10px 12px;
    }
    .kpi-label {
        font-size: 0.72rem;
        opacity: 0.7;
        margin-bottom: 2px;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .kpi-value {
        font-size: 1.25rem;
        font-weight: 800;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.72rem;
        opacity: 0.65;
        margin-top: 2px;
    }

    /* Smartphone Stock Card */
    .stock-card {
        background: var(--secondary-background-color);
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 16px;
        padding: 14px 15px;
        margin-bottom: 12px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.05);
    }
    .stock-card.bullish {
        border-left: 5px solid #16a34a;
    }
    .stock-card.neutral {
        border-left: 5px solid #64748b;
    }
    .card-top {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 8px;
        margin-bottom: 10px;
    }
    .card-ticker-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
    }
    .card-ticker {
        font-size: 1.2rem;
        font-weight: 800;
        letter-spacing: 0.02em;
    }
    .card-sector {
        font-size: 0.72rem;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(59, 130, 246, 0.14);
        color: #3b82f6;
        font-weight: 600;
    }
    .card-company {
        font-size: 0.85rem;
        opacity: 0.82;
        margin-top: 2px;
    }
    .status-badge {
        font-size: 0.72rem;
        font-weight: 700;
        padding: 4px 9px;
        border-radius: 999px;
        white-space: nowrap;
    }
    .status-bull {
        background: rgba(22, 163, 74, 0.15);
        color: #16a34a;
        border: 1px solid rgba(22, 163, 74, 0.35);
    }
    .status-neut {
        background: rgba(100, 116, 139, 0.16);
        color: #94a3b8;
        border: 1px solid rgba(100, 116, 139, 0.35);
    }

    /* 6er -> 3x2 Metrik-Grid auf der Karte */
    .card-metrics {
        display: grid;
        grid-template-columns: repeat(6, 1fr);
        gap: 8px;
        margin-bottom: 10px;
    }
    @media (max-width: 768px) {
        .card-metrics {
            grid-template-columns: repeat(3, 1fr);
            gap: 6px;
        }
    }
    .metric-cell {
        background: var(--background-color);
        border: 1px solid rgba(128, 128, 128, 0.15);
        border-radius: 10px;
        padding: 6px 8px;
    }
    .metric-lbl {
        font-size: 0.67rem;
        opacity: 0.65;
        text-transform: uppercase;
    }
    .metric-val {
        font-size: 0.92rem;
        font-weight: 700;
        margin-top: 1px;
    }

    /* Wachstums-Leiste */
    .growth-row {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 8px;
        margin-bottom: 10px;
    }
    @media (max-width: 480px) {
        .growth-row {
            grid-template-columns: 1fr;
            gap: 6px;
        }
    }
    .growth-pill {
        background: var(--background-color);
        border: 1px solid rgba(128, 128, 128, 0.15);
        border-radius: 10px;
        padding: 6px 10px;
        font-size: 0.78rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    /* Footer Tags & Quick Links */
    .card-footer {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        padding-top: 8px;
        border-top: 1px solid rgba(128, 128, 128, 0.16);
        font-size: 0.74rem;
    }
    .badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 5px;
    }
    .mini-badge {
        padding: 2px 7px;
        border-radius: 6px;
        background: rgba(128, 128, 128, 0.12);
        font-weight: 600;
    }
    .mini-badge.good {
        background: rgba(22, 163, 74, 0.14);
        color: #16a34a;
    }
    .ext-links {
        display: flex;
        gap: 6px;
    }
    .ext-link {
        text-decoration: none !important;
        padding: 3px 8px;
        border-radius: 6px;
        background: rgba(59, 130, 246, 0.12);
        color: #3b82f6 !important;
        font-weight: 600;
        font-size: 0.72rem;
    }
    </style>
    """
    st.markdown("\n".join(line.strip() for line in css.splitlines()), unsafe_allow_html=True)


inject_mobile_css()

# 🔴 Roter, kursiver Disclaimer ganz oben
st.markdown(
    '<div class="disclaimer-box"><p class="disclaimer-text">'
    "⚠️ Achtung, ist nur eine Testumgebung von Mag. Ralph Gollner, der erstmals einen KI-Agent aufgesetzt hat. "
    "Alle Angaben ohne Gewähr und keine Aktienempfehlung(en)!"
    "</p></div>",
    unsafe_allow_html=True,
)

st.title("🤖 Live AI-Agent Screener")
st.markdown(
    '<div class="filter-summary">'
    '<span class="filter-pill">MCap &gt; $4B</span>'
    '<span class="filter-pill">6M Perf &gt; 0%</span>'
    '<span class="filter-pill">3J CAGR &gt; 5%</span>'
    '<span class="filter-pill">ROIC &gt; 15%</span>'
    '<span class="filter-pill">OCF &gt; 0</span>'
    '<span class="filter-pill">EV/OCF &lt; 35</span>'
    '<span class="filter-pill">Kurs &gt; SMA200</span>'
    '<span class="filter-pill">Piotroski ≥ 7</span>'
    "</div>",
    unsafe_allow_html=True,
)

try:
    fv_version = importlib.metadata.version("finvizfinance")
except Exception:
    fv_version = "unbekannt"

# ⚙️ Sidebar Steuerung
st.sidebar.header("⚙️ Live-Filter Einstellungen")
max_fwd_pe = st.sidebar.slider("📉 Max. Forward PE", min_value=15, max_value=60, value=40, step=1)
min_piotroski = st.sidebar.selectbox("🏛️ Min. Piotroski F-Score", options=[7, 8, 9], index=0)
scan_limit = st.sidebar.slider("🔎 Max. Finviz-Vorkandidaten prüfen", min_value=20, max_value=200, value=80, step=10)

st.sidebar.markdown("---")
st.sidebar.subheader("Zusatz- & Diagnose-Optionen")
moat_filter = st.sidebar.checkbox("🏰 Nur Wide-Moat ETF (MOAT = JA)", value=False)
glassdoor_filter = st.sidebar.checkbox("🏢 Nur Glassdoor Best Places 2026 (JA)", value=False)
allow_2y_fallback = st.sidebar.checkbox(
    "⏳ 2J-CAGR Fallback (falls Yahoo <4 Bilanzjahre liefert)",
    value=False,
)
relax_finviz_prefilter = st.sidebar.checkbox(
    "🌐 Finviz-Vorfilter lockern (ohne 5J- & 26W-Vorauswahl)",
    value=False,
)
validate_gf = st.sidebar.checkbox("🔍 GuruFocus F-Score Live-Check (langsam)", value=False)

if st.sidebar.button("🔄 Cache leeren & Live neu scannen", type="primary"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.caption(f"Streamlit: `{st.__version__}` | finvizfinance: `{fv_version}`")


# --- OFFIZIELLE GLASSDOOR 2026 REFERENZDATEN (U.S. Best Places to Work 2026) ---
GLASSDOOR_2026_TICKERS = {
    "NVDA", "NOW", "EPAM", "GOOGL", "GOOG", "MSI", "BSX", "GE", "PGR", "ISRG",
    "MRK", "CRM", "LLY", "DAL", "SAIC", "URI", "LMT", "ALK", "TT", "GWW",
    "RHHBY", "SYK", "SAP", "GRMN", "BAH", "COMP", "MA", "KBR", "ADBE", "ABBV",
    "SBGSY", "MOG-A", "MOG-B", "CSCO", "J", "SPGI", "SIEGY", "NGG", "BCS",
    "EBAY", "BROS", "AAPL", "BBWI", "COST", "VRSK", "SHEL", "CBRE", "CALX",
    "PG", "TRV", "MS", "JPM", "BAC", "CMI", "MU", "LULU"
}

GLASSDOOR_2026_NAMES = {
    "nvidia", "servicenow", "epam systems", "google", "alphabet", "motorola solutions",
    "boston scientific", "ge aerospace", "progressive", "intuitive", "intuitive surgical",
    "merck", "salesforce", "eli lilly", "delta air lines", "saic", "united rentals",
    "lockheed martin", "alaska airlines", "trane technologies", "grainger", "w w grainger",
    "roche", "stryker", "sap", "garmin", "booz allen hamilton", "compass", "mastercard",
    "kbr", "adobe", "abbvie", "schneider electric", "moog", "cisco", "cisco systems",
    "jacobs", "s p global", "siemens", "national grid", "barclays", "ebay", "dutch bros",
    "apple", "bath body works", "costco wholesale", "verisk", "verisk analytics",
    "shell", "cbre", "calix", "procter gamble", "travelers", "morgan stanley",
    "jpmorganchase", "jpmorgan chase", "bank of america", "cummins",
    "micron technology", "lululemon"
}


# --- HILFSFUNKTIONEN ---

def normalize_company_name(name: str) -> str:
    if not name:
        return ""
    s = name.lower()
    s = re.sub(r"[^\w\s]", " ", s)
    stop_words = {
        "inc", "incorporated", "corp", "corporation", "co", "company",
        "llc", "ltd", "limited", "plc", "ag", "se", "sa", "nv", "group",
        "holdings", "holding", "the", "and"
    }
    tokens = [t for t in s.split() if t not in stop_words]
    return " ".join(tokens).strip()


def matches_name_set(norm_comp: str, name_set: set) -> bool:
    if not norm_comp or not name_set:
        return False
    if norm_comp in name_set:
        return True
    for entry in name_set:
        if len(entry) >= 5 and (norm_comp.startswith(entry + " ") or entry.startswith(norm_comp + " ")):
            return True
    return False


def parse_mcap_to_billions(val) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    if isinstance(val, (int, float)):
        if val > 1e7:
            return float(val) / 1e9
        if val > 100:
            return float(val) / 1e3
        return float(val)
    s = str(val).strip().upper().replace(",", "")
    try:
        if s.endswith("T"):
            return float(s.replace("T", "")) * 1000.0
        if s.endswith("B"):
            return float(s.replace("B", ""))
        if s.endswith("M"):
            return float(s.replace("M", "")) / 1000.0
        num = float(s)
        return num / 1e9 if num > 1e7 else num
    except Exception:
        return 0.0


@st.cache_data(ttl=86400)
def fetch_glassdoor_universe():
    url = "https://www.glassdoor.com/Award/Best-Places-to-Work-LST_KQ0,19.htm"
    try:
        resp = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6,
        )
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            live_names = set()
            for tag in soup.find_all(["h2", "h3", "a", "span"]):
                txt = tag.get_text(" ", strip=True)
                if 3 <= len(txt) <= 60:
                    norm = normalize_company_name(txt)
                    if norm:
                        live_names.add(norm)
            if len(live_names) >= 20:
                return live_names.union(GLASSDOOR_2026_NAMES), f"Live + 2026-Referenz ({len(live_names)} live)"
        return GLASSDOOR_2026_NAMES, f"Verifizierte 2026-Jahresliste aktiv (Live HTTP {resp.status_code})"
    except Exception:
        return GLASSDOOR_2026_NAMES, "Verifizierte 2026-Jahresliste aktiv (Live-Timeout)"


@st.cache_data(ttl=86400)
def fetch_gurufocus_piotroski(ticker: str):
    try:
        url = f"https://www.gurufocus.com/stock/{ticker}/summary"
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
        if resp.status_code != 200:
            return None
        soup = BeautifulSoup(resp.text, "lxml")
        text = soup.get_text(" ", strip=True)
        match = re.search(r"Piotroski\s*F-Score\s*[:\-]?\s*(\d)\s*/\s*9", text, re.IGNORECASE)
        if match:
            return f"{match.group(1)}/9"
        return None
    except Exception:
        return None


@st.cache_data(ttl=86400)
def get_fx_rate(from_curr: str, to_curr: str) -> float:
    if not from_curr or not to_curr or from_curr == to_curr:
        return 1.0
    try:
        if from_curr == "GBp" and to_curr == "GBP":
            return 0.01
        pair = f"{from_curr}{to_curr}=X"
        hist = yf.Ticker(pair).history(period="5d")
        if not hist.empty:
            closes = hist["Close"].dropna()
            if not closes.empty:
                rate = float(closes.iloc[-1])
                if rate > 0:
                    return rate
    except Exception:
        pass
    return 1.0


def _resolve_mcap_order(fscreen) -> str:
    if hasattr(fscreen, "get_orders"):
        try:
            orders = fscreen.get_orders()
            for candidate in ("Market Cap.", "Market Cap"):
                if candidate in orders:
                    return candidate
        except Exception:
            pass
    return "Market Cap."


@st.cache_data(ttl=1800)
def fetch_finviz_prefiltered(limit: int, relaxed: bool = False):
    if relaxed:
        finviz_url = (
            "https://finviz.com/screener.ashx?v=111"
            "&f=cap_midover,fa_roi_o15,ta_sma200_pa,ind_stocksonly"
        )
    else:
        finviz_url = (
            "https://finviz.com/screener.ashx?v=111"
            "&f=cap_midover,fa_roi_o15,fa_sales5years_pos,fa_eps5years_pos,ta_sma200_pa,ta_perf_26wup,ind_stocksonly"
        )

    fscreen = None
    mode_note = "Finviz URL-Screener"

    if hasattr(screener, "from_url"):
        try:
            fscreen = screener.from_url(finviz_url)
        except Exception:
            fscreen = None

    if fscreen is None:
        mode_note = "Finviz Overview-Fallback"
        try:
            fscreen = Overview()
            filters_dict = {
                "Market Cap.": "+Mid (over $2bln)",
                "Return on Investment": "Over +15%",
                "200-Day Simple Moving Average": "Price above SMA200",
            }
            if not relaxed:
                filters_dict["Performance"] = "Half Year Up"
            fscreen.set_filter(filters_dict=filters_dict)
        except Exception as e:
            return pd.DataFrame(), mode_note, str(e)

    try:
        order_col = _resolve_mcap_order(fscreen)
        try:
            df = fscreen.screener_view(order=order_col, ascend=False, limit=limit, verbose=0)
        except Exception:
            df = fscreen.screener_view(limit=limit, verbose=0)

        if df is None or df.empty:
            return pd.DataFrame(), mode_note, None
        return df, mode_note, None
    except Exception as e:
        return pd.DataFrame(), mode_note, str(e)


@st.cache_data(ttl=3600)
def fetch_finviz_quote_meta(ticker: str) -> dict:
    meta = {"fwd_pe": None, "mcap_b": 0.0, "moat_etf": "NEIN"}
    try:
        fq = finvizfinance(ticker)
        fund = fq.ticker_fundament() or {}
        fpe_str = str(fund.get("Forward P/E", "-")).strip()
        if fpe_str and fpe_str != "-":
            meta["fwd_pe"] = float(fpe_str)
        meta["mcap_b"] = parse_mcap_to_billions(fund.get("Market Cap", "0"))
        etf_holders = fq.ticker_etf_holders()
        if isinstance(etf_holders, (list, tuple)):
            meta["moat_etf"] = "JA" if "MOAT" in [str(x).upper() for x in etf_holders] else "NEIN"
        time.sleep(0.15)
    except Exception:
        pass
    return meta


@st.cache_data(ttl=3600)
def fetch_yahoo_bundle(ticker: str) -> dict:
    last_err = None
    for attempt in range(2):
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="3y")

            info = {}
            try:
                info = stock.info or {}
            except Exception:
                info = {}

            fast_meta = {}
            try:
                fi = stock.fast_info
                fast_meta = {
                    "market_cap": fi.get("market_cap"),
                    "currency": fi.get("currency"),
                }
            except Exception:
                fast_meta = {}

            fin = stock.financials
            bs = stock.balance_sheet
            cf = stock.cashflow

            if (hist is None or hist.empty) and not info and (fin is None or fin.empty):
                raise _TransientFetchError(f"Leere Yahoo-Antwort fuer {ticker}")

            time.sleep(0.15)
            return {
                "info": info,
                "fast_meta": fast_meta,
                "hist": hist if hist is not None else pd.DataFrame(),
                "fin": fin if fin is not None else pd.DataFrame(),
                "bs": bs if bs is not None else pd.DataFrame(),
                "cf": cf if cf is not None else pd.DataFrame(),
            }
        except _TransientFetchError as e:
            last_err = e
            time.sleep(0.8 * (attempt + 1))
        except Exception as e:
            last_err = e
            err_txt = str(e).lower()
            if "rate" in err_txt or "429" in err_txt or "crumb" in err_txt or "401" in err_txt:
                time.sleep(1.0 * (attempt + 1))
            else:
                time.sleep(0.4)

    raise _TransientFetchError(str(last_err or "Yahoo Abruffehler"))


def clean_statement_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    df_clean = df.dropna(axis=1, how="all").sort_index(axis=1, ascending=False)
    while not df_clean.empty and int(df_clean.iloc[:, 0].notna().sum()) < 4:
        df_clean = df_clean.iloc[:, 1:]
    return df_clean


def get_row_val(df: pd.DataFrame, keys: list, col_idx: int):
    if df is None or df.empty or col_idx >= len(df.columns):
        return None
    col_name = df.columns[col_idx]
    for k in keys:
        if k in df.index:
            val = df.at[k, col_name]
            if isinstance(val, pd.Series):
                non_na = val.dropna()
                val = non_na.iloc[0] if not non_na.empty else None
            if pd.notna(val):
                return float(val)
    return None


def compute_ev_fallback(mcap_usd: float, bs: pd.DataFrame, fx_rate: float = 1.0):
    if not mcap_usd or mcap_usd <= 0 or bs is None or bs.empty:
        return None

    total_debt = get_row_val(bs, ["Total Debt"], 0)
    if total_debt is None:
        ltd = get_row_val(bs, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"], 0) or 0.0
        cur_d = get_row_val(bs, ["Current Debt", "Current Debt And Capital Lease Obligation"], 0) or 0.0
        total_debt = ltd + cur_d

    cash = (
        get_row_val(
            bs,
            [
                "Cash Cash Equivalents And Short Term Investments",
                "Cash And Cash Equivalents",
                "Cash And Short Term Investments",
            ],
            0,
        )
        or 0.0
    )

    ev = mcap_usd + (total_debt - cash) * fx_rate
    return ev if ev > 0 else None


def calculate_piotroski_9(fin: pd.DataFrame, bs: pd.DataFrame, cf: pd.DataFrame):
    if fin.empty or bs.empty or cf.empty:
        return None
    if len(fin.columns) < 2 or len(bs.columns) < 2 or len(cf.columns) < 2:
        return None

    score = 0
    ni_0 = get_row_val(fin, ["Net Income", "Net Income Common Stockholders"], 0)
    ni_1 = get_row_val(fin, ["Net Income", "Net Income Common Stockholders"], 1)
    ta_0 = get_row_val(bs, ["Total Assets"], 0)
    ta_1 = get_row_val(bs, ["Total Assets"], 1)
    cfo_0 = get_row_val(
        cf,
        [
            "Operating Cash Flow",
            "Cash Flow From Continuing Operating Activities",
            "Total Cash From Operating Activities",
            "Net Cash Provided By Operating Activities",
        ],
        0,
    )

    if None in (ni_0, ta_0, ta_1, cfo_0) or ta_0 <= 0 or ta_1 <= 0:
        return None

    if ni_0 > 0:
        score += 1
    if ni_1 is not None and (ni_0 / ta_0) > (ni_1 / ta_1):
        score += 1
    if cfo_0 > 0:
        score += 1
    if cfo_0 > ni_0:
        score += 1

    ltd_0 = get_row_val(bs, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"], 0) or 0.0
    ltd_1 = get_row_val(bs, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"], 1) or 0.0
    if (ltd_0 / ta_0) <= (ltd_1 / ta_1):
        score += 1

    ca_0 = get_row_val(bs, ["Current Assets"], 0)
    cl_0 = get_row_val(bs, ["Current Liabilities"], 0)
    ca_1 = get_row_val(bs, ["Current Assets"], 1)
    cl_1 = get_row_val(bs, ["Current Liabilities"], 1)
    if None not in (ca_0, cl_0, ca_1, cl_1) and cl_0 > 0 and cl_1 > 0:
        if (ca_0 / cl_0) > (ca_1 / cl_1):
            score += 1

    sh_0 = get_row_val(bs, ["Ordinary Shares Number", "Share Issued"], 0)
    sh_1 = get_row_val(bs, ["Ordinary Shares Number", "Share Issued"], 1)
    if sh_0 is not None and sh_1 is not None and sh_0 <= sh_1:
        score += 1

    gp_0 = get_row_val(fin, ["Gross Profit"], 0)
    gp_1 = get_row_val(fin, ["Gross Profit"], 1)
    rev_0 = get_row_val(fin, ["Total Revenue"], 0)
    rev_1 = get_row_val(fin, ["Total Revenue"], 1)
    if None not in (gp_0, gp_1, rev_0, rev_1) and rev_0 > 0 and rev_1 > 0:
        if (gp_0 / rev_0) > (gp_1 / rev_1):
            score += 1
    if None not in (rev_0, rev_1) and (rev_0 / ta_0) > (rev_1 / ta_1):
        score += 1

    return score


def calculate_roic(fin: pd.DataFrame, bs: pd.DataFrame):
    ebit = get_row_val(fin, ["EBIT", "Operating Income"], 0)
    if ebit is None:
        return None

    tax_prov = get_row_val(fin, ["Tax Provision"], 0)
    pretax = get_row_val(fin, ["Pretax Income"], 0)
    if tax_prov is not None and pretax is not None and pretax > 0:
        tax_rate = max(0.0, min(0.35, tax_prov / pretax))
    else:
        tax_rate = 0.21

    nopat = ebit * (1.0 - tax_rate)

    inv_cap = get_row_val(bs, ["Invested Capital"], 0)
    if inv_cap is None or inv_cap <= 0:
        debt = get_row_val(bs, ["Total Debt"], 0) or 0.0
        equity = get_row_val(bs, ["Stockholders Equity", "Common Stock Equity"], 0)
        cash = get_row_val(bs, ["Cash And Cash Equivalents"], 0) or 0.0
        if equity is None:
            return None
        inv_cap = debt + equity - cash

    if inv_cap <= 0:
        return None
    return (nopat / inv_cap) * 100.0


def calculate_cagr_and_trend(df_stmt: pd.DataFrame, row_keys: list, allow_2y: bool = False):
    vals = []
    for idx in range(len(df_stmt.columns)):
        v = get_row_val(df_stmt, row_keys, idx)
        if v is not None:
            vals.append(v)

    if len(vals) >= 4:
        v_now, v_1, v_2, v_3y = vals[0], vals[1], vals[2], vals[3]
        if v_3y <= 0 or v_now <= 0:
            return None, None
        cagr = ((v_now / v_3y) ** (1.0 / 3.0) - 1.0) * 100.0
        monotonic = v_now > v_1 > v_2 > v_3y
        trend_label = f"📈 +{cagr:.1f}% p.a." if monotonic else f"🔄 +{cagr:.1f}% (Zyklisch)"
        return cagr, trend_label

    if allow_2y and len(vals) == 3:
        v_now, v_1, v_2y = vals[0], vals[1], vals[2]
        if v_2y <= 0 or v_now <= 0:
            return None, None
        cagr = ((v_now / v_2y) ** (1.0 / 2.0) - 1.0) * 100.0
        monotonic = v_now > v_1 > v_2y
        prefix = "📈" if monotonic else "🔄"
        return cagr, f"{prefix} +{cagr:.1f}% (2J)"

    return None, None


def evaluate_candidate(
    ticker: str,
    finviz_mcap_b: float,
    finviz_company: str,
    finviz_sector: str,
    allow_2y: bool,
):
    try:
        bundle = fetch_yahoo_bundle(ticker)
    except _TransientFetchError:
        return None, "Yahoo Rate-Limit / Abruffehler", []
    except Exception:
        return None, "Yahoo Abruffehler", []

    info = bundle["info"]
    fast_meta = bundle["fast_meta"]
    hist = bundle["hist"]
    fin = clean_statement_df(bundle["fin"])
    bs = clean_statement_df(bundle["bs"])
    cf = clean_statement_df(bundle["cf"])
    tags = []

    mcap_raw = info.get("marketCap") or fast_meta.get("market_cap") or (finviz_mcap_b * 1e9 if finviz_mcap_b > 0 else 0)
    mcap_yf_b = float(mcap_raw) / 1e9 if mcap_raw else 0.0
    if mcap_yf_b < 4.0:
        return None, "Market Cap < $4B", tags

    if hist is None or hist.empty or len(hist) < 220:
        return None, "Kurshistorie < 220 Handelstage", tags

    closes = hist["Close"].dropna()
    if len(closes) < 220:
        return None, "Kurshistorie < 220 Handelstage", tags

    curr_price = float(closes.iloc[-1])
    sma_50 = closes.rolling(window=50).mean()
    sma_200 = closes.rolling(window=200).mean()

    curr_sma50 = float(sma_50.iloc[-1])
    curr_sma200 = float(sma_200.iloc[-1])

    if pd.isna(curr_sma200) or curr_price <= curr_sma200:
        return None, "Kurs <= SMA-200", tags

    p_6m = float(closes.tail(126).iloc[0])
    perf_6m = ((curr_price - p_6m) / p_6m) * 100.0
    if perf_6m <= 0:
        return None, "6M-Performance <= 0%", tags

    if len(closes) >= 504:
        p_2y = float(closes.tail(504).iloc[0])
        perf_2y_str = f"{'+' if curr_price > p_2y else ''}{((curr_price - p_2y) / p_2y) * 100.0:.1f}%"
    else:
        perf_2y_str = "N/A (<2J)"

    delta = closes.diff()
    gain = delta.clip(lower=0).rolling(window=14).mean()
    loss = -delta.clip(upper=0).rolling(window=14).mean()
    rs = gain / loss.replace(0, 1e-9)
    rsi = float((100.0 - (100.0 / (1.0 + rs))).iloc[-1])

    diff_daily = (sma_50 - sma_200).tail(40)
    gc_40d = bool(((diff_daily.shift(1) <= 0) & (diff_daily > 0)).any())

    weekly_closes = closes.resample("W-FRI").last().dropna()
    weekly_cross = False
    weekly_bullish = False
    if len(weekly_closes) >= 35:
        w_sma15 = weekly_closes.rolling(window=15).mean()
        w_sma30 = weekly_closes.rolling(window=30).mean()
        weekly_bullish = bool(w_sma15.iloc[-1] > w_sma30.iloc[-1])
        w_diff = w_sma15 - w_sma30
        weekly_cross = bool(((w_diff.shift(1) <= 0) & (w_diff > 0)).tail(10).any())

    is_bullish_chart = (curr_price > curr_sma50 > curr_sma200) and (50.0 <= rsi <= 72.0)

    if fin.empty or bs.empty or cf.empty:
        return None, "Fehlende Bilanzdaten (Yahoo)", tags

    ocf = get_row_val(
        cf,
        [
            "Operating Cash Flow",
            "Cash Flow From Continuing Operating Activities",
            "Total Cash From Operating Activities",
            "Net Cash Provided By Operating Activities",
        ],
        0,
    )
    if ocf is None:
        ocf = info.get("operatingCashflow")

    if ocf is None:
        return None, "OCF fehlt in Bilanz", tags
    if ocf <= 0:
        return None, "OCF <= 0", tags

    fin_curr = info.get("financialCurrency")
    trade_curr = info.get("currency") or fast_meta.get("currency") or "USD"
    fx_rate = get_fx_rate(fin_curr, trade_curr) if (fin_curr and trade_curr and fin_curr != trade_curr) else 1.0

    ev = info.get("enterpriseValue")
    if not ev or ev <= 0:
        ev = compute_ev_fallback(float(mcap_raw), bs, fx_rate=fx_rate)
        if ev:
            tags.append("EV per Bilanz-Fallback")

    if not ev or ev <= 0:
        return None, "EV fehlt / <= 0", tags

    ocf_converted = ocf * fx_rate
    ev_ocf = ev / ocf_converted
    if ev_ocf >= 35.0:
        return None, "EV/OCF >= 35", tags

    rev_cagr, rev_label = calculate_cagr_and_trend(fin, ["Total Revenue"], allow_2y=allow_2y)
    ni_cagr, ni_label = calculate_cagr_and_trend(fin, ["Net Income", "Net Income Common Stockholders"], allow_2y=allow_2y)
    if rev_cagr is None or ni_cagr is None:
        return None, "Unvollstaendige/negative 3J-Historie", tags
    if rev_cagr <= 5.0 or ni_cagr <= 5.0:
        return None, "Umsatz/Gewinn-CAGR <= 5%", tags

    roic = calculate_roic(fin, bs)
    if roic is None or roic <= 15.0:
        return None, "ROIC <= 15%", tags

    p_score = calculate_piotroski_9(fin, bs, cf)
    if p_score is None:
        return None, "Piotroski nicht berechenbar", tags

    fv_meta = fetch_finviz_quote_meta(ticker)
    fwd_pe_yf = info.get("forwardPE")
    final_fwd_pe = fv_meta["fwd_pe"] if fv_meta["fwd_pe"] is not None else fwd_pe_yf
    if final_fwd_pe is None or final_fwd_pe <= 0:
        return None, "Forward PE nicht verfuegbar", tags

    fv_mcap_b = fv_meta["mcap_b"]
    mcap_cross = "✅ yf" if info.get("marketCap") else "✅ Finviz"
    if fv_mcap_b > 0 and mcap_yf_b > 0:
        diff_pct = abs(mcap_yf_b - fv_mcap_b) / mcap_yf_b * 100.0
        mcap_cross = "✅ Finviz & yf" if diff_pct < 10.0 else f"⚠️ Diff {diff_pct:.0f}%"

    signals = []
    if gc_40d:
        signals.append("🌟 Golden Cross (<40d)")
    if weekly_cross:
        signals.append("🌟 Weekly SMA 15/30 Cross")
    elif weekly_bullish:
        signals.append("W-SMA 15>30")

    signal_summary = " | ".join(signals) if signals else f"RSI {rsi:.0f}"
    status_text = ("🟢 BULLISCH: " if is_bullish_chart else "⚪ ÜBER SMA200: ") + signal_summary

    company_name = finviz_company or info.get("shortName", ticker)
    return {
        "Ticker": ticker,
        "Unternehmen": company_name,
        "Sektor": finviz_sector or info.get("sector", "N/A"),
        "Market Cap ($B)": round(float(mcap_yf_b), 1),
        "MCap Check": mcap_cross,
        "Forward PE": round(float(final_fwd_pe), 1),
        "EV/OCF": round(float(ev_ocf), 1),
        "ROIC (%)": round(float(roic), 1),
        "Umsatz (3J)": rev_label,
        "Earnings (3J)": ni_label,
        "6M Perf. (%)": f"+{perf_6m:.1f}%",
        "2Y Perf. (%)": perf_2y_str,
        "Piotroski": f"{p_score}/9",
        "Wide-Moat ETF": fv_meta["moat_etf"],
        "Status": status_text,
        "_piotroski_num": int(p_score),
        "_perf_6m_num": float(perf_6m),
        "_is_bullish": bool(is_bullish_chart),
        "_signal_short": signal_summary,
    }, None, tags


def render_mobile_cards(df_cards: pd.DataFrame):
    """Rendert schicke Smartphone-Karten inkl. Direkt-Links zu Finviz, Yahoo & TradingView."""
    cards_html = []
    for _, row in df_cards.iterrows():
        ticker = html.escape(str(row["Ticker"]))
        comp = html.escape(str(row["Unternehmen"]))
        sector = html.escape(str(row["Sektor"]))
        mcap = f"${row['Market Cap ($B)']:.1f}B"
        fpe = f"{row['Forward PE']:.1f}"
        ev_ocf = f"{row['EV/OCF']:.1f}"
        roic = f"{row['ROIC (%)']:.1f}%"
        piot = html.escape(str(row["Piotroski"]))
        perf_6m = html.escape(str(row["6M Perf. (%)"]))
        perf_2y = html.escape(str(row["2Y Perf. (%)"]))
        rev_3j = html.escape(str(row["Umsatz (3J)"]))
        ni_3j = html.escape(str(row["Earnings (3J)"]))
        sig = html.escape(str(row.get("_signal_short", "")))
        is_bull = bool(row.get("_is_bullish", False))

        card_cls = "bullish" if is_bull else "neutral"
        badge_cls = "status-bull" if is_bull else "status-neut"
        badge_txt = f"🟢 {sig}" if is_bull else f"⚪ {sig}"

        moat_val = str(row.get("Wide-Moat ETF", "NEIN"))
        gd_val = str(row.get("Glassdoor 100", "NEIN"))
        moat_cls = "mini-badge good" if moat_val == "JA" else "mini-badge"
        gd_cls = "mini-badge good" if gd_val == "JA" else "mini-badge"
        mcap_chk = html.escape(str(row.get("MCap Check", "")))

        gf_html = ""
        if "Piotroski (GuruFocus)" in row and pd.notna(row["Piotroski (GuruFocus)"]):
            gf_html = f'<span class="mini-badge">GF: {html.escape(str(row["Piotroski (GuruFocus)"]))}</span>'

        card_html = (
            f'<div class="stock-card {card_cls}">'
            f'<div class="card-top">'
            f'<div>'
            f'<div class="card-ticker-row">'
            f'<span class="card-ticker">{ticker}</span>'
            f'<span class="card-sector">{sector}</span>'
            f'</div>'
            f'<div class="card-company">{comp}</div>'
            f'</div>'
            f'<span class="status-badge {badge_cls}">{badge_txt}</span>'
            f'</div>'
            f'<div class="card-metrics">'
            f'<div class="metric-cell"><div class="metric-lbl">Fwd PE</div><div class="metric-val">{fpe}</div></div>'
            f'<div class="metric-cell"><div class="metric-lbl">EV/OCF</div><div class="metric-val">{ev_ocf}</div></div>'
            f'<div class="metric-cell"><div class="metric-lbl">ROIC</div><div class="metric-val">{roic}</div></div>'
            f'<div class="metric-cell"><div class="metric-lbl">Piotroski</div><div class="metric-val">{piot}</div></div>'
            f'<div class="metric-cell"><div class="metric-lbl">MCap</div><div class="metric-val">{mcap}</div></div>'
            f'<div class="metric-cell"><div class="metric-lbl">6M / 2Y</div><div class="metric-val">{perf_6m}</div></div>'
            f'</div>'
            f'<div class="growth-row">'
            f'<div class="growth-pill"><span>Umsatz (3J)</span><strong>{rev_3j}</strong></div>'
            f'<div class="growth-pill"><span>Gewinn (3J)</span><strong>{ni_3j}</strong></div>'
            f'</div>'
            f'<div class="card-footer">'
            f'<div class="badge-row">'
            f'<span class="{moat_cls}">🏰 MOAT: {html.escape(moat_val)}</span>'
            f'<span class="{gd_cls}">🏢 GD26: {html.escape(gd_val)}</span>'
            f'<span class="mini-badge">2Y: {perf_2y}</span>'
            f'<span class="mini-badge">{mcap_chk}</span>'
            f'{gf_html}'
            f'</div>'
            f'<div class="ext-links">'
            f'<a class="ext-link" href="https://finviz.com/quote.ashx?t={ticker}" target="_blank">Finviz ↗</a>'
            f'<a class="ext-link" href="https://finance.yahoo.com/quote/{ticker}" target="_blank">Yahoo ↗</a>'
            f'<a class="ext-link" href="https://www.tradingview.com/symbols/{ticker}/" target="_blank">Chart ↗</a>'
            f'</div>'
            f'</div>'
            f'</div>'
        )
        cards_html.append(card_html)

    st.markdown("\n".join(cards_html), unsafe_allow_html=True)


def prepare_display_dataframe(df_in: pd.DataFrame) -> pd.DataFrame:
    drop_cols = [c for c in df_in.columns if c.startswith("_")]
    df_clean = df_in.drop(columns=drop_cols).copy().reset_index(drop=True)
    df_clean.index = pd.RangeIndex(start=1, stop=len(df_clean) + 1, name="Nr.")
    numeric_cols = ["Market Cap ($B)", "Forward PE", "EV/OCF", "ROIC (%)"]
    for col in df_clean.columns:
        if col in numeric_cols:
            df_clean[col] = pd.to_numeric(df_clean[col], errors="coerce")
        else:
            df_clean[col] = df_clean[col].fillna("-").astype(str)
    return df_clean


# --- HAUPTPROGRAMM ---

with st.spinner("1/3 Lade Glassdoor 2026 Vergleichsdaten..."):
    gd_names, gd_status = fetch_glassdoor_universe()

with st.spinner(f"2/3 Frage Finviz Live-Screener ab (max. {scan_limit} Top-Kandidaten nach Market Cap)..."):
    df_finviz, fv_mode, fv_error = fetch_finviz_prefiltered(scan_limit, relaxed=relax_finviz_prefilter)

if fv_error or df_finviz.empty:
    st.error(
        f"Finviz Live-Abfrage lieferte aktuell keine Daten ({fv_error or '0 Treffer / Rate-Limit'}). "
        f"(Modus: {fv_mode} | finvizfinance: {fv_version}). "
        "Es werden bewusst KEINE statischen Beispiel-Aktien als Ersatz angezeigt."
    )
    st.stop()

base_qualified = []
funnel = Counter()
info_notes = Counter()
progress = st.progress(0.0)
total = len(df_finviz)

for i, (_, fv_row) in enumerate(df_finviz.iterrows()):
    ticker = str(fv_row.get("Ticker", "")).strip().upper()
    fv_mcap_b = parse_mcap_to_billions(fv_row.get("Market Cap", 0))
    fv_comp = str(fv_row.get("Company", "")).strip()
    fv_sec = str(fv_row.get("Sector", "")).strip()

    if not ticker:
        funnel["Ungueltiger Ticker"] += 1
        progress.progress((i + 1) / total)
        continue

    if 0 < fv_mcap_b < 4.0:
        funnel["Market Cap < $4B (Vorfilter)"] += 1
        progress.progress((i + 1) / total)
        continue

    res, reject_reason, tags = evaluate_candidate(ticker, fv_mcap_b, fv_comp, fv_sec, allow_2y=allow_2y_fallback)
    for t in tags:
        info_notes[t] += 1

    if res is not None:
        norm_comp = normalize_company_name(res["Unternehmen"])
        is_gd = (ticker in GLASSDOOR_2026_TICKERS) or matches_name_set(norm_comp, gd_names)
        res["Glassdoor 100"] = "JA" if is_gd else "NEIN"
        base_qualified.append(res)
    else:
        funnel[reject_reason or "Unbekannt"] += 1

    progress.progress((i + 1) / total)

progress.empty()

# Slider-Filter sofort in-memory anwenden
filtered_results = []
for row in base_qualified:
    if row["Forward PE"] > max_fwd_pe:
        funnel[f"Forward PE > {max_fwd_pe}"] += 1
        continue
    if row["_piotroski_num"] < min_piotroski:
        funnel[f"Piotroski < {min_piotroski}"] += 1
        continue
    filtered_results.append(row)

df_final = pd.DataFrame(filtered_results)

if not df_final.empty:
    if moat_filter:
        df_final = df_final[df_final["Wide-Moat ETF"] == "JA"]
    if glassdoor_filter:
        df_final = df_final[df_final["Glassdoor 100"] == "JA"]

if validate_gf and not df_final.empty:
    with st.spinner(f"Prüfe GuruFocus Piotroski-Score für {len(df_final)} Finalisten..."):
        df_final["Piotroski (GuruFocus)"] = [
            fetch_gurufocus_piotroski(t) or "Nicht abrufbar" for t in df_final["Ticker"]
        ]

# Responsive 2x2 / 4er KPI-Leiste
kpi_html = (
    '<div class="kpi-grid">'
    f'<div class="kpi-box"><div class="kpi-label">Treffer (Live)</div><div class="kpi-value">{len(df_final)}</div><div class="kpi-sub">Qualifizierte Aktien</div></div>'
    f'<div class="kpi-box"><div class="kpi-label">Geprüft</div><div class="kpi-value">{total}</div><div class="kpi-sub">{html.escape(fv_mode)}</div></div>'
    f'<div class="kpi-box"><div class="kpi-label">Max. Fwd PE</div><div class="kpi-value">≤ {max_fwd_pe}</div><div class="kpi-sub">Menü links anpassbar</div></div>'
    f'<div class="kpi-box"><div class="kpi-label">Min. Piotroski</div><div class="kpi-value">≥ {min_piotroski}/9</div><div class="kpi-sub">Finanzqualität</div></div>'
    "</div>"
)
st.markdown(kpi_html, unsafe_allow_html=True)

# Transparente Screening-Diagnose
with st.expander("🔎 Screening-Diagnose (Warum sind Kandidaten ausgeschieden?)", expanded=(len(df_final) == 0)):
    if funnel:
        diag_df = pd.DataFrame([{"Grund": k, "Anzahl": v} for k, v in funnel.most_common()])
        st.dataframe(diag_df, hide_index=True, use_container_width=True)
    else:
        st.info("Alle geprüften Kandidaten haben die Basisfilter bestanden.")

    if info_notes.get("EV per Bilanz-Fallback", 0) > 0:
        st.caption(
            f"ℹ️ Bei {info_notes['EV per Bilanz-Fallback']} Titeln war Yahoo `info['enterpriseValue']` leer – "
            "der EV wurde automatisch sauber aus Market Cap + Schulden - Cash berechnet."
        )

    if funnel.get("Yahoo Rate-Limit / Abruffehler", 0) > 0:
        st.warning(
            "Yahoo Finance hat Anfragen temporär gedrosselt. Diese Fehler wurden bewusst NICHT gecacht – "
            "ein erneuter Durchlauf oder kleineres Scan-Limit hilft oft sofort."
        )

# Daumenfreundliche Steuerung fuer Smartphone & Desktop
ctrl_c1, ctrl_c2, ctrl_c3 = st.columns([1.2, 1.3, 1.5])
with ctrl_c1:
    view_mode = st.radio(
        "Ansicht",
        options=["📱 Karten (Mobil)", "📊 Tabelle (Desktop)"],
        horizontal=True,
        label_visibility="collapsed",
    )
with ctrl_c2:
    sort_by = st.selectbox(
        "Sortierung",
        options=[
            "Market Cap (Größte)",
            "ROIC % (Höchste)",
            "EV/OCF (Günstigste)",
            "Forward PE (Günstigste)",
            "Piotroski (Beste)",
            "6M Perf. (Stärkste)",
        ],
        label_visibility="collapsed",
    )
with ctrl_c3:
    search = st.text_input("🔍 Suche (Ticker, Firma, Sektor)", "", label_visibility="collapsed", placeholder="🔍 Ticker, Firma oder Sektor...")

if search and not df_final.empty:
    mask = (
        df_final["Ticker"].str.contains(search, case=False, na=False)
        | df_final["Unternehmen"].str.contains(search, case=False, na=False)
        | df_final["Sektor"].str.contains(search, case=False, na=False)
    )
    df_final = df_final[mask]

if not df_final.empty:
    sort_map = {
        "Market Cap (Größte)": ("Market Cap ($B)", False),
        "ROIC % (Höchste)": ("ROIC (%)", False),
        "EV/OCF (Günstigste)": ("EV/OCF", True),
        "Forward PE (Günstigste)": ("Forward PE", True),
        "Piotroski (Beste)": ("_piotroski_num", False),
        "6M Perf. (Stärkste)": ("_perf_6m_num", False),
    }
    s_col, s_asc = sort_map[sort_by]
    df_final = df_final.sort_values(by=s_col, ascending=s_asc).reset_index(drop=True)

    st.markdown(f"### 📊 Live-Auslese ({len(df_final)} Treffer)")

    if view_mode.startswith("📱"):
        render_mobile_cards(df_final)
    else:
        df_display = prepare_display_dataframe(df_final)
        table_key = f"stock_grid_{len(df_display)}_{len(df_display.columns)}_{'_'.join(df_display.columns)}"
        try:
            st.dataframe(df_display, width="stretch", key=table_key)
        except TypeError:
            st.dataframe(df_display, use_container_width=True, key=table_key)

    df_export = prepare_display_dataframe(df_final)
    csv_data = df_export.to_csv(index=True).encode("utf-8")
    st.download_button(
        label="⬇️ Ergebnis als CSV herunterladen",
        data=csv_data,
        file_name=f"ai_stock_screener_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
    )

    st.caption(f"✅ Live-Screening aktualisiert am {datetime.now().strftime('%d.%m.%Y um %H:%M Uhr')}.")
else:
    st.warning(
        "0 Aktien aus den geprüften Finviz-Kandidaten haben aktuell ALLE harten Kriterien gleichzeitig bestanden. "
        "Öffne oben die 'Screening-Diagnose', um den Engpass zu sehen."
    )

# Fußnote
st.markdown("---")
st.markdown(
    f"""
    <div style="font-size: 0.8rem; opacity: 0.78;">
        <p><b>* Hinweise zu den Prüfquellen:</b><br>
        - <b>Cashflow-Bewertung:</b> Operativer Cash Flow (<b>OCF &gt; 0</b>, <b>EV/OCF &lt; 35</b>; inkl. Bilanz-EV-Fallback &amp; Währungsabgleich).<br>
        - <b>Wide-Moat ETF (MOAT):</b> Live-Abfrage der Top-ETF-Halter via Finviz (<code>ticker_etf_holders</code>).<br>
        - <b>Glassdoor Best Places to Work 2026:</b> Offizielle 2026er-Auszeichnung (<a href="https://www.glassdoor.com/Award/Best-Places-to-Work-LST_KQ0,19.htm" target="_blank">Glassdoor U.S. 2026</a>, Status: {html.escape(gd_status)}).</p>
    </div>
    """,
    unsafe_allow_html=True,
)
