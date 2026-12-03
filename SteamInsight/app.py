import streamlit as st
import pandas as pd
import plotly.express as px
import hashlib
import secrets
import textwrap
import hmac
import sys
from pathlib import Path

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
# 2. SESSION STATE
# =========================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "page" not in st.session_state:
    st.session_state.page = "Overview"

# =========================================================
# 3. PALET WARNA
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

# =========================================================
# 4. CUSTOM CSS
# =========================================================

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
    padding: 10px 16px;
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

.stTextInput input, .stSelectbox div[data-baseweb="select"] > div {{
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
# 5. AUTHENTICATION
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
# 6. LOAD & PREPARE DATA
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

    # Samakan nama game (hapus simbol ™ atau ® agar Apex Legends cocok)
    if "nama_game" in games_df.columns:
        games_df["nama_game"] = games_df["nama_game"].astype(str).str.replace("™", "", regex=False).str.replace("®", "", regex=False).str.strip()
    if "nama_game" in reviews_df.columns:
        reviews_df["nama_game"] = reviews_df["nama_game"].astype(str).str.replace("™", "", regex=False).str.replace("®", "", regex=False).str.strip()

    # Isi harga/developer yang kosong agar tidak muncul nan atau None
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


games, reviews = load_data()

# =========================================================
# 7. HELPER FUNCTIONS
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

# =========================================================
# 8. LOGIN PAGE
# =========================================================

def login_page():
    st.markdown(textwrap.dedent(f"""
        <div style="max-width:440px; margin:55px auto 25px auto; text-align:center;">
            <div style="font-size:11px; font-weight:700; letter-spacing:3px; color:{C['purple']};">
                GAME REVIEW ANALYTICS
            </div>
            <div style="font-size:38px; font-weight:800; letter-spacing:-1.5px; color:{C['blue_dark']}; margin-top:8px;">
                SteamInsight<span style="color:{C['purple']};">.</span>
            </div>
            <div style="font-size:14px; color:{C['muted']}; margin-top:6px;">
                Understand the voice of gamers.
            </div>
        </div>
    """), unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.2, 1])

    with center:
        with st.container(border=True):
            login_tab, register_tab = st.tabs(["Sign In", "Create Account"])

            with login_tab:
                st.markdown("#### Welcome back")
                st.caption("Sign in to continue to your dashboard.")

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
            SteamInsight · Game Review Analytics
        </div>
    """), unsafe_allow_html=True)

# =========================================================
# 9. SIDEBAR
# =========================================================

def sidebar():
    with st.sidebar:
        user_display = st.session_state.username.upper() if st.session_state.username else "USER"
        initial = user_display[0] if user_display else "U"

        st.markdown(textwrap.dedent(f"""
            <div style="text-align: center; padding: 18px 10px 20px 10px;">
                <div style="
                    width: 72px;
                    height: 72px;
                    border-radius: 50%;
                    background: linear-gradient(135deg, {C['blue']} 0%, {C['purple']} 100%);
                    color: white;
                    font-size: 28px;
                    font-weight: 800;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    margin: 0 auto 12px auto;
                    box-shadow: 0 6px 16px rgba(0,0,0,0.25);
                    border: 3px solid rgba(255,255,255,0.2);
                ">
                    {initial}
                </div>
                <div style="font-size: 16px; font-weight: 800; letter-spacing: 0.5px; color: #FFFFFF;">
                    {user_display}
                </div>
                <div style="font-size: 11px; color: #94A3B8; margin-top: 2px;">
                    SteamInsight Analyst
                </div>
            </div>
        """), unsafe_allow_html=True)

        st.divider()

        menu_items = [
            ("Overview", "🏠  Overview"),
            ("Game Catalog", "🕹️  Game Catalog"),
            ("Sentiment Analysis", "📊  Sentiment Analysis"),
            ("Game Comparison", "🎮  Game Comparison"),
            ("Review Explorer", "🔍  Review Explorer")
        ]

        for page_key, label in menu_items:
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if st.session_state.page == page_key else "secondary"
            ):
                st.session_state.page = page_key
                st.rerun()

        st.divider()

        if st.button("🚪  Log Out", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.page = "Overview"
            st.rerun()

# =========================================================
# 10. OVERVIEW PAGE
# =========================================================

def overview_page():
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
        st.info("Belum ada data ulasan.")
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

    # Grafik Top Genres dari data_game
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

# =========================================================
# 11. GAME CATALOG PAGE (INFORMASI DARI DATA_GAME)
# =========================================================

def game_catalog_page():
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

    # Detail Game Terpilih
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

    # Tabel Lengkap Semua Game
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

# =========================================================
# 12. SENTIMENT ANALYSIS PAGE
# =========================================================

def sentiment_page():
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

# =========================================================
# 13. GAME COMPARISON PAGE
# =========================================================

def comparison_page():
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

# =========================================================
# 14. REVIEW EXPLORER PAGE
# =========================================================

def review_explorer_page():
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
# 15. MAIN APPLICATION
# =========================================================

if not st.session_state.logged_in:
    login_page()
else:
    sidebar()

    if st.session_state.page == "Overview":
        overview_page()
    elif st.session_state.page == "Game Catalog":
        game_catalog_page()
    elif st.session_state.page == "Sentiment Analysis":
        sentiment_page()
    elif st.session_state.page == "Game Comparison":
        comparison_page()
    elif st.session_state.page == "Review Explorer":
        review_explorer_page()