
from database import get_connection

conn = get_connection()
cursor = conn.cursor()

# Cek jumlah data game
cursor.execute("SELECT COUNT(*) FROM games")
jumlah_game = cursor.fetchone()[0]

# Cek jumlah data ulasan
cursor.execute("SELECT COUNT(*) FROM reviews")
jumlah_ulasan = cursor.fetchone()[0]

# Cek nama game
cursor.execute("""
    SELECT nama_game, COUNT(*) AS jumlah
    FROM reviews
    GROUP BY nama_game
    ORDER BY jumlah DESC
""")
hasil_game = cursor.fetchall()

# Cek distribusi sentimen
cursor.execute("""
    SELECT sentimen, COUNT(*)
    FROM reviews
    GROUP BY sentimen
""")
hasil_sentimen = cursor.fetchall()

print("=== HASIL PEMERIKSAAN DATABASE ===")
print("Jumlah game:", jumlah_game)
print("Jumlah ulasan:", jumlah_ulasan)

print("\nJumlah ulasan per game:")
for row in hasil_game:
    print(row["nama_game"], ":", row["jumlah"])

print("\nDistribusi sentimen:")
for row in hasil_sentimen:
    print(row[0], ":", row[1])

conn.close()