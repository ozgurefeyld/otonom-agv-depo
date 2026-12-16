import sqlite3

with sqlite3.connect("depo.db") as conn:
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()

    # 1. Stok tablosu (rfid_uid sütunu eklendi)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS stok (
        palet_id TEXT PRIMARY KEY,
        rfid_uid TEXT UNIQUE,
        agirlik_g INTEGER,
        konum TEXT,
        durum TEXT CHECK (durum IN ('BEKLIYOR', 'RAFTA', 'KARANTINA', 'CIKIS_YAPILDI')) DEFAULT 'BEKLIYOR',
        giris_zamani TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        guncelleme_zamani TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. Lokasyon tablosu (24 raf gözü)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS lokasyon (
        konum TEXT PRIMARY KEY,
        raf TEXT NOT NULL,
        kat TEXT NOT NULL CHECK (kat IN ('Z1', 'Z2', 'Z3')),
        oncelik INTEGER NOT NULL,
        dolu INTEGER NOT NULL DEFAULT 0 CHECK (dolu IN (0, 1)),
        palet_id TEXT,
        FOREIGN KEY (palet_id) REFERENCES stok(palet_id)
    )
    """)

    # 3. Log tablosu
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kategori TEXT CHECK (kategori IN ('HAREKET', 'KARANTINA', 'ALARM', 'SISTEM')) DEFAULT 'HAREKET',
        olay TEXT NOT NULL,
        detay TEXT,
        zaman TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    durak_oncelikleri = [
        ("A5", 1), ("A7", 2),
        ("A6", 3), ("A8", 4),
        ("A3", 5), ("A9", 6),
        ("A4", 7), ("A10", 8)
    ]
    gozler = [(f"{raf}-{kat}", raf, kat, oncelik) for raf, oncelik in durak_oncelikleri for kat in ["Z1", "Z2", "Z3"]]

    cursor.executemany("""
        INSERT OR IGNORE INTO lokasyon (konum, raf, kat, oncelik)
        VALUES (?, ?, ?, ?)
    """, gozler)

    # RFID UID tanımlı test paletleri
    ornek_paletler = [
        ("P001", "04A27B1C", 500, None, "BEKLIYOR"),   # Orta -> Z2
        ("P002", "19F83D2A", 1000, None, "BEKLIYOR"),  # Ağır -> Z1
        ("P003", "88C14E90", 100, None, "BEKLIYOR")    # Hafif -> Z3
    ]
    cursor.executemany("""
        INSERT OR IGNORE INTO stok (palet_id, rfid_uid, agirlik_g, konum, durum)
        VALUES (?, ?, ?, ?, ?)
    """, ornek_paletler)

    cursor.execute("""
        INSERT INTO log (kategori, olay, detay)
        VALUES ('SISTEM', 'DB_BASLATILDI', 'RFID destekli 24 raf gözü ve ön kayıtlı paletler oluşturuldu.')
    """)

print("RFID destekli yeni depo.db oluşturuldu.")