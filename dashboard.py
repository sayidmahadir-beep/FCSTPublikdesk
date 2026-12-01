import base64
import datetime
import io
import os
import sqlite3
import textwrap
import re
import tempfile
import sys
import importlib.util
import requests
import xml.etree.ElementTree as ET
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import streamlit as st

# =========================================================================
# DATA CONSTANTS & PRESETS (6 KABUPATEN/KOTA GORONTALO)
# =========================================================================
WILAYAH_BMKG_GORONTALO = {
    "Tibawa (Djalaluddin / Stamet)": "75.01.03.2001",
    "Limboto (Kab. Gorontalo)": "75.01.01.1001",
    "Kota Selatan (Kota Gorontalo)": "75.71.01.1001",
    "Kabila (Bone Bolango)": "75.03.01.1001",
    "Tilamuta (Boalemo)": "75.02.01.2001",
    "Marisa (Pohuwato)": "75.04.01.2001",
    "Kwandang (Gorontalo Utara)": "75.05.01.2001"
}

DAFTAR_FORECASTER = [
    "Arimi Pratiwi Gani, S.Tr", "Frankie Rizky Stevent, S.Tr. Met",
    "Hani Setyaning Rahayu, S.Tr Met", "Naufal Pramudya Irawan, S.Tr Met",
    "Nike Noermasari, S.Tr", "Rinaldi, S.Tr Met", "Riri Febriani, S.Tr Met",
    "Roni Ridwan Bandani, S.Kom", "Sayid Mahadir, S.Tr", "Supandi Nikolas, S.Tr Met",
    "Virginia Rumimpunu, S.Tr", "Wisnu Wijaksana, S.Tr Met"
]

DAFTAR_KEPALA = ["Satria Topan Primadi, S.Si.", "Fitri, S.Tr."]

DAFTAR_WILAYAH = [
    "Kab. Pohuwato", "Kab. Boalemo", "Kab. Gorontalo",
    "Kab. Gorontalo Utara", "Kab. Bone Bolango", "Kota Gorontalo"
]

KONDISI_CUACA_OPSI = [
    "Cerah", "Cerah Berawan", "Berawan", "Berawan Tebal",
    "Udara Kabur", "Kabut",
    "Hujan Ringan", "Hujan Sedang", "Hujan Lebat", "Hujan Petir"
]

# Kandidat file background yang tersimpan di repositori GitHub
BG_CANDIDATES_HARIAN = ("bg_cuaca_harian.png", "bg_harian.png", "bg_cuaca_harian.jpg", "bg_harian.jpg")
BG_CANDIDATES_ESOK = ("bg_cuaca_esok.png", "bg_esok.png", "bg_cuaca_esok.jpg", "bg_esok.jpg", "bg_cuaca_harian.png", "bg_harian.png")
BG_CANDIDATES_KHUSUS = ("bg_cuaca_khusus.png", "bg_khusus.png", "bg_cuaca_khusus.jpg", "bg_khusus.jpg")
BG_CANDIDATES_EVENT = ("bg_cuaca_event.png", "bg_event.png", "bg_cuaca_event.jpg", "bg_event.jpg", "bg_cuaca_khusus.png", "bg_khusus.png")
BG_CANDIDATES_3HARIAN = ("bg_cuaca_3harian.png", "bg_3harian.png", "bg_cuaca_3harian.jpg", "bg_3harian.jpg")

PRESET_EVENT_TAHUNAN = {
    "Custom / Event Baru": {
        "judul": "Event Tahunan Provinsi Gorontalo",
        "lokasi": [
            {"nama": "Lapangan Taruna Remaja", "wilayah_api": "Kota Selatan (Kota Gorontalo)"},
            {"nama": "Bandara Djalaluddin Gorontalo", "wilayah_api": "Tibawa (Djalaluddin / Stamet)"}
        ]
    },
    "Gorontalo Karnaval Karawo": {
        "judul": "Gorontalo Karnaval Karawo",
        "lokasi": [
            {"nama": "Simpang Lima / Pusat Kota Gorontalo", "wilayah_api": "Kota Selatan (Kota Gorontalo)"},
            {"nama": "Lapangan Taruna Remaja", "wilayah_api": "Kota Selatan (Kota Gorontalo)"}
        ]
    },
    "Festival Pesona Danau Limboto": {
        "judul": "Festival Pesona Danau Limboto",
        "lokasi": [
            {"nama": "Pentadio Resort / Danau Limboto", "wilayah_api": "Limboto (Kab. Gorontalo)"},
            {"nama": "Menara Keagungan Limboto", "wilayah_api": "Limboto (Kab. Gorontalo)"}
        ]
    },
    "Tradisi Malam Tumbilotohe": {
        "judul": "Tradisi Malam Tumbilotohe",
        "lokasi": [
            {"nama": "Kota Gorontalo", "wilayah_api": "Kota Selatan (Kota Gorontalo)"},
            {"nama": "Limboto (Kab. Gorontalo)", "wilayah_api": "Limboto (Kab. Gorontalo)"},
            {"nama": "Kabila (Bone Bolango)", "wilayah_api": "Kabila (Bone Bolango)"}
        ]
    },
    "Hari Patriotik 23 Januari Gorontalo": {
        "judul": "Peringatan Hari Patriotik 23 Januari",
        "lokasi": [
            {"nama": "Rumah Dinas Gubernur / Kota Gorontalo", "wilayah_api": "Kota Selatan (Kota Gorontalo)"},
            {"nama": "Makam Pahlawan Nani Wartabone", "wilayah_api": "Kabila (Bone Bolango)"}
        ]
    },
    "Festival Pesona Pulo Cinta & Boalemo": {
        "judul": "Festival Pesona Pulo Cinta",
        "lokasi": [
            {"nama": "Pulo Cinta / Patoameme", "wilayah_api": "Tilamuta (Boalemo)"},
            {"nama": "Pantai Bolihutuo", "wilayah_api": "Tilamuta (Boalemo)"}
        ]
    },
    "Posko Angkutan Lebaran / Nataru": {
        "judul": "Posko Terpadu Angkutan Lebaran / Nataru",
        "lokasi": [
            {"nama": "Bandara Djalaluddin Gorontalo", "wilayah_api": "Tibawa (Djalaluddin / Stamet)"},
            {"nama": "Pelabuhan Penyeberangan Gorontalo", "wilayah_api": "Kota Selatan (Kota Gorontalo)"},
            {"nama": "Pelabuhan Kwandang", "wilayah_api": "Kwandang (Gorontalo Utara)"}
        ]
    }
}

PRESET_NARASI_3H = {
    "Kondusif (Labilitas Lemah)": (
        "Dinamika atmosfer menunjukkan bahwa kondisi labilitas atmosfer lokal di wilayah Gorontalo cenderung fluktuatif "
        "dengan kelembapan udara relatif kering. Potensi pertumbuhan awan konvektif terpantau minim di sebagian besar wilayah."
    ),
    "Labilitas Lokal Kuat": (
        "Kondisi labilitas atmosfer lokal skala kuat didukung oleh adanya kelembapan udara yang basah di lapisan bawah hingga menengah. "
        "Hal ini berkontribusi signifikan pada peningkatan potensi pembentukan awan hujan disertai kilat/petir."
    ),
    "Konvergensi / Belokan Angin": (
        "Terpantau adanya daerah konvergensi (penumpukan massa udara) dan belokan angin di sekitar wilayah Provinsi Gorontalo. "
        "Kondisi ini meningkatkan potensi pertumbuhan awan Cumulonimbus secara konvektif lokal."
    ),
    "Aktivitas Gelombang MJO / Ekuatorial": (
        "Aktivitas gelombang atmosfer MJO / Ekuatorial yang aktif di wilayah Indonesia bagian utara memberikan suplai uap air melimpah, "
        "yang memicu pembentukan awan hujan skala konvektif di wilayah Gorontalo."
    ),
}

# URL STREAMING INDERAJA & CITRA GAMBAR BMKG
URL_RSS_CAP_NOWCAST = "https://www.bmkg.go.id/alerts/nowcast/id/rss.xml"
URL_GEO_10MIN_TXT = "https://inderaja.bmkg.go.id/IMAGE/GEOHOTSPOT/H08_GH_Indonesia.txt"
URL_GEO_24JAM_TXT = "https://inderaja.bmkg.go.id/IMAGE/GEOHOTSPOT/H08_GH_Indonesia_accuh24.txt"

IMG_POLAR_BMKG = "https://www.bmkg.go.id/cuaca/satelit/polar-hotspot/27"
IMG_GEO_10MIN = "https://inderaja.bmkg.go.id/IMAGE/GEOHOTSPOT/H08_GH_Gorontalo.png"
IMG_GEO_24JAM = "https://inderaja.bmkg.go.id/IMAGE/GEOHOTSPOT/H08_GH_Gorontalo_accuh24.png"

# =========================================================================
# HELPER BACKGROUND GITHUB & FONT
# =========================================================================
LANCZOS_RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS

def muat_font(font_name, size, fallback_path):
    try:
        return ImageFont.truetype(font_name, size)
    except Exception:
        try:
            return ImageFont.truetype(fallback_path, size)
        except Exception:
            return ImageFont.load_default()

@st.cache_data(ttl=3600, show_spinner=False)
def _unduh_background_github(raw_base_url, filename):
    """Unduh background dari GitHub raw; raw_base_url diisi melalui env/secrets."""
    try:
        url = f"{raw_base_url.rstrip('/')}/{filename.lstrip('/')}"
        response = requests.get(url, timeout=12)
        response.raise_for_status()
        Image.open(io.BytesIO(response.content)).verify()
        return response.content
    except Exception:
        return None


def cari_file_background_github(bg_candidates):
    """Cari background lokal; jika tidak ada, unduh dari GitHub Raw yang dikonfigurasi."""
    if isinstance(bg_candidates, str):
        bg_candidates = (bg_candidates,)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(base_dir)
    search_dirs = [
        os.getcwd(), base_dir, parent_dir,
        os.path.join(os.getcwd(), "assets"), os.path.join(os.getcwd(), "images"),
        os.path.join(base_dir, "assets"), os.path.join(base_dir, "images")
    ]

    for fname in bg_candidates:
        for directory in search_dirs:
            full_path = os.path.join(directory, fname)
            if os.path.isfile(full_path):
                return full_path

    # Contoh konfigurasi: https://raw.githubusercontent.com/OWNER/REPO/BRANCH
    raw_base = os.getenv("BMKG_GITHUB_RAW_BASE", "").strip()
    if not raw_base:
        try:
            raw_base = str(st.secrets.get("BMKG_GITHUB_RAW_BASE", "")).strip()
        except Exception:
            raw_base = ""

    if raw_base:
        for fname in bg_candidates:
            content = _unduh_background_github(raw_base, fname)
            if content:
                cache_dir = os.path.join(tempfile.gettempdir(), "bmkg_gorontalo_assets")
                os.makedirs(cache_dir, exist_ok=True)
                target = os.path.join(cache_dir, os.path.basename(fname))
                with open(target, "wb") as f:
                    f.write(content)
                return target
    return None

def muat_background(bg_candidates, width, height, custom_bg_bytes=None):
    """Memuat background dari upload manual (jika diaktifkan & diunggah), lalu otomatis dari GitHub."""
    if custom_bg_bytes:
        try:
            return Image.open(io.BytesIO(custom_bg_bytes)).convert("RGBA").resize((width, height), LANCZOS_RESAMPLE)
        except Exception:
            pass

    found_path = cari_file_background_github(bg_candidates)
    if found_path:
        try:
            return Image.open(found_path).convert("RGBA").resize((width, height), LANCZOS_RESAMPLE)
        except Exception:
            pass

    return Image.new("RGBA", (width, height), (15, 23, 42, 255))

# =========================================================================
# 🎨 GENERATOR IKON CUACA & PARAMETER 3D VOLUMETRIK (SUPERSAMPLED PILLOW)
# =========================================================================
def _draw_3d_sun(draw, cx, cy, r, scale=3):
    # Outer soft aura
    for step in range(5, 0, -1):
        alpha = int(28 * (6 - step))
        rr = r + step * 5 * scale
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(253, 224, 71, alpha))

    # 3D Sun rays (golden beveled triangles/pills)
    import math
    for i in range(12):
        ang = math.radians(i * 30)
        x1 = cx + math.cos(ang) * (r + 5 * scale)
        y1 = cy + math.sin(ang) * (r + 5 * scale)
        x2 = cx + math.cos(ang) * (r + 14 * scale)
        y2 = cy + math.sin(ang) * (r + 14 * scale)
        draw.line([(x1, y1), (x2, y2)], fill=(251, 191, 36, 235), width=max(2, 4 * scale))

    # Base warm orange-amber sphere
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(245, 158, 11, 255))
    # Mid golden sphere shifted top-left for 3D volume
    r2 = int(r * 0.88)
    off = int(r * 0.09)
    draw.ellipse([cx - off - r2, cy - off - r2, cx - off + r2, cy - off + r2], fill=(251, 191, 36, 255))
    # Bright yellow inner core
    r3 = int(r * 0.68)
    off2 = int(r * 0.16)
    draw.ellipse([cx - off2 - r3, cy - off2 - r3, cx - off2 + r3, cy - off2 + r3], fill=(254, 240, 138, 255))
    # Glossy specular highlight
    rx, ry = int(r * 0.30), int(r * 0.18)
    hx, hy = cx - int(r * 0.32), cy - int(r * 0.34)
    draw.ellipse([hx - rx, hy - ry, hx + rx, hy + ry], fill=(255, 255, 255, 210))

def _draw_3d_cloud(draw, x, y, w, h, dark=False, scale=3):
    # Soft drop shadow underneath cloud
    sh_off = 5 * scale
    shadow_col = (15, 23, 42, 75)
    draw.rounded_rectangle([x + 6 * scale, y + h * 0.45 + sh_off, x + w - 4 * scale, y + h + sh_off], radius=int(h * 0.32), fill=shadow_col)

    if dark:
        base_col = (71, 85, 105, 255)      # Slate-600
        mid_col = (100, 116, 139, 255)    # Slate-500
        top_col = (148, 163, 184, 255)    # Slate-400
        rim_col = (203, 213, 225, 190)
    else:
        base_col = (186, 204, 224, 255)   # Cool 3D shadow underside
        mid_col = (232, 242, 252, 255)    # Soft sky-white body
        top_col = (255, 255, 255, 255)    # Bright white upper volume
        rim_col = (255, 255, 255, 240)

    # Cloud puff geometry (left puff, center-high puff, right puff, base)
    puffs = [
        (x + w * 0.27, y + h * 0.56, w * 0.24),
        (x + w * 0.52, y + h * 0.40, w * 0.30),
        (x + w * 0.75, y + h * 0.58, w * 0.22),
    ]

    # Layer 1: Bottom 3D shaded silhouette
    draw.rounded_rectangle([x + w * 0.06, y + h * 0.46, x + w * 0.94, y + h * 0.90], radius=int(h * 0.24), fill=base_col)
    for px, py, pr in puffs:
        draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=base_col)

    # Layer 2: Mid volumetric body shifted slightly up-left
    shift_y = 3 * scale
    draw.rounded_rectangle([x + w * 0.07, y + h * 0.44 - shift_y, x + w * 0.93, y + h * 0.84 - shift_y], radius=int(h * 0.22), fill=mid_col)
    for px, py, pr in puffs:
        pr2 = pr * 0.94
        draw.ellipse([px - pr2, py - shift_y - pr2, px + pr2, py - shift_y + pr2], fill=mid_col)

    # Layer 3: Upper bright 3D highlight dome
    shift_y2 = 6 * scale
    for px, py, pr in puffs:
        pr3 = pr * 0.80
        draw.ellipse([px - pr3 - scale, py - shift_y2 - pr3, px + pr3 - scale, py - shift_y2 + pr3], fill=top_col)

    # Glossy rim highlight on main top puff
    cpx, cpy, cpr = puffs[1]
    draw.ellipse([cpx - cpr * 0.45, cpy - cpr * 0.72, cpx + cpr * 0.20, cpy - cpr * 0.42], fill=rim_col)

def _draw_3d_raindrop(draw, x, y, r, scale=3, outer_color=(2, 132, 199, 255), inner_color=(56, 189, 248, 255)):
    # Shadow
    draw.polygon([(x + 2 * scale, y - r * 1.4 + 2 * scale), (x - r + 2 * scale, y + 2 * scale), (x + r + 2 * scale, y + 2 * scale)], fill=(15, 23, 42, 65))
    draw.ellipse([x - r + 2 * scale, y - r * 0.7 + 2 * scale, x + r + 2 * scale, y + r * 1.2 + 2 * scale], fill=(15, 23, 42, 65))

    # Deep blue outer teardrop
    draw.polygon([(x, y - r * 1.45), (x - r, y), (x + r, y)], fill=outer_color)
    draw.ellipse([x - r, y - r * 0.75, x + r, y + r * 1.15], fill=outer_color)

    # Bright cyan inner 3D volume
    r_in = r * 0.74
    draw.polygon([(x - scale, y - r_in * 1.3), (x - r_in - scale, y), (x + r_in - scale, y)], fill=inner_color)
    draw.ellipse([x - r_in - scale, y - r_in * 0.65, x + r_in - scale, y + r_in * 1.05], fill=inner_color)

    # Specular white droplet gleam
    draw.ellipse([x - r * 0.48, y - r * 0.15, x - r * 0.15, y + r * 0.35], fill=(255, 255, 255, 230))

def _draw_3d_lightning(draw, x, y, w, h, scale=3):
    pts = [
        (x + w * 0.55, y),
        (x + w * 0.12, y + h * 0.54),
        (x + w * 0.48, y + h * 0.54),
        (x + w * 0.30, y + h),
        (x + w * 0.88, y + h * 0.40),
        (x + w * 0.52, y + h * 0.40),
    ]
    # 3D extruded amber-orange shadow
    pts_shadow = [(px + 3 * scale, py + 3 * scale) for px, py in pts]
    draw.polygon(pts_shadow, fill=(180, 83, 9, 240))
    # Main bright golden bolt
    draw.polygon(pts, fill=(250, 204, 21, 255))
    # Inner bright lemon highlight
    pts_inner = [(px - 1 * scale, py - 1 * scale) for px, py in pts]
    draw.polygon(pts_inner, fill=(254, 240, 138, 210))

@st.cache_data
def buat_ikon_cuaca_3d_bytes(kond_str, size=64):
    """Merender ikon cuaca 3D beresolusi tinggi dengan supersampling 3x."""
    scale = 3
    S = size * scale
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    k = str(kond_str).lower()

    if "petir" in k:
        _draw_3d_cloud(draw, int(S * 0.08), int(S * 0.04), int(S * 0.84), int(S * 0.56), dark=True, scale=scale)
        _draw_3d_lightning(draw, int(S * 0.34), int(S * 0.44), int(S * 0.34), int(S * 0.52), scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.24), int(S * 0.78), int(S * 0.065), scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.76), int(S * 0.78), int(S * 0.065), scale=scale)
    elif "lebat" in k or "sedang" in k:
        _draw_3d_cloud(draw, int(S * 0.08), int(S * 0.05), int(S * 0.84), int(S * 0.58), dark=True, scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.27), int(S * 0.78), int(S * 0.075), scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.50), int(S * 0.83), int(S * 0.075), scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.73), int(S * 0.78), int(S * 0.075), scale=scale)
    elif "hujan" in k or "ringan" in k:
        _draw_3d_sun(draw, int(S * 0.70), int(S * 0.26), int(S * 0.16), scale=scale)
        _draw_3d_cloud(draw, int(S * 0.08), int(S * 0.12), int(S * 0.82), int(S * 0.56), dark=False, scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.36), int(S * 0.80), int(S * 0.072), scale=scale)
        _draw_3d_raindrop(draw, int(S * 0.62), int(S * 0.80), int(S * 0.072), scale=scale)
    elif "kabur" in k or "kabut" in k:
        _draw_3d_cloud(draw, int(S * 0.10), int(S * 0.08), int(S * 0.80), int(S * 0.52), dark=False, scale=scale)
        for row_i, y_bar in enumerate([0.68, 0.81]):
            bar_w = int(S * (0.68 if row_i == 0 else 0.54))
            bx = (S - bar_w) // 2
            by = int(S * y_bar)
            draw.rounded_rectangle([bx, by, bx + bar_w, by + int(S * 0.07)], radius=int(S * 0.035), fill=(148, 163, 184, 220))
            draw.rounded_rectangle([bx, by - scale, bx + bar_w, by + int(S * 0.05)], radius=int(S * 0.03), fill=(226, 232, 240, 245))
    elif "tebal" in k:
        _draw_3d_cloud(draw, int(S * 0.18), int(S * 0.10), int(S * 0.74), int(S * 0.54), dark=True, scale=scale)
        _draw_3d_cloud(draw, int(S * 0.06), int(S * 0.28), int(S * 0.82), int(S * 0.58), dark=False, scale=scale)
    elif "cerah berawan" in k:
        _draw_3d_sun(draw, int(S * 0.68), int(S * 0.30), int(S * 0.19), scale=scale)
        _draw_3d_cloud(draw, int(S * 0.06), int(S * 0.24), int(S * 0.82), int(S * 0.60), dark=False, scale=scale)
    elif "berawan" in k:
        _draw_3d_cloud(draw, int(S * 0.22), int(S * 0.12), int(S * 0.70), int(S * 0.52), dark=False, scale=scale)
        _draw_3d_cloud(draw, int(S * 0.06), int(S * 0.30), int(S * 0.82), int(S * 0.58), dark=False, scale=scale)
    else:
        # Cerah
        _draw_3d_sun(draw, S // 2, S // 2, int(S * 0.25), scale=scale)

    final_icon = canvas.resize((size, size), LANCZOS_RESAMPLE)
    buf = io.BytesIO()
    final_icon.save(buf, format="PNG")
    return buf.getvalue()

def tempel_ikon_cuaca_3d(target_rgba_img, x, y, kond_str, size=62):
    icon_bytes = buat_ikon_cuaca_3d_bytes(kond_str, size=size)
    icon_img = Image.open(io.BytesIO(icon_bytes)).convert("RGBA")
    target_rgba_img.alpha_composite(icon_img, (int(x), int(y)))

@st.cache_data
def buat_ikon_param_3d_bytes(jenis, size=42):
    """Merender ikon 3D untuk Suhu, Kelembapan, dan Angin."""
    scale = 3
    S = size * scale
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    if jenis == "suhu":
        # Tabung termometer 3D
        cx = S // 2
        draw.rounded_rectangle([cx - 8 * scale, 6 * scale, cx + 8 * scale, S - 12 * scale], radius=8 * scale, fill=(226, 232, 240, 255), outline=(148, 163, 184, 255), width=2 * scale)
        draw.ellipse([cx - 13 * scale, S - 26 * scale, cx + 13 * scale, S - 2 * scale], fill=(124, 58, 237, 255))
        draw.rounded_rectangle([cx - 4 * scale, 14 * scale, cx + 4 * scale, S - 12 * scale], radius=4 * scale, fill=(147, 51, 234, 255))
        draw.ellipse([cx - 10 * scale, S - 24 * scale, cx + 8 * scale, S - 6 * scale], fill=(192, 132, 252, 255))
        draw.ellipse([cx - 6 * scale, S - 20 * scale, cx - 1 * scale, S - 15 * scale], fill=(255, 255, 255, 220))
    elif jenis == "lembab":
        _draw_3d_raindrop(draw, S // 2, int(S * 0.52), int(S * 0.32), scale=scale, outer_color=(109, 40, 217, 255), inner_color=(192, 132, 252, 255))
    else:
        # Angin 3D berlapis
        for idx, (y_pos, x_end) in enumerate([(0.30, 0.88), (0.52, 0.94), (0.74, 0.76)]):
            yy = int(S * y_pos)
            xx2 = int(S * x_end)
            xx1 = int(S * (0.10 if idx != 1 else 0.06))
            draw.rounded_rectangle([xx1, yy + 2 * scale, xx2, yy + 7 * scale], radius=3 * scale, fill=(148, 163, 184, 200))
            draw.rounded_rectangle([xx1, yy, xx2, yy + 5 * scale], radius=3 * scale, fill=(147, 51, 234, 255))

    final_icon = canvas.resize((size, size), LANCZOS_RESAMPLE)
    buf = io.BytesIO()
    final_icon.save(buf, format="PNG")
    return buf.getvalue()

def tempel_ikon_param_3d(target_rgba_img, x, y, jenis, size=40):
    icon_bytes = buat_ikon_param_3d_bytes(jenis, size=size)
    icon_img = Image.open(io.BytesIO(icon_bytes)).convert("RGBA")
    target_rgba_img.alpha_composite(icon_img, (int(x), int(y)))

def tampilkan_preview_pdf(pdf_bytes, height=620):
    """Tampilkan preview PDF sebagai gambar agar tidak bergantung pada PDF viewer Chrome."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        if len(doc) == 0:
            raise ValueError("Dokumen PDF kosong.")
        for page_no, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=fitz.Matrix(1.45, 1.45), alpha=False)
            st.image(
                pix.tobytes("png"),
                caption=f"Preview PDF • Halaman {page_no}",
                use_container_width=True,
            )
        doc.close()
    except ImportError:
        st.warning(
            "Preview PDF berbasis gambar memerlukan PyMuPDF. "
            "Tambahkan `pymupdf` ke requirements.txt. "
            "PDF tetap dapat diunduh melalui tombol Unduh."
        )
    except Exception as exc:
        st.warning(
            f"Preview PDF tidak dapat dirender: {exc}. "
            "Silakan gunakan tombol Unduh PDF."
        )

# =========================================================================
# 🖼️ GENERATOR INFOGRAFIS MEDSOS & FLYER (DENGAN IKON 3D)
# =========================================================================
@st.cache_data
def buat_infografis_medsos(
    tgl_str, c_pagi, c_siang, c_malam, c_dini, suhu, lembab, angin, pd,
    judul_header="PRAKIRAAN CUACA PROVINSI GORONTALO",
    sub_wilayah="",
    bg_candidates=BG_CANDIDATES_HARIAN,
    custom_bg_bytes=None
):
    img_w, img_h = 1080, 1080
    base_image = muat_background(bg_candidates, img_w, img_h, custom_bg_bytes=custom_bg_bytes)
    overlay = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_path_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_title = muat_font("arialbd.ttf", 25, font_path_bold)
    font_sub = muat_font("arialbd.ttf", 17, font_path_bold)
    font_time_pill = muat_font("arialbd.ttf", 20, font_path_bold)
    font_cond_txt = muat_font("arialbd.ttf", 17, font_path_bold)
    font_param_lbl = muat_font("arialbd.ttf", 17, font_path_bold)
    font_param_val = muat_font("arialbd.ttf", 28, font_path_bold)
    font_pd_lbl = muat_font("arialbd.ttf", 18, font_path_bold)
    font_pd_val = muat_font("arialbd.ttf", 19, font_path_bold)

    start_y = 142
    draw.text((img_w // 2, start_y), judul_header.upper(), font=font_title, fill="#ffffff", anchor="mm")

    if sub_wilayah:
        draw.text((img_w // 2, start_y + 28), sub_wilayah.upper(), font=font_sub, fill="#bae6fd", anchor="mm")
        pill_offset_y = 48
    else:
        pill_offset_y = 24

    t_left, t_top, t_right, t_bottom = font_sub.getbbox(f"BERLAKU: {tgl_str.upper()}")
    pill_w = (t_right - t_left) + 40
    p_x1 = (img_w - pill_w) // 2
    p_x2 = p_x1 + pill_w
    draw.rounded_rectangle([p_x1, start_y + pill_offset_y, p_x2, start_y + pill_offset_y + 38], radius=12, fill="#6D28D9")
    draw.text((img_w // 2, start_y + pill_offset_y + 19), f"BERLAKU: {tgl_str.upper()}", font=font_sub, fill="#ffffff", anchor="mm")

    card_y = start_y + pill_offset_y + 56
    waktu_data = [("DINI HARI", c_dini), ("PAGI", c_pagi), ("SIANG", c_siang), ("MALAM", c_malam)]

    row_curr_y = card_y + 10
    for label_waktu, kond_str in waktu_data:
        draw.rounded_rectangle([50, row_curr_y, 210, row_curr_y + 115], radius=15, fill="#6D28D9")
        draw.text((130, row_curr_y + 57), label_waktu, font=font_time_pill, fill="#ffffff", anchor="mm")
        draw.rounded_rectangle([225, row_curr_y, 540, row_curr_y + 115], radius=15, fill=(255, 255, 255, 242), outline="#D8B4FE", width=2)
        draw.ellipse([236, row_curr_y + 21, 310, row_curr_y + 95], fill="#F3E8FF", outline="#C084FC", width=2)

        # Tempel Ikon Cuaca 3D
        tempel_ikon_cuaca_3d(overlay, 241, row_curr_y + 26, kond_str, size=64)

        wrapped_kond = textwrap.wrap(kond_str, width=14)
        txt_y = row_curr_y + (57 - (len(wrapped_kond) - 1) * 12)
        for line in wrapped_kond:
            draw.text((322, txt_y), line, font=font_cond_txt, fill="#24113F")
            txt_y += 24
        row_curr_y += 135

    draw.rounded_rectangle([560, card_y + 10, 1030, card_y + 175], radius=15, fill=(255, 255, 255, 242), outline="#A855F7", width=2)
    tempel_ikon_param_3d(overlay, 580, card_y + 20, "suhu", size=40)
    draw.text((628, card_y + 30), "SUHU UDARA", font=font_param_lbl, fill="#6D28D9")
    draw.text((628, card_y + 80), suhu, font=font_param_val, fill="#24113F")

    draw.rounded_rectangle([560, card_y + 190, 1030, card_y + 355], radius=15, fill=(255, 255, 255, 242), outline="#A855F7", width=2)
    tempel_ikon_param_3d(overlay, 580, card_y + 200, "lembab", size=40)
    draw.text((628, card_y + 210), "KELEMBABAN UDARA", font=font_param_lbl, fill="#6D28D9")
    draw.text((628, card_y + 260), lembab, font=font_param_val, fill="#24113F")

    draw.rounded_rectangle([560, card_y + 370, 1030, card_y + 535], radius=15, fill=(255, 255, 255, 242), outline="#A855F7", width=2)
    tempel_ikon_param_3d(overlay, 580, card_y + 380, "angin", size=40)
    draw.text((628, card_y + 390), "ARAH & KECEPATAN ANGIN", font=font_param_lbl, fill="#6D28D9")
    wrapped_angin = textwrap.wrap(angin, width=22)
    ang_y = card_y + 435
    for a_line in wrapped_angin:
        draw.text((628, ang_y), a_line, font=font_param_val, fill="#24113F")
        ang_y += 30

    pd_y1 = card_y + 560
    pd_y2 = pd_y1 + 75
    draw.rounded_rectangle([50, pd_y1, 280, pd_y2], radius=15, fill="#6D28D9")
    draw.text((165, (pd_y1 + pd_y2) // 2), "PERINGATAN DINI", font=font_pd_lbl, fill="#ffffff", anchor="mm")

    pd_text_clean = pd.strip().upper() if pd else "NIHIL"
    bg_pd_fill = (254, 242, 242, 245) if pd_text_clean != "NIHIL" else (240, 253, 244, 245)
    border_pd = "#EF4444" if pd_text_clean != "NIHIL" else "#86EFAC"
    draw.rounded_rectangle([295, pd_y1, 1030, pd_y2], radius=15, fill=bg_pd_fill, outline=border_pd, width=2)

    wrapped_pd = textwrap.wrap(pd_text_clean, width=58)
    pd_draw_y = (pd_y1 + pd_y2) // 2 - ((len(wrapped_pd) - 1) * 10)
    for pd_l in wrapped_pd:
        draw.text((320, pd_draw_y), pd_l, font=font_pd_val, fill="#B91C1C" if pd_text_clean != "NIHIL" else "#166534", anchor="lm")
        pd_draw_y += 22

    final_image = Image.alpha_composite(base_image, overlay).convert("RGB")
    img_byte_arr = io.BytesIO()
    final_image.save(img_byte_arr, format="PNG")
    return img_byte_arr.getvalue()


def buat_infografis_tabel_peringatan(
    periode_str, list_waspada, list_siaga, list_awas, list_angin, forecaster,
    bg_candidates=BG_CANDIDATES_3HARIAN
):
    """Buat flyer 3 harian tanpa cache agar perubahan background GitHub langsung terbaca."""
    img_w, img_h = 1080, 1080
    base_image = muat_background(bg_candidates, img_w, img_h, custom_bg_bytes=None)
    overlay = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_path_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_path_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    font_title = muat_font("arialbd.ttf", 22, font_path_bold)
    font_date = muat_font("arialbd.ttf", 17, font_path_bold)
    font_header = muat_font("arialbd.ttf", 19, font_path_bold)
    font_label_bold = muat_font("arialbd.ttf", 19, font_path_bold)
    font_label_sub = muat_font("arial.ttf", 14, font_path_reg)
    font_content = muat_font("arialbd.ttf", 15, font_path_bold)
    font_footer = muat_font("arial.ttf", 14, font_path_reg)

    draw.text((img_w // 2, 138), "PERINGATAN DINI CUACA 3 HARIAN PROVINSI GORONTALO", font=font_title, fill="#0f172a", anchor="mm")

    date_text = periode_str.upper()
    t_left, t_top, t_right, t_bottom = font_date.getbbox(date_text)
    pill_w = max(420, (t_right - t_left) + 50)
    pill_x1 = (img_w - pill_w) // 2
    pill_x2 = pill_x1 + pill_w
    pill_y1, pill_y2 = 168, 206
    draw.rounded_rectangle([pill_x1, pill_y1, pill_x2, pill_y2], radius=20, fill="#22c55e")
    draw.text((img_w // 2, (pill_y1 + pill_y2) // 2), date_text, font=font_date, fill="#ffffff", anchor="mm")

    header_y1, header_y2 = 222, 262
    col1_x1, col1_x2 = 40, 350
    col2_x1, col2_x2 = 360, 1040

    draw.rounded_rectangle([col1_x1, header_y1, col1_x2, header_y2], radius=12, fill="#0284c7")
    draw.text(((col1_x1 + col1_x2) // 2, (header_y1 + header_y2) // 2), "LEVEL PERINGATAN", font=font_header, fill="#ffffff", anchor="mm")

    draw.rounded_rectangle([col2_x1, header_y1, col2_x2, header_y2], radius=12, fill="#0284c7")
    draw.text(((col2_x1 + col2_x2) // 2, (header_y1 + header_y2) // 2), "POTENSI WILAYAH PER TANGGAL", font=font_header, fill="#ffffff", anchor="mm")

    rows_data = [
        {"title": "WASPADA", "subtitle": "(hujan sedang - lebat)", "data_list": list_waspada, "bg_left": (234, 179, 8, 227), "bg_right": (253, 224, 71, 227)},
        {"title": "SIAGA", "subtitle": "(hujan lebat - sangat lebat)", "data_list": list_siaga, "bg_left": (234, 88, 12, 227), "bg_right": (251, 146, 60, 227)},
        {"title": "AWAS", "subtitle": "(hujan sangat lebat - ekstrem)", "data_list": list_awas, "bg_left": (220, 38, 38, 227), "bg_right": (248, 113, 113, 227)},
        {"title": "Peringatan Dini", "subtitle": "Angin Kencang", "data_list": list_angin, "bg_left": (2, 132, 199, 227), "bg_right": (56, 189, 248, 227)},
    ]

    curr_y = 270
    row_height = 165
    x_date = col2_x1 + 12
    x_colon = col2_x1 + 195
    x_text = col2_x1 + 208

    for row in rows_data:
        draw.rectangle([col1_x1, curr_y, col1_x2, curr_y + row_height], fill=row["bg_left"])
        draw.rectangle([col2_x1, curr_y, col2_x2, curr_y + row_height], fill=row["bg_right"])

        left_mid_x = (col1_x1 + col1_x2) // 2
        draw.text((left_mid_x, curr_y + 55), row["title"], font=font_label_bold, fill="#0f172a", anchor="mm")
        draw.text((left_mid_x, curr_y + 88), row["subtitle"], font=font_label_sub, fill="#0f172a", anchor="mm")

        items = row["data_list"]
        if not items:
            draw.text((x_date, curr_y + 20), "• Nihil", font=font_content, fill="#0f172a")
        else:
            y_item = curr_y + 12
            for item in items:
                tgl_tag = item["tgl"]
                wil_txt = item["wilayah"]
                if not wil_txt or wil_txt.strip().upper() in ["NIHIL", "N I H I L", ""]:
                    wil_txt = "Nihil"

                draw.text((x_date, y_item), f"• {tgl_tag}", font=font_content, fill="#0f172a")
                draw.text((x_colon, y_item), ":", font=font_content, fill="#0f172a")

                wrapped_wil = textwrap.wrap(wil_txt, width=52)
                if not wrapped_wil:
                    wrapped_wil = ["Nihil"]

                y_line = y_item
                for line in wrapped_wil:
                    if y_line < curr_y + row_height - 18:
                        draw.text((x_text, y_line), line, font=font_content, fill="#0f172a")
                        y_line += 21
                y_item = max(y_line + 4, y_item + 23)

        curr_y += row_height + 8

    footer_text = "Peringatan dini cuaca ini menunjukkan nilai akumulasi harian paling tinggi dalam satu kabupaten/kota."
    draw.text((img_w // 2, 980), footer_text, font=font_footer, fill="#ffffff", anchor="mm")

    final_image = Image.alpha_composite(base_image, overlay).convert("RGB")
    img_byte_arr = io.BytesIO()
    final_image.save(img_byte_arr, format="PNG")
    return img_byte_arr.getvalue()


@st.cache_data
def buat_infografis_cuaca_khusus_multi_page(
    judul_event, periode_str, lokasi_data_list, jam_update_str,
    bg_candidates=BG_CANDIDATES_KHUSUS,
    custom_bg_bytes=None,
    header_kicker="PRAKIRAAN CUACA"
):
    img_w, img_h = 1080, 1080
    base_image = muat_background(bg_candidates, img_w, img_h, custom_bg_bytes=custom_bg_bytes)
    font_path_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_path_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    font_title = muat_font("arialbd.ttf", 28, font_path_bold)
    font_sub = muat_font("arialbd.ttf", 19, font_path_bold)
    font_loc = muat_font("arialbd.ttf", 19, font_path_bold)
    font_time_title = muat_font("arialbd.ttf", 15, font_path_bold)
    font_time_val = muat_font("arial.ttf", 14, font_path_reg)
    font_date_col = muat_font("arialbd.ttf", 15, font_path_bold)
    font_footer = muat_font("arialbd.ttf", 16, font_path_bold)

    colors_header = ["#0284c7", "#15803d", "#1e40af", "#b91c1c", "#6b21a8"]
    max_height_per_page = 660

    pages_bytes = []
    current_page_items = []
    current_height_used = 0

    for loc_idx, loc in enumerate(lokasi_data_list):
        harian_list = loc["harian"]
        card_height = 48 + (len(harian_list) * 75) + 20
        if (
            current_height_used + card_height > max_height_per_page
            and current_page_items
        ):
            pages_bytes.append(current_page_items)
            current_page_items = []
            current_height_used = 0
        current_page_items.append((loc_idx, loc, card_height - 20))
        current_height_used += card_height

    if current_page_items:
        pages_bytes.append(current_page_items)

    total_pages = len(pages_bytes)
    result_images_bytes = []

    for page_num, items_in_page in enumerate(pages_bytes, start=1):
        overlay = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        start_y = 115
        draw.text((50, start_y), header_kicker.upper(), font=font_title, fill="#16a34a")
        draw.text((50, start_y + 38), f"WILAYAH {judul_event.upper()}", font=font_title, fill="#ffffff")

        pill_text = f"BERLAKU TGL : {periode_str.upper()}"
        draw.rounded_rectangle([50, start_y + 82, 560, start_y + 122], radius=10, fill="#1e3a8a")
        draw.text((70, start_y + 92), pill_text, font=font_sub, fill="#ffffff")

        curr_y = start_y + 140
        for loc_idx, loc, card_height in items_in_page:
            nama_lokasi = loc["nama_lokasi"]
            harian_list = loc["harian"]
            header_color = colors_header[loc_idx % len(colors_header)]

            draw.rounded_rectangle([50, curr_y, 1030, curr_y + card_height], radius=12, fill=(255, 255, 255, 217), outline="#cbd5e1", width=2)
            draw.rounded_rectangle([50, curr_y, 1030, curr_y + 44], radius=10, fill=header_color)
            draw.ellipse([68, curr_y + 14, 82, curr_y + 28], fill="#ffffff", outline="#ffffff")
            draw.ellipse([72, curr_y + 18, 78, curr_y + 24], fill=header_color)
            draw.text((92, curr_y + 10), f"PRAKIRAAN CUACA WILAYAH {nama_lokasi.upper()}", font=font_loc, fill="#ffffff")

            row_y = curr_y + 46
            for h_data in harian_list:
                tgl_str_short = h_data["tgl_obj"].strftime("%d\n%b\n%Y").upper()
                draw.rectangle([50, row_y, 140, row_y + 73], fill=header_color)
                draw.text((95, row_y + 36), tgl_str_short, font=font_date_col, fill="#ffffff", align="center", anchor="mm")

                waktu_cols = [
                    ("PAGI", h_data["pagi"], 155),
                    ("SIANG", h_data["siang"], 375),
                    ("MALAM", h_data["malam"], 595),
                    ("DINI HARI", h_data["dini"], 815),
                ]

                for w_label, w_val, x_pos in waktu_cols:
                    # Tempel Ikon Cuaca 3D di setiap kolom waktu
                    tempel_ikon_cuaca_3d(overlay, x_pos - 2, row_y + 11, w_val, size=48)
                    draw.text((x_pos + 52, row_y + 12), w_label, font=font_time_title, fill="#1e293b")
                    val_lines = textwrap.wrap(w_val, width=14)
                    v_y = row_y + 34
                    for v_line in val_lines:
                        draw.text((x_pos + 52, v_y), v_line, font=font_time_val, fill="#334155")
                        v_y += 16
                    if x_pos < 815:
                        draw.line([(x_pos + 210, row_y + 8), (x_pos + 210, row_y + 65)], fill="#94a3b8", width=1)

                draw.line([(50, row_y + 74), (1030, row_y + 74)], fill="#94a3b8", width=1)
                row_y += 75
            curr_y += card_height + 20

        page_info = f"   (Halaman {page_num} dari {total_pages})" if total_pages > 1 else ""
        draw.text((50, 940), f"Data update pukul {jam_update_str} WITA{page_info}", font=font_footer, fill="#16a34a")

        final_image = Image.alpha_composite(base_image, overlay).convert("RGB")
        img_byte_arr = io.BytesIO()
        final_image.save(img_byte_arr, format="PNG")
        result_images_bytes.append(img_byte_arr.getvalue())

    return result_images_bytes


# =========================================================================
# CAP ALERT & BMKG PUBLIC API HELPERS
# =========================================================================
@st.cache_data(ttl=600)
def fetch_bmkg_cap_rss():
    try:
        res = requests.get(URL_RSS_CAP_NOWCAST, timeout=10)
        if res.status_code == 200:
            root = ET.fromstring(res.content)
            items = []
            for item in root.findall('./channel/item'):
                title = item.find('title').text if item.find('title') is not None else "Tanpa Judul"
                link = item.find('link').text if item.find('link') is not None else "#"
                desc = item.find('description').text if item.find('description') is not None else "Tanpa Deskripsi"
                pub_date = item.find('pubDate').text if item.find('pubDate') is not None else "N/A"
                author = item.find('author').text if item.find('author') is not None else "BMKG"
                
                content_check = f"{title} {desc}".lower()
                if "gorontalo" in content_check or "pohuwato" in content_check or "boalemo" in content_check or "bone bolango" in content_check:
                    items.append({
                        "title": title, "link": link,
                        "description": desc, "pubDate": pub_date,
                        "author": author, "is_gorontalo": True
                    })
            return items, None
        return [], f"HTTP Error {res.status_code}"
    except Exception as e:
        return [], str(e)

@st.cache_data(ttl=1800)
def fetch_cuaca_bmkg(adm4_code):
    url = f"https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4={adm4_code}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json(), None
        else:
            return None, f"Gagal mengambil data dari BMKG (Status Code: {response.status_code})"
    except Exception as e:
        return None, f"Terjadi kesalahan koneksi: {e}"

def terjemahkan_arah_angin(wd_code):
    mapping = {
        "N": "Utara", "NNE": "Utara Timur Laut", "NE": "Timur Laut", "ENE": "Timur Timur Laut",
        "E": "Timur", "ESE": "Timur Tenggara", "SE": "Tenggara", "SSE": "Selatan Tenggara",
        "S": "Selatan", "SSW": "Selatan Barat Daya", "SW": "Barat Daya", "WSW": "Barat Barat Daya",
        "W": "Barat", "WNW": "Barat Barat Laut", "NW": "Barat Laut", "NNW": "Utara Barat Laut",
        "VARIABLE": "Berubah-ubah"
    }
    return mapping.get(str(wd_code).upper().strip(), str(wd_code))

def ekstrak_cuaca_bmkg_harian(api_json, target_date):
    if not api_json or "data" not in api_json or not api_json["data"]:
        return None

    cuaca_blocks = api_json["data"][0].get("cuaca", [])
    semua_slot = []
    for blok in cuaca_blocks:
        if isinstance(blok, list):
            semua_slot.extend(blok)
        elif isinstance(blok, dict):
            semua_slot.append(blok)

    if not semua_slot:
        return None

    target_str = target_date.strftime("%Y-%m-%d")
    slot_hari = []
    for s in semua_slot:
        ldt = str(s.get("local_datetime", s.get("datetime", "")))
        if ldt.startswith(target_str):
            slot_hari.append(s)

    if not slot_hari:
        idx_fallback = min(max((target_date - datetime.date.today()).days, 0), len(cuaca_blocks) - 1)
        if idx_fallback >= 0 and isinstance(cuaca_blocks[idx_fallback], list):
            slot_hari = cuaca_blocks[idx_fallback]
        else:
            slot_hari = semua_slot[:8]

    def _pilih_kondisi(jam_awal, jam_akhir, default_val="Cerah Berawan"):
        kandidat = []
        for s in slot_hari:
            ldt = str(s.get("local_datetime", ""))
            try:
                jam = int(ldt[11:13])
            except Exception:
                jam = 12
            if jam_awal <= jam <= jam_akhir:
                kandidat.append(s.get("weather_desc", default_val))
        if kandidat:
            prioritas = ["Hujan Petir", "Hujan Lebat", "Hujan Sedang", "Hujan Ringan", "Berawan Tebal", "Berawan", "Cerah Berawan", "Cerah"]
            for p in prioritas:
                for k in kandidat:
                    if p.lower() in str(k).lower():
                        return k
            return kandidat[0]
        return slot_hari[0].get("weather_desc", default_val)

    suhu_list = [float(s["t"]) for s in slot_hari if s.get("t") is not None]
    hu_list = [float(s["hu"]) for s in slot_hari if s.get("hu") is not None]
    ws_list = [float(s["ws"]) for s in slot_hari if s.get("ws") is not None]
    wd_list = [terjemahkan_arah_angin(s["wd"]) for s in slot_hari if s.get("wd")]

    suhu_str = f"{int(min(suhu_list))} - {int(max(suhu_list))} °C" if suhu_list else "24 - 33 °C"
    lembab_str = f"{int(min(hu_list))} - {int(max(hu_list))} %" if hu_list else "65 - 95 %"

    if wd_list and ws_list:
        arah_dom = max(set(wd_list), key=wd_list.count)
        angin_str = f"{arah_dom}, {int(round(min(ws_list)))} - {int(round(max(ws_list)))} km/jam"
    else:
        angin_str = "Timur - Tenggara, 5 - 25 km/jam"

    return {
        "pagi": _pilih_kondisi(6, 11),
        "siang": _pilih_kondisi(12, 17),
        "malam": _pilih_kondisi(18, 23),
        "dini": _pilih_kondisi(0, 5),
        "suhu": suhu_str,
        "lembab": lembab_str,
        "angin": angin_str,
    }

def tgl_indo(tgl, dengan_hari=False, format_tipe="d B Y"):
    hari_indo = {0: "Senin", 1: "Selasa", 2: "Rabu", 3: "Kamis", 4: "Jumat", 5: "Sabtu", 6: "Minggu"}
    bulan_indo = {1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember"}
    d = tgl.strftime("%d")
    b = bulan_indo[tgl.month]
    y = tgl.strftime("%Y")
    h = hari_indo[tgl.weekday()]
    if dengan_hari: return f"{h}, {d} {b} {y}"
    if format_tipe == "d B": return f"{d} {b}"
    return f"{d} {b} {y}"

def bersihkan_teks(teks):
    if not teks: return ""
    return str(teks).replace("–", "-").replace("—", "-").replace("•", "-")

def buat_kop_surat(pdf):
    pdf.set_fill_color(230, 230, 230)
    pdf.rect(10, 8, 190, 29, "F")
    try: pdf.image("logo.png", x=13, y=10.5, w=18)
    except Exception:
        pdf.set_fill_color(0, 102, 204)
        pdf.ellipse(13, 10.5, 18, 18, "F")

    pdf.set_y(10.5)
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(18, 5, "")
    pdf.cell(0, 5, "BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 12.5)
    pdf.cell(18, 4.8, "")
    pdf.cell(0, 4.8, "STASIUN METEOROLOGI KELAS I DJALALUDDIN GORONTALO", ln=True, align="C")
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(18, 4, "")
    pdf.cell(0, 4, "Jl. Djalaluddin Tantu, Desa Tolotio, Kecamatan Tibawa, Kabupaten Gorontalo, Gorontalo 96231", ln=True, align="C")
    pdf.cell(18, 4, "")
    pdf.cell(0, 4, "Telp : +62 811-4340-283 Email : stamet.djalaluddin@bmkg.go.id / bmkggorontalo@gmail.com", ln=True, align="C")
    pdf.set_line_width(0.8)
    pdf.line(10, 37, 200, 37)
    pdf.set_line_width(0.2)
    pdf.line(10, 38.2, 200, 38.2)
    pdf.set_y(44)

def sisipkan_ttd_pdf(pdf, ttd_bytes, x_pos, y_pos, width=45, height=20):
    if ttd_bytes:
        try:
            temp_path = "temp_ttd_inline.png"
            with open(temp_path, "wb") as f:
                f.write(ttd_bytes)
            pdf.image(temp_path, x=x_pos, y=y_pos, w=width, h=height)
            if os.path.exists(temp_path): os.remove(temp_path)
            return True
        except Exception: pass
    return False

# =========================================================================
# PDF GENERATORS
# =========================================================================
def cetak_pdf_cuaca_harian(judul_dokumen, wilayah_str, tgl_obj, c_pagi, c_siang, c_malam, c_dini, suhu, lembab, angin, peringatan_dini, forecaster, ttd_bytes=None):
    pdf = FPDF()
    pdf.add_page()
    buat_kop_surat(pdf)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 6, bersihkan_teks(judul_dokumen).upper(), ln=True, align="C")
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, f"WILAYAH: {bersihkan_teks(wilayah_str).upper()}", ln=True, align="C")
    pdf.cell(0, 5, f"BERLAKU TANGGAL: {tgl_indo(tgl_obj, dengan_hari=True).upper()}", ln=True, align="C")
    pdf.ln(6)

    pdf.set_fill_color(2, 132, 199)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(47.5, 8, "PAGI (06-12 WITA)", 1, 0, "C", True)
    pdf.cell(47.5, 8, "SIANG (12-18 WITA)", 1, 0, "C", True)
    pdf.cell(47.5, 8, "MALAM (18-24 WITA)", 1, 0, "C", True)
    pdf.cell(47.5, 8, "DINI HARI (00-06 WITA)", 1, 1, "C", True)

    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(47.5, 10, bersihkan_teks(c_pagi), 1, 0, "C")
    pdf.cell(47.5, 10, bersihkan_teks(c_siang), 1, 0, "C")
    pdf.cell(47.5, 10, bersihkan_teks(c_malam), 1, 0, "C")
    pdf.cell(47.5, 10, bersihkan_teks(c_dini), 1, 1, "C")
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Parameter Meteorologi:", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(65, 6, "Suhu Udara", 1, 0, "L")
    pdf.cell(125, 6, f": {bersihkan_teks(suhu)}", 1, 1, "L")
    pdf.cell(65, 6, "Kelembapan Udara", 1, 0, "L")
    pdf.cell(125, 6, f": {bersihkan_teks(lembab)}", 1, 1, "L")
    pdf.cell(65, 6, "Arah & Kecepatan Angin", 1, 0, "L")
    pdf.cell(125, 6, f": {bersihkan_teks(angin)}", 1, 1, "L")
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Peringatan Dini Cuaca:", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, bersihkan_teks(peringatan_dini if peringatan_dini else "NIHIL"))
    pdf.ln(10)

    pdf.cell(120, 5, "")
    pdf.cell(0, 5, "Forecaster On Duty,", ln=True, align="C")
    y_ttd = pdf.get_y()
    ada_ttd = sisipkan_ttd_pdf(pdf, ttd_bytes, x_pos=140, y_pos=y_ttd + 1)
    if ada_ttd: pdf.ln(22)
    else: pdf.ln(14)

    pdf.cell(120, 5, "")
    pdf.set_font("Helvetica", "BU", 11)
    pdf.cell(0, 5, bersihkan_teks(forecaster), ln=True, align="C")
    return pdf.output()

def cetak_pdf_3harian(tgl1, tgl2, tgl3, narasi, p_umum, list_waspada, list_siaga, list_awas, list_angin, himbauan, nama_forecaster, ttd_bytes=None):
    pdf = FPDF()
    pdf.add_page()
    buat_kop_surat(pdf)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 6, "PROSPEK CUACA 3 HARIAN WILAYAH GORONTALO", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, f"(BERLAKU TANGGAL {tgl1.strftime('%d')} - {tgl_indo(tgl3).upper()})", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "A. Kondisi Umum", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(narasi))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "B. Prakiraan Cuaca & Peringatan Dini", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(p_umum))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "C. Himbauan", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(himbauan))
    pdf.ln(6)

    pdf.cell(120, 5, "")
    pdf.cell(0, 5, "Forecaster On Duty,", ln=True, align="C")
    y_ttd = pdf.get_y()
    ada_ttd = sisipkan_ttd_pdf(pdf, ttd_bytes, x_pos=140, y_pos=y_ttd + 1)
    if ada_ttd: pdf.ln(22)
    else: pdf.ln(12)
    pdf.cell(120, 5, "")
    pdf.set_font("Helvetica", "BU", 11)
    pdf.cell(0, 5, bersihkan_teks(nama_forecaster), ln=True, align="C")
    return pdf.output()

def cetak_pdf_mingguan(tgl1, tgl7, din_atmo, kond_umum, p1_tgl_label, p1_teks_potensi, p2_tgl_label, p2_teks_potensi, peringatan, himbauan, nama_kepala, ttd_bytes=None):
    pdf = FPDF()
    pdf.add_page()
    buat_kop_surat(pdf)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.cell(0, 6, "PROSPEK CUACA SEPEKAN KEDEPAN PROVINSI GORONTALO", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, f"(Periode {tgl_indo(tgl1, format_tipe='d B')} - {tgl_indo(tgl7, format_tipe='d B Y')})", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "A. Dinamika Atmosfer", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(din_atmo))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "B. Kondisi Umum", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(kond_umum))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "C. Potensi Hujan Sepekan Ke Depan", ln=True)
    pdf.ln(1)

    y_start_tables = pdf.get_y()
    w_col = 95

    pdf.set_fill_color(220, 225, 230)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 8.5)

    pdf.set_xy(10, y_start_tables)
    pdf.cell(w_col, 6, f" Periode: {p1_tgl_label}", 1, 0, "L", True)

    pdf.set_xy(105, y_start_tables)
    pdf.cell(w_col, 6, f" Periode: {p2_tgl_label}", 1, 1, "L", True)

    y_body_start = y_start_tables + 6
    pdf.set_font("Helvetica", "", 8.5)

    pdf.set_xy(10, y_body_start)
    pdf.multi_cell(w_col, 4.8, bersihkan_teks(p1_teks_potensi), 0, "L")
    y_end_left = pdf.get_y()

    pdf.set_xy(105, y_body_start)
    pdf.multi_cell(w_col, 4.8, bersihkan_teks(p2_teks_potensi), 0, "L")
    y_end_right = pdf.get_y()

    max_h_body = max(y_end_left, y_end_right) - y_body_start
    if max_h_body < 18: max_h_body = 18

    pdf.rect(10, y_body_start, w_col, max_h_body)
    pdf.rect(105, y_body_start, w_col, max_h_body)

    pdf.set_y(y_body_start + max_h_body + 5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "D. Peringatan Dini", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(peringatan))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "E. Himbauan", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, bersihkan_teks(himbauan))
    pdf.ln(6)

    pdf.cell(120, 5, "")
    pdf.cell(0, 5, "Kepala Stasiun,", ln=True, align="C")
    y_ttd = pdf.get_y()
    ada_ttd = sisipkan_ttd_pdf(pdf, ttd_bytes, x_pos=140, y_pos=y_ttd + 1)
    if ada_ttd: pdf.ln(22)
    else: pdf.ln(15)

    pdf.cell(120, 5, "")
    pdf.set_font("Helvetica", "BU", 11)
    pdf.cell(0, 5, bersihkan_teks(nama_kepala), ln=True, align="C")

    return pdf.output()

def cetak_pdf_cuaca_khusus(judul_event, periode_str, lokasi_data_list, forecaster, ttd_bytes=None, jenis_produk="PRAKIRAAN CUACA KHUSUS"):
    pdf = FPDF()
    pdf.add_page()
    buat_kop_surat(pdf)
    judul_clean = bersihkan_teks(judul_event).upper()
    periode_clean = bersihkan_teks(periode_str)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, f"{bersihkan_teks(jenis_produk).upper()} WILAYAH {judul_clean}", ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 5, f"BERLAKU PERIODE: {periode_clean}", ln=True, align="C")
    pdf.ln(6)

    for loc in lokasi_data_list:
        nama_lokasi = bersihkan_teks(loc["nama_lokasi"]).upper()
        harian_list = loc["harian"]
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 6, f"* LOKASI: {nama_lokasi}", ln=True)

        pdf.set_fill_color(2, 132, 199)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(30, 7, "Tanggal", 1, 0, "C", True)
        pdf.cell(40, 7, "Pagi", 1, 0, "C", True)
        pdf.cell(40, 7, "Siang / Sore", 1, 0, "C", True)
        pdf.cell(40, 7, "Malam", 1, 0, "C", True)
        pdf.cell(40, 7, "Dini Hari", 1, 1, "C", True)

        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        for h in harian_list:
            pdf.cell(30, 6, h["tgl_obj"].strftime("%d-%m-%Y"), 1, 0, "C")
            pdf.cell(40, 6, bersihkan_teks(h["pagi"]), 1, 0, "C")
            pdf.cell(40, 6, bersihkan_teks(h["siang"]), 1, 0, "C")
            pdf.cell(40, 6, bersihkan_teks(h["malam"]), 1, 0, "C")
            pdf.cell(40, 6, bersihkan_teks(h["dini"]), 1, 1, "C")
        pdf.ln(4)

    pdf.ln(6)
    pdf.cell(120, 5, "")
    pdf.cell(0, 5, "Prakirawan BMKG Gorontalo,", ln=True, align="C")
    y_ttd = pdf.get_y()
    ada_ttd = sisipkan_ttd_pdf(pdf, ttd_bytes, x_pos=140, y_pos=y_ttd + 1)
    if ada_ttd: pdf.ln(22)
    else: pdf.ln(12)

    pdf.cell(120, 5, "")
    pdf.set_font("Helvetica", "BU", 11)
    pdf.cell(0, 5, bersihkan_teks(forecaster), ln=True, align="C")

    return pdf.output()

def cetak_pdf_press_release(nomor_surat, judul_rilis, tgl_mulai, tgl_selesai, wilayah_dampak, jenis_bencana_list, narasi_atmosfer, dampak_list, himbauan_tambahan, kepala_stasiun, nip_kepala, tgl_terbit, ttd_bytes=None):
    pdf = FPDF()
    pdf.add_page()
    buat_kop_surat(pdf)

    pdf.set_font("Helvetica", "BU", 12)
    pdf.cell(0, 6, "PRESS RELEASE", ln=True, align="C")
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.multi_cell(190, 5, f"KEWASPADAAN CUACA EKSTREM DI PROVINSI GORONTALO\nPADA TANGGAL {tgl_indo(tgl_mulai, format_tipe='d B Y').upper()} - {tgl_indo(tgl_selesai, format_tipe='d B Y').upper()}", align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(190, 5, bersihkan_teks(nomor_surat), ln=True, align="C")
    pdf.ln(6)

    indent = "        "
    str_bencana = ", ".join(jenis_bencana_list) if isinstance(jenis_bencana_list, list) and jenis_bencana_list else "hujan lebat, banjir, dan angin kencang"
    str_wilayah = ", ".join(wilayah_dampak) if isinstance(wilayah_dampak, list) and wilayah_dampak else "sebagian besar wilayah Gorontalo"

    p1 = f"{indent}Waspadai potensi cuaca ekstrem di beberapa wilayah Provinsi Gorontalo yang dapat mengakibatkan terjadinya bencana hidrometeorologi ({str_bencana}) pada periode {tgl_indo(tgl_mulai, format_tipe='d B')} - {tgl_indo(tgl_selesai, format_tipe='d B Y')}, yaitu di wilayah {str_wilayah} dan sekitarnya."
    pdf.multi_cell(190, 5, bersihkan_teks(p1), align="J")
    pdf.ln(4)

    p2 = f"{indent}{narasi_atmosfer.strip()}"
    pdf.multi_cell(190, 5, bersihkan_teks(p2), align="J")
    pdf.ln(4)

    str_dampak = ", ".join(dampak_list) if isinstance(dampak_list, list) and dampak_list else "banjir dan tanah longsor"
    p3 = f"{indent}BMKG Djalaluddin Gorontalo menghimbau masyarakat agar senantiasa waspada terhadap dampak yang ditimbulkan seperti {str_dampak}. {himbauan_tambahan.strip()}"
    pdf.multi_cell(190, 5, bersihkan_teks(p3), align="J")
    pdf.ln(8)

    pdf.set_x(110)
    pdf.cell(0, 5, f"Gorontalo, {tgl_indo(tgl_terbit, format_tipe='d B Y')}", ln=True)
    pdf.set_x(110)
    pdf.cell(0, 5, "Kepala Stasiun,", ln=True)
    y_ttd_start = pdf.get_y()
    ada_ttd = sisipkan_ttd_pdf(pdf, ttd_bytes, x_pos=115, y_pos=y_ttd_start + 1)
    if ada_ttd: pdf.ln(22)
    else: pdf.ln(18)
    pdf.set_x(110)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, bersihkan_teks(kepala_stasiun), ln=True)
    if nip_kepala:
        pdf.set_x(110)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 5, f"NIP. {nip_kepala.strip()}", ln=True)

    return pdf.output()

# =========================================================================
# REUSABLE UI RENDERER: HARIAN (UPLOAD BG OPSIONAL) & ESOK HARI (BG GITHUB)
# =========================================================================
def _render_tab_cuaca_harian_esok(
    mode_key, default_date, judul_section, sub_section,
    judul_flyer_default, bg_candidates, allow_bg_upload=False
):
    col_form, col_preview = st.columns([1.02, 0.98], gap="large")

    state_prefix = f"{mode_key}_data"
    if state_prefix not in st.session_state:
        st.session_state[state_prefix] = {
            "pagi": "Cerah Berawan",
            "siang": "Hujan Ringan",
            "malam": "Berawan",
            "dini": "Cerah Berawan",
            "suhu": "24 - 33 °C",
            "lembab": "65 - 95 %",
            "angin": "Timur - Tenggara, 5 - 25 km/jam",
            "pd": "NIHIL"
        }

    with col_form:
        st.markdown(f"""
        <div class="section-card">
            <div class="section-title">{judul_section}</div>
            <div class="section-sub">{sub_section}</div>
        </div>
        """, unsafe_allow_html=True)

        sumber_data = st.radio(
            "⚙️ Sumber Data Prakiraan:",
            ["🌐 Otomatis dari API BMKG (Bisa Diedit Manual)", "✍️ Input Manual Penuh"],
            horizontal=True,
            key=f"{mode_key}_sumber"
        )

        wilayah_pilihan = st.selectbox(
            "📍 Wilayah Referensi / Kabupaten-Kota:",
            ["Provinsi Gorontalo (Umum)"] + list(WILAYAH_BMKG_GORONTALO.keys()),
            key=f"{mode_key}_wilayah_sel"
        )

        tgl_berlaku = st.date_input(
            "📅 Tanggal Berlaku Prakiraan:",
            value=default_date,
            key=f"{mode_key}_tgl"
        )

        if sumber_data.startswith("🌐"):
            api_col1, api_col2 = st.columns([2, 1])
            with api_col1:
                wilayah_api_key = (
                    "Tibawa (Djalaluddin / Stamet)"
                    if wilayah_pilihan == "Provinsi Gorontalo (Umum)"
                    else wilayah_pilihan
                )
                adm4_code = WILAYAH_BMKG_GORONTALO[wilayah_api_key]
                st.caption(f"Kode ADM4 BMKG: `{adm4_code}` ({wilayah_api_key})")
            with api_col2:
                if st.button("⚡ Tarik API BMKG", key=f"{mode_key}_btn_api", use_container_width=True, type="primary"):
                    with st.spinner("Mengambil data API BMKG..."):
                        raw_json, err_api = fetch_cuaca_bmkg(adm4_code)
                        if err_api:
                            st.error(err_api)
                        else:
                            parsed = ekstrak_cuaca_bmkg_harian(raw_json, tgl_berlaku)
                            if parsed:
                                st.session_state[state_prefix].update(parsed)
                                for f_k in ["pagi", "siang", "malam", "dini", "suhu", "lembab", "angin"]:
                                    st.session_state[f"{mode_key}_inp_{f_k}"] = parsed[f_k]
                                st.success(f"Data API BMKG berhasil dimuat ({tgl_indo(tgl_berlaku)})!")
                            else:
                                st.warning("Data API kosong untuk tanggal tersebut, silakan isi manual.")

        # Mode manual (Esok Hari) tidak mengambil background dari GitHub.
        # Mode otomatis (Harian) selalu mencari background dari GitHub.
        detected_bg = None if allow_bg_upload else cari_file_background_github(bg_candidates)
        custom_bg_bytes = None
        if allow_bg_upload:
            bg_upload = st.file_uploader(
                "🖼️ Upload Background Flyer Esok Hari (PNG/JPG)",
                type=["png", "jpg", "jpeg"],
                key=f"{mode_key}_bg_upload",
                help="Background untuk flyer Esok Hari diunggah manual. Jika tidak diunggah, sistem memakai latar polos."
            )
            custom_bg_bytes = bg_upload.getvalue() if bg_upload else None
            if custom_bg_bytes:
                st.success("✅ Menggunakan background hasil upload manual.")
            else:
                st.info("Unggah background secara manual untuk flyer Esok Hari.")
        else:
            if detected_bg:
                st.caption(f"📂 Background otomatis dari GitHub: `{os.path.basename(detected_bg)}`")
            else:
                st.warning("Background belum ditemukan. Periksa konfigurasi GitHub dan nama file background.")

        judul_infografis = st.text_input(
            "🏷️ Judul Header Flyer:",
            value=judul_flyer_default,
            key=f"{mode_key}_judul_flyer"
        )

        st.markdown("**🌦️ Kondisi Cuaca per Waktu**")
        w1, w2 = st.columns(2)
        with w1:
            def_pagi = st.session_state[state_prefix]["pagi"]
            idx_pagi = KONDISI_CUACA_OPSI.index(def_pagi) if def_pagi in KONDISI_CUACA_OPSI else 1
            c_pagi = st.selectbox("Pagi (06-12 WITA)", KONDISI_CUACA_OPSI, index=idx_pagi, key=f"{mode_key}_inp_pagi")

            def_malam = st.session_state[state_prefix]["malam"]
            idx_malam = KONDISI_CUACA_OPSI.index(def_malam) if def_malam in KONDISI_CUACA_OPSI else 2
            c_malam = st.selectbox("Malam (18-24 WITA)", KONDISI_CUACA_OPSI, index=idx_malam, key=f"{mode_key}_inp_malam")

        with w2:
            def_siang = st.session_state[state_prefix]["siang"]
            idx_siang = KONDISI_CUACA_OPSI.index(def_siang) if def_siang in KONDISI_CUACA_OPSI else 6
            c_siang = st.selectbox("Siang (12-18 WITA)", KONDISI_CUACA_OPSI, index=idx_siang, key=f"{mode_key}_inp_siang")

            def_dini = st.session_state[state_prefix]["dini"]
            idx_dini = KONDISI_CUACA_OPSI.index(def_dini) if def_dini in KONDISI_CUACA_OPSI else 1
            c_dini = st.selectbox("Dini Hari (00-06 WITA)", KONDISI_CUACA_OPSI, index=idx_dini, key=f"{mode_key}_inp_dini")

        st.markdown("**🌡️ Parameter Meteorologi & Peringatan Dini**")
        p1, p2 = st.columns(2)
        with p1:
            suhu_val = st.text_input("Suhu Udara", value=st.session_state[state_prefix]["suhu"], key=f"{mode_key}_inp_suhu")
        with p2:
            lembab_val = st.text_input("Kelembapan Udara", value=st.session_state[state_prefix]["lembab"], key=f"{mode_key}_inp_lembab")

        angin_val = st.text_input("Arah & Kecepatan Angin", value=st.session_state[state_prefix]["angin"], key=f"{mode_key}_inp_angin")
        pd_val = st.text_input(
            "Peringatan Dini Cuaca",
            value=st.session_state[state_prefix]["pd"],
            placeholder="Isi NIHIL jika tidak ada peringatan dini",
            key=f"{mode_key}_inp_pd"
        )

        fc_sel = st.selectbox("Forecaster On Duty:", DAFTAR_FORECASTER, key=f"{mode_key}_fc")
        ttd_up = st.file_uploader("✍️ Upload Tanda Tangan / Stempel PDF (Opsional):", type=["png", "jpg", "jpeg"], key=f"{mode_key}_ttd")
        ttd_bytes = ttd_up.getvalue() if ttd_up else None

    sub_wilayah_txt = "" if wilayah_pilihan == "Provinsi Gorontalo (Umum)" else f"WILAYAH {wilayah_pilihan}"
    img_bytes = buat_infografis_medsos(
        tgl_indo(tgl_berlaku, dengan_hari=True),
        c_pagi, c_siang, c_malam, c_dini,
        suhu_val, lembab_val, angin_val, pd_val,
        judul_header=judul_infografis,
        sub_wilayah=sub_wilayah_txt,
        bg_candidates=bg_candidates,
        custom_bg_bytes=custom_bg_bytes
    )

    pdf_bytes = bytes(cetak_pdf_cuaca_harian(
        judul_infografis,
        wilayah_pilihan,
        tgl_berlaku,
        c_pagi, c_siang, c_malam, c_dini,
        suhu_val, lembab_val, angin_val, pd_val,
        fc_sel,
        ttd_bytes=ttd_bytes
    ))

    with col_preview:
        st.markdown(f"""
        <div class="section-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                    <div class="section-title">🖼️ Preview Infografis 3D & Dokumen</div>
                    <div class="section-sub">Ikon cuaca 3D otomatis mengikuti data API maupun edit manual.</div>
                </div>
                <span class="live-pill"><span class="live-dot"></span>Live 3D Preview</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="preview-frame">', unsafe_allow_html=True)
        st.image(img_bytes, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                "🎨 Download Flyer PNG",
                img_bytes,
                file_name=f"Flyer_{mode_key}_{tgl_berlaku}.png",
                mime="image/png",
                use_container_width=True,
                key=f"{mode_key}_dl_png"
            )
        with dl2:
            st.download_button(
                "📄 Download PDF Resmi",
                pdf_bytes,
                file_name=f"Prakiraan_{mode_key}_{tgl_berlaku}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key=f"{mode_key}_dl_pdf"
            )

        with st.expander("📄 Lihat Preview PDF Resmi", expanded=False):
            tampilkan_preview_pdf(pdf_bytes, height=620)


# =========================================================================
# REUSABLE UI RENDERER: CUACA KHUSUS (BG GITHUB) & EVENT TAHUNAN (UPLOAD BG)
# =========================================================================
def _render_tab_cuaca_khusus_atau_event(mode_prefix, is_event_tahunan=False):
    if is_event_tahunan:
        section_title = "🎉 Input Prakiraan Cuaca Event Tahunan"
        section_sub = "Prakiraan khusus agenda/event tahunan Gorontalo (API BMKG / Manual + Upload Background Event)."
        default_judul = "Gorontalo Karnaval Karawo"
        bg_candidates = BG_CANDIDATES_EVENT
        header_kicker = "PRAKIRAAN CUACA EVENT"
        jenis_produk_pdf = "PRAKIRAAN CUACA EVENT TAHUNAN"
        allow_bg_upload = True
    else:
        section_title = "🏛️ Input Prakiraan Cuaca Khusus Resmi"
        section_sub = "Prakiraan cuaca resmi multi-lokasi hingga 7 hari (API BMKG / Manual • Background otomatis dari GitHub)."
        default_judul = "Provinsi Gorontalo"
        bg_candidates = BG_CANDIDATES_KHUSUS
        header_kicker = "PRAKIRAAN CUACA KHUSUS"
        jenis_produk_pdf = "PRAKIRAAN CUACA KHUSUS"
        allow_bg_upload = False

    loc_state_key = f"{mode_prefix}_locations"
    if loc_state_key not in st.session_state:
        st.session_state[loc_state_key] = [
            {"nama": "Pelabuhan Leato", "wilayah_api": "Kota Selatan (Kota Gorontalo)", "hari": []},
            {"nama": "Bandara Djalaluddin Gorontalo", "wilayah_api": "Tibawa (Djalaluddin / Stamet)", "hari": []},
        ]

    def _reset_form():
        for k in list(st.session_state.keys()):
            if k.startswith(f"{mode_prefix}_"):
                st.session_state.pop(k, None)
        st.rerun()

    col_ck_form, col_ck_preview = st.columns([1.02, 0.98], gap="large")

    with col_ck_form:
        st.markdown(f"""
        <div class="section-card">
            <div class="section-title">{section_title}</div>
            <div class="section-sub">{section_sub}</div>
        </div>
        """, unsafe_allow_html=True)

        rc1, rc2 = st.columns([4, 1])
        with rc2:
            st.button("🧹 Reset", key=f"{mode_prefix}_reset_btn", on_click=_reset_form, use_container_width=True)

        if is_event_tahunan:
            preset_ev = st.selectbox(
                "📌 Pilih Template Event Tahunan:",
                list(PRESET_EVENT_TAHUNAN.keys()),
                key=f"{mode_prefix}_preset_event"
            )
            if st.button("✨ Terapkan Template Event", key=f"{mode_prefix}_apply_preset", use_container_width=True):
                ev_cfg = PRESET_EVENT_TAHUNAN[preset_ev]
                st.session_state[f"{mode_prefix}_judul_event"] = ev_cfg["judul"]
                st.session_state[loc_state_key] = [
                    {"nama": item["nama"], "wilayah_api": item["wilayah_api"], "hari": []}
                    for item in ev_cfg["lokasi"]
                ]
                st.rerun()

        nama_event = st.text_input(
            "Judul Event / Wilayah Resmi:",
            value=st.session_state.get(f"{mode_prefix}_judul_event", default_judul),
            key=f"{mode_prefix}_judul_event"
        )

        # Upload Background hanya aktif di Event Tahunan; Cuaca Khusus Resmi langsung dari GitHub
        detected_bg = cari_file_background_github(bg_candidates)
        custom_bg_bytes = None
        if allow_bg_upload:
            bg_event_up = st.file_uploader(
                "🖼️ Upload Background Event Tahunan (Opsional - PNG/JPG 1080x1080)",
                type=["png", "jpg", "jpeg"],
                key=f"{mode_prefix}_bg_upload",
                help="Unggah desain background khusus sesuai event tahunan yang sedang berlangsung."
            )
            custom_bg_bytes = bg_event_up.getvalue() if bg_event_up else None
            if custom_bg_bytes:
                st.success("✅ Background event custom aktif untuk flyer ini.")
            elif detected_bg:
                st.caption(f"📂 Background default GitHub: `{os.path.basename(detected_bg)}`")
        else:
            if detected_bg:
                st.caption(f"📂 Background otomatis dari GitHub: `{os.path.basename(detected_bg)}`")
            else:
                st.caption(f"ℹ️ Mencari file background di GitHub: `{bg_candidates[0]}`")

        fc_ck = st.selectbox(
            "Prakirawan On Duty:",
            DAFTAR_FORECASTER,
            key=f"{mode_prefix}_fc_sel"
        )

        d1, d2, d3 = st.columns(3)
        with d1:
            tgl_ck_mulai = st.date_input("Tanggal Mulai", datetime.date.today(), key=f"{mode_prefix}_tgl_mulai")
        with d2:
            tgl_ck_selesai = st.date_input(
                "Tanggal Selesai",
                datetime.date.today() + datetime.timedelta(days=1),
                key=f"{mode_prefix}_tgl_selesai"
            )
        with d3:
            jam_update_ck = st.selectbox(
                "Jam Update Data",
                [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 10, 20, 30, 40, 50)],
                index=127,
                key=f"{mode_prefix}_jam_update"
            )

        if tgl_ck_selesai < tgl_ck_mulai:
            tgl_ck_selesai = tgl_ck_mulai

        total_days = (tgl_ck_selesai - tgl_ck_mulai).days + 1
        max_days_ck = min(total_days, 7)
        if total_days > 7:
            st.warning("Periode maksimum 7 hari. Tanggal selesai dibatasi otomatis.")
            tgl_ck_selesai = tgl_ck_mulai + datetime.timedelta(days=6)

        harian_template = [
            tgl_ck_mulai + datetime.timedelta(days=i)
            for i in range(max_days_ck)
        ]

        if st.button("🌐 Auto-Isi Semua Lokasi dari API BMKG", key=f"{mode_prefix}_autofill_all", use_container_width=True, type="primary"):
            with st.spinner("Menarik data prakiraan BMKG untuk semua lokasi..."):
                berhasil = 0
                for li, loc in enumerate(st.session_state[loc_state_key]):
                    wil_api = loc.get("wilayah_api", "Tibawa (Djalaluddin / Stamet)")
                    adm4 = WILAYAH_BMKG_GORONTALO.get(wil_api, "75.01.03.2001")
                    raw_json, err = fetch_cuaca_bmkg(adm4)
                    if not err and raw_json:
                        for di, tgl in enumerate(harian_template):
                            parsed = ekstrak_cuaca_bmkg_harian(raw_json, tgl)
                            if parsed:
                                for ci, slot_k in enumerate(["pagi", "siang", "malam", "dini"]):
                                    val_k = parsed[slot_k]
                                    if val_k in KONDISI_CUACA_OPSI:
                                        st.session_state[f"{mode_prefix}_sel_{li}_{di}_{ci}"] = val_k
                        berhasil += 1
                if berhasil > 0:
                    st.success(f"Berhasil menarik data API BMKG untuk {berhasil} lokasi!")
                else:
                    st.warning("Gagal mengambil data API BMKG, silakan isi manual.")

        add_c1, add_c2 = st.columns(2)
        with add_c1:
            if st.button("➕ Tambah Lokasi", key=f"{mode_prefix}_add_loc", use_container_width=True):
                st.session_state[loc_state_key].append({
                    "nama": f"Lokasi #{len(st.session_state[loc_state_key])+1}",
                    "wilayah_api": "Tibawa (Djalaluddin / Stamet)",
                    "hari": []
                })
                st.rerun()
        with add_c2:
            if len(st.session_state[loc_state_key]) > 1:
                if st.button("➖ Hapus Lokasi Terakhir", key=f"{mode_prefix}_del_loc", use_container_width=True):
                    st.session_state[loc_state_key].pop()
                    st.rerun()

        wilayah_api_list = list(WILAYAH_BMKG_GORONTALO.keys())

        for li, loc in enumerate(st.session_state[loc_state_key]):
            nama_lokasi_display = loc.get("nama", f"Lokasi #{li+1}") or f"Lokasi #{li+1}"
            with st.expander(
                f"📍 Lokasi #{li+1}  •  {nama_lokasi_display}",
                expanded=(li == 0)
            ):
                loc["nama"] = st.text_input(
                    f"Nama Lokasi / Venue #{li+1}",
                    value=loc.get("nama", f"Lokasi #{li+1}"),
                    key=f"{mode_prefix}_loc_name_{li}"
                )

                cur_wil_api = loc.get("wilayah_api", wilayah_api_list[0])
                idx_wil_api = wilayah_api_list.index(cur_wil_api) if cur_wil_api in wilayah_api_list else 0
                loc["wilayah_api"] = st.selectbox(
                    f"Titik Referensi API BMKG #{li+1}",
                    wilayah_api_list,
                    index=idx_wil_api,
                    key=f"{mode_prefix}_loc_api_{li}"
                )

                loc["hari"] = []
                for di, tgl in enumerate(harian_template):
                    st.markdown(
                        f"<div style='font-size:12px;font-weight:800;color:#31506e;margin:8px 0 4px;'>📅 {tgl_indo(tgl, dengan_hari=True)}</div>",
                        unsafe_allow_html=True
                    )
                    cc1, cc2, cc3, cc4 = st.columns(4)
                    vals = []
                    for ci, (lab, default) in enumerate([
                        ("Pagi", "Cerah Berawan"),
                        ("Siang", "Cerah Berawan"),
                        ("Malam", "Berawan"),
                        ("Dini Hari", "Cerah")
                    ]):
                        with [cc1, cc2, cc3, cc4][ci]:
                            vals.append(
                                st.selectbox(
                                    lab,
                                    KONDISI_CUACA_OPSI,
                                    index=KONDISI_CUACA_OPSI.index(default),
                                    key=f"{mode_prefix}_sel_{li}_{di}_{ci}"
                                )
                            )
                    loc["hari"].append({
                        "tgl_obj": tgl,
                        "pagi": vals[0],
                        "siang": vals[1],
                        "malam": vals[2],
                        "dini": vals[3]
                    })

        ttd_ck = st.file_uploader(
            "✍️ Upload Tanda Tangan / Stempel PDF (Opsional)",
            type=["png", "jpg", "jpeg"],
            key=f"{mode_prefix}_ttd"
        )
        ttd_ck_bytes = ttd_ck.getvalue() if ttd_ck else None

    sample_loc_ck = [
        {"nama_lokasi": x["nama"], "harian": x["hari"]}
        for x in st.session_state[loc_state_key]
    ]
    periode_ck = (
        f"{tgl_indo(tgl_ck_mulai, format_tipe='d B Y')} - "
        f"{tgl_indo(tgl_ck_selesai, format_tipe='d B Y')}"
    )
    pdf_ck_bytes = bytes(
        cetak_pdf_cuaca_khusus(
            nama_event, periode_ck, sample_loc_ck, fc_ck, ttd_ck_bytes,
            jenis_produk=jenis_produk_pdf
        )
    )
    imgs_ck = buat_infografis_cuaca_khusus_multi_page(
        nama_event, periode_ck, sample_loc_ck, jam_update_ck,
        bg_candidates=bg_candidates,
        custom_bg_bytes=custom_bg_bytes,
        header_kicker=header_kicker
    )

    with col_ck_preview:
        st.markdown("""
        <div class="section-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                    <div class="section-title">🖼️ Preview Flyer 3D & Dokumen Resmi</div>
                    <div class="section-sub">Ikon cuaca 3D dan background otomatis diperbarui.</div>
                </div>
                <span class="live-pill"><span class="live-dot"></span>Live 3D Preview</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if imgs_ck:
            st.markdown('<div class="preview-frame">', unsafe_allow_html=True)
            for idx_img, img_bytes in enumerate(imgs_ck):
                st.image(
                    img_bytes,
                    caption=f"Flyer Halaman {idx_img+1} dari {len(imgs_ck)}",
                    use_container_width=True
                )
            st.markdown('</div>', unsafe_allow_html=True)

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                "📄 Download PDF Resmi",
                pdf_ck_bytes,
                file_name=f"{mode_prefix}_{tgl_ck_mulai}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key=f"{mode_prefix}_dl_pdf"
            )
        with dl2:
            if imgs_ck:
                st.download_button(
                    "🎨 Download Flyer PNG",
                    imgs_ck[0],
                    file_name=f"Flyer_{mode_prefix}_Hal1_{tgl_ck_mulai}.png",
                    mime="image/png",
                    use_container_width=True,
                    key=f"{mode_prefix}_dl_png"
                )

        with st.expander("📄 Lihat Live Preview PDF Tabular", expanded=False):
            tampilkan_preview_pdf(pdf_ck_bytes, height=680)


# =========================================================================
# OPTIONAL SUB-MODULES (AMAN JIKA BELUM DIUPLOAD KE GITHUB)
# =========================================================================
try:
    from respon_cepat import render_respon_cepat
except ImportError:
    def render_respon_cepat():
        st.info("ℹ️ Modul **Respon Cepat** (`respon_cepat.py`) belum diunggah ke repositori GitHub.")

try:
    from analisa_lengkap import render_analisa_lengkap
except ImportError:
    def render_analisa_lengkap():
        st.info("ℹ️ Modul **Analisa Lengkap** (`analisa_lengkap.py`) belum diunggah ke repositori GitHub.")

def _load_optional_renderer(module_name, function_name):
    """Muat modul opsional dari root atau subfolder umum deployment."""
    try:
        module = __import__(module_name, fromlist=[function_name])
        return getattr(module, function_name)
    except Exception:
        pass

    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, f"{module_name}.py"),
        os.path.join(base_dir, "modules", f"{module_name}.py"),
        os.path.join(base_dir, "pages", f"{module_name}.py"),
        os.path.join(base_dir, "pages", "meteorologi_publik", f"{module_name}.py"),
        os.path.join(base_dir, "src", f"{module_name}.py"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                spec = importlib.util.spec_from_file_location(module_name, path)
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
                return getattr(module, function_name)
            except Exception as exc:
                st.warning(f"Modul `{module_name}.py` ditemukan tetapi gagal dimuat: {exc}")
                return None
    return None


render_respon_cepat = _load_optional_renderer("respon_cepat", "render_respon_cepat")
render_analisa_lengkap = _load_optional_renderer("analisa_lengkap", "render_analisa_lengkap")
render_hotspot = _load_optional_renderer("hotspot", "render_hotspot")

if render_respon_cepat is None:
    def render_respon_cepat():
        st.info("Modul `respon_cepat.py` belum ditemukan pada root, modules/, pages/, atau src/.")
if render_analisa_lengkap is None:
    def render_analisa_lengkap():
        st.info("Modul `analisa_lengkap.py` belum ditemukan pada root, modules/, pages/, atau src/.")
if render_hotspot is None:
    def render_hotspot():
        st.info("Modul `hotspot.py` belum ditemukan pada root, modules/, pages/, atau src/. Pastikan file ikut di-commit dan berada pada salah satu folder tersebut.")


# =========================================================================
# MAIN RENDER FUNCTION METEOROLOGI PUBLIK (TEMA KAIN KARAWO GORONTALO)
# =========================================================================
def apply_public_dashboard_css():
    """UI shell dengan header bertema Kain Karawo Gorontalo."""
    st.markdown(
        """
        <style>
        :root {
            --bmkg-blue:#087fca;
            --bmkg-dark:#0b315d;
            --bmkg-cyan:#20a9e8;
            --karawo-navy:#0b4f8a;
            --karawo-gold:#16a34a;
            --karawo-crimson:#087fca;
            --ink:#17233b;
            --muted:#64748b;
            --line:#dbe5f0;
            --surface:#ffffff;
            --soft:#f4f8fc;
            --green:#16a34a;
            --shadow:0 10px 28px rgba(12, 31, 63, .16);
        }

        .block-container {
            padding-top: 1rem !important;
            padding-bottom: 2rem !important;
            max-width: 1600px !important;
        }

        /* =========================================================
           HERO HEADER TEMA KAIN KARAWO GORONTALO
           ========================================================= */
        .karawo-hero {
            position: relative;
            overflow: hidden;
            border: 2px solid #16a34a;
            border-radius: 20px;
            padding: 24px 28px;
            margin: 0 0 16px 0;
            background-color: #0b4f8a;
            background-image:
                /* Motif Sulam Geometris Kain Karawo (Belah Ketupat & Bintang Pixel) */
                url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='80' viewBox='0 0 80 80'%3E%3Cg fill='none'%3E%3Cpath d='M0 0h80v80H0z'/%3E%3C!-- Tekstur Tenun --%3E%3Cpath d='M0 20h80M0 40h80M0 60h80M20 0v80M40 0v80M60 0v80' stroke='%23ffffff' stroke-opacity='0.04' stroke-width='1'/%3E%3C!-- Belah Ketupat Karawo Utama --%3E%3Cpolygon points='40,8 56,24 40,40 24,24' stroke='%2316a34a' stroke-opacity='0.65' stroke-width='2'/%3E%3Cpolygon points='40,15 49,24 40,33 31,24' fill='%23087fca' fill-opacity='0.35'/%3E%3Crect x='37' y='21' width='6' height='6' fill='%23ffffff' fill-opacity='0.75'/%3E%3C!-- Motif Samping Karawo --%3E%3Cpolygon points='40,44 52,56 40,68 28,56' stroke='%23ffffff' stroke-opacity='0.65' stroke-width='2'/%3E%3Crect x='37' y='53' width='6' height='6' fill='%23ffffff' fill-opacity='0.30'/%3E%3C!-- Titik Pixel Sulaman --%3E%3Crect x='10' y='37' width='5' height='5' fill='%2316a34a' fill-opacity='0.55'/%3E%3Crect x='65' y='37' width='5' height='5' fill='%2316a34a' fill-opacity='0.55'/%3E%3C/g%3E%3C/svg%3E"),
                linear-gradient(135deg, #087fca 0%, #0b4f8a 55%, #16a34a 100%);
            box-shadow: var(--shadow);
        }

        /* Pita Tepi Atas & Bawah Khas Sulaman Karawo */
        .karawo-hero::before,
        .karawo-hero::after {
            content: "";
            position: absolute;
            left: 0;
            right: 0;
            height: 7px;
            background-image: repeating-linear-gradient(
                90deg,
                #087fca 0px, #087fca 14px,
                #ffffff 14px, #ffffff 28px,
                #16a34a 28px, #16a34a 42px,
                #ffffff 42px, #ffffff 50px
            );
        }
        .karawo-hero::before { top: 0; }
        .karawo-hero::after { bottom: 0; }

        .karawo-hero-inner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            position: relative;
            z-index: 2;
        }
        .karawo-hero-kicker {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 1.4px;
            color: #ffffff;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.55);
            padding: 4px 12px;
            border-radius: 999px;
            text-transform: uppercase;
        }
        .karawo-hero-title {
            color: #ffffff;
            font-size: 32px;
            line-height: 1.1;
            font-weight: 900;
            margin: 8px 0 4px;
            text-shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
        }
        .karawo-hero-sub {
            color: #dbeafe;
            font-size: 13.5px;
            font-weight: 500;
        }
        .karawo-emblem-box {
            flex-shrink: 0;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.65);
            border-radius: 16px;
            padding: 10px 14px;
            text-align: center;
            backdrop-filter: blur(4px);
        }
        .karawo-emblem-lbl {
            font-size: 10px;
            font-weight: 800;
            letter-spacing: 1px;
            color: #ffffff;
            margin-top: 4px;
            text-transform: uppercase;
        }

        .section-card {
            background:linear-gradient(135deg,#ffffff 0%,#eff8ff 72%,#fdf2f8 100%);
            border:1px solid #cfe7f7;
            border-radius:18px;
            padding:16px 18px;
            box-shadow:0 8px 24px rgba(8,127,202,.08);
            margin-bottom:14px;
            position:relative;
            overflow:hidden;
        }
        .section-card:before {
            content:"";position:absolute;left:0;top:0;width:5px;height:100%;
            background:linear-gradient(180deg,#f59e0b,#e11d48,#0284c7);
        }
        .section-title {
            display:flex;align-items:center;gap:9px;
            color:var(--ink);
            font-size:18px;font-weight:850;
            margin:0 0 2px;
        }
        .section-sub {
            color:var(--muted);font-size:12px;margin-bottom:12px;
        }
        .live-pill {
            display:inline-flex;align-items:center;gap:7px;
            background:#dcfce7;color:#15803d;
            border:1px solid #bbf7d0;
            padding:6px 10px;border-radius:999px;
            font-size:11px;font-weight:800;
        }
        .live-dot {
            width:7px;height:7px;border-radius:50%;
            background:#16a34a;display:inline-block;
            box-shadow:0 0 0 4px rgba(22,163,74,.10);
        }

        /* MENU NAVIGASI BERBENTUK KARTU: 5 KOLOM PER BARIS */
        div[data-testid="stTabs"] [data-testid="stTabBar"] {
            display:block !important;
            width:100% !important;
            overflow:visible !important;
            white-space:normal !important;
            height:auto !important;
            border:1px solid #cfe3f2;
            border-radius:18px;
            padding:12px;
            margin:0 0 18px 0;
            background:linear-gradient(135deg,#f3f9ff 0%,#ffffff 52%,#f0faf4 100%);
            box-shadow:0 8px 22px rgba(11,79,138,.08);
        }
        div[data-testid="stTabs"] [data-testid="stTabBar"] > div {
            display:grid !important;
            grid-template-columns:repeat(5,minmax(0,1fr)) !important;
            gap:10px !important;
            width:100% !important;
            overflow:visible !important;
            transform:none !important;
        }
        div[data-testid="stTabs"] [data-testid="stTabBarScrollButton"],
        div[data-testid="stTabs"] button[aria-label*="scroll" i] {
            display:none !important;
        }
        div[data-testid="stTabs"] button[role="tab"] {
            display:flex !important;
            align-items:center !important;
            justify-content:center !important;
            width:100% !important;
            min-width:0 !important;
            min-height:76px !important;
            padding:12px 9px !important;
            margin:0 !important;
            border:1px solid #d5e5f1 !important;
            border-radius:15px !important;
            color:#17436a !important;
            background:linear-gradient(145deg,#ffffff 0%,#edf6ff 100%) !important;
            box-shadow:0 4px 12px rgba(11,79,138,.07);
            font-size:13px !important;
            font-weight:800 !important;
            line-height:1.35 !important;
            text-align:center !important;
            white-space:normal !important;
            overflow-wrap:anywhere !important;
            transition:all .18s ease;
        }
        div[data-testid="stTabs"] button[role="tab"]:hover {
            border-color:#16a34a !important;
            background:linear-gradient(145deg,#ffffff 0%,#e8f7ee 100%) !important;
            box-shadow:0 7px 16px rgba(22,163,74,.13);
            transform:translateY(-2px);
        }
        div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
            color:#ffffff !important;
            border:2px solid #16a34a !important;
            background:linear-gradient(135deg,#087fca 0%,#0b4f8a 72%,#16a34a 100%) !important;
            box-shadow:0 7px 18px rgba(8,127,202,.22);
        }
        @media (max-width: 900px) {
            div[data-testid="stTabs"] [data-testid="stTabBar"] > div {
                grid-template-columns:repeat(3,minmax(0,1fr)) !important;
            }
        }
        @media (max-width: 560px) {
            div[data-testid="stTabs"] [data-testid="stTabBar"] { padding:8px; }
            div[data-testid="stTabs"] [data-testid="stTabBar"] > div {
                grid-template-columns:repeat(2,minmax(0,1fr)) !important;
                gap:7px !important;
            }
            div[data-testid="stTabs"] button[role="tab"] {
                min-height:68px !important;
                font-size:11px !important;
                padding:9px 6px !important;
            }
        }

        div[data-testid="stExpander"] {
            border:1px solid #cfe2f3 !important;
            border-radius:14px !important;
            background:linear-gradient(135deg,#ffffff,#f4f9fd) !important;
            margin-bottom:10px !important;
            overflow:hidden !important;
        }

        div[data-testid="stExpander"] summary {
            color:#173b5f !important;
            font-weight:800 !important;
            min-height:46px !important;
        }

        div[data-testid="stExpander"] summary:hover {
            background:#eef7ff !important;
        }

        div[data-baseweb="select"] > div {
            background:#ffffff !important;
            border:1px solid #cfe2f3 !important;
            border-radius:9px !important;
            color:#24415f !important;
        }

        div[data-testid="stTextInput"] input,
        div[data-testid="stNumberInput"] input,
        div[data-testid="stDateInput"] input,
        div[data-testid="stTimeInput"] input,
        div[data-testid="stTextArea"] textarea {
            background:#ffffff !important;
            color:#24415f !important;
            border:1px solid #cfe2f3 !important;
            border-radius:9px !important;
        }

        .stButton > button, .stDownloadButton > button {
            border-radius:12px !important;
            border:1px solid #b8ddf2 !important;
            background:linear-gradient(135deg,#e9f7ff,#fdf0f7) !important;
            color:#075985 !important;
            font-weight:800 !important;
            box-shadow:0 4px 12px rgba(8,127,202,.08);
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            border-color:#7cc8ee !important;
            transform:translateY(-1px);
        }

        .preview-frame {
            background:linear-gradient(180deg,#f8fbff,#eef5fb);
            border:1px solid #d8e5f1;
            border-radius:16px;
            padding:12px;
        }

        @media (max-width: 900px) {
            .karawo-hero-title {font-size:24px;}
            .karawo-emblem-box {display:none;}
            .block-container {padding-left:1rem !important;padding-right:1rem !important;}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render():
    apply_public_dashboard_css()

    st.markdown("""
    <div class="karawo-hero">
        <div class="karawo-hero-inner">
            <div>
                <div class="karawo-hero-kicker">❖ BMKG DJALALUDDIN GORONTALO • PUBLIC WEATHER SERVICE ❖</div>
                <div class="karawo-hero-title">🌤️ Meteorologi Publik</div>
                <div class="karawo-hero-sub">Layanan Informasi Cuaca Harian, Esok Hari, Cuaca Khusus Resmi & Event Tahunan • Bernuansa Kain Karawo Gorontalo</div>
            </div>
            <div class="karawo-emblem-box">
                <svg width="56" height="56" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
                    <polygon points="32,4 60,32 32,60 4,32" fill="none" stroke="#16a34a" stroke-width="3"/>
                    <polygon points="32,12 52,32 32,52 12,32" fill="#087fca" fill-opacity="0.85" stroke="#ffffff" stroke-width="2"/>
                    <polygon points="32,20 44,32 32,44 20,32" fill="#16a34a" stroke="#ffffff" stroke-width="1.5"/>
                    <rect x="29" y="29" width="6" height="6" fill="#ffffff"/>
                </svg>
                <div class="karawo-emblem-lbl">Motif Karawo</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Jam real-time UTC dan WITA pada header (diperbarui setiap detik di browser).
    st.components.v1.html(
        """
        <div style="display:flex;justify-content:flex-end;align-items:center;gap:8px;flex-wrap:wrap;margin:-6px 2px 14px;">
          <span style="background:#ffffff;color:#075985;border:1px solid #16a34a;border-radius:10px;padding:7px 12px;font-weight:700;">
            📅 <span id="bmkg-wita-date">Memuat tanggal...</span>
          </span>
          <span style="background:#087fca;color:white;border:1px solid #ffffff;border-radius:10px;padding:7px 12px;font-weight:700;">
            UTC <span id="bmkg-utc-clock">--:--:--</span>
          </span>
          <span style="background:#16a34a;color:white;border:1px solid #ffffff;border-radius:10px;padding:7px 12px;font-weight:700;">
            WITA <span id="bmkg-wita-clock">--:--:--</span>
          </span>
        </div>
        <script>
        (function(){
          const utc=document.getElementById('bmkg-utc-clock');
          const wita=document.getElementById('bmkg-wita-clock');
          const date=document.getElementById('bmkg-wita-date');
          function tick(){
            const now=new Date();
            if(date) date.textContent=new Intl.DateTimeFormat('id-ID',{
              timeZone:'Asia/Makassar',weekday:'long',day:'2-digit',month:'long',year:'numeric'
            }).format(now);
            if(utc) utc.textContent=new Intl.DateTimeFormat('id-ID',{
              timeZone:'UTC',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false
            }).format(now);
            if(wita) wita.textContent=new Intl.DateTimeFormat('id-ID',{
              timeZone:'Asia/Makassar',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false
            }).format(now);
          }
          tick(); setInterval(tick,1000);
        })();
        </script>
        """,
        height=52,
        scrolling=False
    )

    # Navigasi utama berbentuk kartu: 6 kartu per baris, bukan st.tabs().
    # Dengan demikian semua menu terlihat sekaligus tanpa panah/geser horizontal.
    MENU_UTAMA = [
        ("harian", "☀️", "Prakiraan\nHarian"),
        ("esok", "🌤️", "Prakiraan\nEsok Hari"),
        ("khusus", "🏛️", "Cuaca Khusus\nResmi"),
        ("event", "🎉", "Cuaca Event\nTahunan"),
        ("3h", "📅", "Prospek\n3 Harian"),
        ("mingguan", "📆", "Prospek\nMingguan"),
        ("pr", "📰", "Press\nRelease"),
        ("cap", "⚠️", "CAP Alert\nBMKG"),
        ("respon", "🚨", "Respon\nCepat"),
        ("analisa", "📊", "Analisa\nLengkap"),
        ("hotspot", "🔥", "Hotspot"),
        ("link_terkait", "🔗", "Link Terkait"),
    ]
    if "menu_utama_aktif" not in st.session_state:
        st.session_state["menu_utama_aktif"] = "harian"

    st.markdown("""
    <style>
    /* Ukuran ringkas khusus kartu navigasi; tombol pada formulir tidak ikut berubah. */
    div[class*="st-key-kartu_menu_"] button {
        width:100%; min-height:58px; height:58px; white-space:pre-line;
        padding:7px 6px !important;
        border:1px solid #cbdde9; border-radius:12px;
        background:linear-gradient(145deg,#ffffff 0%,#eef8ff 58%,#effaf3 100%);
        color:#12324a; font-weight:700; font-size:12px;
        line-height:1.2;
        box-shadow:0 2px 8px rgba(16,55,80,.06);
        transition:all .18s ease;
    }
    div[class*="st-key-kartu_menu_"] button:hover {
        border-color:#16a34a; color:#075985;
        box-shadow:0 5px 12px rgba(8,127,202,.13);
        transform:translateY(-1px);
    }
    div[class*="st-key-kartu_menu_"] button[kind=primary] {
        background:linear-gradient(135deg,#087fca 0%,#16a34a 100%);
        color:#ffffff; border:2px solid #ffffff;
        box-shadow:0 4px 12px rgba(8,127,202,.18);
    }
    @media (max-width: 900px) {
        div[class*="st-key-kartu_menu_"] button {min-height:54px;height:54px;font-size:11px;}
    }
    </style>
    """, unsafe_allow_html=True)

    for start in range(0, len(MENU_UTAMA), 6):
        kelompok_menu = MENU_UTAMA[start:start + 6]
        kolom_menu = st.columns(6, gap="small")
        # Kartu menu ditampilkan dalam dua baris, masing-masing maksimal enam kartu.
        pasangan_kolom = list(zip(kolom_menu, kelompok_menu))
        for kolom, (menu_key, ikon, nama_menu) in pasangan_kolom:
            aktif = st.session_state["menu_utama_aktif"] == menu_key
            with kolom:
                if st.button(
                    f"{ikon}\n{nama_menu}",
                    key=f"kartu_menu_{menu_key}",
                    type="primary" if aktif else "secondary",
                    use_container_width=True
                ):
                    st.session_state["menu_utama_aktif"] = menu_key
                    st.rerun()

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # Hanya bagian dari menu yang dipilih yang dijalankan.
    _menu_aktif = st.session_state["menu_utama_aktif"]

    # ------------------------------------------------------------------
    # TAB 1: PRAKIRAAN CUACA HARIAN (BG GITHUB + OPSI UPLOAD MANUAL)
    # ------------------------------------------------------------------
    if _menu_aktif == "harian":
        _render_tab_cuaca_harian_esok(
            mode_key="harian",
            default_date=datetime.date.today(),
            judul_section="☀️ Input Prakiraan Cuaca Harian",
            sub_section="Tarik data otomatis dari API BMKG atau input manual • Background dari GitHub / Upload Custom.",
            judul_flyer_default="PRAKIRAAN CUACA HARIAN PROVINSI GORONTALO",
            bg_candidates=BG_CANDIDATES_HARIAN,
            allow_bg_upload=False
        )

    # ------------------------------------------------------------------
    # TAB 2: PRAKIRAAN CUACA ESOK HARI (BG OTOMATIS DARI GITHUB)
    # ------------------------------------------------------------------
    if _menu_aktif == "esok":
        _render_tab_cuaca_harian_esok(
            mode_key="esok",
            default_date=datetime.date.today() + datetime.timedelta(days=1),
            judul_section="🌤️ Input Prakiraan Cuaca Esok Hari",
            sub_section="Prakiraan cuaca hari esok (H+1) via API BMKG atau manual • Background diunggah manual.",
            judul_flyer_default="PRAKIRAAN CUACA ESOK HARI PROVINSI GORONTALO",
            bg_candidates=(),
            allow_bg_upload=True
        )

    # ------------------------------------------------------------------
    # TAB 3: PRAKIRAAN CUACA KHUSUS RESMI (BG OTOMATIS DARI GITHUB)
    # ------------------------------------------------------------------
    if _menu_aktif == "khusus":
        _render_tab_cuaca_khusus_atau_event(mode_prefix="ck_resmi", is_event_tahunan=False)

    # ------------------------------------------------------------------
    # TAB 4: PRAKIRAAN CUACA EVENT TAHUNAN (BG GITHUB + UPLOAD MANUAL)
    # ------------------------------------------------------------------
    if _menu_aktif == "event":
        _render_tab_cuaca_khusus_atau_event(mode_prefix="ck_event", is_event_tahunan=True)

    # ------------------------------------------------------------------
    # TAB 5: PROSPEK 3 HARIAN (BG OTOMATIS DARI GITHUB)
    # ------------------------------------------------------------------
    if _menu_aktif == "3h":
        LEVEL_3H = [
            "WASPADA (hujan sedang - lebat)",
            "SIAGA (hujan lebat - sangat lebat)",
            "AWAS (hujan sangat lebat - ekstrem)",
            "Peringatan Dini Angin Kencang",
        ]

        if "p3h_entries" not in st.session_state:
            st.session_state["p3h_entries"] = {
                1: [{"level": LEVEL_3H[0], "wilayah": [], "kecamatan": ""}],
                2: [{"level": LEVEL_3H[0], "wilayah": [], "kecamatan": ""}],
                3: [{"level": LEVEL_3H[0], "wilayah": [], "kecamatan": ""}],
            }

        col_form, col_preview = st.columns([1.02, 0.98], gap="large")

        with col_form:
            st.markdown("""
            <div class="section-card">
                <div class="section-title">📄 Input Prospek 3 Harian</div>
                <div class="section-sub">Buat prospek cuaca 3 harian Provinsi Gorontalo • Background otomatis dari GitHub.</div>
            </div>
            """, unsafe_allow_html=True)

            reset_col1, reset_col2 = st.columns([4, 1])
            with reset_col1:
                detected_3h = cari_file_background_github(BG_CANDIDATES_3HARIAN)
                if detected_3h:
                    st.caption(f"📂 Background otomatis dari GitHub: `{os.path.basename(detected_3h)}`")
                else:
                    st.caption(f"ℹ️ Mencari file background di GitHub: `{BG_CANDIDATES_3HARIAN[0]}`")
            with reset_col2:
                if st.button("🧹 Reset", key="reset_p3h_modern", use_container_width=True):
                    for k in ["p3h_entries", "p3h_signature", "preset_3h_complete",
                              "txt_narasi_3h_complete", "txt_pumum_3h_complete",
                              "txt_himbauan_3h_complete"]:
                        st.session_state.pop(k, None)
                    st.rerun()

            tgl_mulai_3h = st.date_input(
                "Tanggal Mulai Berlaku",
                datetime.date.today(),
                key="tgl_start_3h_complete"
            )
            tgl_2 = tgl_mulai_3h + datetime.timedelta(days=1)
            tgl_3 = tgl_mulai_3h + datetime.timedelta(days=2)

            st.markdown(
                f"""
                <div style="background:#e7f3ff;border:1px solid #c7e3fb;border-radius:12px;
                            padding:10px 13px;color:#075985;font-size:12px;margin:6px 0 12px;">
                    <b>📅 Periode:</b> {tgl_indo(tgl_mulai_3h, dengan_hari=True)}
                    s/d {tgl_indo(tgl_3, dengan_hari=True)}
                </div>
                """,
                unsafe_allow_html=True,
            )

            preset_sel = st.selectbox(
                "Template Narasi Atmosfer",
                ["- Pilih Preset -"] + list(PRESET_NARASI_3H.keys()),
                key="preset_3h_complete"
            )
            default_narasi = (
                PRESET_NARASI_3H[preset_sel]
                if preset_sel != "- Pilih Preset -"
                else st.session_state.get(
                    "txt_narasi_3h_complete",
                    "Dinamika atmosfer menunjukkan kondisi labilitas atmosfer lokal di wilayah Gorontalo cenderung kondusif untuk pembentukan awan hujan."
                )
            )
            narasi_3h = st.text_area(
                "A. Kondisi Umum",
                value=default_narasi,
                height=105,
                key="txt_narasi_3h_complete"
            )
            p_umum_3h = st.text_area(
                "B. Prakiraan Cuaca Secara Umum",
                value=st.session_state.get(
                    "txt_pumum_3h_complete",
                    "Secara umum dalam 3 hari ke depan, kondisi cuaca di wilayah Gorontalo diprakirakan cerah berawan hingga berawan, dengan potensi hujan ringan hingga sedang di beberapa wilayah."
                ),
                height=105,
                key="txt_pumum_3h_complete"
            )

            def _render_p3h_day_modern(day_no, tanggal, accent):
                entries = st.session_state["p3h_entries"][day_no]
                with st.expander(
                    f"📅 HARI ke-{day_no}  •  {tgl_indo(tanggal, dengan_hari=True)}  •  {len(entries)} entri",
                    expanded=False
                ):
                    for idx, entry in enumerate(entries):
                        head1, head2 = st.columns([5, 1])
                        with head1:
                            st.markdown(f"**🔹 Entry #{idx+1}**")
                        with head2:
                            if len(entries) > 1 and st.button(
                                "🗑️", key=f"p3h_del_mod_{day_no}_{idx}",
                                help="Hapus entry", use_container_width=True
                            ):
                                entries.pop(idx)
                                st.rerun()

                        level = st.selectbox(
                            f"Level Peringatan #{idx+1}",
                            LEVEL_3H,
                            index=LEVEL_3H.index(entry.get("level", LEVEL_3H[0]))
                            if entry.get("level", LEVEL_3H[0]) in LEVEL_3H else 0,
                            key=f"p3h_level_mod_{day_no}_{idx}"
                        )
                        entry["level"] = level

                        wilayah = st.multiselect(
                            f"Kabupaten/Kota #{idx+1}",
                            DAFTAR_WILAYAH,
                            default=entry.get("wilayah", []),
                            key=f"p3h_wilayah_mod_{day_no}_{idx}"
                        )
                        entry["wilayah"] = wilayah

                        kecamatan = st.text_input(
                            f"Detail Kecamatan #{idx+1} (pisahkan ';' per kabupaten)",
                            value=entry.get("kecamatan", ""),
                            placeholder="Contoh: Popayato ; Tilamuta",
                            key=f"p3h_kec_mod_{day_no}_{idx}"
                        )
                        entry["kecamatan"] = kecamatan

                    if st.button(
                        f"➕ Tambah Level di Hari ke-{day_no}",
                        key=f"p3h_add_mod_{day_no}"
                    ):
                        entries.append({
                            "level": LEVEL_3H[0],
                            "wilayah": [],
                            "kecamatan": ""
                        })
                        st.rerun()

            _render_p3h_day_modern(1, tgl_mulai_3h, "#0ea5e9")
            _render_p3h_day_modern(2, tgl_2, "#16a34a")
            _render_p3h_day_modern(3, tgl_3, "#f59e0b")

            himbauan_3h = st.text_area(
                "C. Himbauan Keselamatan",
                value=st.session_state.get(
                    "txt_himbauan_3h_complete",
                    "Masyarakat dihimbau agar tetap waspada."
                ),
                height=80,
                key="txt_himbauan_3h_complete"
            )

            fc_3h = st.selectbox(
                "Forecaster On Duty",
                DAFTAR_FORECASTER,
                key="fc_3h_complete"
            )

            ttd_3h = st.file_uploader(
                "✍️ Upload Tanda Tangan / Stempel (Opsional)",
                type=["png", "jpg", "jpeg"],
                key="p3h_signature"
            )
            ttd_bytes_3h = ttd_3h.getvalue() if ttd_3h else None

        list_waspada = {1: [], 2: [], 3: []}
        list_siaga = {1: [], 2: [], 3: []}
        list_awas = {1: [], 2: [], 3: []}
        list_angin = {1: [], 2: [], 3: []}

        for dno in [1, 2, 3]:
            for entry in st.session_state["p3h_entries"][dno]:
                item = {
                    "tgl": tgl_indo(
                        {1: tgl_mulai_3h, 2: tgl_2, 3: tgl_3}[dno],
                        format_tipe="d B"
                    ),
                    "wilayah": ", ".join(entry.get("wilayah", [])) or "Nihil",
                    "kecamatan": entry.get("kecamatan", "").strip()
                }
                if item["kecamatan"]:
                    item["wilayah"] += f" ({item['kecamatan']})"

                level = entry.get("level", LEVEL_3H[0])
                if level.startswith("WASPADA"):
                    list_waspada[dno].append(item)
                elif level.startswith("SIAGA"):
                    list_siaga[dno].append(item)
                elif level.startswith("AWAS"):
                    list_awas[dno].append(item)
                else:
                    list_angin[dno].append(item)

        img_3h_complete = buat_infografis_tabel_peringatan(
            f"{tgl_indo(tgl_mulai_3h, format_tipe='d B')} - {tgl_indo(tgl_3, format_tipe='d B Y')}",
            [x for d in [1, 2, 3] for x in list_waspada[d]],
            [x for d in [1, 2, 3] for x in list_siaga[d]],
            [x for d in [1, 2, 3] for x in list_awas[d]],
            [x for d in [1, 2, 3] for x in list_angin[d]],
            fc_3h,
            bg_candidates=BG_CANDIDATES_3HARIAN
        )

        pdf_3h_complete = bytes(cetak_pdf_3harian(
            tgl_mulai_3h, tgl_2, tgl_3, narasi_3h, p_umum_3h,
            list_waspada, list_siaga, list_awas, list_angin,
            himbauan_3h, fc_3h, ttd_bytes_3h
        ))

        with col_preview:
            st.markdown("""
            <div class="section-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div class="section-title">🖼️ Preview Flyer 3 Harian</div>
                        <div class="section-sub">Preview otomatis mengikuti input di sebelah kiri.</div>
                    </div>
                    <span class="live-pill"><span class="live-dot"></span>Live Preview</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown('<div class="preview-frame">', unsafe_allow_html=True)
            st.image(img_3h_complete, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

            b1, b2 = st.columns(2)
            with b1:
                st.download_button(
                    "📄 Download PDF",
                    pdf_3h_complete,
                    file_name=f"Prospek_3Harian_{tgl_mulai_3h}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="p3h_pdf_modern"
                )
            with b2:
                st.download_button(
                    "🎨 Download Flyer",
                    img_3h_complete,
                    file_name=f"Flyer_3Harian_{tgl_mulai_3h}.png",
                    mime="image/png",
                    use_container_width=True,
                    key="p3h_flyer_modern"
                )

            with st.expander("📄 Lihat Preview PDF Resmi", expanded=False):
                tampilkan_preview_pdf(pdf_3h_complete, height=680)

    # ------------------------------------------------------------------
    # TAB 6: PROSPEK MINGGUAN
    # ------------------------------------------------------------------
    if _menu_aktif == "mingguan":
        st.markdown("<div style='background:#0788c9;color:white;padding:9px 16px;border-radius:22px;display:inline-block;font-weight:800;margin-bottom:12px;'>📆 Input Prospek Mingguan (7 Hari)</div>", unsafe_allow_html=True)

        def reset_mingguan():
            for k in ["tgl_m1", "txt_din_m", "txt_ku_m", "wil_m_p1", "wil_m_p2", "kec_m_p1", "kec_m_p2", "peringatan_m", "himbauan_m", "kepala_m_sel"]:
                st.session_state.pop(k, None)
            st.rerun()

        st.button("🖌️ Reset Form", key="reset_mingguan", on_click=reset_mingguan)
        c_m1, c_m2 = st.columns([1.05, 0.95], gap="large")

        with c_m1:
            with st.expander("📝 Input Prospek Mingguan • 7 Hari", expanded=True):
                tgl_m1 = st.date_input("Tanggal Mulai Berlaku", datetime.date.today(), key="tgl_m1")
                tgl_m7 = tgl_m1 + datetime.timedelta(days=6)
                st.markdown(f"**Periode:** {tgl_indo(tgl_m1, dengan_hari=True)} s/d {tgl_indo(tgl_m7, dengan_hari=True)}")

                din_atmo_m = st.text_area("A. Dinamika Atmosfer:", value="Kondisi dinamika atmosfer di wilayah Gorontalo dipengaruhi oleh kelembapan udara relatif yang basah.", height=70, key="txt_din_m")
                kond_umum_m = st.text_area("B. Kondisi Umum:", value="Secara umum cuaca sepekan ke depan diprakirakan cerah berawan hingga berawan dengan potensi hujan.", height=70, key="txt_ku_m")

                st.markdown(f"📌 **PERIODE 1 ({tgl_indo(tgl_m1, format_tipe='d B')} - {tgl_indo(tgl_m1+datetime.timedelta(days=2), format_tipe='d B Y')})**")
                wil_m_p1 = st.multiselect("Kabupaten Periode 1:", DAFTAR_WILAYAH, default=["Kab. Pohuwato", "Kab. Boalemo"], key="wil_m_p1")
                kec_m_p1 = st.text_input("Detail Kecamatan Periode 1:", value="Pohuwato, Buntulia, Tilamuta", key="kec_m_p1")

                st.markdown(f"📌 **PERIODE 2 ({tgl_indo(tgl_m1+datetime.timedelta(days=3), format_tipe='d B')} - {tgl_indo(tgl_m7, format_tipe='d B Y')})**")
                wil_m_p2 = st.multiselect("Kabupaten Periode 2:", DAFTAR_WILAYAH, default=["Kab. Gorontalo", "Kab. Gorontalo Utara"], key="wil_m_p2")
                kec_m_p2 = st.text_input("Detail Kecamatan Periode 2:", value="Tibawa, Limboto, Kwandang", key="kec_m_p2")

                st.markdown("📌 **D. PERINGATAN DINI**")
                peringatan_m = st.text_area("Kabupaten Peringatan Dini:", value="Waspada potensi hujan sedang-lebat disertai kilat/petir dan angin kencang di wilayah yang berpotensi.", height=70, key="peringatan_m")
                himbauan_m = st.text_area("E. Himbauan:", value="Masyarakat dihimbau agar tetap waspada dan berhati-hati terhadap dampak bencana hidrometeorologi.", height=70, key="himbauan_m")
                kepala_m = st.selectbox("Penandatangan (Kepala Stasiun):", DAFTAR_KEPALA, key="kepala_m_sel")
                ttd_m = st.file_uploader("🖼️ Upload Tanda Tangan / Stempel PDF (Opsional):", type=["png", "jpg", "jpeg"], key="ttd_m")
                ttd_m_bytes = ttd_m.getvalue() if ttd_m else None

        p1_lbl = f"{tgl_indo(tgl_m1, format_tipe='d B')} - {tgl_indo(tgl_m1+datetime.timedelta(days=2), format_tipe='d B Y')}"
        p2_lbl = f"{tgl_indo(tgl_m1+datetime.timedelta(days=3), format_tipe='d B')} - {tgl_indo(tgl_m7, format_tipe='d B Y')}"
        p1_txt = f"Potensi Hujan: {', '.join(wil_m_p1) if wil_m_p1 else 'Nihil'} ({kec_m_p1})."
        p2_txt = f"Potensi Hujan: {', '.join(wil_m_p2) if wil_m_p2 else 'Nihil'} ({kec_m_p2})."
        pdf_m_bytes = bytes(cetak_pdf_mingguan(tgl_m1, tgl_m7, din_atmo_m, kond_umum_m, p1_lbl, p1_txt, p2_lbl, p2_txt, peringatan_m, himbauan_m, kepala_m, ttd_m_bytes))

        whatsapp_m = f"PROSPEK CUACA SEPEKAN KEDEPAN PROVINSI GORONTALO\n(Periode {tgl_indo(tgl_m1, format_tipe='d B')} - {tgl_indo(tgl_m7, format_tipe='d B Y')})\n\nA. DINAMIKA ATMOSFER\n{din_atmo_m}\n\nB. KONDISI UMUM\n{kond_umum_m}\n\nC. POTENSI HUJAN SEPEKAN KE DEPAN\n[Periode 1: {p1_lbl}]\n{p1_txt}\n\n[Periode 2: {p2_lbl}]\n{p2_txt}\n\nD. PERINGATAN DINI\n{peringatan_m}\n\nE. HIMBAUAN\n{himbauan_m}\n\nKepala Stasiun Meteorologi Kelas I Djalaluddin Gorontalo\n{kepala_m}"

        with c_m2:
            st.markdown("<div style='background:#0788c9;color:white;padding:9px 16px;border-radius:22px;display:inline-block;font-weight:800;margin-bottom:12px;'>📋 Preview WhatsApp Mingguan</div>", unsafe_allow_html=True)
            st.code(whatsapp_m, language=None)
            a1, a2 = st.columns(2)
            with a1:
                if st.button("💾 Simpan DB", key="save_mingguan", use_container_width=True, type="primary"):
                    st.success("Data Prospek Mingguan siap disimpan ke database.")
            with a2:
                st.download_button("📄 Cetak PDF Resmi", pdf_m_bytes, file_name=f"Prospek_Mingguan_{tgl_m1}.pdf", mime="application/pdf", use_container_width=True)

            with st.expander("📄 Lihat Live Preview PDF Dokumen Resmi Mingguan", expanded=True):
                tampilkan_preview_pdf(pdf_m_bytes, height=620)

    # ------------------------------------------------------------------
    # TAB 7: PRESS RELEASE
    # ------------------------------------------------------------------
    if _menu_aktif == "pr":
        st.markdown("<div style='background:#0788c9;color:white;padding:9px 16px;border-radius:22px;display:inline-block;font-weight:800;margin-bottom:12px;'>📰 Form Press Release Cuaca Ekstrem</div>", unsafe_allow_html=True)

        preset_pr = {
            "Labilitas Atmosfer & Konvergensi": "Memperhatikan saat ini sebagian besar wilayah Gorontalo berada dalam kondisi atmosfer yang labil disertai adanya daerah konvergensi (penumpukan massa udara) dan belokan angin. Suhu muka laut yang relatif hangat memicu peningkatan pasokan uap air yang mendukung pertumbuhan awan-awan konvektif secara masif di wilayah Gorontalo.",
            "Kelembapan Tinggi": "Kelembapan udara lapisan bawah hingga menengah yang tinggi mendukung pertumbuhan awan konvektif dan meningkatkan potensi hujan dengan intensitas sedang hingga lebat di sejumlah wilayah.",
            "Konvergensi": "Terpantau daerah konvergensi dan belokan angin di sekitar wilayah Gorontalo yang dapat meningkatkan pertumbuhan awan konvektif serta potensi cuaca ekstrem."
        }
        impact_ops = ["banjir", "banjir bandang", "tanah longsor", "pohon tumbang", "jalan licin", "angin kencang", "gelombang tinggi"]
        bencana_ops = ["hujan lebat", "banjir", "tanah longsor", "angin kencang", "puting beliung", "gelombang tinggi"]

        c_pr1, c_pr2 = st.columns([1.05, 0.95], gap="large")
        with c_pr1:
            no_surat = st.text_input("Nomor Surat / Rilis:", value="ME.02.04/001/KGOR/XII/2026", key="pr_no_surat")
            tgl_start_pr = st.date_input("Tanggal Mulai Periode:", datetime.date.today(), key="pr_tgl_start")
            tgl_end_pr = st.date_input("Tanggal Selesai Periode:", datetime.date.today()+datetime.timedelta(days=5), key="pr_tgl_end")
            wilayah_pr = st.multiselect("📍 Wilayah Berpotensi Ekstrem:", DAFTAR_WILAYAH, default=DAFTAR_WILAYAH, key="pr_wilayah")
            bencana_pr = st.multiselect("🌊 Potensi Bencana Hidrometeorologi:", bencana_ops, default=["hujan lebat","banjir","tanah longsor","angin kencang","puting beliung"], key="pr_bencana")
            preset_choice = st.selectbox("🎯 Preset Dinamika Atmosfer:", list(preset_pr.keys()), key="pr_preset")
            narasi_pr = st.text_area("Dinamika Atmosfer (Paragraf 2):", value=preset_pr[preset_choice], height=115, key="pr_narasi")
            dampak_pr = st.multiselect("⚠️ Potensi Dampak Yang Perlu Diantisipasi:", impact_ops, default=["banjir","banjir bandang","tanah longsor","pohon tumbang","jalan licin"], key="pr_dampak")
            himbauan_tambahan_pr = st.text_area("ℹ️ Tautan / Himbauan Tambahan:", value="Informasi pemantauan cuaca terkini dapat diakses melalui website stasiun dan media sosial InfoBMKG Gorontalo.", height=60, key="pr_himbauan")

            st.markdown("### ✍️ Tanda Tangan & Penandatangan")
            kepala_pr = st.selectbox("Kepala Stasiun:", DAFTAR_KEPALA, key="pr_kepala")
            nip_pr = st.text_input("NIP Kepala Stasiun:", value="197312151995031001", key="pr_nip")
            tgl_terbit_pr = st.date_input("Tanggal Terbit Surat:", datetime.date.today(), key="pr_tgl_terbit")
            ttd_pr = st.file_uploader("🖼️ Upload Tanda Tangan / Stempel PDF (Opsional - PNG/JPG):", type=["png","jpg","jpeg"], key="ttd_pr")
            ttd_pr_bytes = ttd_pr.getvalue() if ttd_pr else None

        pdf_pr_bytes = bytes(cetak_pdf_press_release(no_surat, "KEWASPADAAN CUACA EKSTREM", tgl_start_pr, tgl_end_pr, wilayah_pr, bencana_pr, narasi_pr, dampak_pr, himbauan_tambahan_pr, kepala_pr, nip_pr, tgl_terbit_pr, ttd_pr_bytes))

        with c_pr2:
            st.markdown("<div style='background:#0788c9;color:white;padding:9px 16px;border-radius:22px;display:inline-block;font-weight:800;margin-bottom:12px;'>📄 Preview & Live PDF Press Release</div>", unsafe_allow_html=True)
            st.download_button("📄 Unduh PDF Press Release Resmi", pdf_pr_bytes, file_name=f"Press_Release_BMKG_{tgl_start_pr}.pdf", mime="application/pdf", use_container_width=True)
            tampilkan_preview_pdf(pdf_pr_bytes, height=620)

    # ------------------------------------------------------------------
    # TAB 8: CAP ALERT NOWCAST BMKG
    # ------------------------------------------------------------------
    if _menu_aktif == "cap":
        st.subheader("📢 Peringatan Dini Cuaca BMKG (CAP Alert Nowcast RSS)")
        
        col_r1, col_r2 = st.columns([2.5, 1])
        with col_r1:
            st.caption("Sumber Live Stream CAP RSS: `https://www.bmkg.go.id/alerts/nowcast/id/rss.xml`")
        with col_r2:
            if st.button("🔄 Refresh RSS CAP Alert", use_container_width=True, type="primary"):
                st.cache_data.clear()
                st.rerun()

        cap_items, cap_err = fetch_bmkg_cap_rss()

        if cap_err:
            st.error(f"❌ Gagal mengambil data RSS CAP Alert: {cap_err}")
        elif not cap_items:
            st.info("🟢 Tidak ada peringatan dini cuaca ekstrem *nowcast* aktif untuk wilayah Provinsi Gorontalo saat ini.")
        else:
            st.success(f"⚠️ Ditemukan {len(cap_items)} Peringatan Dini Cuaca Aktif Wilayah Gorontalo!")
            for item in cap_items:
                st.markdown(f"""
                <div style="background-color: #fef2f2; border-left: 5px solid #ef4444; border-radius: 8px; padding: 15px; margin-bottom: 15px;">
                    <h4 style="margin:0 0 5px 0; color:#dc2626;"><a href="{item['link']}" target="_blank" style="text-decoration:none; color:#dc2626;">{item['title']}</a></h4>
                    <p style="margin:0; font-size:12px; color:#64748b;"><b>Dipublikasikan:</b> {item['pubDate']} | <b>Oleh:</b> {item['author']}</p>
                    <hr style="margin:10px 0; border:0; border-top:1px solid #fca5a5;">
                    <p style="margin:0; font-size:13px; color:#1e293b;">{item['description']}</p>
                </div>
                """, unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # TAB 9-11: MODUL LANJUTAN
    # ------------------------------------------------------------------
    if _menu_aktif == "respon":
        render_respon_cepat()

    if _menu_aktif == "analisa":
        render_analisa_lengkap()

    if _menu_aktif == "hotspot":
        render_hotspot()

    if _menu_aktif == "link_terkait":
        st.markdown("""
        <div style="padding:12px 16px;border-radius:14px;background:linear-gradient(120deg,#eaf5ff,#effaf3);border:1px solid #cfe4ef;margin-bottom:10px;">
          <h2 style="margin:0;color:#12324a;font-size:22px;">🔗 Link Terkait</h2>
          <p style="margin:4px 0 0;color:#476477;font-size:12px;">Kumpulan tautan pemantauan atmosfer, peringatan dini, informasi maritim, dan iklim.</p>
        </div>
        """, unsafe_allow_html=True)

        LINK_TERKAIT = [
            ("🌏", "Monitoring MJO – NCICS", "Pemantauan Madden-Julian Oscillation (MJO).", "https://ncics.org/portfolio/monitor/mjo/"),
            ("🌧️", "Peringatan Dini Hujan Gorontalo (PDF)", "Dokumen peringatan dini hujan wilayah Gorontalo.", "https://cuaca.bmkg.go.id/data/public/peringdi/df/pdf/peringatan_dini_hujan_gorontalo.pdf"),
            ("📅", "Peringatan Dini Curah Hujan Harian", "Informasi peringatan dini curah hujan harian BMKG.", "https://www.bmkg.go.id/peringatan-dini/curah-hujan/harian"),
            ("🌦️", "Peringatan Dini Curah Hujan", "Halaman informasi peringatan dini curah hujan BMKG.", "https://www.bmkg.go.id/peringatan-dini/curah-hujan/"),
            ("🛰️", "Event DWT BMKG", "Peta pemantauan event DWT BMKG.", "https://publik.bmkg.go.id/event/dwt/#c=0.5709,121.7174&z=8.5&m=darat&o=radar"),
            ("🌊", "Analisis Maritim BMKG", "Portal analisis meteorologi maritim BMKG.", "https://api-maritim.bmkg.go.id/met/analisis/"),
            ("🧭", "Tools Maritim BMKG", "Kumpulan perangkat dan tools informasi maritim.", "https://maritim.bmkg.go.id/tools/"),
            ("🌐", "InaSIAM BMKG", "Portal informasi dan pemantauan iklim/atmosfer InaSIAM.", "https://inasiam.bmkg.go.id/?zoom=4.11&lat=-0.4&lng=113.85"),
            ("⚠️", "SIGNATURE – Dashboard Meteorologi", "Dashboard pemantauan SIGNATURE BMKG.", "https://signature.bmkg.go.id/aware/dashboard-met/"),
            ("🌤️", "Informasi Iklim BMKG", "Portal informasi iklim BMKG.", "https://iklim.bmkg.go.id/id/"),
        ]

        for i in range(0, len(LINK_TERKAIT), 2):
            cols = st.columns(2, gap="medium")
            for col, item in zip(cols, LINK_TERKAIT[i:i+2]):
                ikon, judul, deskripsi, url = item
                with col:
                    st.markdown(f"""
                    <a href="{url}" target="_blank" rel="noopener noreferrer" style="display:block;text-decoration:none;color:inherit;">
                      <div style="height:100%;min-height:78px;padding:10px 12px;margin-bottom:8px;border:1px solid #cbdde9;border-radius:12px;background:linear-gradient(145deg,#ffffff 0%,#f0f8ff 62%,#f0faf3 100%);box-shadow:0 2px 8px rgba(16,55,80,.05);">
                        <div style="font-size:17px;display:inline-block;margin-right:6px;">{ikon}</div><span style="font-size:13px;font-weight:750;color:#12324a;">{judul} ↗</span>
                        <div style="font-size:11px;line-height:1.35;color:#587184;margin-top:5px;">{deskripsi}</div>
                      </div>
                    </a>
                    """, unsafe_allow_html=True)
