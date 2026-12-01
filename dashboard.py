import base64
import datetime
import io
import os
import sqlite3
import textwrap
import re
import tempfile
import requests
import xml.etree.ElementTree as ET
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont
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
# HELPER INFOGRAFIS & DRAWING CANVAS
# =========================================================================
def muat_font(font_name, size, fallback_path):
    try:
        return ImageFont.truetype(font_name, size)
    except Exception:
        try:
            return ImageFont.truetype(fallback_path, size)
        except Exception:
            return ImageFont.load_default()

def muat_background(bg_filename, width, height, custom_bg_bytes=None):
    """Memuat background dari file upload manual (jika ada), lalu fallback ke file lokal / canvas solid."""
    if custom_bg_bytes:
        try:
            return Image.open(io.BytesIO(custom_bg_bytes)).convert("RGBA").resize((width, height))
        except Exception:
            pass

    base_dir = os.path.dirname(os.path.abspath(__file__))
    bg_candidates = [
        bg_filename,
        os.path.join(base_dir, bg_filename),
        os.path.join(os.getcwd(), bg_filename)
    ]
    for bg_path in bg_candidates:
        if os.path.exists(bg_path):
            try:
                return Image.open(bg_path).convert("RGBA").resize((width, height))
            except Exception:
                pass
    return Image.new("RGBA", (width, height), (15, 23, 42, 255))

def gambar_ikon_cuaca(draw, x, y, kond_str):
    k = str(kond_str).lower()
    if "petir" in k:
        draw.ellipse([x, y, x + 35, y + 25], fill="#94a3b8")
        draw.polygon([(x + 15, y + 20), (x + 10, y + 35), (x + 20, y + 35), (x + 15, y + 50)], fill="#facc15")
    elif "lebat" in k or "sedang" in k:
        draw.ellipse([x, y, x + 35, y + 25], fill="#64748b")
        for i in range(3):
            draw.line([(x + 10 + i * 8, y + 28), (x + 5 + i * 8, y + 40)], fill="#38bdf8", width=2)
    elif "hujan" in k or "ringan" in k:
        draw.ellipse([x, y, x + 35, y + 25], fill="#cbd5e1")
        for i in range(2):
            draw.line([(x + 12 + i * 10, y + 28), (x + 8 + i * 10, y + 38)], fill="#38bdf8", width=2)
    elif "berawan" in k:
        draw.ellipse([x + 5, y - 5, x + 25, y + 15], fill="#facc15")
        draw.ellipse([x, y + 5, x + 35, y + 30], fill="#e2e8f0")
    else:
        draw.ellipse([x, y, x + 35, y + 35], fill="#facc15", outline="#f59e0b", width=2)

def gambar_ikon_suhu(draw, x, y):
    draw.rounded_rectangle([x, y, x + 8, y + 30], radius=4, fill="#ef4444")
    draw.ellipse([x - 4, y + 24, x + 12, y + 40], fill="#ef4444")

def gambar_ikon_lembap(draw, x, y):
    draw.polygon([(x + 10, y), (x, y + 25), (x + 20, y + 25)], fill="#0284c7")
    draw.ellipse([x, y + 12, x + 20, y + 32], fill="#0284c7")

def gambar_ikon_angin(draw, x, y):
    draw.line([(x, y + 10), (x + 25, y + 10)], fill="#0f172a", width=3)
    draw.line([(x + 5, y + 20), (x + 20, y + 20)], fill="#0f172a", width=3)

def tampilkan_preview_pdf(pdf_bytes, height=620):
    """Menampilkan preview PDF secara aman di berbagai versi Streamlit."""
    try:
        st.pdf(pdf_bytes, height=height)
    except Exception:
        b64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
        pdf_display = f'<iframe src="data:application/pdf;base64,{b64_pdf}" width="100%" height="{height}" type="application/pdf" style="border:none;border-radius:10px;"></iframe>'
        st.markdown(pdf_display, unsafe_allow_html=True)

# =========================================================================
# 🖼️ GENERATOR INFOGRAFIS MEDSOS & FLYER
# =========================================================================
@st.cache_data
def buat_infografis_medsos(
    tgl_str, c_pagi, c_siang, c_malam, c_dini, suhu, lembab, angin, pd,
    judul_header="PRAKIRAAN CUACA PROVINSI GORONTALO",
    sub_wilayah="",
    bg_default="bg_cuaca_harian.png",
    custom_bg_bytes=None
):
    img_w, img_h = 1080, 1080
    base_image = muat_background(bg_default, img_w, img_h, custom_bg_bytes=custom_bg_bytes)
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
    draw.rounded_rectangle([p_x1, start_y + pill_offset_y, p_x2, start_y + pill_offset_y + 38], radius=12, fill="#0369a1")
    draw.text((img_w // 2, start_y + pill_offset_y + 19), f"BERLAKU: {tgl_str.upper()}", font=font_sub, fill="#ffffff", anchor="mm")

    card_y = start_y + pill_offset_y + 56
    waktu_data = [("PAGI", c_pagi), ("SIANG", c_siang), ("MALAM", c_malam), ("DINI HARI", c_dini)]

    row_curr_y = card_y + 10
    for label_waktu, kond_str in waktu_data:
        draw.rounded_rectangle([50, row_curr_y, 210, row_curr_y + 115], radius=15, fill="#0284c7")
        draw.text((130, row_curr_y + 57), label_waktu, font=font_time_pill, fill="#ffffff", anchor="mm")
        draw.rounded_rectangle([225, row_curr_y, 540, row_curr_y + 115], radius=15, fill=(255, 255, 255, 240), outline="#cbd5e1", width=2)
        draw.ellipse([240, row_curr_y + 25, 305, row_curr_y + 90], fill="#e0f2fe", outline="#38bdf8", width=2)

        gambar_ikon_cuaca(draw, 250, row_curr_y + 35, kond_str)
        wrapped_kond = textwrap.wrap(kond_str, width=14)
        txt_y = row_curr_y + (57 - (len(wrapped_kond) - 1) * 12)
        for line in wrapped_kond:
            draw.text((320, txt_y), line, font=font_cond_txt, fill="#0f172a")
            txt_y += 24
        row_curr_y += 135

    draw.rounded_rectangle([560, card_y + 10, 1030, card_y + 175], radius=15, fill=(255, 255, 255, 240), outline="#0284c7", width=2)
    gambar_ikon_suhu(draw, 585, card_y + 28)
    draw.text((625, card_y + 30), "SUHU UDARA", font=font_param_lbl, fill="#0284c7")
    draw.text((625, card_y + 80), suhu, font=font_param_val, fill="#0f172a")

    draw.rounded_rectangle([560, card_y + 190, 1030, card_y + 355], radius=15, fill=(255, 255, 255, 240), outline="#0284c7", width=2)
    gambar_ikon_lembap(draw, 585, card_y + 208)
    draw.text((625, card_y + 210), "KELEMBABAN UDARA", font=font_param_lbl, fill="#0284c7")
    draw.text((625, card_y + 260), lembab, font=font_param_val, fill="#0f172a")

    draw.rounded_rectangle([560, card_y + 370, 1030, card_y + 535], radius=15, fill=(255, 255, 255, 240), outline="#0284c7", width=2)
    gambar_ikon_angin(draw, 585, card_y + 388)
    draw.text((625, card_y + 390), "ARAH & KECEPATAN ANGIN", font=font_param_lbl, fill="#0284c7")
    wrapped_angin = textwrap.wrap(angin, width=22)
    ang_y = card_y + 435
    for a_line in wrapped_angin:
        draw.text((625, ang_y), a_line, font=font_param_val, fill="#0f172a")
        ang_y += 30

    pd_y1 = card_y + 560
    pd_y2 = pd_y1 + 75
    draw.rounded_rectangle([50, pd_y1, 280, pd_y2], radius=15, fill="#0284c7")
    draw.text((165, (pd_y1 + pd_y2) // 2), "PERINGATAN DINI", font=font_pd_lbl, fill="#ffffff", anchor="mm")

    pd_text_clean = pd.strip().upper() if pd else "NIHIL"
    bg_pd_fill = (254, 242, 242, 240) if pd_text_clean != "NIHIL" else (255, 255, 255, 240)
    border_pd = "#ef4444" if pd_text_clean != "NIHIL" else "#cbd5e1"
    draw.rounded_rectangle([295, pd_y1, 1030, pd_y2], radius=15, fill=bg_pd_fill, outline=border_pd, width=2)

    wrapped_pd = textwrap.wrap(pd_text_clean, width=58)
    pd_draw_y = (pd_y1 + pd_y2) // 2 - ((len(wrapped_pd) - 1) * 10)
    for pd_l in wrapped_pd:
        draw.text((320, pd_draw_y), pd_l, font=font_pd_val, fill="#b91c1c" if pd_text_clean != "NIHIL" else "#0f172a", anchor="lm")
        pd_draw_y += 22

    final_image = Image.alpha_composite(base_image, overlay).convert("RGB")
    img_byte_arr = io.BytesIO()
    final_image.save(img_byte_arr, format="PNG")
    return img_byte_arr.getvalue()


@st.cache_data
def buat_infografis_tabel_peringatan(
    periode_str, list_waspada, list_siaga, list_awas, list_angin, forecaster,
    custom_bg_bytes=None
):
    img_w, img_h = 1080, 1080
    base_image = muat_background("bg_cuaca_3harian.png", img_w, img_h, custom_bg_bytes=custom_bg_bytes)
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
    bg_default="bg_cuaca_khusus.png",
    custom_bg_bytes=None,
    header_kicker="PRAKIRAAN CUACA"
):
    img_w, img_h = 1080, 1080
    base_image = muat_background(bg_default, img_w, img_h, custom_bg_bytes=custom_bg_bytes)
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
        draw.text((50, start_y), header_kicker.upper(), font=font_title, fill="#38bdf8")
        draw.text((50, start_y + 38), f"WILAYAH {judul_event.upper()}", font=font_title, fill="#ffffff")

        pill_text = f"BERLAKU TGL : {periode_str.upper()}"
        draw.rounded_rectangle([50, start_y + 82, 560, start_y + 122], radius=10, fill="#1e3a8a")
        draw.text((70, start_y + 92), pill_text, font=font_sub, fill="#ffffff")

        curr_y = start_y + 140
        for loc_idx, loc, card_height in items_in_page:
            nama_lokasi = loc["nama_lokasi"]
            harian_list = loc["harian"]
            header_color = colors_header[loc_idx % len(colors_header)]

            draw.rounded_rectangle([50, curr_y, 1030, curr_y + card_height], radius=12, fill=(255, 255, 255, 232), outline="#cbd5e1", width=2)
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
                    gambar_ikon_cuaca(draw, x_pos, row_y + 14, w_val)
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
        draw.text((50, 940), f"Data update pukul {jam_update_str} WITA{page_info}", font=font_footer, fill="#38bdf8")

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
    """
    Mengubah respon JSON API BMKG Publik menjadi dictionary ringkas:
    pagi, siang, malam, dini, suhu, lembab, angin untuk tanggal tertentu.
    """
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
# REUSABLE UI RENDERER: HARIAN & ESOK HARI (API BMKG / MANUAL + UPLOAD BG)
# =========================================================================
def _render_tab_cuaca_harian_esok(mode_key, default_date, judul_section, sub_section, judul_flyer_default, bg_default_file):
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

        bg_upload = st.file_uploader(
            "🖼️ Upload Background Custom (Opsional - PNG/JPG 1080x1080)",
            type=["png", "jpg", "jpeg"],
            key=f"{mode_key}_bg_upload",
            help="Unggah gambar background baru jika ada perubahan tema/event. Jika kosong, menggunakan background default."
        )
        custom_bg_bytes = bg_upload.getvalue() if bg_upload else None
        if custom_bg_bytes:
            st.success("✅ Menggunakan background custom hasil upload.")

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
        bg_default=bg_default_file,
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
                    <div class="section-title">🖼️ Preview Infografis & Dokumen</div>
                    <div class="section-sub">Update otomatis mengikuti data API maupun edit manual.</div>
                </div>
                <span class="live-pill"><span class="live-dot"></span>Live Preview</span>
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
# REUSABLE UI RENDERER: CUACA KHUSUS RESMI & CUACA EVENT TAHUNAN
# =========================================================================
def _render_tab_cuaca_khusus_atau_event(mode_prefix, is_event_tahunan=False):
    if is_event_tahunan:
        section_title = "🎉 Input Prakiraan Cuaca Event Tahunan"
        section_sub = "Prakiraan khusus agenda/event tahunan Gorontalo (API BMKG / Manual + Background Event)."
        default_judul = "Gorontalo Karnaval Karawo"
        bg_default_name = "bg_cuaca_event.png"
        header_kicker = "PRAKIRAAN CUACA EVENT"
        jenis_produk_pdf = "PRAKIRAAN CUACA EVENT TAHUNAN"
    else:
        section_title = "🏛️ Input Prakiraan Cuaca Khusus Resmi"
        section_sub = "Susun prakiraan cuaca resmi multi-lokasi hingga 7 hari (API BMKG / Manual + Custom Background)."
        default_judul = "Provinsi Gorontalo"
        bg_default_name = "bg_cuaca_khusus.png"
        header_kicker = "PRAKIRAAN CUACA KHUSUS"
        jenis_produk_pdf = "PRAKIRAAN CUACA KHUSUS"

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

        bg_event_up = st.file_uploader(
            "🖼️ Upload Background Event / Khusus (Opsional - PNG/JPG 1080x1080)",
            type=["png", "jpg", "jpeg"],
            key=f"{mode_prefix}_bg_upload",
            help="Unggah desain background khusus event tahunan atau tema resmi."
        )
        custom_bg_bytes = bg_event_up.getvalue() if bg_event_up else None
        if custom_bg_bytes:
            st.success("✅ Background custom aktif untuk flyer ini.")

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
        bg_default=bg_default_name,
        custom_bg_bytes=custom_bg_bytes,
        header_kicker=header_kicker
    )

    with col_ck_preview:
        st.markdown("""
        <div class="section-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                    <div class="section-title">🖼️ Preview Flyer & Dokumen Resmi</div>
                    <div class="section-sub">Flyer otomatis menyesuaikan background upload dan data lokasi.</div>
                </div>
                <span class="live-pill"><span class="live-dot"></span>Live Preview</span>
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

try:
    from hotspot import render_hotspot
except ImportError:
    def render_hotspot():
        st.info("ℹ️ Modul **Hotspot** (`hotspot.py`) belum diunggah ke repositori GitHub.")


# =========================================================================
# MAIN RENDER FUNCTION METEOROLOGI PUBLIK
# =========================================================================
def apply_public_dashboard_css():
    """UI shell khusus halaman Meteorologi Publik."""
    st.markdown(
        """
        <style>
        :root {
            --bmkg-blue:#087fca;
            --bmkg-dark:#0b315d;
            --bmkg-cyan:#20a9e8;
            --ink:#17233b;
            --muted:#64748b;
            --line:#dbe5f0;
            --surface:#ffffff;
            --soft:#f4f8fc;
            --green:#16a34a;
            --shadow:0 8px 24px rgba(15, 58, 95,.08);
        }

        .block-container {
            padding-top: 1rem !important;
            padding-bottom: 2rem !important;
            max-width: 1600px !important;
        }

        .public-hero {
            position:relative;
            overflow:hidden;
            border:1px solid #d8e7f5;
            border-radius:20px;
            padding:20px 24px;
            margin:0 0 14px 0;
            background:
                radial-gradient(circle at 90% 10%, rgba(32,169,232,.18), transparent 28%),
                linear-gradient(135deg,#fafdff 0%,#eef7ff 58%,#e8f5ff 100%);
            box-shadow:var(--shadow);
        }
        .public-hero:after {
            content:"";
            position:absolute;
            width:240px;height:240px;
            right:-80px;bottom:-120px;
            border-radius:50%;
            background:rgba(8,127,202,.08);
        }
        .public-hero-kicker {
            font-size:11px;
            font-weight:800;
            letter-spacing:1.3px;
            color:var(--bmkg-blue);
            text-transform:uppercase;
        }
        .public-hero-title {
            color:var(--bmkg-dark);
            font-size:31px;
            line-height:1.05;
            font-weight:900;
            margin:5px 0 3px;
        }
        .public-hero-sub {
            color:#52627a;
            font-size:14px;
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
            background:linear-gradient(180deg,#20a9e8,#f472b6);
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

        div[data-testid="stTabs"] > div:first-child {
            gap:5px;
            background:linear-gradient(90deg,#e8f7ff,#fdf0f7);
            border:1px solid #d5e3f1;
            padding:5px;
            border-radius:14px;
            box-shadow:0 5px 16px rgba(15,58,95,.05);
            flex-wrap: wrap;
        }
        div[data-testid="stTabs"] button {
            border-radius:10px !important;
            color:#29405f !important;
            font-weight:700 !important;
            min-height:40px;
            border:1px solid transparent !important;
        }
        div[data-testid="stTabs"] button[aria-selected="true"] {
            color:#075da1 !important;
            background:linear-gradient(135deg,#ffffff,#eff8ff) !important;
            border-color:#a9d9f2 !important;
            box-shadow:0 4px 12px rgba(8,127,202,.12);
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
            .public-hero-title {font-size:24px;}
            .block-container {padding-left:1rem !important;padding-right:1rem !important;}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render():
    apply_public_dashboard_css()

    st.markdown("""
    <div class="public-hero">
        <div class="public-hero-kicker">BMKG DJALALUDDIN GORONTALO • PUBLIC WEATHER SERVICE</div>
        <div class="public-hero-title">🌤️ Meteorologi Publik</div>
        <div class="public-hero-sub">Layanan Informasi Cuaca Harian, Esok Hari, Cuaca Khusus Resmi & Event Tahunan • API BMKG + Manual + Custom Background</div>
    </div>
    """, unsafe_allow_html=True)

    (
        tab_harian,
        tab_esok,
        tab_khusus,
        tab_event,
        tab_3h,
        tab_mingguan,
        tab_pr,
        tab_cap,
        tab_respon,
        tab_analisa,
        tab_hotspot
    ) = st.tabs([
        "☀️ Prakiraan Harian",
        "🌤️ Prakiraan Esok Hari",
        "🏛️ Cuaca Khusus Resmi",
        "🎉 Cuaca Event Tahunan",
        "📅 Prospek 3 Harian",
        "📆 Prospek Mingguan",
        "📰 Press Release",
        "⚠️ CAP Alert BMKG",
        "🚨 Respon Cepat",
        "📊 Analisa Lengkap",
        "🔥 Hotspot"
    ])

    # ------------------------------------------------------------------
    # TAB 1: PRAKIRAAN CUACA HARIAN (TODAY)
    # ------------------------------------------------------------------
    with tab_harian:
        _render_tab_cuaca_harian_esok(
            mode_key="harian",
            default_date=datetime.date.today(),
            judul_section="☀️ Input Prakiraan Cuaca Harian",
            sub_section="Tarik data otomatis dari API BMKG atau input manual, lengkap dengan upload background custom.",
            judul_flyer_default="PRAKIRAAN CUACA HARIAN PROVINSI GORONTALO",
            bg_default_file="bg_cuaca_harian.png"
        )

    # ------------------------------------------------------------------
    # TAB 2: PRAKIRAAN CUACA ESOK HARI (TOMORROW)
    # ------------------------------------------------------------------
    with tab_esok:
        _render_tab_cuaca_harian_esok(
            mode_key="esok",
            default_date=datetime.date.today() + datetime.timedelta(days=1),
            judul_section="🌤️ Input Prakiraan Cuaca Esok Hari",
            sub_section="Prakiraan cuaca untuk hari esok (H+1) via API BMKG atau manual dengan background custom.",
            judul_flyer_default="PRAKIRAAN CUACA ESOK HARI PROVINSI GORONTALO",
            bg_default_file="bg_cuaca_esok.png"
        )

    # ------------------------------------------------------------------
    # TAB 3: PRAKIRAAN CUACA KHUSUS RESMI
    # ------------------------------------------------------------------
    with tab_khusus:
        _render_tab_cuaca_khusus_atau_event(mode_prefix="ck_resmi", is_event_tahunan=False)

    # ------------------------------------------------------------------
    # TAB 4: PRAKIRAAN CUACA EVENT TAHUNAN
    # ------------------------------------------------------------------
    with tab_event:
        _render_tab_cuaca_khusus_atau_event(mode_prefix="ck_event", is_event_tahunan=True)

    # ------------------------------------------------------------------
    # TAB 5: PROSPEK 3 HARIAN
    # ------------------------------------------------------------------
    with tab_3h:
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
                <div class="section-sub">Buat prospek cuaca 3 harian Provinsi Gorontalo dan susun level peringatan per hari.</div>
            </div>
            """, unsafe_allow_html=True)

            reset_col1, reset_col2 = st.columns([4, 1])
            with reset_col2:
                if st.button("🧹 Reset", key="reset_p3h_modern", use_container_width=True):
                    for k in ["p3h_entries", "p3h_signature", "preset_3h_complete",
                              "txt_narasi_3h_complete", "txt_pumum_3h_complete",
                              "txt_himbauan_3h_complete", "bg_3h_upload"]:
                        st.session_state.pop(k, None)
                    st.rerun()

            bg_3h_up = st.file_uploader("🖼️ Upload Background Custom 3 Harian (Opsional)", type=["png", "jpg", "jpeg"], key="bg_3h_upload")
            bg_3h_bytes = bg_3h_up.getvalue() if bg_3h_up else None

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
            custom_bg_bytes=bg_3h_bytes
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
    with tab_mingguan:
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
    with tab_pr:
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
    with tab_cap:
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
    with tab_respon:
        render_respon_cepat()

    with tab_analisa:
        render_analisa_lengkap()

    with tab_hotspot:
        render_hotspot()
