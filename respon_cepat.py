
import streamlit as st
import streamlit.components.v1 as components
from datetime import date
from html import escape
import json

# ============================================================
# RESPON CEPAT - UI mengikuti generator HTML target
# Tidak menggunakan st.expander dan tidak menggunakan multiselect.
# ============================================================

KEJADIAN = ["Banjir", "Angin Kencang", "Tanah Longsor", "Puting Beliung", "Petir", "Banjir Bandang", "Hujan Lebat", "Hujan Es", "Kabut Asap"]
KAB = ["Boalemo", "Gorontalo (Limboto)", "Pohuwato", "Bone Bolango", "Gorontalo Utara", "Gorontalo"]
SUMBER = ["Instagram", "Facebook", "TikTok", "X/Twitter", "Threads", "Laporan Masyarakat melalui Grup WhatsApp", "Laporan Masyarakat melalui Call Center", "BPBD Setempat", "Media Online", "Masyarakat"]
AWAN = ["Cumulonimbus", "Cumulus Congestus", "Nimbostratus", "Stratocumulus", "Altocumulus", "Awan Konvektif"]
ARAH = ["Utara / 360°", "Utara Timur Laut / 020°", "Timur Laut / 045°", "Timur Timur Laut / 070°", "Timur / 090°", "Timur Tenggara / 110°", "Tenggara / 135°", "Selatan Tenggara / 160°", "Selatan / 180°", "Selatan Barat Daya / 200°", "Barat Daya / 225°", "Barat Barat Daya / 240°", "Barat / 270°", "Barat Barat Laut / 290°", "Barat Laut / 315°", "Utara Barat Laut / 340°"]
DAMPAK = ["Genangan/Banjir", "Tanah Longsor", "Pohon Tumbang", "Rumah Rusak Ringan", "Rumah Rusak Berat", "Fasilitas Umum Terdampak", "Jalan Tergenang/Tertutup", "Jembatan Terdampak", "Listrik Padam", "Gangguan Telekomunikasi", "Gangguan Transportasi", "Lahan Pertanian Terdampak", "Aktivitas Masyarakat Terganggu"]
GLOBAL = ["MJO aktif", "Gelombang Kelvin aktif", "Gelombang Rossby Ekuator aktif", "ENSO berpengaruh", "IOD berpengaruh", "Monsun Asia/Australia aktif"]
REGIONAL = ["Adanya daerah konvergensi", "Adanya belokan angin", "Adanya shearline", "Cold Surge aktif", "Kelembapan udara tinggi", "Labilitas atmosfer tinggi", "Suhu muka laut hangat", "Pola tekanan mendukung pembentukan awan hujan"]
LOKAL = ["Pemanasan siang hari cukup kuat", "Pertumbuhan awan Cumulonimbus", "Pengaruh topografi lokal", "Angin permukaan cukup kuat", "Kondisi udara labil secara lokal", "Nilai CAPE tinggi", "Adanya suplai uap air di sekitar wilayah kejadian"]
PERINGATAN = ["Prospek Cuaca 7 Harian", "Peringatan Dini Cuaca Ekstrem 3 Harian", "Peringatan Dini Cuaca Harian", "Peringatan Dini Nowcasting", "Peringatan Dini Banjir"]
DISEMINASI = ["Instagram", "Facebook", "Website BMKG", "Website BMKG Gorontalo", "WhatsApp Group", "WhatsApp Group Kebencanaan", "Koordinasi langsung dengan stakeholder"]
PENERIMA = ["BPBD Provinsi Gorontalo", "BPBD Kabupaten/Kota", "BASARNAS Provinsi Gorontalo", "PUSDALOPS Provinsi Gorontalo", "Pemerintah Daerah", "Dinas Perhubungan", "Media/Diseminasi Informasi", "Masyarakat", "Stakeholder terkait"]
RESPON = ["Monitoring kondisi lapangan", "Koordinasi antar instansi", "Assessment dampak kejadian", "Evakuasi warga terdampak", "Pembersihan material/pohon tumbang", "Penanganan genangan/banjir", "Distribusi bantuan/logistik", "Pembukaan posko/layanan informasi", "Penyampaian informasi lanjutan kepada masyarakat", "Siaga personel dan peralatan", "Perkuat koordinasi", "Pantau drainase dan sungai", "Tingkatkan kewaspadaan transportasi", "Siapkan dukungan penanganan darurat", "Sebarluaskan informasi kewaspadaan", "Hindari area berisiko"]

ANALYSIS = {
    "MJO aktif": "Aktivitas MJO yang berada pada fase mendukung wilayah Indonesia berpotensi meningkatkan suplai uap air serta memperkuat pembentukan awan hujan di wilayah Gorontalo.",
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

DAMPAK_AWAL = {
    "Banjir": ["beberapa rumah warga terendam", "beberapa jalan tergenang", "aktivitas masyarakat terganggu"],
    "Angin Kencang": ["pohon tumbang", "atap rumah rusak", "jaringan listrik terganggu"],
    "Tanah Longsor": ["material longsor menutup jalan", "akses transportasi terganggu"],
    "Puting Beliung": ["atap rumah rusak", "pohon tumbang"],
    "Petir": ["gangguan listrik", "aktivitas luar ruangan terganggu"],
    "Banjir Bandang": ["arus membawa material", "akses jalan terputus"],
    "Hujan Lebat": ["genangan", "debit air meningkat", "jarak pandang menurun"],
    "Hujan Es": ["atap bangunan terdampak", "tanaman terdampak"],
    "Kabut Asap": ["jarak pandang menurun", "kualitas udara menurun"],
}

def _checkbox_grid(options, prefix, cols=3):
    result = []
    columns = st.columns(cols, gap="small")
    for i, item in enumerate(options):
        with columns[i % cols]:
            if st.checkbox(item, key=f"{prefix}_{i}"):
                result.append(item)
    return result

def _section(letter, title):
    st.markdown(
        f'<div class="rc-html-section"><span class="rc-html-letter">{letter}</span><b>{escape(title)}</b></div>',
        unsafe_allow_html=True,
    )

def _label(text):
    st.markdown(f'<div class="rc-html-label">{escape(text)}</div>', unsafe_allow_html=True)

def _join(items):
    if not items:
        return "belum terdapat informasi yang dilaporkan"
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " dan " + items[-1]

def generate_report(v):
    kej = v["kejadian"] + ([v["kejadian_lain"]] if v["kejadian_lain"] else [])
    sumber = v["sumber"] + ([v["sumber_lain"]] if v["sumber_lain"] else [])
    dampak = []
    for x in v["kejadian"]:
        dampak += DAMPAK_AWAL.get(x, [])
    dampak += v["dampak_awal_manual"]

    faktor = v.get("global_", v.get("global", [])) + v.get("regional", []) + v.get("lokal", [])
    analisis = [ANALYSIS[x] for x in faktor if x in ANALYSIS]
    if v["analisis_tambahan"]:
        analisis.append(v["analisis_tambahan"])

    lines = [
        "*INFORMASI RESPON CEPAT KEJADIAN CUACA EKSTREM / BENCANA HIDROMETEOROLOGI WILAYAH PROVINSI GORONTALO*",
        "",
        "*A. Informasi Kejadian Bencana*",
        f"Jenis kejadian: {_join(kej)}.",
        f"Kabupaten/Kota terdampak: {_join(v['kab'])}.",
        f"Sumber informasi: {_join(sumber)}.",
    ]
    if v["link_sumber"]:
        lines.append(f"Link sumber/media: {v['link_sumber']}.")
    lines += ["", "*B. Kronologis*"]
    if v["lokasi"]:
        lines.append("Lokasi: " + "; ".join(v["lokasi"]) + ".")
    lines.append(f"Kejadian berlangsung pada {v['tanggal_kejadian'].strftime('%d %B %Y')} pukul {v['jam_mulai'] or '........'} WITA" + (f" hingga {v['jam_selesai']} WITA." if v["jam_selesai"] else "."))
    if v["ket_waktu"]:
        lines.append(v["ket_waktu"] + ".")
    lines.append(f"Dampak awal: {_join(dampak)}.")
    if v["kronologi_tambahan"]:
        lines.append(v["kronologi_tambahan"])

    lines += ["", "*C. Kondisi Cuaca*"]
    if v["hujan"]: lines.append(f"Kondisi hujan: {v['hujan']}.")
    lines.append(f"Akumulasi curah hujan: {v['curah_hujan']} mm.")
    if v["arah_angin"]: lines.append(f"Arah angin: {v['arah_angin']}.")
    lines.append(f"Kecepatan angin: {v['kec_angin']} knot.")
    if v["awan"]: lines.append(f"Awan dominan: {_join(v['awan'])}.")
    if v["petir"]: lines.append(f"Aktivitas petir: {v['petir']}.")
    if v["sumber_cuaca"]: lines.append(f"Sumber data cuaca: {v['sumber_cuaca']}.")

    lines += ["", "*D. Dampak*"]
    if v["dampak_detail"]: lines.append(f"Dampak teridentifikasi: {_join(v['dampak_detail'])}.")
    for name, n in [("meninggal",v["meninggal"]),("luka",v["luka"]),("hilang",v["hilang"]),("pengungsi",v["pengungsi"])]:
        if n: lines.append(f"Korban {name}: {n} orang.")

    lines += ["", "*E. Analisis Cuaca Sementara*", _join(analisis)]
    if v["use_cloud_temp"]: lines.append(f"Suhu puncak awan: {v['cloud_temp']} °C.")
    if v["use_dbz"]: lines.append(f"dBz maksimum: {v['dbz']} dBz.")
    if v["use_cloud_top"]: lines.append(f"Tinggi puncak awan: {v['cloud_top']} km.")

    lines += [
        "",
        "*F. Peringatan Dini*",
        f"Informasi peringatan dini yang telah disampaikan meliputi {_join(v['peringatan'])}.",
        f"Peringatan dini telah dilakukan diseminasi melalui {_join(v['diseminasi'])}.",
    ]
    if v["jam_peringatan"]:
        lines.append(f"Tanggal terbit: {v['tanggal_peringatan'].strftime('%d %B %Y')}, pukul {v['jam_peringatan']} WITA.")
    if v["updates"]:
        lines.append("Jam update: " + ", ".join(v["updates"]) + " WITA.")
    if v["masih_berlangsung"]:
        lines.append("Kondisi masih berlangsung hingga laporan ini dibuat.")

    lines += [
        "",
        "*G. Penerima Informasi*",
        f"Informasi peringatan dini cuaca ekstrem telah disampaikan kepada {_join(v['penerima'])}.",
        "",
        "*H. Respon Tindak Lanjut*",
        f"Respon tindak lanjut dari penerima informasi/stakeholder antara lain {_join(v['respon'])}.",
        "",
        "*I. Rekomendasi*",
        "1. Waspada terhadap potensi bencana hidrometeorologi akibat cuaca ekstrem.",
        "2. Daerah bertopografi curam/bergunung atau rawan longsor agar tetap waspada.",
        "3. Masyarakat dihimbau memonitor informasi dan peringatan dini melalui kanal resmi BMKG.",
        "4. Koordinasi UPT: BPBD Provinsi Gorontalo; BASARNAS Provinsi Gorontalo; PUSDALOPS Provinsi Gorontalo.",
        "",
        f"*Gorontalo, {v['tanggal_laporan'].strftime('%d %B %Y')}*",
        "Prakirawan Cuaca,",
        "Stasiun Meteorologi Djalaluddin Gorontalo",
    ]
    return "\n".join(lines)

def render_respon_cepat():
    # CSS sengaja memakai !important dan membungkus modul dengan class unik.
    # Tidak ada st.expander di modul ini.
    st.markdown("""
    <style>
    /* Collapsible A-I sections */
    .st-key-rc_layout [data-testid="stExpander"] {
        background:#ffffff !important;
        border:1px solid #d8e8f7 !important;
        border-radius:12px !important;
        overflow:hidden !important;
        margin-bottom:10px !important;
    }
    .st-key-rc_layout [data-testid="stExpander"] details {
        background:#ffffff !important;
        border:0 !important;
        border-radius:12px !important;
    }
    .st-key-rc_layout [data-testid="stExpander"] summary {
        background:#eef7ff !important;
        color:#075b9f !important;
        min-height:42px !important;
        padding:8px 12px !important;
    }
    .st-key-rc_layout [data-testid="stExpander"] summary p,
    .st-key-rc_layout [data-testid="stExpander"] summary span,
    .st-key-rc_layout [data-testid="stExpander"] summary svg {
        color:#075b9f !important;
        fill:#075b9f !important;
        font-weight:700 !important;
    }
    /* ========================================================
       RESPON CEPAT - HTML TARGET
       Putih + biru muda. Tidak ada panel abu-abu/hijau.
       ======================================================== */
    .st-key-rc_layout,
    .st-key-rc_layout * { box-sizing:border-box; }

    .st-key-rc_layout {
        background:#f7fbff !important;
        color:#193b5d !important;
        border-radius:14px;
        padding:10px;
    }

    .rc-html-card {
        background:#ffffff !important;
        border:1px solid #d8e8f7 !important;
        border-radius:12px !important;
        margin:0 0 10px 0 !important;
        overflow:hidden !important;
        box-shadow:0 1px 4px rgba(20,70,110,.04) !important;
    }

    .rc-html-section {
        height:42px;
        display:flex;
        align-items:center;
        gap:9px;
        padding:0 12px;
        background:#eef7ff !important;
        color:#075b9f !important;
        border-bottom:1px solid #d8e8f7 !important;
        font-size:13px !important;
    }

    .rc-html-letter {
        display:inline-flex;
        align-items:center;
        justify-content:center;
        width:20px;
        height:20px;
        border-radius:5px;
        background:#0b72b9 !important;
        color:#ffffff !important;
        font-size:10px;
    }

    .rc-html-body {
        background:#ffffff !important;
        padding:12px 16px 7px 16px !important;
    }

    .rc-html-label {
        color:#173b5d !important;
        font-weight:700 !important;
        font-size:11px !important;
        margin:2px 0 5px 0 !important;
    }

    .st-key-rc_layout [data-testid="stWidgetLabel"] p,
    .st-key-rc_layout label p {
        color:#173b5d !important;
        font-size:11px !important;
    }

    .st-key-rc_layout input,
    .st-key-rc_layout textarea,
    .st-key-rc_layout [data-baseweb="select"] > div {
        background:#ffffff !important;
        color:#263d55 !important;
        border:1px solid #cfe1f3 !important;
        border-radius:7px !important;
        box-shadow:none !important;
    }

    .st-key-rc_layout input::placeholder,
    .st-key-rc_layout textarea::placeholder {
        color:#9aafc4 !important;
        opacity:1 !important;
    }

    .st-key-rc_layout [data-baseweb="select"] *,
    .st-key-rc_layout [data-baseweb="select"] svg {
        color:#263d55 !important;
        fill:#263d55 !important;
    }

    .st-key-rc_layout [data-testid="stCheckbox"] {
        background:#ffffff !important;
        border:1px solid #dce9f5 !important;
        border-radius:7px !important;
        padding:0 6px !important;
        min-height:26px !important;
        margin:0 0 4px 0 !important;
    }

    .st-key-rc_layout [data-testid="stCheckbox"] label {
        width:100% !important;
    }

    .st-key-rc_layout [data-testid="stCheckbox"] p {
        color:#263d55 !important;
        font-size:10px !important;
    }

    .st-key-rc_layout .stButton button,
    .st-key-rc_layout .stDownloadButton button {
        background:#0b72b9 !important;
        color:#ffffff !important;
        border:0 !important;
        border-radius:7px !important;
    }

    .rc-preview-box {
        background:#ffffff !important;
        border:1px solid #d8e8f7 !important;
        border-radius:12px !important;
        padding:14px !important;
    }


    .rc-preview-content {
        margin-top:10px;
        background:#ffffff !important;
        color:#202020 !important;
        border-top:1px solid #e5eef7;
        padding-top:12px;
        font-family:Arial, sans-serif;
        font-size:11px;
        line-height:1.48;
        white-space:normal;
        overflow-wrap:anywhere;
    }

    .st-key-rc_layout > div {
        gap:18px !important;
    }

    .st-key-rc_layout .rc-html-body {
        padding-left:16px !important;
        padding-right:16px !important;
    }

    .st-key-rc_layout .rc-html-card {
        margin-left:0 !important;
        margin-right:0 !important;
    }

    .rc-preview-box h3 {
        color:#075b9f !important;
        margin:0 0 8px 0 !important;
        font-size:14px !important;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("## 🚨 Respon Cepat")
    st.caption("Generator Respon Cepat Cuaca Ekstrem Wilayah Gorontalo")

    root = st.container(key="rc_layout")
    with root:
        left, right = st.columns([1.03, .97], gap="large")

        with left:
            # A
            with st.expander("A · Informasi Kejadian Bencana", expanded=True):
                _label("Jenis Kejadian")
                kejadian = _checkbox_grid(KEJADIAN, "rcx_kej", 3)
                c1,c2 = st.columns(2)
                kejadian_lain = c1.text_input("Jenis kejadian lainnya", placeholder="Jenis kejadian lain, jika ada", key="rcx_kej_lain")
                link_sumber = c2.text_input("Link sumber/media", placeholder="Link sumber/media, boleh lebih dari satu", key="rcx_link")
                _label("Kabupaten/Kota Terdampak")
                kab = _checkbox_grid(KAB, "rcx_kab", 3)
                _label("Sumber Informasi")
                sumber = _checkbox_grid(SUMBER, "rcx_sumber", 3)
                sumber_lain = st.text_input("Sumber lainnya", placeholder="Sumber lainnya, jika ada", key="rcx_sumber_lain")
                st.markdown('</div></div>', unsafe_allow_html=True)

            # B
            with st.expander("B · Kronologis", expanded=True):
                lokasi = st.text_area("Lokasi / Kecamatan / Kelurahan / Desa", placeholder="Pilih wilayah pada setiap baris agar Kecamatan/Kelurahan tersusun sesuai Kabupaten/Kota terdampak.", key="rcx_lokasi")
                c1,c2 = st.columns(2)
                tanggal_kejadian = c1.date_input("Tanggal Kejadian", value=date.today(), key="rcx_tgl")
                jam_mulai = c2.text_input("Jam Mulai / Jam Pasti", placeholder="HH:MM", key="rcx_mulai")
                c1,c2 = st.columns(2)
                jam_selesai = c1.text_input("Jam Selesai / Hingga Pukul", placeholder="--:--", key="rcx_selesai")
                ket_waktu = c2.selectbox("Keterangan Waktu", ["Pilih jika perlu","Waktu kejadian pasti","Rentang waktu kejadian","Masih berlangsung hingga laporan dibuat"], key="rcx_ket")
                dampak_awal_manual = st.text_area("Dampak Awal Sesuai Jenis Kejadian", placeholder="Tambahan kronologis manual, jika diperlukan", key="rcx_dampak_awal")
                kronologi_tambahan = st.text_area("Tambahan kronologis", key="rcx_kronologi")
                st.markdown('</div></div>', unsafe_allow_html=True)

            # C
            with st.expander("C · Kondisi Cuaca", expanded=True):
                c1,c2 = st.columns(2)
                hujan = c1.selectbox("Kondisi Hujan", ["Pilih","Hujan Ringan","Hujan Sedang","Hujan Lebat","Hujan Sangat Lebat","Hujan Lebat Disertai Petir","Hujan Lebat Disertai Angin Kencang","Hujan Lebat Disertai Petir dan Angin Kencang"], key="rcx_hujan")
                curah_hujan = c2.number_input("Akumulasi Curah Hujan (mm)", min_value=0.0, value=0.0, step=.1, key="rcx_curah")
                c1,c2 = st.columns(2)
                arah_angin = c1.selectbox("Arah Angin", ["Pilih"] + ARAH, key="rcx_arah")
                kec_angin = c2.number_input("Kecepatan Angin (knot)", min_value=0.0, value=0.0, step=.1, key="rcx_kec")
                _label("Awan Dominan")
                awan = _checkbox_grid(AWAN, "rcx_awan", 3)
                c1,c2 = st.columns(2)
                petir = c1.selectbox("Aktivitas Petir", ["Pilih","Terpantau","Tidak Terpantau"], key="rcx_petir")
                sumber_cuaca = c2.text_input("Sumber Data Cuaca", placeholder="AWS, radar, satelit, pos hujan, pengamatan visual", key="rcx_sumber_cuaca")
                cuaca_tambahan = st.text_area("Tambahan kondisi cuaca", key="rcx_cuaca_tambahan")
                st.markdown('</div></div>', unsafe_allow_html=True)

            # D
            with st.expander("D · Dampak", expanded=True):
                _label("Dampak Teridentifikasi")
                dampak_detail = _checkbox_grid(DAMPAK, "rcx_dampak", 3)
                c1,c2 = st.columns(2)
                meninggal = c1.number_input("Korban meninggal", min_value=0, value=0, step=1, key="rcx_meninggal")
                luka = c2.number_input("Korban luka", min_value=0, value=0, step=1, key="rcx_luka")
                c1,c2 = st.columns(2)
                hilang = c1.number_input("Korban hilang", min_value=0, value=0, step=1, key="rcx_hilang")
                pengungsi = c2.number_input("Pengungsi", min_value=0, value=0, step=1, key="rcx_pengungsi")
                dampak_tambahan = st.text_area("Tambahan dampak", key="rcx_dampak_tambahan")
                st.markdown('</div></div>', unsafe_allow_html=True)

            # E
            with st.expander("E · Analisis Cuaca Sementara", expanded=True):
                _label("Faktor Global")
                global_ = _checkbox_grid(GLOBAL, "rcx_global", 3)
                _label("Faktor Regional")
                regional = _checkbox_grid(REGIONAL, "rcx_regional", 3)
                _label("Faktor Lokal")
                lokal = _checkbox_grid(LOKAL, "rcx_lokal", 3)
                c1,c2,c3 = st.columns(3)
                use_cloud_temp = c1.checkbox("Suhu puncak awan", key="rcx_use_ct")
                cloud_temp = c1.number_input("°C", value=0.0, step=.1, key="rcx_ct")
                use_dbz = c2.checkbox("Nilai dBz", key="rcx_use_dbz")
                dbz = c2.number_input("dBz", value=0.0, step=.1, key="rcx_dbz")
                use_cloud_top = c3.checkbox("Tinggi puncak awan", key="rcx_use_top")
                cloud_top = c3.number_input("km", value=0.0, step=.1, key="rcx_top")
                analisis_tambahan = st.text_area("Tambahan analisis", key="rcx_analisis")
                rain_measured = st.text_area("Curah Hujan Terukur", key="rcx_rain")
                wind_measured = st.text_area("Kecepatan Angin Terukur", key="rcx_wind")
                st.markdown('</div></div>', unsafe_allow_html=True)

            # F
            with st.expander("F · Peringatan Dini", expanded=True):
                _label("Jenis Peringatan Dini")
                peringatan = _checkbox_grid(PERINGATAN, "rcx_peringatan", 3)
                _label("Diseminasi Peringatan Dini")
                diseminasi = _checkbox_grid(DISEMINASI, "rcx_diseminasi", 3)
                c1,c2 = st.columns(2)
                tanggal_peringatan = c1.date_input("Tanggal Terbit", value=date.today(), key="rcx_tgl_per")
                jam_peringatan = c2.text_input("Jam Terbit", placeholder="HH:MM", key="rcx_jam_per")
                updates = st.text_input("Jam Update", placeholder="Contoh: 14:20; 15:00", key="rcx_updates")
                c1,c2 = st.columns(2)
                jam_hingga = c1.text_input("Berlangsung Hingga Pukul", placeholder="HH:MM", key="rcx_hingga")
                masih_berlangsung = c2.checkbox("Masih berlangsung hingga laporan dibuat", key="rcx_masih")
                peringatan_tambahan = st.text_area("Tambahan keterangan peringatan dini", key="rcx_per_tambahan")
                st.markdown('</div></div>', unsafe_allow_html=True)

            # G/H/I
            with st.expander("G · Penerima Informasi", expanded=True):
                _label("Penerima Informasi")
                penerima = _checkbox_grid(PENERIMA, "rcx_penerima", 3)
                penerima_lain = st.text_input("Penerima lainnya", key="rcx_penerima_lain")

            with st.expander("H · Respon Tindak Lanjut", expanded=True):
                _label("Respon Tindak Lanjut")
                respon = _checkbox_grid(RESPON, "rcx_respon", 3)
                respon_tambahan = st.text_area("Tambahan respon tindak lanjut", key="rcx_respon_tambahan")

            with st.expander("I · Rekomendasi & Penutup", expanded=True):
                tanggal_laporan = st.date_input("Tanggal Pembuatan Laporan", value=date.today(), key="rcx_tgl_lap")
                rekom_tambahan = st.text_area("Tambahan rekomendasi khusus", key="rcx_rekom")

            values = {
                "kejadian":kejadian,"kejadian_lain":kejadian_lain,"kab":kab,"sumber":sumber,
                "sumber_lain":sumber_lain,"link_sumber":link_sumber,
                "lokasi":[x.strip() for x in lokasi.splitlines() if x.strip()],
                "tanggal_kejadian":tanggal_kejadian,"jam_mulai":jam_mulai,"jam_selesai":jam_selesai,
                "ket_waktu":ket_waktu,"dampak_awal_manual":[x.strip() for x in dampak_awal_manual.splitlines() if x.strip()],
                "kronologi_tambahan":kronologi_tambahan,"hujan":hujan if hujan!="Pilih" else "",
                "curah_hujan":curah_hujan,"arah_angin":arah_angin if arah_angin!="Pilih" else "",
                "kec_angin":kec_angin,"awan":awan,"petir":petir if petir!="Pilih" else "",
                "sumber_cuaca":sumber_cuaca,"cuaca_tambahan":cuaca_tambahan,"dampak_detail":dampak_detail,
                "meninggal":meninggal,"luka":luka,"hilang":hilang,"pengungsi":pengungsi,
                "global_":global_,"regional":regional,"lokal":lokal,
                "use_cloud_temp":use_cloud_temp,"cloud_temp":cloud_temp,"use_dbz":use_dbz,"dbz":dbz,
                "use_cloud_top":use_cloud_top,"cloud_top":cloud_top,"analisis_tambahan":analisis_tambahan,
                "rain_measured":[x.strip() for x in rain_measured.split(";") if x.strip()],
                "wind_measured":[x.strip() for x in wind_measured.split(";") if x.strip()],
                "peringatan":peringatan,"diseminasi":diseminasi,"tanggal_peringatan":tanggal_peringatan,
                "jam_peringatan":jam_peringatan,"updates":[x.strip() for x in updates.split(";") if x.strip()],
                "jam_hingga":jam_hingga,"masih_berlangsung":masih_berlangsung,
                "peringatan_tambahan":peringatan_tambahan,"penerima":penerima,"penerima_lain":penerima_lain,
                "respon":respon,"respon_tambahan":respon_tambahan,"tanggal_laporan":tanggal_laporan,
                "rekom_tambahan":rekom_tambahan,"dampak_tambahan":dampak_tambahan,
            }

        with right:
            report = generate_report(values)
            # Header Preview WhatsApp + tombol Copy di pojok kanan
            clipboard_payload = json.dumps(report, ensure_ascii=False)

            components.html(
                f"""
                <div style="width:100%; margin-top:0;">
                    <div style="
                        display:flex;
                        align-items:center;
                        justify-content:space-between;
                        gap:10px;
                        margin-bottom:8px;
                    ">
                        <div style="
                            color:#075b9f;
                            font-size:14px;
                            font-weight:700;
                        ">
                            Preview WhatsApp
                        </div>

                        <button id="copyWhatsappBtn"
                                style="
                                    padding:6px 12px;
                                    border:1px solid #0b72b9;
                                    border-radius:7px;
                                    background:#0b72b9;
                                    color:white;
                                    font-size:12px;
                                    font-weight:700;
                                    cursor:pointer;
                                ">
                            📋 Copy
                        </button>
                    </div>

                    <div style="
                        background:#ffffff;
                        border:1px solid #d8e8f7;
                        border-radius:12px;
                        padding:14px;
                        color:#202020;
                        font-family:Arial,sans-serif;
                        font-size:11px;
                        line-height:1.48;
                        white-space:pre-wrap;
                        overflow-wrap:anywhere;
                        max-height:650px;
                        overflow-y:auto;
                    ">{escape(report)}</div>

                    <div id="copyStatus"
                         style="
                            text-align:right;
                            margin-top:4px;
                            font-size:11px;
                            color:#2e7d32;
                            min-height:15px;
                         ">
                    </div>
                </div>

                <script>
                const reportText = {clipboard_payload};
                const copyBtn = document.getElementById("copyWhatsappBtn");
                const copyStatus = document.getElementById("copyStatus");

                copyBtn.addEventListener("click", async function() {{
                    try {{
                        await navigator.clipboard.writeText(reportText);
                        copyBtn.innerText = "✅ Copied";
                        copyStatus.innerText = "Teks berhasil disalin.";
                        setTimeout(() => {{
                            copyBtn.innerText = "📋 Copy";
                            copyStatus.innerText = "";
                        }}, 1800);
                    }} catch (err) {{
                        try {{
                            const ta = document.createElement("textarea");
                            ta.value = reportText;
                            ta.style.position = "fixed";
                            ta.style.left = "-9999px";
                            document.body.appendChild(ta);
                            ta.focus();
                            ta.select();
                            document.execCommand("copy");
                            ta.remove();

                            copyBtn.innerText = "✅ Copied";
                            copyStatus.innerText = "Teks berhasil disalin.";
                            setTimeout(() => {{
                                copyBtn.innerText = "📋 Copy";
                                copyStatus.innerText = "";
                            }}, 1800);
                        }} catch (fallbackErr) {{
                            copyStatus.style.color = "#c62828";
                            copyStatus.innerText = "Gagal menyalin teks.";
                        }}
                    }}
                }});
                </script>
                """,
                height=710,
            )

            st.download_button(
                "📋 Unduh TXT",
                report,
                file_name=f"respon_cepat_{date.today().isoformat()}.txt",
                mime="text/plain",
                use_container_width=True,
            )

# End of module
