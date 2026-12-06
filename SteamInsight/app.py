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

BASE_DIR = Path(_file_).resolve().parent.parent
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