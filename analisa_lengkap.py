import io
import os
import tempfile
from datetime import date

import streamlit as st
import pandas as pd

# Tidak membutuhkan package OpenAI/API eksternal.
from fpdf import FPDF
from PIL import Image


# V5: vertical centering, uppercase/reordered indicators, and page-safe attachments.
class ReportPDF(FPDF):
    def header(self):
        # Header ringkas pada halaman lanjutan agar dokumen tetap teridentifikasi.
        if self.page_no() > 1:
            self.set_font('Helvetica', 'B', 7.5)
            self.set_text_color(80, 95, 110)
            self.cell(self.epw, 4, 'STASIUN METEOROLOGI KELAS I DJALALUDDIN GORONTALO - ANALISIS CUACA', 0, 1, 'C')
            self.set_draw_color(190, 205, 215)
            self.set_line_width(0.2)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(2)
            self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-12)
        self.set_font('Helvetica', '', 7.5)
        self.cell(self.epw, 5, f'BMKG - Analisis Cuaca    Halaman {self.page_no()}', 0, 0, 'C')


EVENT_TYPES = [
    "Hujan Lebat", "Hujan Sangat Lebat", "Angin Kencang", "Puting Beliung",
    "Petir", "Banjir", "Tanah Longsor", "Gelombang Tinggi", "Kekeringan",
    "Kabut", "Cuaca Ekstrem Lainnya"
]

ADMIN_AREAS = [
    "Kab. Pohuwato",
    "Kab. Boalemo",
    "Kab. Gorontalo",
    "Kab. Gorontalo Utara",
    "Kab. Bone Bolango",
    "Kota Gorontalo",
]

IMPACT_TYPES = [
    "Banjir", "Genangan", "Tanah Longsor", "Pohon Tumbang", "Kerusakan Bangunan",
    "Gangguan Listrik", "Gangguan Transportasi", "Gangguan Penerbangan",
    "Gangguan Pelayaran", "Korban/evakuasi", "Dampak lainnya"
]

GLOBAL_OPTIONS = [
    "MJO aktif", "Gelombang Kelvin aktif", "Gelombang Rossby Ekuator aktif",
    "ENSO berpengaruh", "IOD berpengaruh", "Monsun Asia/Australia aktif",
]
REGIONAL_OPTIONS = [
    "Adanya daerah konvergensi", "Adanya belokan angin", "Adanya shearline",
    "Cold Surge aktif", "Kelembapan udara tinggi", "Labilitas atmosfer tinggi",
    "Suhu muka laut hangat", "Pola tekanan mendukung pembentukan awan hujan",
]
LOCAL_OPTIONS = [
    "Pemanasan siang hari cukup kuat", "Pertumbuhan awan Cumulonimbus",
    "Pengaruh topografi lokal", "Angin permukaan cukup kuat",
    "Kondisi udara labil secara lokal", "Nilai CAPE tinggi",
    "Adanya suplai uap air di sekitar wilayah kejadian",
]
ANALYSIS = {
    "MJO aktif": "Aktivitas MJO yang berada pada fase mendukung wilayah Indonesia berpotensi meningkatkan suplai uap air serta memperkuat pembentukan awan hujan di wilayah kejadian.",
    "Gelombang Kelvin aktif": "Gelombang Kelvin aktif dapat meningkatkan konvergensi dan pertumbuhan awan konvektif.",
    "Gelombang Rossby Ekuator aktif": "Gelombang Rossby Ekuator aktif dapat memperkuat gangguan atmosfer skala tropis.",
    "ENSO berpengaruh": "Kondisi ENSO berpengaruh terhadap ketersediaan uap air dan pola hujan regional.",
    "IOD berpengaruh": "IOD berpengaruh terhadap distribusi uap air di wilayah Indonesia.",
    "Monsun Asia/Australia aktif": "Aktivitas monsun memengaruhi pola angin dominan dan suplai massa udara basah.",
    "Adanya daerah konvergensi": "Daerah konvergensi mendukung pengangkatan udara basah dan pertumbuhan awan.",
    "Adanya belokan angin": "Belokan angin dapat memperkuat pertemuan massa udara dan proses konveksi.",
    "Adanya shearline": "Shearline dapat menjadi pemicu pertumbuhan awan hujan signifikan.",
    "Cold Surge aktif": "Cold Surge dapat meningkatkan aliran massa udara dan memperkuat konvergensi.",
    "Kelembapan udara tinggi": "Kelembapan udara tinggi menyediakan suplai uap air untuk pembentukan awan hujan.",
    "Labilitas atmosfer tinggi": "Labilitas atmosfer tinggi meningkatkan potensi hujan lebat, petir, dan angin kencang.",
    "Suhu muka laut hangat": "Suhu muka laut hangat mendukung penguapan dan suplai uap air.",
    "Pola tekanan mendukung pembentukan awan hujan": "Pola tekanan mendukung aliran massa udara basah dan pengangkatan.",
    "Pemanasan siang hari cukup kuat": "Pemanasan siang hari meningkatkan energi konvektif lokal.",
    "Pertumbuhan awan Cumulonimbus": "Cumulonimbus mengindikasikan proses konveksi kuat yang dapat menghasilkan cuaca ekstrem.",
    "Pengaruh topografi lokal": "Topografi lokal dapat memperkuat pengangkatan orografis.",
    "Angin permukaan cukup kuat": "Angin permukaan kuat dapat memperparah dampak cuaca ekstrem.",
    "Kondisi udara labil secara lokal": "Kondisi udara labil memperbesar peluang pertumbuhan awan konvektif.",
    "Nilai CAPE tinggi": "CAPE tinggi menunjukkan energi potensial konvektif yang besar.",
    "Adanya suplai uap air di sekitar wilayah kejadian": "Suplai uap air memadai membantu mempertahankan pertumbuhan awan hujan.",
}

DEFAULTS = {
    "global": "Uraikan kondisi ENSO, IOD, SST/anomali SST, monsun, atau fenomena global lain yang relevan terhadap kejadian. Jelaskan keterkaitannya dengan suplai uap air, konveksi, atau dinamika atmosfer di wilayah kejadian.",
    "regional": "Uraikan kondisi regional Indonesia dan sekitar Gorontalo, termasuk MJO, monsun, konvergensi, shearline, atau gelombang ekuatorial apabila tersedia dan relevan.",
    "synoptic": "Uraikan pola medan angin, tekanan udara, konvergensi/shearline, dan dinamika sinoptik yang mendukung kejadian. Sertakan waktu analisis dan sumber data.",
    "satellite": "Uraikan perkembangan awan berdasarkan citra satelit: lokasi pertumbuhan awan, suhu puncak awan/indikasi konveksi, perkembangan sebelum-saat-sesudah kejadian, serta waktu citra.",
    "radar": "Uraikan distribusi dan intensitas echo radar, lokasi sel hujan, perkembangan/pelemahan, serta arah pergerakan sistem hujan terhadap lokasi kejadian.",
    "upperair": "Uraikan kondisi udara atas yang tersedia, misalnya profil suhu, kelembapan, angin, stabilitas/ketidakstabilan, dan parameter sounding yang relevan.",
    "humidity": "Uraikan kelembapan udara lapisan 850, 700, dan 500 mb atau lapisan lain yang tersedia. Jelaskan dukungannya terhadap pembentukan dan pertumbuhan awan konvektif.",
}

MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]


def _safe(v):
    return str(v or "").strip()

def _pdf_safe_text(text, chunk=24):
    """Normalisasi teks agar aman untuk FPDF core fonts seperti Helvetica."""
    value = _safe(text)
    replacements = {
        "℃": " deg C", "℉": " deg F",
        "°C": " deg C", "°F": " deg F", "°": " deg",
        "–": "-", "—": "-", "−": "-",
        "•": "-", "·": "-", "’": "'", "‘": "'",
        "“": '"', "”": '"', "…": "...",
        "≤": "<=", "≥": ">=", "±": "+/-",
        "→": "->", "←": "<-", "×": "x", "µ": "u",
        "\u00a0": " ",
    }
    for old, new in replacements.items():
        value = value.replace(old, new)

    value = value.encode("latin-1", errors="replace").decode("latin-1")
    value = value.replace("\r", " ").replace("\n", " ")

    words = value.split()
    safe_words = []
    for word in words:
        if len(word) <= chunk:
            safe_words.append(word)
        else:
            safe_words.extend(word[i:i + chunk] for i in range(0, len(word), chunk))
    return " ".join(safe_words)


def _day_name(d):
    names = [
        "Senin", "Selasa", "Rabu", "Kamis",
        "Jumat", "Sabtu", "Minggu"
    ]
    return names[d.weekday()] if d else ""

def _fmt_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}" if d else ""


def _bytes(uploaded):
    try:
        return uploaded.getvalue() if uploaded else None
    except Exception:
        return None


def _validate_report(data):
    """Validasi ringan sebelum PDF/Word dibuat. Mengembalikan errors dan warnings."""
    errors = []
    warnings = []

    if not _safe(data.get("event_type")):
        errors.append("Jenis kejadian belum dipilih.")
    if not _safe(data.get("detail_location")) and not _safe(data.get("admin_area")):
        errors.append("Lokasi atau wilayah administratif belum diisi.")
    if not _safe(data.get("event_datetime")):
        errors.append("Tanggal/waktu kejadian belum tersedia.")
    if not _safe(data.get("admin_area")):
        warnings.append("Wilayah administratif belum dipilih.")
    if not _safe(data.get("news_source")):
        warnings.append("Sumber berita belum diisi.")
    if not _safe(data.get("impact_text")):
        warnings.append("Uraian dampak/kerugian belum diisi.")

    parameter = data.get("obs_parameter") or ""
    if parameter.startswith("Jumlah Curah Hujan"):
        period = data.get("rain_period") or "24 jam"
        for idx, row in enumerate(data.get("obs_table") or [], 1):
            raw = row.get(parameter, "")
            if raw in (None, ""):
                continue
            try:
                value = float(str(raw).replace(',', '.'))
                if value < 0:
                    errors.append(f"Nilai curah hujan pada baris {idx} tidak boleh negatif.")
                else:
                    expected = _rain_category(value, period)
                    if row.get("Kategori") and row.get("Kategori") != expected:
                        warnings.append(f"Kategori pada baris {idx} disesuaikan otomatis menjadi '{expected}'.")
            except (TypeError, ValueError):
                errors.append(f"Nilai curah hujan pada baris {idx} harus berupa angka.")
    elif parameter.startswith("Kecepatan Angin"):
        for idx, row in enumerate(data.get("obs_table") or [], 1):
            raw = row.get(parameter, "")
            if raw in (None, ""):
                continue
            try:
                value = float(str(raw).replace(',', '.'))
                if value < 0:
                    errors.append(f"Kecepatan angin pada baris {idx} tidak boleh negatif.")
            except (TypeError, ValueError):
                errors.append(f"Kecepatan angin pada baris {idx} harus berupa angka.")

    if len(data.get("attachments") or []) >= 10:
        warnings.append("Jumlah lampiran sudah mencapai batas 10 gambar.")
    if len(data.get("warning_images") or []) >= 10:
        warnings.append("Jumlah gambar peringatan dini sudah mencapai batas 10 gambar.")
    return errors, warnings


def _observation_summary(obs_table, parameter, rain_period=None):
    """Ringkasan statistik sederhana untuk data pengamatan yang tersedia."""
    if not parameter or not obs_table:
        return {}
    values=[]
    for row in obs_table:
        raw=row.get(parameter, "")
        try:
            value=float(str(raw).replace(',', '.'))
            if value >= 0:
                values.append(value)
        except (TypeError, ValueError):
            pass
    if not values:
        return {}
    result={"count": len(values), "min": min(values), "max": max(values), "mean": sum(values)/len(values)}
    if parameter.startswith("Jumlah Curah Hujan"):
        result["period"] = rain_period or "24 jam"
        result["max_category"] = _rain_category(result["max"], result["period"])
    return result


def _rain_category(value, period):
    """Kategori otomatis curah hujan berdasarkan kriteria BMKG.

    Untuk akumulasi 24 jam: <5, 5-20, 20-50, 50-100, >100 mm/24 jam.
    Untuk intensitas 1 jam: <1, 1-5, 5-10, 10-20, >20 mm/jam.
    """
    try:
        v = float(str(value).replace(',', '.'))
    except (TypeError, ValueError):
        return ''
    if period == '1 jam':
        if v < 1: return 'Hujan sangat ringan'
        if v < 5: return 'Hujan ringan'
        if v < 10: return 'Hujan sedang'
        if v <= 20: return 'Hujan lebat'
        return 'Hujan sangat lebat'
    if v < 5: return 'Hujan sangat ringan'
    if v < 20: return 'Hujan ringan'
    if v < 50: return 'Hujan sedang'
    if v <= 100: return 'Hujan lebat'
    return 'Hujan sangat lebat'


def _make_docx(data):
    """Buat versi Word editable dari data laporan."""
    from docx import Document
    from docx.shared import Pt, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(1.5); sec.bottom_margin = Cm(1.5)
    sec.left_margin = Cm(1.5); sec.right_margin = Cm(1.5)

    styles = doc.styles
    styles['Normal'].font.name = 'Arial'
    styles['Normal'].font.size = Pt(10)
    styles['Normal'].paragraph_format.line_spacing = 1.5

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA\n')
    r.bold = True; r.font.size = Pt(11)
    r = p.add_run('STASIUN METEOROLOGI KELAS I DJALALUDDIN GORONTALO')
    r.bold = True; r.font.size = Pt(10)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(f"ANALISA TERKAIT {data['event_type'].upper()}\nDI {data.get('report_location','').upper()}")
    r.bold=True; r.font.size=Pt(14)

    def heading(txt):
        p=doc.add_paragraph(); r=p.add_run(txt); r.bold=True; r.font.size=Pt(11)
        p.paragraph_format.space_before=Pt(8); p.paragraph_format.space_after=Pt(3)

    def table(rows, widths=None):
        tbl=doc.add_table(rows=0, cols=2); tbl.style='Table Grid'; tbl.alignment=WD_TABLE_ALIGNMENT.CENTER
        for a,b in rows:
            cells=tbl.add_row().cells
            cells[0].text=str(a or '-')
            cells[1].text=str(b or '-')
            for c in cells:
                c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
                for p in c.paragraphs:
                    p.paragraph_format.line_spacing=1.5
        return tbl

    heading('I. INFORMASI KEJADIAN')
    table([
        ('JENIS KEJADIAN', data.get('event_type')),
        ('WILAYAH ADMINISTRATIF', data.get('admin_area')),
        ('LOKASI', data.get('detail_location')),
        ('HARI', data.get('event_day')),
        ('TANGGAL / WAKTU', data.get('event_datetime')),
        ('DAMPAK / KERUGIAN', data.get('impact_text')),
        ('SUMBER BERITA', data.get('news_source')),
    ])

    impact_images=data.get('impact_images') or []
    if impact_images:
        heading('GAMBAR DAERAH TERDAMPAK')
        if data.get('impact_image_note'):
            doc.add_paragraph(data['impact_image_note'])
        for item in impact_images:
            p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            try:
                p.add_run().add_picture(io.BytesIO(item['bytes']), width=Cm(12))
            except Exception:
                pass

    heading('II. DATA PENGAMATAN SINOPTIK')
    rows=data.get('obs_table') or []
    tbl=doc.add_table(rows=1, cols=4); tbl.style='Table Grid'; tbl.alignment=WD_TABLE_ALIGNMENT.CENTER
    headers=['No.','Lokasi Pengamatan',data.get('obs_parameter','Parameter'),'Kategori']
    for i,h in enumerate(headers): tbl.rows[0].cells[i].text=str(h)
    for i,row in enumerate(rows,1):
        cells=tbl.add_row().cells
        vals=[i,row.get('Lokasi Pengamatan',''),row.get(data.get('obs_parameter',''),'') ,row.get('Kategori','')]
        for j,v in enumerate(vals): cells[j].text=str(v)
    for row in tbl.rows:
        for cell in row.cells:
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs: p.paragraph_format.line_spacing=1.5

    heading('III. ANALISIS METEOROLOGI')
    tbl=doc.add_table(rows=1, cols=2); tbl.style='Table Grid'; tbl.alignment=WD_TABLE_ALIGNMENT.CENTER
    tbl.rows[0].cells[0].text='INDIKATOR'; tbl.rows[0].cells[1].text='KETERANGAN'
    for row in data.get('meteorology_table') or []:
        cells=tbl.add_row().cells; cells[0].text=str(row.get('Indikator','')); cells[1].text=str(row.get('Keterangan',''))
    for row in tbl.rows:
        for cell in row.cells:
            for p in cell.paragraphs: p.paragraph_format.line_spacing=1.5

    for title,key in [('IV. KESIMPULAN','conclusion_text'),('V. PROSPEK KEDEPAN','outlook_text'),('VI. INFORMASI PERINGATAN DINI YANG DITERBITKAN','warning_text')]:
        heading(title)
        p=doc.add_paragraph(data.get(key) or 'Belum diisi.')
        p.paragraph_format.line_spacing=1.5

    warning_images=data.get('warning_images') or []
    if warning_images:
        heading('GAMBAR PERINGATAN DINI')
        for idx,item in enumerate(warning_images,1):
            try:
                p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(io.BytesIO(item['bytes']), width=Cm(12))
                cap=doc.add_paragraph(f"Peringatan Dini {idx}: {item.get('name','')}"); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER
            except Exception: pass

    heading('LAMPIRAN')
    for idx,item in enumerate(data.get('attachments') or [],1):
        try:
            p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(io.BytesIO(item['bytes']), width=Cm(15))
            cap=doc.add_paragraph(f"Gambar {idx}. {item.get('caption') or item.get('name','Lampiran')}"); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER
        except Exception: pass

    out=io.BytesIO(); doc.save(out); return out.getvalue()



def _save_pdf_to_google_drive(pdf_bytes, filename):
    """Simpan PDF ke Google Drive jika service-account API dikonfigurasi."""
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaIoBaseUpload
    except Exception:
        return False, "Library Google Drive belum terpasang. Instal google-api-python-client dan google-auth."
    try:
        cfg = st.secrets.get("google_drive", {})
        credentials_json = cfg.get("credentials_json")
        folder_id = cfg.get("folder_id")
        if not credentials_json or not folder_id:
            return False, "Konfigurasi st.secrets [google_drive] belum diisi: credentials_json dan folder_id."
        import json
        info = json.loads(credentials_json) if isinstance(credentials_json, str) else dict(credentials_json)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/drive.file"]
        )
        service = build("drive", "v3", credentials=creds, cache_discovery=False)
        media = MediaIoBaseUpload(io.BytesIO(pdf_bytes), mimetype="application/pdf", resumable=False)
        result = service.files().create(
            body={"name": filename, "parents": [folder_id]},
            media_body=media, fields="id,name,webViewLink"
        ).execute()
        return True, result.get("webViewLink") or result.get("id")
    except Exception as exc:
        return False, str(exc)


def _factor_narrative(factors):
    """Mengubah faktor yang dipilih menjadi narasi berdasarkan rule meteorologi lokal."""
    return " ".join(ANALYSIS.get(f, "") for f in factors if f in ANALYSIS).strip()

def _compose_analysis(global_factors, regional_factors, local_factors,
                      rain=None, wind=None, dbz=None, cloud_temp=None, cloud_top=None):
    parts = []
    g = _factor_narrative(global_factors)
    r = _factor_narrative(regional_factors)
    l = _factor_narrative(local_factors)
    if g: parts.append("Skala global: " + g)
    if r: parts.append("Skala regional: " + r)
    if l: parts.append("Skala lokal: " + l)
    measured = []
    if rain is not None and rain != "":
        measured.append(f"curah hujan terukur {rain} mm")
    if wind is not None and wind != "":
        measured.append(f"kecepatan angin terukur {wind} knot")
    if dbz is not None and dbz != "":
        measured.append(f"echo radar maksimum {dbz} dBZ")
    if cloud_temp is not None and cloud_temp != "":
        measured.append(f"suhu puncak awan {cloud_temp} °C")
    if cloud_top is not None and cloud_top != "":
        measured.append(f"tinggi puncak awan {cloud_top} km")
    if measured:
        parts.append("Parameter terukur yang tersedia: " + ", ".join(measured) + ".")
    return " ".join(parts)

def _auto_conclusion(event_type, location, impacts, global_factors, regional_factors,
                     local_factors, rain=None, wind=None, dbz=None):
    faktor = global_factors + regional_factors + local_factors
    narasi = _compose_analysis(global_factors, regional_factors, local_factors, rain, wind, dbz)
    if not narasi:
        narasi = "Belum terdapat faktor meteorologis yang dipilih. Kesimpulan perlu dilengkapi berdasarkan data pengamatan dan produk analisis yang tersedia."
    dampak = ", ".join(impacts) if impacts else "dampak yang telah teridentifikasi"
    return (f"Kejadian {event_type} di {location or '[Kota/Kabupaten]'} menunjukkan {dampak}. "
            f"Berdasarkan faktor dan parameter yang tersedia, {narasi} "
            "Interpretasi akhir perlu disesuaikan dengan waktu kejadian, data observasi, citra, dan produk analisis yang digunakan.")

def _style():
    st.markdown("""
    <style>
    .al-hero{background:linear-gradient(135deg,#eef8ff,#fff 55%,#f3fbff);border:1px solid #cfe4f3;border-radius:18px;padding:18px 20px;margin-bottom:14px}
    .al-hero h2{margin:0;color:#0b315d;font-size:25px}.al-hero p{margin:6px 0 0;color:#607286;font-size:13px}
    .al-preview{background:#fff;border:1px solid #d5e4ef;border-radius:16px;padding:20px;box-shadow:0 8px 24px rgba(19,68,100,.07)}
    .al-title{font-size:17px;font-weight:800;color:#0b315d}.al-sub{font-size:14px;font-weight:800;color:#0b315d;margin:16px 0 5px}
    .al-note{background:#f5faff;border-left:4px solid #168bd1;padding:10px 12px;border-radius:8px;color:#3e5870;font-size:12px}
    .al-chip{display:inline-block;background:#eef8ff;border:1px solid #cfe4f3;border-radius:20px;padding:4px 9px;margin:2px;font-size:11px;color:#164d73}
    div[data-testid="stExpander"]{border:1px solid #cfe2f1!important;border-radius:12px!important;margin-bottom:8px!important;background:#fff!important}
    div[data-testid="stExpander"] summary{background:#eef8ff!important;border-radius:11px!important}
    div[data-testid="stTextInput"] input,div[data-testid="stTextArea"] textarea,div[data-testid="stDateInput"] input,div[data-testid="stNumberInput"] input,div[data-baseweb="select"]>div{background:#fff!important;color:#17233b!important;border-color:#bcd9ed!important}
    .stButton>button{border-radius:10px!important}
    </style>
    """, unsafe_allow_html=True)


def _section(title, icon, expanded=False):
    return st.expander(f"{icon}  {title}", expanded=expanded)


def _render_image_cards(files, label):
    if not files:
        st.caption(f"Belum ada gambar {label.lower()}.")
        return
    cols = st.columns(min(3, len(files)))
    for i, item in enumerate(files):
        with cols[i % len(cols)]:
            st.image(item["bytes"], caption=item["name"], use_container_width=True)



def _preview(data):
    st.markdown('<div class="al-preview">', unsafe_allow_html=True)
    st.markdown(
        f'<div class="al-title">ANALISA TERKAIT {data["event_type"].upper()}<br>DI {data.get("report_location", data["location"]).upper()}</div>',
        unsafe_allow_html=True,
    )
    st.caption(f'{data["event_datetime"]}')

    st.markdown("### I. INFORMASI KEJADIAN")
    info = [
        ("Jenis Kejadian", data["event_type"]),
        ("Wilayah Administratif", data["admin_area"]),
        ("Lokasi", data["detail_location"]),
        ("Tanggal / Waktu Kejadian", data["event_datetime"]),
        ("Dampak / Kerugian", data["impact_text"]),
        ("Sumber Berita", data["news_source"]),
    ]
    for label, value in info:
        st.write(f"**{label}:** {value or '-'}")

    if data["impact_images"]:
        st.markdown("**Gambar daerah terdampak**")
        _render_image_cards(data["impact_images"], "daerah terdampak")

    st.markdown("### II. DATA PENGAMATAN SINOPTIK")
    if data["obs_table"]:
        st.dataframe(data["obs_table"], use_container_width=True, hide_index=True)
    else:
        st.write("Belum ada data pengamatan.")

    st.markdown("### III. ANALISIS METEOROLOGI")
    if data["meteorology_table"]:
        st.dataframe(data["meteorology_table"], use_container_width=True, hide_index=True)

    st.markdown("### IV. KESIMPULAN")
    st.write(data.get("conclusion_text") or "Belum diisi.")
    st.markdown("### V. PROSPEK KEDEPAN")
    st.write(data.get("outlook_text") or "Belum diisi.")
    st.markdown("### VI. INFORMASI PERINGATAN DINI")
    st.write(data.get("warning_text") or "Belum diisi.")

    st.markdown("### LAMPIRAN")
    st.write(f"Total gambar lampiran: **{len(data['attachments'])} / 10**")
    if data["attachments"]:
        _render_image_cards(data["attachments"], "lampiran")
    st.markdown("</div>", unsafe_allow_html=True)


def _table_cell_lines(value, width_chars):
    import textwrap
    return textwrap.wrap(
        _pdf_safe_text(value or "-"),
        width=max(8, int(width_chars)),
        break_long_words=True,
        break_on_hyphens=False,
    ) or ["-"]


def _draw_table(pdf, headers, rows, widths, font_size=8.5, line_h=6.5, aligns=None):
    """Draw a bordered table and wrap text to the actual PDF cell width."""
    epw = pdf.epw
    if abs(sum(widths) - epw) > 2:
        scale = epw / sum(widths)
        widths = [w * scale for w in widths]
    aligns = aligns or ["L"] * len(headers)

    def wrap_pdf(value, width):
        value = _pdf_safe_text(value or "-")
        lines = []
        for paragraph in value.split("\n"):
            words = paragraph.split()
            if not words:
                lines.append("")
                continue
            current = ""
            for word in words:
                if pdf.get_string_width(word) > width:
                    if current:
                        lines.append(current)
                        current = ""
                    chunk = ""
                    for ch in word:
                        trial = chunk + ch
                        if pdf.get_string_width(trial) <= width:
                            chunk = trial
                        else:
                            if chunk:
                                lines.append(chunk)
                            chunk = ch
                    current = chunk
                    continue
                trial = word if not current else current + " " + word
                if pdf.get_string_width(trial) <= width:
                    current = trial
                else:
                    if current:
                        lines.append(current)
                    current = word
            if current:
                lines.append(current)
        return lines or ["-"]

    pdf.set_font("Helvetica", "B", font_size)
    header_h = 8
    for i, h in enumerate(headers):
        pdf.cell(widths[i], header_h, _pdf_safe_text(h), 1, 0, "C")
    pdf.ln(header_h)

    pdf.set_font("Helvetica", "", font_size)
    for row in rows:
        wrapped = [wrap_pdf(value, max(8, width - 4))
                   for value, width in zip(row, widths)]
        row_h = max(line_h, max(len(x) for x in wrapped) * line_h)

        if pdf.get_y() + row_h > pdf.h - pdf.b_margin:
            pdf.add_page()
            pdf.set_font("Helvetica", "B", font_size)
            for i, h in enumerate(headers):
                pdf.cell(widths[i], header_h, _pdf_safe_text(h), 1, 0, "C")
            pdf.ln(header_h)
            pdf.set_font("Helvetica", "", font_size)

        x0, y0 = pdf.get_x(), pdf.get_y()
        for i, width in enumerate(widths):
            pdf.rect(x0, y0, width, row_h)
            # Posisikan blok teks di tengah vertikal sel, sementara
            # alignment horizontal tetap mengikuti konfigurasi kolom.
            block_h = len(wrapped[i]) * line_h
            start_y = y0 + max(0, (row_h - block_h) / 2)
            for j, line in enumerate(wrapped[i]):
                pdf.set_xy(x0 + 1.5, start_y + j * line_h)
                pdf.cell(width - 3, line_h, line, 0, 0,
                         aligns[i] if i < len(aligns) else "L")
            x0 += width
        pdf.set_xy(pdf.l_margin, y0 + row_h)


def _build_pdf(data):
    import textwrap

    pdf = ReportPDF(format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    epw = pdf.epw
    left = pdf.l_margin

    def safe(value):
        return _pdf_safe_text(value or "-")

    def wrap(value, width=95):
        result = []
        for paragraph in safe(value).split("\n"):
            result.extend(textwrap.wrap(
                paragraph, width=width, break_long_words=True,
                break_on_hyphens=False, replace_whitespace=True
            ) or ["-"])
        return result

    def section(title, min_space=0):
        if min_space and pdf.get_y() + min_space > pdf.h - pdf.b_margin:
            pdf.add_page()
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(epw, 7, safe(title), 0, 1, "L")

    def label_value(label, value):
        label_w = 50
        lines = wrap(value, 64)
        pdf.set_font("Helvetica", "", 8.8)
        line_h = 6.5
        row_h = max(line_h, len(lines) * line_h)
        y0 = pdf.get_y()
        pdf.rect(left, y0, label_w, row_h)
        pdf.rect(left + label_w, y0, epw - label_w, row_h)
        label_y = y0 + max(0, (row_h - line_h) / 2)
        pdf.set_xy(left + 2, label_y)
        pdf.cell(label_w - 4, line_h, safe(label), 0, 0, "L")
        pdf.set_font("Helvetica", "", 8.8)
        value_block_h = len(lines) * line_h
        value_y = y0 + max(0, (row_h - value_block_h) / 2)
        for j, line in enumerate(lines):
            pdf.set_xy(left + label_w + 3, value_y + j * line_h)
            pdf.cell(epw - label_w - 6, line_h, line, 0, 0, "L")
        pdf.set_y(y0 + row_h)

    def footer():
        pdf.set_y(-12)
        pdf.set_font("Helvetica", "", 7.5)
        pdf.cell(epw, 5, f"BMKG - Analisis Cuaca    Halaman {pdf.page_no()}", 0, 0, "C")

    # KOP SURAT RESMI - hanya pada halaman pertama.
    # Simpan file kop pada: assets/KOP Surat.png
    kop_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "KOP Surat.png")
    if os.path.exists(kop_path):
        try:
            # Lebar mengikuti area isi A4 (margin kiri/kanan 15 mm).
            kop_w = epw
            with Image.open(kop_path) as kop_img:
                kop_ratio = kop_img.height / max(1, kop_img.width)
            kop_h = kop_w * kop_ratio
            pdf.image(kop_path, x=left, y=pdf.get_y(), w=kop_w, h=kop_h)
            pdf.set_y(pdf.get_y() + kop_h + 4)
        except Exception:
            # Fallback jika gambar kop bermasalah: gunakan teks kop lama.
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(epw, 5, "BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA", 0, 1, "C")
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.cell(epw, 4.5, "STASIUN METEOROLOGI KELAS I DJALALUDDIN GORONTALO", 0, 1, "C")
            pdf.ln(2)
    else:
        # Fallback jika assets/KOP Surat.png belum ditempatkan di server.
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(epw, 5, "BADAN METEOROLOGI, KLIMATOLOGI, DAN GEOFISIKA", 0, 1, "C")
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(epw, 4.5, "STASIUN METEOROLOGI KELAS I DJALALUDDIN GORONTALO", 0, 1, "C")
        pdf.ln(2)

    # Tidak menambahkan garis tambahan di bawah kop; garis pada gambar kop
    # sudah menjadi bagian dari kop surat resmi.
    pdf.ln(3)

    report_location = _safe(data.get("detail_location"))
    admin = _safe(data.get("admin_area"))
    if admin and admin not in report_location:
        report_location = f"{report_location}, {admin}" if report_location else admin

    # Judul: kejadian di baris pertama, lokasi di baris kedua.
    # Format sesuai permintaan: "ANALISA TERKAIT HUJAN LEBAT"
    # lalu "DI DESA TOLOTIO KABUPATEN GORONTALO".
    event_name = _pdf_safe_text(data["event_type"]).upper()
    location_name = _pdf_safe_text(report_location).upper()

    pdf.set_font("Helvetica", "B", 13)
    pdf.set_x(left)
    pdf.multi_cell(
        epw, 6.5,
        _pdf_safe_text(f"ANALISA TERKAIT {event_name}"),
        0, "C"
    )
    if location_name:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_x(left)
        pdf.multi_cell(
            epw, 6,
            _pdf_safe_text(f"DI {location_name}"),
            0, "C"
        )
    pdf.ln(5)

    # I. Informasi Kejadian
    section("I. INFORMASI KEJADIAN")

    for label, value in [
        ("JENIS KEJADIAN", data["event_type"]),
        ("WILAYAH ADMINISTRATIF", data["admin_area"]),
        ("LOKASI", data["detail_location"]),
        ("HARI", data.get("event_day")),
        ("TANGGAL / WAKTU", data["event_datetime"]),
    ]:
        label_value(label, value)

    # Dampak/Kerugian: satu sel berisi uraian saja.
    # Gambar tidak dimasukkan di sini; gambar ditampilkan SATU KALI
    # pada bagian "GAMBAR DAERAH TERDAMPAK" di bawah Sumber Berita.
    impact_text = _safe(data.get("impact_text")) or "-"
    def _impact_wrap(value, max_width):
        pdf.set_font("Helvetica", "", 8.8)
        lines = []
        for paragraph in value.split("\n"):
            words = paragraph.split()
            if not words:
                lines.append("")
                continue
            current = ""
            for word in words:
                trial = word if not current else current + " " + word
                if pdf.get_string_width(_pdf_safe_text(trial)) <= max_width:
                    current = trial
                else:
                    if current:
                        lines.append(current)
                    # Pecah kata yang sangat panjang.
                    current = ""
                    chunk = ""
                    for ch in _pdf_safe_text(word):
                        test = chunk + ch
                        if pdf.get_string_width(test) <= max_width:
                            chunk = test
                        else:
                            if chunk:
                                lines.append(chunk)
                            chunk = ch
                    current = chunk
            if current:
                lines.append(current)
        return lines or ["-"]

    # Samakan lebar kolom label dengan tabel informasi kejadian
    # agar garis vertikal Dampak/Kerugian sejajar dengan baris lainnya.
    label_w = 50
    value_w = epw - label_w
    value_inner_w = value_w - 6
    text_lines = _impact_wrap(impact_text, value_inner_w)
    impact_line_h = 6.5

    # Dampak/Kerugian hanya berisi uraian dampak.
    # Keterangan gambar ditampilkan pada bagian gambar tersendiri.
    impact_h = max(
        16,
        6 + len(text_lines) * impact_line_h
    )

    if pdf.get_y() + impact_h > pdf.h - pdf.b_margin:
        pdf.add_page()

    x0 = left
    y0 = pdf.get_y()

    pdf.rect(x0, y0, label_w, impact_h)
    pdf.rect(x0 + label_w, y0, value_w, impact_h)

    # Label DAMPAK / KERUGIAN dibuat normal agar konsisten dengan
    # seluruh label pada tabel Informasi Kejadian.
    pdf.set_font("Helvetica", "", 8.8)
    label_y = y0 + max(0, (impact_h - 5) / 2)
    pdf.set_xy(x0 + 2, label_y)
    pdf.cell(label_w - 4, 5, _pdf_safe_text("DAMPAK / KERUGIAN"), 0, 0, "L")

    pdf.set_font("Helvetica", "", 8.8)
    value_block_h = len(text_lines) * impact_line_h
    yy = y0 + max(0, (impact_h - value_block_h) / 2)
    for line in text_lines:
        pdf.set_xy(x0 + label_w + 3, yy)
        pdf.cell(value_inner_w, impact_line_h, _pdf_safe_text(line), 0, 0, "L")
        yy += impact_line_h

    pdf.set_y(y0 + impact_h)

    # Sumber berita
    label_value("SUMBER BERITA", data["news_source"])

    # Gambar daerah terdampak menjadi kolom tersendiri di bawah sumber berita.
    impact_images = (data.get("impact_images") or [])[:4]
    if impact_images:
        section("GAMBAR DAERAH TERDAMPAK", min_space=35)
        note = _safe(data.get("impact_image_note"))
        if note:
            pdf.set_font("Helvetica", "I", 8)
            pdf.multi_cell(epw, 4.5, _pdf_safe_text(note), 0, "L")
            pdf.ln(1)

        box_top = pdf.get_y()
        rows_count = (len(impact_images) + 1) // 2
        box_h = 65 if len(impact_images) == 1 else 65 * rows_count
        if box_top + box_h > pdf.h - pdf.b_margin:
            pdf.add_page()
            section("GAMBAR DAERAH TERDAMPAK", min_space=35)
            box_top = pdf.get_y()
        pdf.rect(left, box_top, epw, box_h)

        cols = 1 if len(impact_images) == 1 else 2
        cell_w = (epw - 8 - (cols - 1) * 4) / cols
        row_h = box_h / rows_count
        for idx, item in enumerate(impact_images):
            try:
                img = Image.open(io.BytesIO(item["bytes"])).convert("RGB")
                iw, ih = img.size
                max_w, max_h = cell_w - 5, row_h - 7
                ratio = min(max_w / iw, max_h / ih)
                dw, dh = iw * ratio, ih * ratio
                col, row = idx % cols, idx // cols
                xx = left + 4 + col * (cell_w + 4) + (cell_w - dw) / 2
                yy = box_top + row * row_h + (row_h - dh) / 2
                fd, path = tempfile.mkstemp(suffix=".jpg"); os.close(fd)
                try:
                    img.save(path, "JPEG", quality=88)
                    pdf.image(path, x=xx, y=yy, w=dw, h=dh)
                finally:
                    if os.path.exists(path):
                        os.remove(path)
            except Exception:
                pass
        pdf.set_y(box_top + box_h + 4)

    # II. Data Pengamatan Sinoptik
    section("II. DATA PENGAMATAN SINOPTIK")
    parameter = data.get("obs_parameter") or "Parameter"
    obs_rows = []
    for i, row in enumerate(data.get("obs_table") or [], 1):
        obs_rows.append([
            str(i),
            row.get("Lokasi Pengamatan", ""),
            row.get(parameter, ""),
            row.get("Kategori", ""),
        ])
    if obs_rows:
        _draw_table(
            pdf,
            ["No.", "Lokasi Pengamatan", parameter, "Kategori"],
            obs_rows,
            [12, 58, 55, 35],
            font_size=8.3,
            aligns=["C", "L", "C", "C"],
        )
    else:
        pdf.set_font("Helvetica", "", 8.5)
        pdf.cell(epw, 6, "Belum ada data pengamatan.", 1, 1, "L")

    # Ringkasan otomatis tidak ditampilkan pada PDF agar laporan lebih ringkas.

    # III. Analisis Meteorologi
    section("III. ANALISIS METEOROLOGI", min_space=75)
    analysis_rows = [
        [row.get("Indikator", ""), row.get("Keterangan", "")]
        for row in data.get("meteorology_table") or []
        if _safe(row.get("Indikator"))
    ]
    if analysis_rows:
        _draw_table(
            pdf,
            ["INDIKATOR", "KETERANGAN"],
            analysis_rows,
            [52, 118],
            font_size=8.0,
            line_h=6.0,
            aligns=["L", "L"],
        )

    # IV-VI: kotak teks adaptif. Jika teks sangat panjang, kotak dipecah
    # otomatis ke halaman berikutnya sehingga tidak pernah keluar batas halaman.
    def single_box_section(title, content):
        content = _pdf_safe_text(_safe(content) or "Belum diisi.", chunk=40)
        line_h = 6.5
        inner_w = epw - 8
        pdf.set_font("Helvetica", "", 9)

        def wrap_actual(value):
            lines=[]
            for paragraph in value.split("\n"):
                words=paragraph.split()
                if not words:
                    lines.append("")
                    continue
                current=""
                for word in words:
                    # Pecah kata sangat panjang agar tetap berada di dalam kotak.
                    pieces=[]; remaining=word
                    while remaining:
                        piece=""
                        for ch in remaining:
                            trial=piece+ch
                            if pdf.get_string_width(trial) <= inner_w:
                                piece=trial
                            else:
                                break
                        if not piece:
                            piece=remaining[:1]
                        pieces.append(piece); remaining=remaining[len(piece):]
                    for piece in pieces:
                        trial=piece if not current else current+" "+piece
                        if pdf.get_string_width(trial) <= inner_w:
                            current=trial
                        else:
                            if current: lines.append(current)
                            current=piece
                if current: lines.append(current)
            return lines or ["Belum diisi."]

        lines=wrap_actual(content)
        # Jika seluruh isi masih muat pada satu halaman, pindahkan bagian utuh
        # ke halaman baru bila ruang tersisa tidak cukup. Hanya teks yang
        # benar-benar lebih panjang dari satu halaman yang akan dipecah.
        full_box_h = max(18, len(lines) * line_h + 8)
        remaining_before = pdf.h - pdf.b_margin - pdf.get_y()
        full_page_capacity = pdf.h - pdf.t_margin - pdf.b_margin - 24
        if full_box_h + 8 > remaining_before and full_box_h <= full_page_capacity:
            pdf.add_page()

        # Hitung kapasitas berdasarkan halaman tempat bagian benar-benar dimulai.
        section(title)
        available_for_box = pdf.h - pdf.b_margin - pdf.get_y() - 6
        max_lines = max(1, int((available_for_box - 8) // line_h))
        chunks=[lines[i:i+max_lines] for i in range(0, len(lines), max_lines)]

        for part_idx, chunk in enumerate(chunks):
            if part_idx > 0:
                pdf.add_page()
                pdf.set_font("Helvetica", "B", 10)
                pdf.cell(epw, 6, safe(title) + " (lanjutan)", 0, 1, "L")
            box_h=max(18, len(chunk)*line_h+8)
            # Pastikan kotak tidak menyentuh footer.
            if pdf.get_y()+box_h > pdf.h-pdf.b_margin:
                pdf.add_page()
                pdf.set_font("Helvetica", "B", 10)
                pdf.cell(epw, 6, safe(title) + " (lanjutan)", 0, 1, "L")
            top=pdf.get_y()
            pdf.rect(left, top, epw, box_h)
            pdf.set_font("Helvetica", "", 9)
            yy=top+4
            for line in chunk:
                pdf.set_xy(left+4, yy)
                pdf.cell(inner_w, line_h, _pdf_safe_text(line), 0, 0, "L")
                yy += line_h
            pdf.set_y(top+box_h+4)


    single_box_section("IV. KESIMPULAN", data.get("conclusion_text"))
    single_box_section("V. PROSPEK KEDEPAN", data.get("outlook_text"))
    single_box_section("VI. INFORMASI PERINGATAN DINI YANG DITERBITKAN", data.get("warning_text"))

    warning_images = (data.get("warning_images") or [])[:10]
    for idx, item in enumerate(warning_images, 1):
        try:
            img = Image.open(io.BytesIO(item["bytes"])).convert("RGB")
            iw, ih = img.size
            if pdf.get_y() + 85 > pdf.h - pdf.b_margin:
                pdf.add_page()
                section("VI. INFORMASI PERINGATAN DINI YANG DITERBITKAN")
            ratio = min(epw / iw, 82 / ih)
            dw, dh = iw * ratio, ih * ratio
            xx = left + (epw - dw) / 2
            fd, path = tempfile.mkstemp(suffix=".jpg")
            os.close(fd)
            try:
                img.save(path, "JPEG", quality=88)
                pdf.image(path, x=xx, y=pdf.get_y(), w=dw, h=dh)
                pdf.set_y(pdf.get_y() + dh + 2)
            finally:
                if os.path.exists(path):
                    os.remove(path)
            pdf.set_font("Helvetica", "", 7.5)
            pdf.multi_cell(epw, 4, safe(f"Peringatan Dini {idx}: {item.get('name','')}"), 0, "C")
            pdf.ln(3)
        except Exception:
            pass

    # Lampiran maksimal 10 gambar. Jika tidak ada lampiran, halaman kosong tidak dibuat.
    attachments = (data.get("attachments") or [])[:10]
    if attachments:
        pdf.add_page()
        section("LAMPIRAN")
    if not attachments:
        pass
    else:
        for idx, item in enumerate(attachments, 1):
            try:
                img = Image.open(io.BytesIO(item["bytes"])).convert("RGB")
                iw, ih = img.size
                ratio = min(epw / iw, 95 / ih)
                dw, dh = iw * ratio, ih * ratio
                caption = item.get("caption") or item.get("name", "Lampiran")
                caption_lines = max(1, len(wrap(f"Gambar {idx}. {caption}", width=92)))
                required_h = dh + 2 + caption_lines * 4.5 + 4

                # Jika gambar + caption tidak cukup pada sisa halaman,
                # langsung pindah halaman agar gambar tidak terpotong.
                available_h = pdf.h - pdf.b_margin - pdf.get_y()
                if required_h > available_h:
                    pdf.add_page()
                    section("LAMPIRAN")

                x = left + (epw - dw) / 2
                y_img = pdf.get_y()
                fd, path = tempfile.mkstemp(suffix=".jpg")
                os.close(fd)
                try:
                    img.save(path, "JPEG", quality=88)
                    pdf.image(path, x=x, y=y_img, w=dw, h=dh)
                finally:
                    if os.path.exists(path):
                        os.remove(path)

                pdf.set_y(y_img + dh + 2)
                pdf.set_font("Helvetica", "", 8)
                pdf.multi_cell(epw, 4.5, safe(f"Gambar {idx}. {caption}"), 0, "C")
                pdf.ln(4)
            except Exception as exc:
                if pdf.get_y() + 12 > pdf.h - pdf.b_margin:
                    pdf.add_page()
                    section("LAMPIRAN")
                pdf.set_font("Helvetica", "", 8)
                pdf.multi_cell(epw, 5, safe(f"Gambar {idx}: tidak dapat dimasukkan ({exc})"), 0, "L")

    return bytes(pdf.output())


def render_analisa_lengkap():
    _style()
    st.markdown(
        '''<div class="al-hero"><h2>📊 Generator Analisa Cuaca Lengkap</h2>
        <p>Input laporan analisis cuaca dan hasilkan preview PDF dengan format:
        Informasi Kejadian, Data Pengamatan Sinoptik, Analisis Meteorologi,
        Kesimpulan, Prospek Kedepan, Informasi Peringatan Dini, dan Lampiran.</p></div>''',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.02, 0.98], gap="large")

    with left:
        with _section("I. INFORMASI KEJADIAN", "📍", True):
            event_type = st.selectbox("Jenis Kejadian", EVENT_TYPES, key="al_event_type")
            admin_area = st.multiselect(
                "Wilayah Administratif",
                ADMIN_AREAS,
                key="al_admin_area",
                placeholder="Pilih satu atau beberapa Kabupaten/Kota",
                help="Bisa memilih lebih dari satu wilayah administratif di Provinsi Gorontalo.",
            )
            admin_area_value = ", ".join(admin_area)
            detail_location = st.text_input(
                "Lokasi",
                placeholder="Desa/Kelurahan, Kecamatan, atau lokasi spesifik kejadian",
                key="al_detail_location",
            )
            c1, c2, c3 = st.columns([0.9, 1.3, 1.3])
            with c1:
                event_date = st.date_input("Tanggal", value=date.today(), key="al_event_date")
            with c2:
                st.text_input("Hari", value=_day_name(event_date), disabled=True)
            with c3:
                event_time = st.time_input("Waktu Kejadian", value=None, key="al_event_time")
            impact_type = st.multiselect("Dampak / Kerugian", IMPACT_TYPES, key="al_impact_types")
            impact_detail = st.text_area(
                "Uraian Dampak / Kerugian", height=100,
                placeholder="Jelaskan dampak, kerusakan, korban, gangguan akses, dan informasi penting lainnya.",
                key="al_impact_detail",
            )
            news_source = st.text_area(
                "Sumber Berita", height=80,
                placeholder="BPBD, laporan masyarakat, media online, link berita, dan sumber lainnya.",
                key="al_news_source",
            )
            impact_image_note = st.text_input(
                "Keterangan Gambar Daerah Terdampak",
                placeholder="Contoh: Pohon tumbang menutup akses jalan di lokasi kejadian.",
                key="al_impact_image_note",
            )
            impact_files = st.file_uploader(
                "🖼️ Upload Gambar Daerah Terdampak",
                type=["png", "jpg", "jpeg"], accept_multiple_files=True,
                key="al_impact_images",
                help="Gambar ditampilkan pada bagian khusus GAMBAR DAERAH TERDAMPAK di bawah Sumber Berita.",
            )

        with _section("II. DATA PENGAMATAN SINOPTIK", "🌦️", True):
            obs_parameter = st.selectbox(
                "Parameter sesuai kejadian",
                ["Jumlah Curah Hujan (mm)", "Kecepatan Angin (Knot)"],
                key="al_obs_parameter",
            )
            rain_period = "24 jam"
            if obs_parameter == "Jumlah Curah Hujan (mm)":
                rain_period = st.radio(
                    "Periode curah hujan", ["1 jam", "24 jam"], horizontal=True,
                    key="al_rain_period",
                    help="Kategori otomatis mengikuti kriteria intensitas/akumulasi BMKG untuk periode yang dipilih."
                )

            default_obs = pd.DataFrame([{
                "No.": 1, "Lokasi Pengamatan": "",
                obs_parameter: None, "Kategori": ""
            }])
            obs_table = st.data_editor(
                default_obs,
                use_container_width=True,
                hide_index=True,
                num_rows="dynamic",
                key=f"al_obs_table_{obs_parameter}",
                column_config={
                    "No.": st.column_config.NumberColumn("No.", disabled=True, width="small"),
                    "Lokasi Pengamatan": st.column_config.TextColumn("Lokasi Pengamatan", width="medium"),
                    obs_parameter: st.column_config.NumberColumn(
                        obs_parameter, min_value=0.0, step=0.1, format="%.1f", width="medium"
                    ) if obs_parameter.startswith("Jumlah Curah Hujan") else st.column_config.NumberColumn(
                        obs_parameter, min_value=0.0, step=0.1, format="%.1f", width="medium"
                    ),
                    "Kategori": st.column_config.TextColumn(
                        "Kategori (otomatis)", width="medium", disabled=True
                    ),
                },
            )
            obs_table = pd.DataFrame(obs_table).fillna("")
            obs_table["No."] = range(1, len(obs_table) + 1)

            if obs_parameter.startswith("Jumlah Curah Hujan"):
                obs_table["Kategori"] = [
                    _rain_category(row.get(obs_parameter, ""), rain_period)
                    if row.get(obs_parameter, "") != "" else ""
                    for _, row in obs_table.iterrows()
                ]
                st.caption(f"Kategori curah hujan dihitung otomatis berdasarkan periode **{rain_period}**.")
                if obs_table["Kategori"].replace("", pd.NA).notna().any():
                    st.dataframe(
                        obs_table[["No.", "Lokasi Pengamatan", obs_parameter, "Kategori"]],
                        use_container_width=True, hide_index=True
                    )


        with _section("III. ANALISIS METEOROLOGI", "🛰️", True):
            analysis_indicators = [
                "1. KONDISI KLIMATOLOGIS",
                "2. KONDISI ENSO DAN SOI",
                "3. ISOBAR",
                "4. STREAMLINE",
                "5. KELEMBAPAN UDARA",
                "6. CITRA SATELIT CUACA",
                "7. CITRA RADAR CUACA",
            ]
            # Input ringkas: indikator tetap di kiri, keterangan bisa ditulis multiline di kanan.
            # Tinggi tiap kolom dibuat kecil agar seluruh 7 indikator tetap terlihat.
            meteorology_rows = []
            header_l, header_r = st.columns([0.34, 0.66])
            with header_l:
                st.markdown("**INDIKATOR**")
            with header_r:
                st.markdown("**KETERANGAN**")

            for idx, indicator in enumerate(analysis_indicators, 1):
                c1, c2 = st.columns([0.34, 0.66])
                with c1:
                    st.markdown(
                        f'<div style="min-height:58px;display:flex;align-items:center;padding:6px 5px;font-size:12px;font-weight:700;color:#173b5d;text-align:left;line-height:1.25;">{indicator}</div>',
                        unsafe_allow_html=True,
                    )
                with c2:
                    val = st.text_area(
                        f"Keterangan {idx}",
                        height=58,
                        placeholder="Masukkan hasil analisis...",
                        label_visibility="collapsed",
                        key=f"al_analysis_{idx}",
                    )
                meteorology_rows.append({"Indikator": indicator, "Keterangan": val})
            meteorology_table = pd.DataFrame(meteorology_rows)

        with _section("IV. KESIMPULAN", "📝", True):
            conclusion_text = st.text_area(
                "Kesimpulan",
                height=170,
                placeholder="Tulis kesimpulan secara utuh. Jika ada beberapa poin, tekan Enter untuk pindah ke baris berikutnya.",
                label_visibility="collapsed",
                key="al_conclusion_text",
            )

        with _section("V. PROSPEK KEDEPAN", "🔭", True):
            outlook_text = st.text_area(
                "Prospek Kedepan",
                height=150,
                placeholder="Tulis prospek kondisi cuaca ke depan. Jika ada detail, tekan Enter untuk membuat baris baru.",
                label_visibility="collapsed",
                key="al_outlook_text",
            )

        with _section("VI. INFORMASI PERINGATAN DINI YANG DITERBITKAN", "⚠️", True):
            warning_text = st.text_area(
                "Informasi Peringatan Dini",
                height=130,
                placeholder="Tuliskan jenis peringatan dini, waktu penerbitan, masa berlaku, wilayah terdampak, dan informasi penting lainnya.",
                key="al_warning_text",
            )
            warning_files = st.file_uploader(
                "🖼️ Upload Gambar Peringatan Dini yang Diterbitkan",
                type=["png", "jpg", "jpeg"],
                accept_multiple_files=True,
                key="al_warning_images",
                help="Maksimal 10 gambar. Gambar akan tampil di bawah informasi peringatan dini dan ikut masuk ke PDF.",
            )
            if len(warning_files or []) > 10:
                st.warning("Maksimal 10 gambar peringatan dini. Hanya 10 gambar pertama yang akan dimasukkan ke PDF.")
                warning_files = warning_files[:10]
            if warning_files:
                _render_image_cards(
                    [{"name": x.name, "bytes": _bytes(x)} for x in warning_files],
                    "peringatan dini",
                )
            else:
                st.caption("Belum ada gambar peringatan dini. Maksimal 10 gambar.")

        with _section("LAMPIRAN", "📎", True):
            attachment_files = st.file_uploader(
                "Upload Data Dukung / Gambar Analisis",
                type=["png", "jpg", "jpeg"], accept_multiple_files=True,
                key="al_attachments",
                help="Maksimal 10 gambar.",
            )
            if len(attachment_files or []) > 10:
                st.warning("Maksimal 10 gambar. Hanya 10 gambar pertama yang akan dimasukkan ke PDF.")
                attachment_files = attachment_files[:10]
            attachment_meta = []
            if attachment_files:
                st.markdown("**Keterangan setiap gambar lampiran**")
                for idx, x in enumerate(attachment_files, 1):
                    b = _bytes(x)
                    if not b:
                        continue
                    cap = st.text_input(
                        f"Keterangan Gambar {idx} — {x.name}",
                        placeholder="Contoh: Analisis streamline 925 hPa pukul 08.00 WITA.",
                        key=f"al_attachment_caption_{idx}_{x.name}",
                    )
                    attachment_meta.append({"name": x.name, "bytes": b, "caption": cap})
                _render_image_cards(attachment_meta, "lampiran")
            else:
                st.caption("Belum ada lampiran. Maksimal 10 gambar.")
                attachment_meta = []

        impact_images = []
        for x in (impact_files or []):
            b = _bytes(x)
            if b:
                impact_images.append({"name": x.name, "bytes": b})

        attachments = attachment_meta[:10]

        impact_parts = [x for x in impact_type if x]
        if impact_detail.strip():
            impact_parts.append(impact_detail.strip())
        impact_text = "; ".join(impact_parts)

        event_datetime = _fmt_date(event_date)
        if event_time:
            event_datetime += f" pukul {event_time.strftime('%H:%M')} WITA"

        obs_records = pd.DataFrame(obs_table).fillna("").to_dict("records")
        met_records = pd.DataFrame(meteorology_table).fillna("").to_dict("records")

        warning_images = []
        for x in (warning_files or [])[:10]:
            b = _bytes(x)
            if b:
                warning_images.append({"name": x.name, "bytes": b})

        data = {
            "event_type": event_type,
            "admin_area": admin_area_value,
            "location": detail_location or admin_area_value or "[Wilayah]",
            "detail_location": detail_location,
            "report_location": (f"{detail_location}, {admin_area_value}" if detail_location and admin_area_value else (detail_location or admin_area_value or "[Wilayah]")),
            "rain_period": rain_period,
            "event_day": _day_name(event_date),
            "event_datetime": event_datetime,
            "impact_text": impact_text,
            "impact_image_note": impact_image_note,
            "news_source": news_source,
            "impact_images": impact_images[:4],
            "obs_parameter": obs_parameter,
            "obs_table": obs_records,
            "meteorology_table": met_records,
            "conclusion_text": conclusion_text,
            "outlook_text": outlook_text,
            "warning_text": warning_text,
            "warning_images": warning_images,
            "attachments": attachments,
        }
        data["observation_summary"] = _observation_summary(data.get("obs_table") or [], data.get("obs_parameter"), data.get("rain_period"))
        validation_errors, validation_warnings = _validate_report(data)

    with right:
        st.markdown("### 👁️ Preview PDF")
        if validation_errors:
            for msg in validation_errors:
                st.error(f"⚠️ {msg}")
        if validation_warnings:
            with st.expander("ℹ️ Pemeriksaan data", expanded=False):
                for msg in validation_warnings:
                    st.warning(msg)
        try:
            pdf_bytes = _build_pdf(data)
            # Render PDF menjadi gambar halaman agar tidak bergantung pada PDF viewer Chrome
            # maupun komponen st.pdf / streamlit[pdf].
            try:
                import fitz  # PyMuPDF
                pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                if len(pdf_doc) == 0:
                    raise ValueError("Dokumen PDF kosong.")
                for page_no, page in enumerate(pdf_doc, start=1):
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.35, 1.35), alpha=False)
                    st.image(
                        pix.tobytes("png"),
                        caption=f"Preview PDF • Halaman {page_no}",
                        use_container_width=True,
                    )
                pdf_doc.close()
            except ImportError:
                st.warning(
                    "Preview PDF memerlukan PyMuPDF. Tambahkan `pymupdf` "
                    "ke requirements.txt. Tombol Unduh PDF tetap tersedia."
                )
            pdf_name = f"Analisa_Cuaca_{event_type.replace(' ','_')}_{event_date.strftime('%Y%m%d')}.pdf"
            docx_name = f"Analisa_Cuaca_{event_type.replace(' ','_')}_{event_date.strftime('%Y%m%d')}.docx"
            st.download_button(
                "⬇️ Unduh PDF", data=pdf_bytes, file_name=pdf_name, mime="application/pdf",
                use_container_width=True, disabled=bool(validation_errors),
            )
            try:
                docx_bytes = _make_docx(data)
                st.download_button(
                    "📝 Unduh Word (Editable)", data=docx_bytes, file_name=docx_name,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True, disabled=bool(validation_errors),
                )
            except Exception as e: 
                st.error(f"Gagal membuat Word: {e}")

            if st.button("☁️ Simpan PDF ke Google Drive", use_container_width=True, disabled=bool(validation_errors)):
                ok, msg = _save_pdf_to_google_drive(pdf_bytes, pdf_name)
                if ok:
                    st.success(f"PDF berhasil disimpan ke Google Drive: {msg}")
                else:
                    st.warning(f"Belum tersimpan ke Google Drive: {msg}")
        except Exception as e:
            st.error(f"Gagal membuat dokumen PDF: {e}")
