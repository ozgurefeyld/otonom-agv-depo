import json
import sqlite3
import paho.mqtt.client as mqtt

BROKER_IP = "127.0.0.1"  # Mosquitto aynı bilgisayarda çalıştığı için localhost
BROKER_PORT = 1883
DB_PATH = "depo.db"

# Ağırlık eşikleri ve tolerans (gram)
AGIR_ESIK = 800         # >= 800g -> Z1 (Alt kat)
HAFIF_ESIK = 300        # <= 300g -> Z3 (Üst kat)
AGIRLIK_TOLERANS = 50   # ±50g sapma toleransı


def log_yaz(conn, kategori, olay, detay):
    conn.execute(
        "INSERT INTO log (kategori, olay, detay) VALUES (?, ?, ?)",
        (kategori, olay, detay)
    )


def hedef_kat_belirle(agirlik_g):
    if agirlik_g >= AGIR_ESIK:
        return "Z1"
    elif agirlik_g <= HAFIF_ESIK:
        return "Z3"
    else:
        return "Z2"


def karantina_yayinla(conn, client, sebep, olay_kodu, detay, palet_id=None, rfid_uid=None):
    log_yaz(conn, "KARANTINA", olay_kodu, detay)
    conn.commit()
    karar = {
        "palet_id": palet_id,
        "rfid_uid": rfid_uid,
        "hedef_durak": "A2",
        "hedef_kat": "Z1",
        "konum": "A2",
        "durum": "KARANTINA",
        "sebep": sebep
    }
    client.publish("wms/karar", json.dumps(karar, ensure_ascii=False))
    print(f"[KARANTİNA] {detay}")


def mal_kabul_isle(client, payload):
    """
    Tartı (A1) tarafından gönderilen beklenen JSON formatı:
    {"rfid_uid": "04A27B1C", "agirlik_g": 500}
    """
    ham_uid = payload.get("rfid_uid")
    rfid_uid = str(ham_uid).strip().upper() if ham_uid else None

    olculen_agirlik = payload.get("agirlik_g")
    if olculen_agirlik is not None:
        try:
            olculen_agirlik = int(round(float(olculen_agirlik)))
        except (ValueError, TypeError):
            olculen_agirlik = None

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()

        # 1. Kural: Tartıda ağırlık algılandı ama RFID etiketi okunamadıysa -> KARANTİNA (A2)
        if not rfid_uid:
            sebep = "RFID etiketi okunamadı veya etiketsiz palet"
            karantina_yayinla(
                conn, client, sebep, "RFID_OKUNAMADI",
                f"Bilinmeyen palet ({olculen_agirlik}g) -> A2 ({sebep})"
            )
            return

        # 2. Kural: Okunan RFID UID veritabanında kayıtlı mı?
        cursor.execute(
            "SELECT palet_id, agirlik_g, durum, konum FROM stok WHERE rfid_uid = ?",
            (rfid_uid,)
        )
        kayit = cursor.fetchone()

        if not kayit:
            sebep = f"RFID ({rfid_uid}) sistemde kayıtlı değil"
            gecici_id = f"KAYITSIZ_{rfid_uid}"
            cursor.execute("""
                INSERT OR IGNORE INTO stok (palet_id, rfid_uid, agirlik_g, konum, durum)
                VALUES (?, ?, ?, 'A2', 'KARANTINA')
            """, (gecici_id, rfid_uid, olculen_agirlik))
            karantina_yayinla(
                conn, client, sebep, "KAYITSIZ_RFID",
                f"{rfid_uid} -> A2 ({sebep})",
                palet_id=gecici_id, rfid_uid=rfid_uid
            )
            return

        palet_id, kayitli_agirlik, mevcut_durum, mevcut_konum = kayit

        # 3. Kural: Mükerrer okutma koruması (Palet zaten raftaysa ikinci rafa atama yapma)
        if mevcut_durum == "RAFTA":
            uyari = f"{palet_id} ({rfid_uid}) zaten {mevcut_konum} konumunda rafta!"
            log_yaz(conn, "SISTEM", "MUKERRER_OKUMA", uyari)
            conn.commit()
            print(f"[UYARI] {uyari}")
            return

        # 4. Kural: Ölçülen ağırlık ön kayıtla uyuşuyor mu? (±50g tolerans)
        if olculen_agirlik is not None and kayitli_agirlik is not None:
            if abs(olculen_agirlik - kayitli_agirlik) > AGIRLIK_TOLERANS:
                sebep = f"Ağırlık uyuşmazlığı (Kayıt: {kayitli_agirlik}g, Ölçülen: {olculen_agirlik}g)"
                cursor.execute("""
                    UPDATE stok
                    SET konum = 'A2', durum = 'KARANTINA', guncelleme_zamani = CURRENT_TIMESTAMP
                    WHERE palet_id = ?
                """, (palet_id,))
                karantina_yayinla(
                    conn, client, sebep, "AGIRLIK_UYUSMAZLIGI",
                    f"{palet_id} ({rfid_uid}) -> A2 ({sebep})",
                    palet_id=palet_id, rfid_uid=rfid_uid
                )
                return

        # 5. Kural: Ağırlığa göre kat seç ve A1'e en yakın boş gözü bul
        kullanilacak_agirlik = olculen_agirlik if olculen_agirlik is not None else kayitli_agirlik
        if kullanilacak_agirlik is None:
            sebep = "Palet ağırlık bilgisi eksik"
            cursor.execute("""
                UPDATE stok
                SET konum = 'A2', durum = 'KARANTINA', guncelleme_zamani = CURRENT_TIMESTAMP
                WHERE palet_id = ?
            """, (palet_id,))
            karantina_yayinla(
                conn, client, sebep, "AGIRLIK_EKSIK",
                f"{palet_id} ({rfid_uid}) -> A2 ({sebep})",
                palet_id=palet_id, rfid_uid=rfid_uid
            )
            return

        hedef_kat = hedef_kat_belirle(kullanilacak_agirlik)

        cursor.execute("""
            SELECT konum, raf, kat FROM lokasyon
            WHERE kat = ? AND dolu = 0
            ORDER BY oncelik ASC
            LIMIT 1
        """, (hedef_kat,))
        bos_goz = cursor.fetchone()

        if not bos_goz:
            sebep = f"{hedef_kat} katında boş raf gözü kalmadı"
            cursor.execute("""
                UPDATE stok
                SET konum = 'A2', durum = 'KARANTINA', guncelleme_zamani = CURRENT_TIMESTAMP
                WHERE palet_id = ?
            """, (palet_id,))
            karantina_yayinla(
                conn, client, sebep, "RAF_DOLU",
                f"{palet_id} ({rfid_uid}) -> A2 ({sebep})",
                palet_id=palet_id, rfid_uid=rfid_uid
            )
            return

        # 6. Uygun göz bulundu: Rezerve et, veritabanını kaydet ve araca komut gönder
        hedef_konum, hedef_raf, hedef_kat = bos_goz
        cursor.execute(
            "UPDATE lokasyon SET dolu = 1, palet_id = ? WHERE konum = ?",
            (palet_id, hedef_konum)
        )
        cursor.execute("""
            UPDATE stok
            SET konum = ?, durum = 'RAFTA', guncelleme_zamani = CURRENT_TIMESTAMP
            WHERE palet_id = ?
        """, (hedef_konum, palet_id))

        log_yaz(
            conn, "HAREKET", "YERLESTIRME_KARARI",
            f"{palet_id} [RFID:{rfid_uid}] ({kullanilacak_agirlik}g) -> {hedef_konum}"
        )
        conn.commit()

        karar = {
            "palet_id": palet_id,
            "rfid_uid": rfid_uid,
            "hedef_durak": hedef_raf,
            "hedef_kat": hedef_kat,
            "konum": hedef_konum,
            "durum": "ONAYLANDI",
            "hiz_carpani": 0.7 if hedef_kat == "Z3" else (0.9 if hedef_kat == "Z2" else 1.0) 
        }
        client.publish("wms/karar", json.dumps(karar, ensure_ascii=False))
        print(f"[ONAY] {palet_id} ({kullanilacak_agirlik}g) -> Hedef: {hedef_konum} (Hız: %{int(karar['hiz_carpani'] * 100)})")


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"MQTT Broker'a bağlanıldı (Kod: {reason_code}). Dinleniyor...")
    client.subscribe("wms/mal_kabul")
    client.subscribe("agv/rfid")
    client.subscribe("agv/status")
    client.subscribe("agv/safety")


def on_message(client, userdata, msg):
    topic = msg.topic
    raw_text = msg.payload.decode("utf-8", errors="ignore")
    print(f"\n[GELEN] {topic} -> {raw_text}")

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        print("[HATA] Geçersiz JSON formatı!")
        return

    try:
        if topic == "wms/mal_kabul":
            mal_kabul_isle(client, data)
        elif topic in ("agv/rfid", "agv/status", "agv/safety"):
            kategori = "ALARM" if topic == "agv/safety" else "HAREKET"
            with sqlite3.connect(DB_PATH) as conn:
                log_yaz(conn, kategori, topic.upper(), json.dumps(data, ensure_ascii=False))
                conn.commit()
    except Exception as e:
        print(f"[SİSTEM HATASI] İşlem sırasında hata oluştu: {e}")


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER_IP, BROKER_PORT, 60)
client.loop_forever()