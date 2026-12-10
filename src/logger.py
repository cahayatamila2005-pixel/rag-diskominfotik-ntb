
"""
Modul pencatatan riwayat pertanyaan Tanya NTB.

Menggunakan Supabase untuk penyimpanan bersama antara aplikasi Pengguna
dan Admin. Jika Supabase belum dikonfigurasi, menggunakan CSV lokal.
"""

import os
import csv
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_PATH = os.path.join(BASE_DIR, "data", "question_log.csv")

FIELDNAMES = ["waktu", "pertanyaan", "terjawab", "skor", "sumber"]

_supabase_client = None
_supabase_initialized = False


def _get_setting(name):
    """Mengambil konfigurasi dari Streamlit Secrets atau environment."""
    try:
        import streamlit as st
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass

    return os.getenv(name)


def _get_supabase():
    """Membuat koneksi Supabase jika URL dan key tersedia."""
    global _supabase_client, _supabase_initialized

    if _supabase_initialized:
        return _supabase_client

    _supabase_initialized = True

    url = _get_setting("SUPABASE_URL")
    key = _get_setting("SUPABASE_KEY")

    if not url or not key:
        return None

    from supabase import create_client

    _supabase_client = create_client(url, key)
    return _supabase_client


def log_question(
    question: str,
    answered: bool,
    score: float,
    source: str = ""
) -> None:
    """Menyimpan pertanyaan ke Supabase atau CSV lokal."""

    waktu = datetime.now().astimezone().isoformat()

    row = {
        "waktu": waktu,
        "pertanyaan": str(question),
        "terjawab": "Ya" if answered else "Tidak",
        "skor": round(float(score or 0), 3),
        "sumber": str(source or ""),
    }

    client = _get_supabase()

    if client:
        client.table("question_logs").insert(row).execute()
        return

    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

    file_exists = os.path.isfile(LOG_PATH)

    with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)


def read_logs() -> list[dict]:
    """Membaca riwayat pertanyaan dengan urutan terbaru terlebih dahulu."""

    client = _get_supabase()

    if client:
        response = (
            client.table("question_logs")
            .select("*")
            .order("waktu", desc=True)
            .execute()
        )
        return response.data or []

    if not os.path.isfile(LOG_PATH):
        return []

    with open(LOG_PATH, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    return list(reversed(rows))
