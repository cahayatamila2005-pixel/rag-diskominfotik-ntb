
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


def _get_supabase():
    """Membuat koneksi Supabase."""

    global _supabase_client, _supabase_initialized

    if _supabase_initialized:
        return _supabase_client

    url = _get_setting("SUPABASE_URL")
    key = _get_setting("SUPABASE_KEY")

    if not url or not key:
        _supabase_initialized = True
        return None

    from supabase import create_client

    _supabase_client = create_client(url, key)
    _supabase_initialized = True

    return _supabase_client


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


def read_logs() -> list[dict]:
    """Membaca riwayat dari Supabase, dengan CSV sebagai cadangan."""

    # Coba membaca dari Supabase
    try:
        client = _get_supabase()

        if client:
            response = (
                client.table("question_logs")
                .select("*")
                .order("waktu", desc=True)
                .execute()
            )

            return response.data or []

    except Exception as e:
        print(f"Gagal membaca riwayat dari Supabase: {e}")

    # Jika Supabase tidak tersedia atau mengalami error,
    # gunakan CSV lokal sebagai cadangan.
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
