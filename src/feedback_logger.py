
"""
Modul pencatatan feedback warga Tanya NTB.

Supabase digunakan sebagai penyimpanan bersama antara
halaman Pengguna dan Admin.
"""

import os
import streamlit as st
from supabase import create_client


_supabase_client = None
_supabase_initialized = False


def _get_setting(name):
    """Mengambil konfigurasi dari Streamlit Secrets."""

    try:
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

    try:
        _supabase_client = create_client(url, key)
        _supabase_initialized = True
        return _supabase_client

    except Exception as e:
        print(f"Gagal menghubungkan ke Supabase: {e}")
        _supabase_initialized = True
        return None


def log_feedback(
    question: str,
    answer_snippet: str,
    feedback: str
) -> bool:
    """Menyimpan feedback warga ke Supabase."""

    if feedback not in ("like", "dislike"):
        raise ValueError("Jenis feedback tidak valid.")

    client = _get_supabase()

    if client is None:
        raise RuntimeError("Koneksi Supabase belum tersedia.")

    row = {
        "pertanyaan": str(question),
        "jawaban_singkat": str(answer_snippet)[:200],
        "feedback": feedback
    }

    client.table("feedback_logs").insert(
        row,
        returning="minimal"
    ).execute()

    return True


def read_feedback_logs() -> list[dict]:
    """Membaca feedback terbaru dari Supabase dengan aman."""

    try:
        client = _get_supabase()

        if client is None:
            return []

        response = (
            client.table("feedback_logs")
            .select("*")
            .order("waktu", desc=True)
            .execute()
        )

        return response.data or []

    except Exception as e:
        print(f"Gagal membaca feedback dari Supabase: {e}")
        return []
