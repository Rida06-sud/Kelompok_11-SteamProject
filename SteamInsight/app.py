import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from bs4 import BeautifulSoup
import hashlib
import secrets
import textwrap
import hmac
import sys
import re
import json
import time
from pathlib import Path
from datetime import datetime

# =========================================================
# 1. KONFIGURASI APLIKASI
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from database import get_connection, init_database

st.set_page_config(
    page_title="SteamInsight",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_database()

# =========================================================
# 2. SESSION STATE & DAFTAR GAME
# =========================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "page" not in st.session_state:
    st.session_state.page = "Overview"

GAMES = {
    "R.E.P.O.": 3241660,
    "Counter-Strike 2": 730,
    "Stardew Valley": 413150,
    "Left 4 Dead 2": 550,
    "Marvel Rivals": 2767030,
    "Dota 2": 570,
    "PUBG: BATTLEGROUNDS": 578080,
    "Delta Force": 2507950,
    "Apex Legends": 1172470,
    "Grand Theft Auto V Legacy": 271590,
    "PEAK": 3527290,
    "Terraria": 105600
}

# =========================================================
# 3. PALET WARNA & CUSTOM CSS
# =========================================================

C = {
    "bg": "#F4F6FA",
    "sidebar": "#13294B",
    "surface": "#FFFFFF",
    "text": "#1E293B",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "blue": "#2563EB",
    "blue_dark": "#1E3A8A",
    "purple": "#7C3AED",
    "purple_soft": "#EDE9FE",
    "blue_soft": "#DBEAFE",
    "grid": "#E2E8F0"
}

st.markdown(textwrap.dedent(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: 'Plus Jakarta Sans', sans-serif;
}}

.stApp {{
    background-color: {C["bg"]};
    color: {C["text"]};
}}

header[data-testid="stHeader"] {{
    background-color: {C["bg"]};
}}

[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #102542 0%, #17345E 100%);
    border-right: none;
}}

[data-testid="stSidebar"] * {{
    color: #F8FAFC !important;
}}

[data-testid="stSidebar"] .stButton > button {{
    background-color: rgba(255, 255, 255, 0.06) !important;
    color: #E2E8F0 !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 10px;
    text-align: left;
    padding: 9px 14px;
    font-weight: 600;
    justify-content: flex-start;
    transition: all 0.2s ease;
}}

[data-testid="stSidebar"] .stButton > button:hover {{
    background-color: rgba(255, 255, 255, 0.15) !important;
    color: #FFFFFF !important;
}}

[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
    background: linear-gradient(90deg, {C["blue"]} 0%, {C["purple"]} 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: 0 4px 12px rgba(124, 58, 237, 0.35);
}}

.stButton > button[kind="primary"] {{
    background: linear-gradient(90deg, {C["blue"]} 0%, {C["purple"]} 100%);
    color: white !important;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    min-height: 42px;
}}

.stButton > button[kind="secondary"] {{
    background-color: {C["surface"]};
    color: {C["text"]} !important;
    border: 1px solid {C["border"]};
    border-radius: 8px;
    font-weight: 600;
    min-height: 42px;
}}

label, .stMarkdown p, .stCaption, [data-testid="stWidgetLabel"] p {{
    color: {C["text"]} !important;
}}

button[data-baseweb="tab"] {{
    color: #1E293B !important;
}}

button[data-baseweb="tab"] * {{
    color: #1E293B !important;
    font-weight: 600 !important;
}}

button[data-baseweb="tab"][aria-selected="true"] * {{
    color: {C["purple"]} !important;
    font-weight: 700 !important;
}}

.stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div {{
    background-color: {C["surface"]} !important;
    color: {C["text"]} !important;
    border: 1px solid {C["border"]} !important;
    border-radius: 8px;
}}

.stTextInput input::placeholder {{
    color: #64748B !important;
    opacity: 1 !important;
}}

.kpi-card-highlight {{
    background: linear-gradient(135deg, {C["blue_dark"]} 0%, {C["purple"]} 100%);
    color: #FFFFFF;
    border-radius: 14px;
    padding: 20px 22px;
    box-shadow: 0 10px 20px rgba(79, 70, 229, 0.22);
}}

.kpi-card-white {{
    background-color: {C["surface"]};
    color: {C["text"]};
    border-radius: 14px;
    padding: 20px 22px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    border: 1px solid {C["border"]};
}}

.kpi-title-light {{
    font-size: 13px;
    font-weight: 600;
    color: rgba(255, 255, 255, 0.85);
    display: flex;
    justify-content: space-between;
    align-items: center;
}}

.kpi-value-light {{
    font-size: 32px;
    font-weight: 800;
    margin-top: 8px;
    color: #FFFFFF;
}}

.kpi-title-dark {{
    font-size: 13px;
    font-weight: 600;
    color: {C["muted"]};
    display: flex;
    justify-content: space-between;
    align-items: center;
}}

.kpi-value-dark {{
    font-size: 32px;
    font-weight: 800;
    margin-top: 8px;
    color: {C["text"]};
}}

.section-title {{
    font-size: 16px;
    font-weight: 700;
    color: {C["text"]};
    margin-bottom: 12px;
}}

.genre-badge {{
    display: inline-block;
    background-color: {C["purple_soft"]};
    color: {C["purple"]};
    font-size: 12px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 20px;
    margin: 3px 4px 3px 0;
}}

.price-badge {{
    display: inline-block;
    background-color: {C["blue_soft"]};
    color: {C["blue_dark"]};
    font-size: 13px;
    font-weight: 700;
    padding: 5px 12px;
    border-radius: 8px;
}}

[data-testid="stDataFrame"] {{
    background-color: {C["surface"]};
    border: 1px solid {C["border"]};
    border-radius: 12px;
    padding: 6px;
}}

hr {{
    border-color: rgba(255, 255, 255, 0.12);
}}
</style>
"""), unsafe_allow_html=True)

# =========================================================
# 4. AUTHENTICATION
# =========================================================

def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()
    return f"{salt}${hashed}"


def verify_password(password, stored_password):
    try:
        salt, saved_hash = stored_password.split("$")
        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200000
        ).hex()
        return hmac.compare_digest(new_hash, saved_hash)
    except Exception:
        return False


def create_user(username, password):
    conn = get_connection()
    try:
        password_hash = hash_password(password)
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def check_login(username, password):
    conn = get_connection()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()
        if user and verify_password(password, user["password_hash"]):
            return True
        return False
    finally:
        conn.close()

# =========================================================
# 5. LOAD & PREPARE DATA
# =========================================================

def standardize_columns(games_df, reviews_df):
    games_df = games_df.copy()
    reviews_df = reviews_df.copy()

    game_col_map = {
        "Nama Game": "nama_game",
        "Deskripsi": "deskripsi",
        "Developer": "developer",
        "Publisher": "publisher",
        "Genre": "genre",
        "Harga": "harga",
        "Tanggal Rilis": "tanggal_rilis"
    }
    games_df = games_df.rename(columns=game_col_map)

    review_col_map = {
        "ID Ulasan": "review_id",
        "Nama Game": "nama_game",
        "User ID": "user_id",
        "Isi Ulasan": "isi_ulasan",
        "Tanggal Ulasan": "tanggal_ulasan",
        "Sentimen": "sentimen",
        "Skor Sentimen": "skor_sentimen",
        "Rekomendasi_Steam": "rekomendasi_steam",
        "Votes Helpful": "votes_helpful",
        "Jam Bermain": "jam_bermain",
        "URL Ulasan": "url_ulasan",
        "Url Ulasan": "url_ulasan",
        "Link Ulasan": "url_ulasan"
    }
    reviews_df = reviews_df.rename(columns=review_col_map)

    if "tanggal_ulasan" in reviews_df.columns:
        reviews_df["tanggal_ulasan"] = pd.to_datetime(reviews_df["tanggal_ulasan"], errors="coerce")
    if "skor_sentimen" in reviews_df.columns:
        reviews_df["skor_sentimen"] = pd.to_numeric(reviews_df["skor_sentimen"], errors="coerce")
    if "votes_helpful" in reviews_df.columns:
        reviews_df["votes_helpful"] = pd.to_numeric(reviews_df["votes_helpful"], errors="coerce").fillna(0)
    if "jam_bermain" in reviews_df.columns:
        reviews_df["jam_bermain"] = pd.to_numeric(reviews_df["jam_bermain"], errors="coerce").fillna(0)

    if "tanggal_rilis" in games_df.columns:
        games_df["tanggal_rilis"] = pd.to_datetime(games_df["tanggal_rilis"], errors="coerce").dt.strftime("%Y-%m-%d")

    if "nama_game" in games_df.columns:
        games_df["nama_game"] = games_df["nama_game"].astype(str).str.replace("™", "", regex=False).str.replace("®", "", regex=False).str.strip()
    if "nama_game" in reviews_df.columns:
        reviews_df["nama_game"] = reviews_df["nama_game"].astype(str).str.replace("™", "", regex=False).str.replace("®", "", regex=False).str.strip()

    if "harga" in games_df.columns:
        games_df["harga"] = games_df["harga"].fillna("Tidak Tercantum")
    if "developer" in games_df.columns:
        games_df["developer"] = games_df["developer"].fillna("-")

    return games_df, reviews_df


@st.cache_data(ttl=30)
def load_data():
    conn = get_connection()
    try:
        reviews = pd.read_sql_query("SELECT * FROM reviews", conn)
        games = pd.read_sql_query("SELECT * FROM games", conn)
    except Exception:
        reviews = pd.DataFrame()
        games = pd.DataFrame()
    finally:
        conn.close()

    if games.empty:
        for path_candidate in [BASE_DIR / "data" / "data_game.csv", BASE_DIR / "data_game.csv", Path("data/data_game.csv")]:
            if path_candidate.exists():
                games = pd.read_csv(path_candidate, sep=None, engine="python")
                break

    if reviews.empty:
        for path_candidate in [BASE_DIR / "data" / "data_ulasan.csv", BASE_DIR / "data_ulasan.csv", Path("data/data_ulasan.csv")]:
            if path_candidate.exists():
                reviews = pd.read_csv(path_candidate, sep=None, engine="python")
                break

    return standardize_columns(games, reviews)

# =========================================================
# 6. HELPER FUNCTIONS
# =========================================================

def format_number(number):
    return f"{number:,.0f}".replace(",", ".")


def page_header(title, subtitle):
    st.markdown(textwrap.dedent(f"""
        <div style="margin-bottom: 24px;">
            <div style="font-size: 26px; font-weight: 800; color: {C['text']}; letter-spacing: -0.5px;">
                {title}
            </div>
            <div style="font-size: 14px; color: {C['muted']}; margin-top: 4px;">
                {subtitle}
            </div>
        </div>
    """), unsafe_allow_html=True)


def render_kpi_card(title, value, icon, highlight=False):
    if highlight:
        st.markdown(textwrap.dedent(f"""
            <div class="kpi-card-highlight">
                <div class="kpi-title-light">
                    <span>{title}</span>
                    <span style="background: rgba(255,255,255,0.2); padding: 4px 8px; border-radius: 8px; font-size: 14px;">{icon}</span>
                </div>
                <div class="kpi-value-light">{value}</div>
            </div>
        """), unsafe_allow_html=True)
    else:
        st.markdown(textwrap.dedent(f"""
            <div class="kpi-card-white">
                <div class="kpi-title-dark">
                    <span>{title}</span>
                    <span style="background: {C['purple_soft']}; color: {C['purple']}; padding: 4px 8px; border-radius: 8px; font-size: 14px;">{icon}</span>
                </div>
                <div class="kpi-value-dark">{value}</div>
            </div>
        """), unsafe_allow_html=True)


def chart_layout(fig, height=340):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=15, r=15, t=25, b=15),
        paper_bgcolor=C["surface"],
        plot_bgcolor=C["surface"],
        font=dict(family="Plus Jakarta Sans", color=C["text"], size=12),
        xaxis=dict(
            gridcolor=C["grid"],
            zerolinecolor=C["grid"],
            tickfont=dict(color=C["text"]),
            title_font=dict(color=C["text"])
        ),
        yaxis=dict(
            gridcolor=C["grid"],
            zerolinecolor=C["grid"],
            tickfont=dict(color=C["text"]),
            title_font=dict(color=C["text"])
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=C["text"])
        )
    )
    return fig


def get_sentiment_counts(df):
    if df.empty or "sentimen" not in df.columns:
        return pd.DataFrame(columns=["sentimen", "jumlah"])
    result = (
        df["sentimen"]
        .value_counts()
        .reindex(["Positif", "Netral", "Negatif"], fill_value=0)
        .reset_index()
    )
    result.columns = ["sentimen", "jumlah"]
    return result


def get_db_stats():
    conn = get_connection()
    try:
        total_reviews = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        total_games = conn.execute("SELECT COUNT(DISTINCT nama_game) FROM reviews").fetchone()[0]
        return total_reviews, total_games
    except Exception:
        return 0, 0
    finally:
        conn.close()

# =========================================================
# 7. SCRAPING ENGINE
# =========================================================

POSITIVE_WORDS = [
    "good", "great", "excellent", "love", "fun",
    "amazing", "best", "awesome", "enjoy",
    "recommend", "bagus", "seru", "suka",
    "menarik", "mantap", "keren", "puas",
    "terbaik", "menyenangkan", "worth"
]

NEGATIVE_WORDS = [
    "bad", "worst", "boring", "terrible", "hate",
    "broken", "bug", "crash", "lag",
    "disappointed", "buruk", "jelek", "bosan",
    "kecewa", "parah", "payah", "error",
    "mahal", "gagal", "rusak"
]

API_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
STORE_URL = "https://store.steampowered.com/appreviews/{app_id}"


def analyze_sentiment(review):
    text = str(review).lower()
    positive = sum(word in text for word in POSITIVE_WORDS)
    negative = sum(word in text for word in NEGATIVE_WORDS)
    score = positive - negative

    if score > 0:
        sentiment = "Positif"
    elif score < 0:
        sentiment = "Negatif"
    else:
        sentiment = "Netral"

    return sentiment, float(score)


def fetch_game_metadata(app_id, game_name):
    url = "https://store.steampowered.com/api/appdetails"
    try:
        res = requests.get(url, params={"appids": app_id, "cc": "id", "l": "english"}, timeout=20)
        res.raise_for_status()
        payload = res.json().get(str(app_id), {})
        if not payload.get("success"):
            return None

        info = payload.get("data", {})
        genres = ", ".join([g.get("description", "") for g in info.get("genres", [])])
        devs = ", ".join(info.get("developers", []))
        pubs = ", ".join(info.get("publishers", []))
        price = "Free To Play" if info.get("is_free") else info.get("price_overview", {}).get("final_formatted", "Tidak Tercantum")
        release_date = info.get("release_date", {}).get("date", "")

        return {
            "nama_game": game_name,
            "deskripsi": info.get("short_description", ""),
            "developer": devs,
            "publisher": pubs,
            "genre": genres,
            "harga": price,
            "tanggal_rilis": release_date
        }
    except Exception:
        return None


def _make_session():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "/",
        "Accept-Language": "en-US,en;q=0.9"
    })
    session.cookies.set("wants_mature_content", "1", domain="store.steampowered.com")
    session.cookies.set("birthtime", "631152000", domain="store.steampowered.com")
    session.cookies.set("lastagecheckage", "1-0-1990", domain="store.steampowered.com")
    return session


def _request_api(session, app_id, language, review_filter, cursor, retries=4):
    parameter = {
        "appid": app_id,
        "filter": 1 if review_filter == "recent" else 0,
        "review_type": 0,
        "purchase_type": 1,
        "num_per_page": 100,
        "cursor": cursor
    }
    if language != "all":
        parameter["languages"] = [language]

    for attempt in range(1, retries + 1):
        try:
            r = session.get(API_URL, params={"input_json": json.dumps(parameter)}, timeout=30)
            if r.status_code == 429:
                time.sleep(30)
                continue
            r.raise_for_status()
            return r.json().get("response", {})
        except (requests.RequestException, ValueError):
            time.sleep(3 * attempt)
    return None


def _request_store(session, app_id, language, review_filter, cursor, retries=3):
    params = {
        "json": 1,
        "language": language,
        "filter": review_filter,
        "review_type": "all",
        "purchase_type": "all",
        "num_per_page": 100,
        "cursor": cursor
    }
    for attempt in range(1, retries + 1):
        try:
            r = session.get(STORE_URL.format(app_id=app_id), params=params, timeout=30)
            if r.status_code == 429:
                time.sleep(30)
                continue
            r.raise_for_status()
            data = r.json()
            if data.get("success") == 1:
                return data
            return None
        except (requests.RequestException, ValueError):
            time.sleep(3 * attempt)
    return None


def _parse_json_review(item, app_id, game_name):
    author = item.get("author", {})
    steam_id = str(author.get("steamid", ""))
    review_text = item.get("review", "")
    sentiment, sentiment_score = analyze_sentiment(review_text)

    timestamp = item.get("timestamp_created")
    review_date = (
        datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
        if timestamp else None
    )
    review_url = (
        f"https://steamcommunity.com/profiles/{steam_id}/recommended/{app_id}/"
        if steam_id else f"https://steamcommunity.com/app/{app_id}/reviews/"
    )

    return {
        "review_id": str(item.get("recommendationid", "")),
        "nama_game": game_name,
        "user_id": steam_id,
        "isi_ulasan": review_text,
        "tanggal_ulasan": review_date,
        "sentimen": sentiment,
        "skor_sentimen": sentiment_score,
        "rekomendasi_steam": "Positif" if item.get("voted_up") else "Negatif",
        "votes_helpful": int(item.get("votes_up", 0)),
        "jam_bermain": round(author.get("playtime_forever", 0) / 60, 2),
        "url_ulasan": review_url
    }


def _parse_html_card(card, app_id, game_name, seen_ids):
    modal_url = card.get("data-modal-content-url", "") or ""
    link_tag = card.select_one("a[href*='/recommended/']")
    author_a = card.select_one(".apphub_CardContentAuthorName a")
    profile_url = (author_a.get("href", "") if author_a else "") or ""

    if "/recommended/" in modal_url:
        review_url = modal_url.split("?")[0]
    elif link_tag and link_tag.get("href"):
        review_url = link_tag["href"].split("?")[0]
    elif profile_url:
        review_url = profile_url.split("?")[0].rstrip("/") + f"/recommended/{app_id}/"
    else:
        review_url = f"https://steamcommunity.com/app/{app_id}/reviews/"

    m_profile = re.search(r"/profiles/(\d+)", review_url)
    m_vanity = re.search(r"/id/([^/]+)", review_url)
    owner = m_profile.group(1) if m_profile else (m_vanity.group(1) if m_vanity else "")

    if owner:
        review_id = f"{owner}_{app_id}"
    else:
        review_id = f"{app_id}{len(seen_ids)}{int(time.time())}"

    if review_id in seen_ids:
        return None
    seen_ids.add(review_id)

    review_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_el = card.select_one(".date_posted")
    if date_el:
        raw_date = date_el.get_text(" ", strip=True).replace("Posted:", "").strip()
        for fmt in ("%d %B, %Y", "%d %B %Y", "%B %d, %Y", "%d %B", "%B %d"):
            try:
                parsed = datetime.strptime(raw_date, fmt)
                if "%Y" not in fmt:
                    parsed = parsed.replace(year=datetime.now().year)
                    if parsed > datetime.now():
                        parsed = parsed.replace(year=parsed.year - 1)
                review_date = parsed.strftime("%Y-%m-%d %H:%M:%S")
                break
            except ValueError:
                continue

    text_el = card.select_one(".apphub_CardTextContent")
    if text_el:
        for date_div in text_el.select(".date_posted"):
            date_div.decompose()
        review_text = text_el.get_text(" ", strip=True)
    else:
        review_text = ""
    review_text = re.sub(r"^Early Access Review\s*", "", review_text).strip()

    title_el = card.select_one(".title")
    rec_text = title_el.get_text(strip=True) if title_el else ""
    is_pos = "Recommended" in rec_text and "Not" not in rec_text

    hours_val = 0.0
    hours_el = card.select_one(".hours")
    if hours_el:
        h_match = re.search(r"([\d,\.]+)", hours_el.get_text())
        if h_match:
            try:
                hours_val = float(h_match.group(1).replace(",", ""))
            except ValueError:
                hours_val = 0.0

    votes_val = 0
    helpful_el = card.select_one(".found_helpful")
    if helpful_el:
        v_match = re.search(r"([\d,]+)\s+(?:people|person)", helpful_el.get_text(" ", strip=True))
        if v_match:
            votes_val = int(v_match.group(1).replace(",", ""))

    sentiment, sentiment_score = analyze_sentiment(review_text)

    return {
        "review_id": review_id,
        "nama_game": game_name,
        "user_id": owner or "steam_user",
        "isi_ulasan": review_text,
        "tanggal_ulasan": review_date,
        "sentimen": sentiment,
        "skor_sentimen": sentiment_score,
        "rekomendasi_steam": "Positif" if is_pos else "Negatif",
        "votes_helpful": votes_val,
        "jam_bermain": hours_val,
        "url_ulasan": review_url
    }


def scrape_reviews(app_id, game_name, target, language, review_filter, progress, status):
    session = _make_session()
    collected = []
    seen_ids = set()
    exhausted = False

    json_sources = [
        ("API baru", _request_api),
        ("Store API", _request_store),
    ]

    for label, fetcher in json_sources:
        cursor = "*"
        while len(collected) < target:
            data = fetcher(session, app_id, language, review_filter, cursor)

            if data is None:
                status.text(f"{label} gagal, mencoba jalur lain...")
                break

            reviews = data.get("reviews", [])
            if not reviews:
                exhausted = True
                break

            for item in reviews:
                review_id = str(item.get("recommendationid", ""))
                if not review_id or review_id in seen_ids:
                    continue
                seen_ids.add(review_id)
                collected.append(_parse_json_review(item, app_id, game_name))
                if len(collected) >= target:
                    break

            progress.progress(min(len(collected) / target, 1.0))
            status.text(f"Mengambil ulasan ({label}): {len(collected)} / {target}")

            next_cursor = data.get("cursor")
            if not next_cursor or next_cursor == cursor:
                exhausted = True
                break
            cursor = next_cursor
            time.sleep(1.0)

        if len(collected) >= target or exhausted:
            return collected

    status.text("Jalur JSON gagal, pindah ke mode HTML (10 ulasan per halaman)...")
    browse_map = {"recent": "mostrecent", "all": "toprated"}
    comm_url = f"https://steamcommunity.com/app/{app_id}/homecontent/"
    page_no = 1
    empty_pages = 0

    while len(collected) < target:
        comm_params = {
            "userreviewsoffset": (page_no - 1) * 10,
            "p": page_no,
            "workshopitemspage": page_no,
            "readytouseitemspage": page_no,
            "mtpage": page_no,
            "generalpage": page_no,
            "reviewspage": page_no,
            "appHubSubSection": 10,
            "browsefilter": browse_map.get(review_filter, "mostrecent"),
            "filterLanguage": language,
            "l": "english",
            "appid": app_id,
            "forceanon": 1,
        }

        try:
            html_resp = session.get(comm_url, params=comm_params, timeout=30)
            soup = BeautifulSoup(html_resp.text, "html.parser")
            cards = soup.select(".apphub_Card")
        except requests.RequestException:
            cards = []

        if not cards:
            if page_no == 1 and not collected:
                raise Exception(
                    "Akses ke Steam terblokir oleh jaringan/ISP. "
                    "Coba gunakan VPN/WARP 1.1.1.1 atau hotspot seluler."
                )
            break

        page_no += 1
        added_in_page = 0

        for card in cards:
            row = _parse_html_card(card, app_id, game_name, seen_ids)
            if row is None:
                continue
            collected.append(row)
            added_in_page += 1
            if len(collected) >= target:
                break

        if added_in_page == 0:
            empty_pages += 1
            if empty_pages >= 3:
                break
        else:
            empty_pages = 0

        progress.progress(min(len(collected) / target, 1.0))
        status.text(f"Mengambil ulasan (HTML mode): {len(collected)} / {target}")
        time.sleep(0.8)

    return collected


def save_reviews(reviews):
    if not reviews:
        return 0

    conn = get_connection()
    try:
        before = conn.total_changes
        conn.executemany(
            """
            INSERT OR IGNORE INTO reviews (
                review_id, nama_game, user_id, isi_ulasan, tanggal_ulasan,
                sentimen, skor_sentimen, rekomendasi_steam, votes_helpful, jam_bermain, url_ulasan
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["review_id"], r["nama_game"], r["user_id"], r["isi_ulasan"],
                    r["tanggal_ulasan"], r["sentimen"], r["skor_sentimen"],
                    r["rekomendasi_steam"], r["votes_helpful"], r["jam_bermain"],
                    r.get("url_ulasan", "")
                )
                for r in reviews
            ]
        )
        conn.commit()
        return conn.total_changes - before
    finally:
        conn.close()


def save_game_metadata(meta):
    if not meta:
        return
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO games (
                nama_game, deskripsi, developer, publisher, genre, harga, tanggal_rilis
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meta["nama_game"], meta["deskripsi"], meta["developer"],
                meta["publisher"], meta["genre"], meta["harga"], meta["tanggal_rilis"]
            )
        )
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()

# =========================================================
# 8. LOGIN PAGE
# =========================================================

def login_page():
    st.markdown(textwrap.dedent(f"""
        <div style="max-width:440px; margin:55px auto 25px auto; text-align:center;">
            <div style="font-size:11px; font-weight:700; letter-spacing:3px; color:{C['purple']};">
                STEAM REVIEW COLLECTION & ANALYTICS
            </div>
            <div style="font-size:38px; font-weight:800; letter-spacing:-1.5px; color:{C['blue_dark']}; margin-top:8px;">
                SteamInsight<span style="color:{C['purple']};">.</span>
            </div>
            <div style="font-size:14px; color:{C['muted']}; margin-top:6px;">
                Collect, explore, and understand the voice of gamers.
            </div>
        </div>
    """), unsafe_allow_html=True)

    _, center, _ = st.columns([1, 1.2, 1])

    with center:
        with st.container(border=True):
            login_tab, register_tab = st.tabs(["Sign In", "Create Account"])

            with login_tab:
                st.markdown("#### Welcome back")
                st.caption("Sign in to continue to SteamInsight.")

                username = st.text_input("Username", key="login_username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", key="login_password", placeholder="Enter your password")

                if st.button("Sign In", type="primary", use_container_width=True):
                    if not username or not password:
                        st.warning("Username dan password harus diisi.")
                    elif check_login(username, password):
                        st.session_state.logged_in = True
                        st.session_state.username = username
                        st.session_state.page = "Overview"
                        st.rerun()
                    else:
                        st.error("Username atau password salah.")

            with register_tab:
                st.markdown("#### Create your account")
                st.caption("Register to access SteamInsight.")

                new_username = st.text_input("Username", key="register_username", placeholder="Create a username")
                new_password = st.text_input("Password", type="password", key="register_password", placeholder="Create a password")
                confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password", placeholder="Repeat your password")

                if st.button("Create Account", type="primary", use_container_width=True):
                    if not new_username or not new_password:
                        st.warning("Semua kolom harus diisi.")
                    elif len(new_password) < 6:
                        st.warning("Password minimal terdiri dari 6 karakter.")
                    elif new_password != confirm_password:
                        st.error("Konfirmasi password tidak cocok.")
                    elif create_user(new_username, new_password):
                        st.success("Akun berhasil dibuat. Silakan Sign In.")
                    else:
                        st.error("Username sudah digunakan atau terjadi kesalahan.")

    st.markdown(textwrap.dedent(f"""
        <div style="text-align:center; margin-top:25px; color:{C['muted']}; font-size:12px;">
            SteamInsight · Game Review Collector & Analytics
        </div>
    """), unsafe_allow_html=True)

# =========================================================
# 9. SIDEBAR GABUNGAN (DASHBOARD + DATA COLLECTOR)
# =========================================================

def sidebar():
    with st.sidebar:
        user_display = st.session_state.username.upper() if st.session_state.username else "USER"
        initial = user_display[0] if user_display else "U"

        st.markdown(textwrap.dedent(f"""
            <div style="text-align: center; padding: 14px 10px 16px 10px;">
                <div style="
                    width: 66px;
                    height: 66px;
                    border-radius: 50%;
                    background: linear-gradient(135deg, {C['blue']} 0%, {C['purple']} 100%);
                    color: white;
                    font-size: 26px;
                    font-weight: 800;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 0 auto 10px auto;
                    box-shadow: 0 6px 16px rgba(0,0,0,0.25);
                    border: 3px solid rgba(255,255,255,0.2);
                ">
                    {initial}
                </div>
                <div style="font-size: 16px; font-weight: 800; letter-spacing: 0.5px; color: #FFFFFF;">
                    {user_display}
                </div>
                <div style="font-size: 11px; color: #94A3B8; margin-top: 2px;">
                    SteamInsight Platform
                </div>
            </div>
        """), unsafe_allow_html=True)

        st.divider()

        st.markdown("<div style='font-size: 11px; font-weight: 700; letter-spacing: 1px; color: #94A3B8; margin-bottom: 6px;'>ANALYTICS DASHBOARD</div>", unsafe_allow_html=True)
        dashboard_menus = [
            ("Overview", "🏠  Overview"),
            ("Game Catalog", "🕹️  Game Catalog"),
            ("Sentiment Analysis", "📊  Sentiment Analysis"),
            ("Game Comparison", "🎮  Game Comparison"),
            ("Review Explorer", "🔍  Review Explorer")
        ]

        for page_key, label in dashboard_menus:
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if st.session_state.page == page_key else "secondary"
            ):
                st.session_state.page = page_key
                st.rerun()

        st.write("")
        st.markdown("<div style='font-size: 11px; font-weight: 700; letter-spacing: 1px; color: #94A3B8; margin-bottom: 6px;'>DATA COLLECTOR</div>", unsafe_allow_html=True)
        scraper_menus = [
            ("Scraping Center", "⚡  Scraping Center"),
            ("Database History", "🗂️  Database History")
        ]

        for page_key, label in scraper_menus:
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if st.session_state.page == page_key else "secondary"
            ):
                st.session_state.page = page_key
                st.rerun()

        st.divider()

        total_rev, total_gm = get_db_stats()
        st.markdown(textwrap.dedent(f"""
            <div style="background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 12px 14px; margin-bottom: 14px;">
                <div style="font-size: 10px; color: #94A3B8; font-weight: 700; letter-spacing: 0.5px;">DATABASE STORAGE</div>
                <div style="font-size: 20px; font-weight: 800; color: #FFFFFF; margin-top: 4px;">{format_number(total_rev)} <span style="font-size: 11px; font-weight: 500; color: #CBD5E1;">reviews</span></div>
                <div style="font-size: 11px; color: #CBD5E1; margin-top: 2px;">dari {total_gm} game tersimpan</div>
            </div>
        """), unsafe_allow_html=True)

        if st.button("🚪  Log Out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.page = "Overview"
            st.rerun()

# =========================================================
# 10. HALAMAN-HALAMAN DASHBOARD
# =========================================================

def overview_page(games, reviews):
    page_header(
        "Dashboard Overview",
        "Ringkasan katalog game, performa ulasan, dan distribusi sentimen pemain."
    )

    total_reviews = len(reviews)
    total_games = len(games) if not games.empty else (reviews["nama_game"].nunique() if "nama_game" in reviews.columns else 0)
    positive = reviews["sentimen"].eq("Positif").sum() if "sentimen" in reviews.columns else 0
    avg_playtime = reviews["jam_bermain"].mean() if "jam_bermain" in reviews.columns and not reviews.empty else 0
    positive_pct = (positive / total_reviews * 100) if total_reviews > 0 else 0

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_kpi_card("Total Reviews", format_number(total_reviews), "💬", highlight=True)
    with col2:
        render_kpi_card("Games Analyzed", format_number(total_games), "🎮", highlight=False)
    with col3:
        render_kpi_card("Positive Rate", f"{positive_pct:.1f}%", "👍", highlight=False)
    with col4:
        render_kpi_card("Avg. Playtime", f"{avg_playtime:,.0f} jam", "⏱️", highlight=False)

    st.write("")

    if reviews.empty:
        st.info("Belum ada data ulasan. Silakan ambil data melalui menu **Scraping Center**.")
        return

    left, right = st.columns([1.6, 1])

    with left:
        with st.container(border=True):
            st.markdown("<div class='section-title'>Reviews by Game</div>", unsafe_allow_html=True)

            game_data = (
                reviews.groupby("nama_game")
                .size()
                .reset_index(name="Total Reviews")
                .sort_values("Total Reviews", ascending=False)
            )

            fig = px.bar(
                game_data,
                x="nama_game",
                y="Total Reviews",
                text="Total Reviews",
                color="Total Reviews",
                color_continuous_scale=[C["blue"], C["purple"]]
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_layout(coloraxis_showscale=False, xaxis_title="", yaxis_title="Jumlah Ulasan")
            fig = chart_layout(fig, 330)
            st.plotly_chart(fig, use_container_width=True)

    with right:
        with st.container(border=True):
            st.markdown("<div class='section-title'>Sentiment Ratio</div>", unsafe_allow_html=True)

            sentiment_data = get_sentiment_counts(reviews)

            fig = px.pie(
                sentiment_data,
                names="sentimen",
                values="jumlah",
                hole=0.68,
                color="sentimen",
                color_discrete_map={
                    "Positif": C["blue"],
                    "Netral": C["purple"],
                    "Negatif": "#94A3B8"
                }
            )
            fig.update_traces(textposition="inside", textinfo="percent")
            fig.add_annotation(
                text=f"<b>{positive_pct:.0f}%</b><br>Positif",
                x=0.5, y=0.5, font_size=16, showarrow=False, font_color=C["text"]
            )
            fig = chart_layout(fig, 330)
            st.plotly_chart(fig, use_container_width=True)

    if not games.empty and "genre" in games.columns:
        col_g1, col_g2 = st.columns([1.2, 1.4])

        with col_g1:
            with st.container(border=True):
                st.markdown("<div class='section-title'>Top Game Genres</div>", unsafe_allow_html=True)
                all_genres = (
                    games["genre"]
                    .dropna()
                    .str.split(",")
                    .explode()
                    .str.strip()
                    .value_counts()
                    .head(8)
                    .reset_index()
                )
                all_genres.columns = ["Genre", "Jumlah Game"]
                all_genres = all_genres.sort_values("Jumlah Game", ascending=True)

                fig_genre = px.bar(
                    all_genres,
                    x="Jumlah Game",
                    y="Genre",
                    orientation="h",
                    text="Jumlah Game",
                    color="Jumlah Game",
                    color_continuous_scale=[C["blue"], C["purple"]]
                )
                fig_genre.update_traces(textposition="outside", cliponaxis=False)
                fig_genre.update_layout(coloraxis_showscale=False, xaxis_title="", yaxis_title="")
                fig_genre = chart_layout(fig_genre, 310)
                st.plotly_chart(fig_genre, use_container_width=True)

        with col_g2:
            with st.container(border=True):
                st.markdown("<div class='section-title'>Latest Reviews</div>", unsafe_allow_html=True)
                display_columns = ["nama_game", "isi_ulasan", "sentimen", "jam_bermain"]
                available_columns = [col for col in display_columns if col in reviews.columns]
                latest = reviews[available_columns].copy()

                if "tanggal_ulasan" in reviews.columns:
                    latest = latest.loc[reviews.sort_values("tanggal_ulasan", ascending=False).index]

                latest = latest.rename(columns={
                    "nama_game": "Game",
                    "isi_ulasan": "Review",
                    "sentimen": "Sentiment",
                    "jam_bermain": "Playtime (Jam)"
                })
                st.dataframe(latest.head(6), use_container_width=True, hide_index=True, height=310)


def game_catalog_page(games, reviews):
    page_header(
        "Game Catalog & Details",
        "Informasi lengkap profil game, developer, harga, genre, dan deskripsi dari Steam."
    )

    if games.empty:
        st.info("Data informasi game belum tersedia.")
        return

    free_count = games["harga"].astype(str).str.contains("Free", case=False, na=False).sum() if "harga" in games.columns else 0
    paid_count = len(games) - free_count
    dev_count = games["developer"].nunique() if "developer" in games.columns else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Games", format_number(len(games)), "🕹️", highlight=True)
    with c2:
        render_kpi_card("Free To Play", format_number(free_count), "🆓", highlight=False)
    with c3:
        render_kpi_card("Paid Games", format_number(paid_count), "💳", highlight=False)
    with c4:
        render_kpi_card("Developers", format_number(dev_count), "🏢", highlight=False)

    st.write("")

    with st.container(border=True):
        st.markdown("<div class='section-title'>Detail Profil Game</div>", unsafe_allow_html=True)
        selected_game = st.selectbox(
            "Pilih Game untuk Melihat Detail",
            sorted(games["nama_game"].dropna().unique().tolist())
        )

        game_info = games[games["nama_game"] == selected_game].iloc[0]
        game_reviews = reviews[reviews["nama_game"] == selected_game] if not reviews.empty else pd.DataFrame()

        dev = game_info.get("developer", "-")
        pub = game_info.get("publisher", "-")
        release = game_info.get("tanggal_rilis", "-")
        price = game_info.get("harga", "-")
        desc = game_info.get("deskripsi", "Tidak ada deskripsi.")
        genres_raw = str(game_info.get("genre", ""))
        genre_list = [g.strip() for g in genres_raw.split(",") if g.strip()]

        badges_html = "".join([f"<span class='genre-badge'>{g}</span>" for g in genre_list[:10]])

        st.markdown(textwrap.dedent(f"""
            <div style="padding: 10px 4px;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                    <div style="font-size: 22px; font-weight: 800; color: {C['blue_dark']};">
                        {selected_game}
                    </div>
                    <span class="price-badge">🏷️ {price}</span>
                </div>
                <div style="font-size: 13px; color: {C['muted']}; margin-top: 6px; margin-bottom: 14px;">
                    <b>Developer:</b> {dev} &nbsp;•&nbsp; <b>Publisher:</b> {pub} &nbsp;•&nbsp; <b>Rilis:</b> {release}
                </div>
                <p style="font-size: 14px; line-height: 1.6; color: {C['text']}; margin-bottom: 14px;">
                    {desc}
                </p>
                <div>{badges_html}</div>
            </div>
        """), unsafe_allow_html=True)

        if not game_reviews.empty:
            st.write("")
            m1, m2, m3 = st.columns(3)
            pos_rate = game_reviews["sentimen"].eq("Positif").mean() * 100
            avg_jam = game_reviews["jam_bermain"].mean()
            avg_skor = game_reviews["skor_sentimen"].mean()
            m1.metric("Positive Rate (Sample)", f"{pos_rate:.1f}%")
            m2.metric("Rata-rata Jam Bermain", f"{avg_jam:,.0f} jam")
            m3.metric("Rata-rata Skor Sentimen", f"{avg_skor:,.0f}")

    with st.container(border=True):
        st.markdown("<div class='section-title'>Daftar Lengkap Katalog Game</div>", unsafe_allow_html=True)
        display_games = games[["nama_game", "developer", "publisher", "harga", "tanggal_rilis", "genre"]].copy()
        display_games = display_games.rename(columns={
            "nama_game": "Nama Game",
            "developer": "Developer",
            "publisher": "Publisher",
            "harga": "Harga",
            "tanggal_rilis": "Tanggal Rilis",
            "genre": "Genre"
        })
        st.dataframe(display_games, use_container_width=True, hide_index=True)


def sentiment_page(reviews):
    page_header(
        "Sentiment Analysis",
        "Analisis sentimen pemain, perbandingan rekomendasi Steam, dan durasi bermain."
    )

    if reviews.empty:
        st.info("Belum ada data ulasan.")
        return

    game_list = ["All Games"] + sorted(reviews["nama_game"].dropna().unique().tolist())
    selected_game = st.selectbox("Pilih Game", game_list)

    df = reviews.copy() if selected_game == "All Games" else reviews[reviews["nama_game"] == selected_game].copy()
    sentiment_data = get_sentiment_counts(df)

    total = len(df)
    positive = int(df["sentimen"].eq("Positif").sum())
    neutral = int(df["sentimen"].eq("Netral").sum())
    negative = int(df["sentimen"].eq("Negatif").sum())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Reviews", format_number(total), "📊", highlight=True)
    with c2:
        render_kpi_card("Positive", format_number(positive), "💙", highlight=False)
    with c3:
        render_kpi_card("Neutral", format_number(neutral), "💜", highlight=False)
    with c4:
        render_kpi_card("Negative", format_number(negative), "⚪", highlight=False)

    st.write("")
    left, right = st.columns(2)

    with left:
        with st.container(border=True):
            st.markdown("<div class='section-title'>Sentiment Proportion</div>", unsafe_allow_html=True)
            fig = px.pie(
                sentiment_data,
                names="sentimen",
                values="jumlah",
                hole=0.6,
                color="sentimen",
                color_discrete_map={
                    "Positif": C["blue"],
                    "Netral": C["purple"],
                    "Negatif": "#94A3B8"
                }
            )
            fig = chart_layout(fig, 330)
            st.plotly_chart(fig, use_container_width=True)

    with right:
        with st.container(border=True):
            st.markdown("<div class='section-title'>Rata-rata Jam Bermain per Sentimen</div>", unsafe_allow_html=True)
            if "jam_bermain" in df.columns:
                playtime_df = (
                    df.groupby("sentimen")["jam_bermain"]
                    .mean()
                    .reindex(["Positif", "Netral", "Negatif"])
                    .reset_index()
                )
                playtime_df["jam_bermain"] = playtime_df["jam_bermain"].fillna(0).round(1)

                fig_pt = px.bar(
                    playtime_df,
                    x="sentimen",
                    y="jam_bermain",
                    color="sentimen",
                    text="jam_bermain",
                    color_discrete_map={
                        "Positif": C["blue"],
                        "Netral": C["purple"],
                        "Negatif": "#94A3B8"
                    }
                )
                fig_pt.update_traces(textposition="outside")
                fig_pt.update_layout(xaxis_title="", yaxis_title="Rata-rata Jam Bermain", showlegend=False)
                fig_pt = chart_layout(fig_pt, 330)
                st.plotly_chart(fig_pt, use_container_width=True)

    with st.container(border=True):
        st.markdown("<div class='section-title'>Sentiment Summary</div>", unsafe_allow_html=True)
        sentiment_data["Persentase (%)"] = (sentiment_data["jumlah"] / total * 100).round(2) if total > 0 else 0
        st.dataframe(
            sentiment_data.rename(columns={"sentimen": "Sentiment", "jumlah": "Total Reviews"}),
            use_container_width=True,
            hide_index=True
        )


def comparison_page(games, reviews):
    page_header(
        "Game Comparison",
        "Bandingkan volume ulasan, sentimen, dan rata-rata jam bermain antar game."
    )

    if reviews.empty:
        st.info("Belum ada data ulasan.")
        return

    with st.container(border=True):
        st.markdown("<div class='section-title'>Sentiment Comparison Across Games</div>", unsafe_allow_html=True)
        comparison = (
            reviews.groupby(["nama_game", "sentimen"])
            .size()
            .reset_index(name="Total Reviews")
        )

        fig = px.bar(
            comparison,
            x="nama_game",
            y="Total Reviews",
            color="sentimen",
            barmode="group",
            color_discrete_map={
                "Positif": C["blue"],
                "Netral": C["purple"],
                "Negatif": "#94A3B8"
            }
        )
        fig.update_layout(xaxis_title="", yaxis_title="Total Reviews", xaxis_tickangle=-25)
        fig = chart_layout(fig, 390)
        st.plotly_chart(fig, use_container_width=True)

    with st.container(border=True):
        st.markdown("<div class='section-title'>Game Performance & Metadata Summary</div>", unsafe_allow_html=True)
        summary = (
            reviews.groupby("nama_game")
            .agg(
                Total_Reviews=("sentimen", "count"),
                Positive=("sentimen", lambda x: (x == "Positif").sum()),
                Neutral=("sentimen", lambda x: (x == "Netral").sum()),
                Negative=("sentimen", lambda x: (x == "Negatif").sum()),
                Avg_Playtime=("jam_bermain", "mean"),
                Avg_Score=("skor_sentimen", "mean")
            )
            .reset_index()
        )
        summary["Avg_Playtime"] = summary["Avg_Playtime"].round(0)
        summary["Avg_Score"] = summary["Avg_Score"].round(0)

        if not games.empty and "harga" in games.columns:
            summary = summary.merge(games[["nama_game", "harga", "developer"]], on="nama_game", how="left")

        summary = summary.rename(columns={
            "nama_game": "Game",
            "Total_Reviews": "Total Reviews",
            "Avg_Playtime": "Avg Playtime (Jam)",
            "Avg_Score": "Avg Sentiment Score",
            "harga": "Harga",
            "developer": "Developer"
        })
        st.dataframe(summary, use_container_width=True, hide_index=True)


def review_explorer_page(reviews):
    page_header(
        "Review Explorer",
        "Cari, filter, dan urutkan detail setiap ulasan pemain."
    )

    if reviews.empty:
        st.info("Belum ada data ulasan.")
        return

    with st.container(border=True):
        col1, col2, col3, col4 = st.columns([1.2, 1, 1.3, 1])

        with col1:
            selected_game = st.selectbox(
                "Game",
                ["All Games"] + sorted(reviews["nama_game"].dropna().unique().tolist())
            )
        with col2:
            selected_sentiment = st.selectbox(
                "Sentiment",
                ["All Sentiments", "Positif", "Netral", "Negatif"]
            )
        with col3:
            keyword = st.text_input("Search Review", placeholder="Masukkan kata kunci...")
        with col4:
            sort_by = st.selectbox(
                "Urutkan Berdasarkan",
                ["Terbaru", "Votes Helpful Terbanyak", "Jam Bermain Terlama", "Skor Sentimen Tertinggi"]
            )

    filtered = reviews.copy()

    if selected_game != "All Games":
        filtered = filtered[filtered["nama_game"] == selected_game]
    if selected_sentiment != "All Sentiments":
        filtered = filtered[filtered["sentimen"] == selected_sentiment]
    if keyword.strip():
        filtered = filtered[
            filtered["isi_ulasan"].fillna("").str.contains(keyword, case=False, regex=False)
        ]

    if sort_by == "Terbaru" and "tanggal_ulasan" in filtered.columns:
        filtered = filtered.sort_values("tanggal_ulasan", ascending=False)
    elif sort_by == "Votes Helpful Terbanyak" and "votes_helpful" in filtered.columns:
        filtered = filtered.sort_values("votes_helpful", ascending=False)
    elif sort_by == "Jam Bermain Terlama" and "jam_bermain" in filtered.columns:
        filtered = filtered.sort_values("jam_bermain", ascending=False)
    elif sort_by == "Skor Sentimen Tertinggi" and "skor_sentimen" in filtered.columns:
        filtered = filtered.sort_values("skor_sentimen", ascending=False)

    st.markdown(f"**{format_number(len(filtered))} reviews ditemukan**")

    display_columns = [
        "nama_game",
        "isi_ulasan",
        "tanggal_ulasan",
        "sentimen",
        "skor_sentimen",
        "rekomendasi_steam",
        "votes_helpful",
        "jam_bermain",
        "url_ulasan"
    ]
    available_columns = [col for col in display_columns if col in filtered.columns]

    display_df = filtered[available_columns].copy().rename(columns={
        "nama_game": "Game",
        "isi_ulasan": "Review",
        "tanggal_ulasan": "Date",
        "sentimen": "Sentiment",
        "skor_sentimen": "Sentiment Score",
        "rekomendasi_steam": "Steam Recommendation",
        "votes_helpful": "Helpful Votes",
        "jam_bermain": "Playtime (Jam)",
        "url_ulasan": "Link Steam"
    })

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=460,
        column_config={
            "Link Steam": st.column_config.LinkColumn(
                "Link Steam",
                display_text="Buka Ulasan ↗"
            )
        }
    )
    csv = filtered.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇️ Download CSV",
        data=csv,
        file_name="steaminsight_reviews.csv",
        mime="text/csv",
        type="primary"
    )

# =========================================================
# 11. HALAMAN DATA COLLECTOR (SCRAPING CENTER & HISTORY)
# =========================================================

def scraping_page():
    page_header(
        "Scraping Center",
        "Ambil data ulasan dan profil game langsung dari Steam Store API ke database SteamInsight."
    )

    total_rev, total_gm = get_db_stats()

    c1, c2, c3 = st.columns(3)
    with c1:
        render_kpi_card("Total Reviews di DB", format_number(total_rev), "🗄️", highlight=True)
    with c2:
        render_kpi_card("Game Tersedia", format_number(len(GAMES)), "🎮", highlight=False)
    with c3:
        render_kpi_card("Game Tersimpan di DB", format_number(total_gm), "✅", highlight=False)

    st.write("")

    with st.container(border=True):
        st.markdown("<div class='section-title'>Konfigurasi Scraping</div>", unsafe_allow_html=True)

        col1, col2, col3, col4 = st.columns([1.4, 1, 1, 1])

        with col1:
            game_name = st.selectbox("Pilih Game", list(GAMES.keys()))
        with col2:
            amount = st.number_input("Jumlah Ulasan", min_value=1, max_value=500, value=100, step=50)
        with col3:
            lang_map = {"All Languages": "all", "English": "english", "Indonesian": "indonesian"}
            selected_lang = st.selectbox("Bahasa Ulasan", list(lang_map.keys()))
        with col4:
            filter_map = {"Most Recent": "recent", "Most Helpful": "all"}
            selected_filter = st.selectbox("Urutan Ulasan", list(filter_map.keys()))

        update_meta = st.checkbox("Sekalian perbarui profil metadata game (Genre, Developer, Harga) ke database", value=True)

        st.markdown(textwrap.dedent(f"""
            <div style="background: {C['bg']}; border: 1px solid {C['border']}; border-radius: 10px; padding: 14px 18px; margin: 12px 0 18px 0; font-size: 13px; color: {C['muted']};">
                <b style="color: {C['text']};">ℹ️ Informasi Scraping:</b> &nbsp;
                App ID: <b>{GAMES[game_name]}</b> &nbsp;•&nbsp;
                Duplikat ulasan otomatis dilewati &nbsp;•&nbsp;
                Data langsung masuk ke Dashboard SteamInsight
            </div>
        """), unsafe_allow_html=True)

        start_btn = st.button("🚀 Start Scraping", type="primary", use_container_width=True)

    if start_btn:
        progress = st.progress(0)
        status = st.empty()

        try:
            with st.spinner("Menghubungkan ke Steam Store API..."):
                if update_meta:
                    status.text("Mengambil informasi profil game...")
                    meta = fetch_game_metadata(GAMES[game_name], game_name)
                    save_game_metadata(meta)

                scraped_reviews = scrape_reviews(
                    GAMES[game_name],
                    game_name,
                    int(amount),
                    lang_map[selected_lang],
                    filter_map[selected_filter],
                    progress,
                    status
                )

                inserted = save_reviews(scraped_reviews)
                st.cache_data.clear()

            status.empty()
            st.success(f"Scraping selesai! Berhasil menarik {len(scraped_reviews)} ulasan untuk *{game_name}* dan memperbarui Dashboard.")

            m1, m2, m3 = st.columns(3)
            with m1:
                render_kpi_card("Collected", format_number(len(scraped_reviews)), "📥", highlight=True)
            with m2:
                render_kpi_card("Saved (Baru)", format_number(inserted), "💾", highlight=False)
            with m3:
                render_kpi_card("Duplicates Skipped", format_number(len(scraped_reviews) - inserted), "🔁", highlight=False)

            st.write("")

            if scraped_reviews:
                preview = pd.DataFrame(scraped_reviews)

                with st.container(border=True):
                    st.markdown("<div class='section-title'>Preview Hasil Scraping (10 Data Teratas)</div>", unsafe_allow_html=True)
                    st.dataframe(
                        preview[[
                            "nama_game", "isi_ulasan", "tanggal_ulasan",
                            "sentimen", "skor_sentimen", "rekomendasi_steam",
                            "jam_bermain", "url_ulasan"
                        ]].head(10),
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "url_ulasan": st.column_config.LinkColumn("Link Steam", display_text="Buka Ulasan ↗️")
                        }
                    )

                    st.download_button(
                        label="⬇️ Download Hasil Scraping (CSV)",
                        data=preview.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"reviews_{GAMES[game_name]}.csv",
                        mime="text/csv",
                        type="primary"
                    )
            else:
                st.warning("Tidak ditemukan ulasan baru dengan filter yang dipilih.")

        except Exception as error:
            st.error(f"Scraping gagal: {error}")


def history_page():
    page_header(
        "Database History",
        "Ringkasan seluruh data ulasan per game yang sudah tersimpan di database SteamInsight."
    )

    conn = get_connection()
    try:
        df = pd.read_sql_query(
            """
            SELECT
                nama_game AS "Nama Game",
                COUNT(*) AS "Total Reviews",
                SUM(CASE WHEN sentimen = 'Positif' THEN 1 ELSE 0 END) AS "Positif",
                SUM(CASE WHEN sentimen = 'Netral' THEN 1 ELSE 0 END) AS "Netral",
                SUM(CASE WHEN sentimen = 'Negatif' THEN 1 ELSE 0 END) AS "Negatif",
                MAX(tanggal_ulasan) AS "Latest Review"
            FROM reviews
            GROUP BY nama_game
            ORDER BY "Total Reviews" DESC
            """,
            conn
        )
    finally:
        conn.close()

    if df.empty:
        st.info("Belum ada data scraping di database.")
        return

    with st.container(border=True):
        st.markdown("<div class='section-title'>Rekap Data per Game</div>", unsafe_allow_html=True)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.download_button(
            label="⬇️ Download Rekap Database (CSV)",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="rekap_database_steam.csv",
            mime="text/csv",
            type="primary"
        )

# =========================================================
# 12. MAIN APPLICATION
# =========================================================

if not st.session_state.logged_in:
    login_page()
else:
    sidebar()
    games, reviews = load_data()

    if st.session_state.page == "Overview":
        overview_page(games, reviews)
    elif st.session_state.page == "Game Catalog":
        game_catalog_page(games, reviews)
    elif st.session_state.page == "Sentiment Analysis":
        sentiment_page(reviews)
    elif st.session_state.page == "Game Comparison":
        comparison_page(games, reviews)
    elif st.session_state.page == "Review Explorer":
        review_explorer_page(reviews)
    elif st.session_state.page == "Scraping Center":
        scraping_page()
    elif st.session_state.page == "Database History":
        history_page()