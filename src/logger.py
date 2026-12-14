
"""
Modul pencatatan riwayat pertanyaan Tanya NTB.

Supabase digunakan sebagai penyimpanan bersama antara aplikasi
Pengguna dan Admin. CSV lokal digunakan sebagai alternatif
jika Supabase belum dikonfigurasi.
"""

import os
import csv
from datetime import datetime


# =========================================================
# KONFIGURASI CSV
# =========================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_PATH = os.path.join(BASE_DIR, "data", "question_log.csv")

FIELDNAMES = [
    "waktu",
    "pertanyaan",
    "terjawab",
    "skor",
    "sumber"
]


# =========================================================
# KONEKSI SUPABASE
# =========================================================

_supabase_client = None
_supabase_initialized = False

_admin_supabase_client = None
_admin_supabase_initialized = False


def _get_setting(name):
    """Mengambil konfigurasi dari Streamlit Secrets."""

    try:
        import streamlit as st

        value = st.secrets.get(name)

        if value:
            return str(value)

    except Exception:
        pass

    return os.getenv(name)


def _get_supabase(admin=False):
    """Membuat koneksi Supabase untuk Pengguna atau Admin."""

    global _supabase_client, _supabase_initialized
    global _admin_supabase_client, _admin_supabase_initialized

    if admin:
        if _admin_supabase_initialized:
            return _admin_supabase_client

        url = _get_setting("SUPABASE_URL")
        key = _get_setting("SUPABASE_SECRET_KEY")

        if not url or not key:
            _admin_supabase_initialized = True
            return None

        try:
            from supabase import create_client

            _admin_supabase_client = create_client(url, key)
            _admin_supabase_initialized = True
            return _admin_supabase_client

        except Exception as e:
            print(f"Gagal menghubungkan Supabase Admin: {e}")
            _admin_supabase_initialized = True
            return None

    if _supabase_initialized:
        return _supabase_client

    url = _get_setting("SUPABASE_URL")
    key = _get_setting("SUPABASE_KEY")

    if not url or not key:
        _supabase_initialized = True
        return None

    try:
        from supabase import create_client

        _supabase_client = create_client(url, key)
        _supabase_initialized = True
        return _supabase_client

    except Exception as e:
        print(f"Gagal menghubungkan Supabase: {e}")
        _supabase_initialized = True
        return None



# =========================================================
# MENYIMPAN RIWAYAT PERTANYAAN
# =========================================================

def log_question(
    question: str,
    answered: bool,
    score: float,
    source: str = ""
) -> None:
    """Menyimpan riwayat pertanyaan ke Supabase atau CSV."""

    waktu = datetime.now().astimezone().isoformat()

    row = {
        "waktu": waktu,
        "pertanyaan": str(question),
        "terjawab": "Ya" if answered else "Tidak",
        "skor": round(float(score or 0), 3),
        "sumber": str(source or "")
    }

    client = _get_supabase()

    # SIMPAN KE SUPABASE
    if client:
        client.table("question_logs").insert(
            row,
            returning="minimal"
        ).execute()

        return

    # SIMPAN KE CSV JIKA SUPABASE TIDAK DIKONFIGURASI
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

    file_exists = os.path.isfile(LOG_PATH)

    with open(
        LOG_PATH,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=FIELDNAMES
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)


# =========================================================
# MEMBACA RIWAYAT PERTANYAAN
# =========================================================



def read_logs(admin: bool = False) -> list[dict]:
    """Membaca riwayat dari Supabase.

    Admin menggunakan Secret Key khusus.
    Pengguna tetap menggunakan SUPABASE_KEY.
    CSV hanya menjadi cadangan untuk pembacaan biasa.
    """

    try:
        client = _get_supabase(admin=admin)

        if client:
            response = (
                client.table("question_logs")
                .select("*")
                .order("waktu", desc=True)
                .execute()
            )

            return response.data or []

        if admin:
            print("Koneksi Supabase Admin belum tersedia.")
            return []

    except Exception as e:
        print(f"Gagal membaca riwayat dari Supabase: {e}")

        if admin:
            return []

    # CSV hanya digunakan sebagai cadangan untuk pembacaan biasa.
    if not os.path.isfile(LOG_PATH):
        return []

    try:
        with open(
            LOG_PATH,
            "r",
            newline="",
            encoding="utf-8"
        ) as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        return list(reversed(rows))

    except Exception as e:
        print(f"Gagal membaca riwayat dari CSV: {e}")
        return []
