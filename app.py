"""Countdown Hari Penting - aplikasi hitung mundur kegiatan/ujian (Streamlit)."""

import html
import json
import os
import tempfile
import uuid
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

# ----------------------------------------------------------------------------
# Konfigurasi
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Countdown Hari Penting by virda",
    page_icon="⏳",
    layout="wide",
)

TZ = ZoneInfo("Asia/Jakarta")
DATA_FILE = Path(__file__).resolve().with_name("events.json")
DATETIME_FMT = "%Y-%m-%dT%H:%M"

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

CSS = """
<style>
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }
header[data-testid="stHeader"] { background: transparent; }

.app-hero {
    background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 60%, #60A5FA 100%);
    color: #FFFFFF;
    border-radius: 20px;
    padding: 28px 32px;
    margin-bottom: 20px;
    box-shadow: 0 10px 30px rgba(37, 99, 235, 0.25);
}
.app-hero h1 { margin: 0; font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; color: #FFFFFF; padding: 0; }
.app-hero p { margin: 6px 0 0 0; opacity: 0.9; font-size: 1rem; }
.app-clock { margin-top: 14px; display: inline-block; background: rgba(255,255,255,0.16);
    border-radius: 999px; padding: 6px 14px; font-size: 0.9rem; font-weight: 600; }

.stat-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 20px; }
.stat { background: #FFFFFF; border: 1px solid #DBE7FB; border-radius: 16px; padding: 14px 18px; }
.stat .num { font-size: 1.8rem; font-weight: 800; color: #1D4ED8; line-height: 1.1; }
.stat .lbl { font-size: 0.8rem; color: #64748B; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 600; }

.cd-card { border-radius: 20px; padding: 20px; margin-bottom: 8px; }
.cd-upcoming { background: linear-gradient(135deg, #1D4ED8, #3B82F6); color: #FFFFFF;
    box-shadow: 0 8px 22px rgba(37, 99, 235, 0.25); }
.cd-today { background: linear-gradient(135deg, #0F2A6B, #1E40AF); color: #FFFFFF;
    box-shadow: 0 8px 22px rgba(15, 42, 107, 0.35); }
.cd-past { background: #FFFFFF; color: #475569; border: 1px solid #DBE7FB; }

.cd-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.cd-badge { font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
    padding: 4px 10px; border-radius: 999px; background: rgba(255,255,255,0.2); }
.cd-today .cd-badge { background: #FBBF24; color: #1E293B; }
.cd-past .cd-badge { background: #E2E8F0; color: #475569; }
.cd-date { font-size: 0.8rem; opacity: 0.85; }
.cd-name { font-size: 1.25rem; font-weight: 700; margin: 14px 0 14px 0; line-height: 1.25; word-break: break-word; }

.cd-units { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.cd-unit { background: rgba(255,255,255,0.16); border-radius: 12px; padding: 10px 4px; text-align: center; }
.cd-past .cd-unit { background: #EEF4FF; }
.cd-num { font-size: 1.6rem; font-weight: 800; line-height: 1.1; font-variant-numeric: tabular-nums; }
.cd-past .cd-num { color: #1E3A8A; }
.cd-lbl { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.06em; opacity: 0.85; margin-top: 2px; }
.cd-foot { margin-top: 12px; font-size: 0.8rem; opacity: 0.85; }

div.stButton > button, div[data-testid="stFormSubmitButton"] > button { width: 100%; border-radius: 12px; font-weight: 600; }
div[data-testid="stFormSubmitButton"] > button { background: #2563EB; color: #FFFFFF; border: none; }
div[data-testid="stFormSubmitButton"] > button:hover { background: #1D4ED8; color: #FFFFFF; }

@media (max-width: 640px) {
    .app-hero { padding: 20px; }
    .app-hero h1 { font-size: 1.5rem; }
    .stat .num { font-size: 1.4rem; }
    .cd-num { font-size: 1.35rem; }
}
</style>
"""


# ----------------------------------------------------------------------------
# Penyimpanan data (file JSON lokal)
# ----------------------------------------------------------------------------
def load_events() -> list:
    """Baca daftar kegiatan dari events.json. Kembalikan list kosong jika gagal."""
    if not DATA_FILE.exists():
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []

    valid = []
    for item in data:
        if not isinstance(item, dict):
            continue
        if not all(k in item for k in ("id", "name", "target")):
            continue
        try:
            datetime.strptime(item["target"], DATETIME_FMT)
        except (ValueError, TypeError):
            continue
        valid.append(item)
    return valid


def save_events(events: list) -> None:
    """Simpan secara atomik agar file tidak rusak bila proses terhenti."""
    fd, tmp_path = tempfile.mkstemp(dir=str(DATA_FILE.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(events, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, DATA_FILE)
    except OSError:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def add_event(name: str, target: datetime) -> None:
    events = load_events()
    events.append(
        {
            "id": uuid.uuid4().hex,
            "name": name,
            "target": target.strftime(DATETIME_FMT),
        }
    )
    save_events(events)


def delete_event(event_id: str) -> None:
    events = [e for e in load_events() if e["id"] != event_id]
    save_events(events)


# ----------------------------------------------------------------------------
# Utilitas waktu
# ----------------------------------------------------------------------------
def now_jakarta() -> datetime:
    return datetime.now(TZ)


def parse_target(value: str) -> datetime:
    return datetime.strptime(value, DATETIME_FMT).replace(tzinfo=TZ)


def split_seconds(total: int):
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    return days, hours, minutes, seconds


def format_tanggal(dt: datetime) -> str:
    return f"{HARI[dt.weekday()]}, {dt.day} {BULAN[dt.month - 1]} {dt.year} • {dt:%H:%M} WIB"


def evaluate(event: dict, now: datetime) -> dict:
    """Hitung status dan sisa/selisih waktu untuk satu kegiatan."""
    target = parse_target(event["target"])
    delta = (target - now).total_seconds()

    if delta > 0:
        status = "Hari ini" if target.date() == now.date() else "Akan datang"
    else:
        status = "Sudah lewat"

    d, h, m, s = split_seconds(int(abs(delta)))
    return {
        "id": event["id"],
        "name": event["name"],
        "target": target,
        "delta": delta,
        "status": status,
        "units": (d, h, m, s),
    }


# ----------------------------------------------------------------------------
# Tampilan
# ----------------------------------------------------------------------------
def card_html(info: dict) -> str:
    css_class = {
        "Akan datang": "cd-upcoming",
        "Hari ini": "cd-today",
        "Sudah lewat": "cd-past",
    }[info["status"]]

    d, h, m, s = info["units"]
    foot = "Telah berlalu sejak waktu kegiatan" if info["status"] == "Sudah lewat" else "Menuju waktu kegiatan"
    name = html.escape(info["name"])

    units = "".join(
        f'<div class="cd-unit"><div class="cd-num">{value:02d}</div><div class="cd-lbl">{label}</div></div>'
        for value, label in ((d, "Hari"), (h, "Jam"), (m, "Menit"), (s, "Detik"))
    )
    return (
        f'<div class="cd-card {css_class}">'
        f'<div class="cd-top"><span class="cd-badge">{info["status"]}</span>'
        f'<span class="cd-date">{format_tanggal(info["target"])}</span></div>'
        f'<div class="cd-name">{name}</div>'
        f'<div class="cd-units">{units}</div>'
        f'<div class="cd-foot">{foot}</div>'
        f"</div>"
    )


def render_header() -> None:
    st.markdown(
        '<div class="app-hero">'
        "<h1>⏳ Countdown Hari Penting</h1>"
        "<p>Pantau hari penting dan ujianmu dengan hitung mundur otomatis by virda.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_form() -> None:
    with st.container(border=True):
        st.subheader("Tambah kegiatan")
        with st.form("form_tambah", clear_on_submit=True):
            name = st.text_input(
                "Nama kegiatan atau ujian",
                placeholder="Contoh: Ujian Akhir Semester",
                max_chars=80,
            )
            col_date, col_time = st.columns(2)
            with col_date:
                chosen_date = st.date_input("Tanggal", value=now_jakarta().date(), format="DD/MM/YYYY")
            with col_time:
                chosen_time = st.time_input("Waktu (WIB)", value=dtime(9, 0), step=300)
            submitted = st.form_submit_button("➕ Tambah kegiatan")

        if submitted:
            clean_name = name.strip()
            if not clean_name:
                st.warning("Nama kegiatan tidak boleh kosong.")
            else:
                target = datetime.combine(chosen_date, chosen_time)
                try:
                    add_event(clean_name, target)
                    st.success(f"Kegiatan “{clean_name}” berhasil ditambahkan.")
                except OSError:
                    st.error("Gagal menyimpan data. Periksa izin tulis folder aplikasi.")


@st.fragment(run_every=1)
def render_dashboard() -> None:
    """Bagian ini dimuat ulang tiap detik sehingga hitung mundur berjalan otomatis."""
    now = now_jakarta()
    infos = [evaluate(e, now) for e in load_events()]

    # Urutan: yang akan datang (terdekat dulu), lalu yang sudah lewat (terbaru dulu)
    infos.sort(key=lambda i: (0, i["delta"]) if i["delta"] > 0 else (1, -i["delta"]))

    total = len(infos)
    upcoming = sum(1 for i in infos if i["status"] == "Akan datang")
    today = sum(1 for i in infos if i["status"] == "Hari ini")
    past = sum(1 for i in infos if i["status"] == "Sudah lewat")

    st.markdown(
        f'<div class="app-clock">🕒 {format_tanggal(now)} (Asia/Jakarta) • {now:%H:%M:%S}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="stat-row">'
        f'<div class="stat"><div class="num">{total}</div><div class="lbl">Total kegiatan</div></div>'
        f'<div class="stat"><div class="num">{upcoming + today}</div><div class="lbl">Akan datang / hari ini</div></div>'
        f'<div class="stat"><div class="num">{past}</div><div class="lbl">Sudah lewat</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.subheader("Daftar kegiatan")
    if not infos:
        st.info("Belum ada kegiatan. Tambahkan kegiatan pertamamu di atas.")
        return

    per_row = 3
    for start in range(0, len(infos), per_row):
        chunk = infos[start:start + per_row]
        cols = st.columns(per_row)
        for col, info in zip(cols, chunk):
            with col:
                st.markdown(card_html(info), unsafe_allow_html=True)
                st.button(
                    "🗑️ Hapus",
                    key=f"hapus_{info['id']}",
                    on_click=delete_event,
                    args=(info["id"],),
                )


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    render_header()
    render_form()
    render_dashboard()


main()