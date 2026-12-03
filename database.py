import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "steaminsight.db"


def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scraper_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS games (
                nama_game TEXT PRIMARY KEY,
                deskripsi TEXT,
                developer TEXT,
                publisher TEXT,
                genre TEXT,
                harga TEXT,
                tanggal_rilis TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                review_id TEXT PRIMARY KEY,
                nama_game TEXT,
                user_id TEXT,
                isi_ulasan TEXT,
                tanggal_ulasan TEXT,
                sentimen TEXT,
                skor_sentimen REAL,
                rekomendasi_steam TEXT,
                votes_helpful INTEGER,
                jam_bermain REAL,
                url_ulasan TEXT
            )
        """)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
    print(f"Database SQLite siap di: {DB_PATH}")