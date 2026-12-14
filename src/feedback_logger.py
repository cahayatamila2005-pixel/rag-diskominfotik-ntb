
"""
Modul pencatatan feedback warga Tanya NTB.

Pengguna menyimpan feedback menggunakan SUPABASE_KEY.
Admin membaca feedback menggunakan SUPABASE_SECRET_KEY.
"""

import os
import streamlit as st
from supabase import create_client


_supabase_client = None
_supabase_initialized = False

_admin_supabase_client = None
_admin_supabase_initialized = False


def _get_setting(name):
    """Mengambil konfigurasi dari Streamlit Secrets."""

    try:
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass

    return os.getenv(name)



def _get_supabase(admin=False):
    """Membuat koneksi Supabase Pengguna atau Admin."""

    global _supabase_client, _supabase_initialized
    global _admin_supabase_client, _admin_supabase_initialized

    # =====================================================
    # KONEKSI KHUSUS ADMIN (MENGGUNAKAN SECRET KEY)
    # =====================================================
    if admin:
        if _admin_supabase_initialized:
            return _admin_supabase_client

        url = _get_setting("SUPABASE_URL")
        key = _get_setting("SUPABASE_SECRET_KEY")

        print(
            "KONFIGURASI SUPABASE ADMIN:",
            "URL tersedia =", bool(url),
            "| SECRET KEY tersedia =", bool(key)
        )

        if not url or not key:
            _admin_supabase_initialized = True
            return None

        try:
            _admin_supabase_client = create_client(url, key)
            _admin_supabase_initialized = True
            print("Koneksi Supabase Admin berhasil dibuat.")
            return _admin_supabase_client

        except Exception as e:
            print(f"Gagal menghubungkan Supabase Admin: {e}")
            _admin_supabase_initialized = True
            return None

    # =====================================================
    # KONEKSI PENGGUNA (MENGGUNAKAN ANON/PUBLISHABLE KEY)
    # =====================================================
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
        print(f"Gagal menghubungkan Supabase: {e}")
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
def read_feedback_logs(admin=False) -> list[dict]:
    """Membaca feedback dari Supabase dan menampilkan error jika gagal."""

    try:
        client = _get_supabase(admin=admin)

        if client is None:
            pesan = (
                "Koneksi Supabase Admin tidak tersedia. "
                "Periksa SUPABASE_URL dan SUPABASE_SECRET_KEY "
                "pada Streamlit Secrets aplikasi Admin."
                if admin
                else "Koneksi Supabase Pengguna tidak tersedia."
            )
            print(pesan)
            st.error(pesan)
            return []

        response = (
            client.table("feedback_logs")
            .select("*")
            .order("waktu", desc=True)
            .execute()
        )

        data = response.data or []
        print(f"Berhasil membaca {len(data)} feedback dari Supabase.")
        return data

    except Exception as e:
        pesan = (
            f"Gagal membaca feedback dari Supabase: "
            f"{type(e).__name__}: {e}"
        )
        print(pesan)
        st.error(pesan)
        return []
