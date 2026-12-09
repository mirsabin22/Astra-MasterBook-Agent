import os, sqlite3, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = os.environ.get("MB_DB") or str(ROOT / "masterbook_agent.db")
OWNER = "Ronny"
MD = "DAM"  # main dealer yang sudah ada di tabel main_dealers

WITA = timezone(timedelta(hours=8))
today = datetime.now(WITA).date()
def d(n): return (today + timedelta(days=n)).isoformat()
now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

# (nama, kota, provinsi, wa, telp, status, catatan, next_fu)  status None = belum ada FU
ROWS = [
 ("Dealer Dummy Medan 1", "Kota Medan", "Sumatera Utara", "081200000001", "061-0000001", None, "", None),
 ("Dealer Dummy Medan 2", "Kota Medan", "Sumatera Utara", "081200000002", None, "SUDAH_DIHUBUNGI", "Sudah telepon, minta kirim penawaran", d(-2)),
 ("Dealer Dummy Binjai", "Kota Binjai", "Sumatera Utara", None, "061-0000003", "MENUNGGU_RESPONS", "Menunggu balasan WA", d(0)),
 ("Dealer Dummy Pekanbaru", "Kota Pekanbaru", "Riau", "081200000004", "0761-000004", "TERTARIK", "Tertarik paket Messaging", d(3)),
 ("Dealer Dummy Dumai", "Kota Dumai", "Riau", None, None, None, "", None),
 ("Dealer Dummy Batam", "Kota Batam", "Kepulauan Riau", "081200000006", None, "SUDAH_DIHUBUNGI", "Kontak PIC sudah didapat", d(-5)),
 ("Dealer Dummy Tanjung Pinang", "Kota Tanjung Pinang", "Kepulauan Riau", None, "0771-000007", "BELUM_FU", "", None),
 ("Dealer Dummy Bandung", "Kota Bandung", "Jawa Barat", "081200000008", "022-0000008", "WON", "Deal, kontrak sudah ditandatangani", None),
 ("Dealer Dummy Bekasi", "Kota Bekasi", "Jawa Barat", "081200000009", None, "TIDAK_POTENSIAL", "Outlet sudah tutup", None),
 ("Dealer Dummy Bogor", "Kota Bogor", "Jawa Barat", None, None, "MENUNGGU_RESPONS", "Menunggu approval pimpinan", d(7)),
 ("Dealer Dummy Makassar 1", "Kota Makassar", "Sulawesi Selatan", "081200000011", "0411-000011", "TERTARIK", "Minta demo minggu depan", d(8)),
 ("Dealer Dummy Makassar 2", "Kota Makassar", "Sulawesi Selatan", "081200000012", None, None, "", None),
 ("Dealer Dummy Gowa", "Kabupaten Gowa", "Sulawesi Selatan", None, "0411-000013", "SUDAH_DIHUBUNGI", "Telepon belum diangkat", d(-1)),
 ("Dealer Dummy Palopo", "Kota Palopo", "Sulawesi Selatan", None, None, None, "", None),
 ("Dealer Dummy Parepare", "Kota Parepare", "Sulawesi Selatan", "081200000015", None, "MENUNGGU_RESPONS", "Kirim quotation lewat email", d(2)),
]

def seed(c):
    for i, (nm, city, prov, wa, tel, st, note, nxt) in enumerate(ROWS, 1):
        oid = f"dummy:ronny{i:02d}"
        c.execute("INSERT OR REPLACE INTO outlets (id,name,main_dealer_code,address,city,province,services,whatsapp,phone) VALUES (?,?,?,?,?,?,?,?,?)",
                  (oid, f"[DUMMY] {nm}", MD, f"Jl. Contoh No. {i}, {city}", city, prov, '["H1"]', wa, tel))
        c.execute("INSERT OR REPLACE INTO outlet_scope (outlet_id,main_dealer_code,sales_owner) VALUES (?,?,?)", (oid, MD, OWNER))
        if st:
            c.execute("INSERT INTO followup_current (outlet_id,sales_owner,status,note,next_followup,version,updated_at,created_at,actor,source) VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (oid, OWNER, st, note, nxt, 1, now_utc, now_utc, "seed", "seed"))

def hapus(c):
    c.execute("DELETE FROM followup_history WHERE outlet_id LIKE 'dummy:%'")
    c.execute("DELETE FROM followup_current WHERE outlet_id LIKE 'dummy:%'")
    c.execute("DELETE FROM outlet_scope WHERE outlet_id LIKE 'dummy:%'")
    c.execute("DELETE FROM outlets WHERE id LIKE 'dummy:%'")

conn = sqlite3.connect(DB)
c = conn.cursor()
hapus(c)  # selalu bersihkan dulu agar bisa dijalankan ulang
if "--hapus" not in sys.argv:
    seed(c)
conn.commit()
print("selesai:", "dummy dihapus" if "--hapus" in sys.argv else f"{len(ROWS)} outlet dummy untuk {OWNER}")