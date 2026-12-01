# pages/meteorologi_publik/hotspot.py
# ============================================================
# HOTSPOT GORONTALO
# SUMBER: TXT BMKG SAJA
#
# PILIHAN:
#   🛰️ POLAR     -> Hotspot_Indonesia.txt
#   ☁️ HIMAWARI  -> H08_GH_Indonesia.txt
#
# TIDAK ADA:
#   - data dummy
#   - data sample
#   - ArcGIS
#   - Himawari 24 jam
#
# Parser TXT dibuat manual dengan csv.reader agar separator TAB,
# whitespace, dan karakter tersembunyi pada file BMKG tidak membuat
# data Gorontalo hilang.
# ============================================================

from __future__ import annotations

from datetime import date, datetime
from io import StringIO
import csv
import re
from typing import Optional

import folium
from folium.plugins import Fullscreen
import pandas as pd
import requests
import streamlit as st


# ============================================================
# URL BMKG
# ============================================================

URL_POLAR_TXT = (
    "https://inderaja.bmkg.go.id/IMAGE/HOTSPOT/Hotspot_Indonesia.txt"
)

URL_HIMAWARI_TXT = (
    "https://inderaja.bmkg.go.id/IMAGE/GEOHOTSPOT/"
    "H08_GH_Indonesia.txt"
)

URL_POLAR_PAGE = (
    "https://www.bmkg.go.id/cuaca/satelit/polar-hotspot"
)

URL_HIMAWARI_IMAGE = (
    "https://inderaja.bmkg.go.id/IMAGE/GEOHOTSPOT/"
    "H08_GH_Gorontalo.png"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0 Safari/537.36"
    )
}

# ============================================================
# TAMPILAN PETA PROVINSI GORONTALO
# ============================================================
# Bounding box dibuat tetap agar zoom peta tidak berubah-ubah
# mengikuti sebaran hotspot. Hasilnya lebih mirip peta pada
# dashboard contoh: seluruh Provinsi Gorontalo tetap terlihat.
MAP_CENTER = [-0.45, 122.35]
MAP_ZOOM = 8

# [south, west] -> [north, east]
GORONTALO_BOUNDS = [
    [-1.20, 120.95],
    [1.20, 123.65],
]


# ============================================================
# CSS
# ============================================================

def _css():
    st.markdown(
        """
        <style>
        .hs-title {
            color:#172b43;
            font-size:30px;
            font-weight:900;
            letter-spacing:-.6px;
        }

        .hs-sub {
            color:#3184d2;
            font-size:13px;
            font-weight:700;
            margin-top:2px;
        }

        .hs-live {
            display:inline-block;
            padding:7px 12px;
            border-radius:999px;
            background:#eaf8ef;
            border:1px solid #bfe8cb;
            color:#16844b;
            font-size:10px;
            font-weight:900;
        }

        .hs-kpi {
            background:#fff;
            border:1px solid #dce8f4;
            border-radius:16px;
            padding:14px 15px;
            box-shadow:0 5px 18px rgba(35,70,105,.06);
        }

        .hs-kpi-label {
            color:#7f90a4;
            font-size:10px;
            font-weight:850;
        }

        .hs-kpi-value {
            color:#172b43;
            font-size:25px;
            line-height:1.15;
            font-weight:950;
            margin-top:4px;
        }

        .hs-panel {
            background:#fff;
            border:1px solid #dce8f4;
            border-radius:16px;
            box-shadow:0 6px 22px rgba(37,75,110,.07);
            overflow:hidden;
        }

        .hs-head {
            padding:14px 16px;
            background:linear-gradient(135deg,#f8fbff,#edf7ff);
            border-bottom:1px solid #e1edf7;
        }

        .hs-panel-title {
            color:#172b43;
            font-size:16px;
            font-weight:900;
        }

        .hs-panel-sub {
            color:#8091a3;
            font-size:10px;
            margin-top:3px;
        }

        .hs-detail-label {
            color:#8291a2;
            font-size:9px;
            font-weight:900;
            margin-top:12px;
            letter-spacing:.2px;
        }

        .hs-detail-value {
            color:#172b43;
            font-size:13px;
            font-weight:850;
            line-height:1.35;
        }

        .hs-note {
            padding:10px 13px;
            background:#fff;
            border-left:4px solid #e34a4a;
            border-top:1px solid #e3eaf1;
            border-right:1px solid #e3eaf1;
            border-bottom:1px solid #e3eaf1;
            border-radius:7px;
            color:#657588;
            font-size:10px;
            line-height:1.5;
        }

        div[data-testid="stTextInput"] input,
        div[data-testid="stSelectbox"]
        div[data-baseweb="select"] > div,
        div[data-testid="stMultiSelect"]
        div[data-baseweb="select"] > div {
            background:#fff !important;
            border:1px solid #c8ddef !important;
            border-radius:9px !important;
            color:#172b43 !important;
        }

        div[data-testid="stButton"] button,
        div[data-testid="stDownloadButton"] button {
            background:#fff !important;
            color:#173653 !important;
            border:1px solid #c8ddef !important;
            border-radius:9px !important;
            font-weight:750 !important;
        }

        div[data-testid="stButton"] button:hover {
            border-color:#4c94df !important;
            color:#1767b2 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# FETCH
# ============================================================

def _fetch_text(url: str) -> str:
    r = requests.get(
        url,
        headers=HEADERS,
        timeout=20,
    )
    r.raise_for_status()

    # Jangan mengganti encoding secara agresif.
    # BMKG TXT berisi karakter ASCII/UTF-8 yang aman.
    try:
        return r.content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return r.content.decode("latin-1")


# ============================================================
# PARSER ROBUST TXT BMKG
# ============================================================

def _parse_bmkg_txt(text: str) -> pd.DataFrame:
    """
    Parser robust:
    1. membaca HEADER dari baris pertama;
    2. delimiter utama TAB;
    3. fallback whitespace;
    4. menghapus BOM/karakter tersembunyi.
    """
    text = (
        text
        .replace("\x00", "")
        .replace("\ufeff", "")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .strip()
    )

    if not text:
        return pd.DataFrame()

    lines = [
        line
        for line in text.split("\n")
        if line.strip()
    ]

    header_line = lines[0]

    # Normalisasi header.
    if "\t" in header_line:
        header = [
            re.sub(r"\s+", " ", x.strip()).upper()
            for x in next(
                csv.reader(
                    [header_line],
                    delimiter="\t",
                )
            )
        ]

        rows = []

        for line in lines[1:]:
            values = next(
                csv.reader(
                    [line],
                    delimiter="\t",
                )
            )

            values = [
                str(v).strip()
                for v in values
            ]

            if len(values) >= len(header):
                rows.append(
                    values[:len(header)]
                )

        df = pd.DataFrame(
            rows,
            columns=header,
        )

    else:
        # fallback jika server mengirim whitespace
        header = [
            re.sub(r"\s+", " ", x.strip()).upper()
            for x in re.split(r"\s+", header_line)
        ]

        rows = []

        for line in lines[1:]:
            values = re.split(
                r"\s+",
                line.strip(),
            )

            if len(values) >= len(header):
                rows.append(
                    values[:len(header)]
                )

        df = pd.DataFrame(
            rows,
            columns=header,
        )

    return df


# ============================================================
# POLAR
# ============================================================

@st.cache_data(ttl=300, show_spinner=False)
def get_polar() -> tuple[pd.DataFrame, Optional[str]]:
    try:
        text = _fetch_text(URL_POLAR_TXT)
        df = _parse_bmkg_txt(text)

        if df.empty:
            return (
                pd.DataFrame(),
                "TXT Polar BMKG kosong atau gagal diparse.",
            )

        # Pastikan kolom wajib.
        required = [
            "BUJUR",
            "LINTANG",
            "KEPERCAYAAN",
            "PROVINSI",
            "KABUPATEN",
            "KECAMATAN",
            "SATELIT",
            "TANGGAL(WIB)",
            "WAKTU(WIB)",
        ]

        missing = [
            c
            for c in required
            if c not in df.columns
        ]

        if missing:
            return (
                pd.DataFrame(),
                "Kolom TXT Polar tidak sesuai. "
                f"Kolom hilang: {', '.join(missing)}",
            )

        # ====================================================
        # FILTER PROVINSI GORONTALO
        # ====================================================
        province = (
            df["PROVINSI"]
            .astype(str)
            .str.replace("\xa0", " ", regex=False)
            .str.strip()
            .str.upper()
        )

        # Exact utama.
        gor = df[
            province.eq("GORONTALO")
        ].copy()

        # Safety fallback hanya untuk variasi penulisan,
        # bukan data dummy.
        if gor.empty:
            gor = df[
                province.str.contains(
                    "GORONTALO",
                    na=False,
                )
            ].copy()

        if gor.empty:
            return (
                pd.DataFrame(),
                (
                    f"TXT berhasil dibaca ({len(df):,} baris), "
                    "tetapi tidak ada baris PROVINSI=GORONTALO."
                ),
            )

        gor["longitude"] = pd.to_numeric(
            gor["BUJUR"].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )

        gor["latitude"] = pd.to_numeric(
            gor["LINTANG"].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )

        gor["confidence"] = pd.to_numeric(
            gor["KEPERCAYAAN"],
            errors="coerce",
        )

        gor["detected"] = pd.to_datetime(
            gor["TANGGAL(WIB)"].astype(str)
            + " "
            + gor["WAKTU(WIB)"].astype(str),
            errors="coerce",
        )

        gor["source_mode"] = "POLAR"

        return _finalize(gor), None

    except Exception as exc:
        return (
            pd.DataFrame(),
            f"Gagal membaca TXT Polar BMKG: {exc}",
        )


# ============================================================
# HIMAWARI
# ============================================================

@st.cache_data(ttl=120, show_spinner=False)
def get_himawari() -> tuple[pd.DataFrame, Optional[str]]:
    try:
        text = _fetch_text(URL_HIMAWARI_TXT)
        df = _parse_bmkg_txt(text)

        if df.empty:
            return (
                pd.DataFrame(),
                "TXT Himawari BMKG kosong atau gagal diparse.",
            )

        required = [
            "LONGITUDE",
            "LATITUDE",
            "DATE",
            "TIME",
            "SATELLITE",
            "PROVINSI",
            "KABUPATEN",
            "KECAMATAN",
        ]

        missing = [
            c
            for c in required
            if c not in df.columns
        ]

        if missing:
            return (
                pd.DataFrame(),
                "Kolom TXT Himawari tidak sesuai. "
                f"Kolom hilang: {', '.join(missing)}",
            )

        province = (
            df["PROVINSI"]
            .astype(str)
            .str.replace("\xa0", " ", regex=False)
            .str.strip()
            .str.upper()
        )

        gor = df[
            province.eq("GORONTALO")
        ].copy()

        if gor.empty:
            gor = df[
                province.str.contains(
                    "GORONTALO",
                    na=False,
                )
            ].copy()

        if gor.empty:
            return (
                pd.DataFrame(),
                (
                    f"TXT berhasil dibaca ({len(df):,} baris), "
                    "tetapi tidak ada baris "
                    "PROVINSI=GORONTALO."
                ),
            )

        gor["longitude"] = pd.to_numeric(
            gor["LONGITUDE"].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )

        gor["latitude"] = pd.to_numeric(
            gor["LATITUDE"].astype(str).str.replace(",", ".", regex=False),
            errors="coerce",
        )

        gor["confidence"] = pd.NA
        gor["detected"] = pd.to_datetime(
            gor["DATE"].astype(str)
            + " "
            + gor["TIME"].astype(str),
            errors="coerce",
        )

        gor["source_mode"] = "HIMAWARI"

        return _finalize(gor), None

    except Exception as exc:
        return (
            pd.DataFrame(),
            f"Gagal membaca TXT Himawari BMKG: {exc}",
        )


# ============================================================
# FINALIZE
# ============================================================

def _finalize(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    out = df.copy()

    for col in [
        "KABUPATEN",
        "KECAMATAN",
        "SATELIT",
        "SATELLITE",
        "REGION",
        "PROVINSI",
        "RADIUS KEMUNGKINAN",
        "TIPE",
    ]:
        if col not in out.columns:
            out[col] = "-"

        out[col] = (
            out[col]
            .fillna("-")
            .astype(str)
            .str.strip()
        )

    # Himawari menggunakan SATELLITE.
    if (
        out["SATELIT"].eq("-").all()
        and "SATELLITE" in out.columns
    ):
        out["SATELIT"] = out["SATELLITE"]

    out["longitude"] = pd.to_numeric(
        out["longitude"],
        errors="coerce",
    )

    out["latitude"] = pd.to_numeric(
        out["latitude"],
        errors="coerce",
    )

    out = out.dropna(
        subset=[
            "longitude",
            "latitude",
        ]
    ).copy()

    return out.reset_index(drop=True)


# ============================================================
# KATEGORI VISUAL POLAR
# ============================================================

def _visual(confidence) -> str:
    try:
        if pd.isna(confidence):
            return "HOTSPOT"

        value = float(confidence)

        if value >= 9:
            return "CONFIDENCE 9"

        if value >= 8:
            return "CONFIDENCE 8"

        return f"CONFIDENCE {int(value)}"

    except Exception:
        return "HOTSPOT"


def _color(row):
    conf = row.get("confidence")

    try:
        if pd.isna(conf):
            return "#ff922b"

        value = float(conf)

        if value >= 9:
            return "#e63946"

        if value >= 8:
            return "#ff922b"

        return "#f4c542"

    except Exception:
        return "#ff922b"


# ============================================================
# PETA
# ============================================================

def _make_map(
    df: pd.DataFrame,
    selected: int,
):
    m = folium.Map(
        location=MAP_CENTER,
        zoom_start=MAP_ZOOM,
        tiles=None,
        control_scale=False,
        prefer_canvas=True,
        # Tampilan awal dipusatkan pada wilayah Provinsi Gorontalo.
        max_bounds=False,
    )

    # DEFAULT = SATELLITE
    folium.TileLayer(
        tiles=(
            "https://server.arcgisonline.com/ArcGIS/rest/"
            "services/World_Imagery/MapServer/tile/"
            "{z}/{y}/{x}"
        ),
        attr=(
            "Tiles © Esri — Source: Esri, Maxar, "
            "Earthstar Geographics, and the GIS User Community"
        ),
        name="🛰️ Citra Satelit",
        overlay=False,
        control=True,
    ).add_to(m)

    folium.TileLayer(
        tiles=(
            "https://{s}.tile.openstreetmap.org/"
            "{z}/{x}/{y}.png"
        ),
        attr="© OpenStreetMap contributors",
        name="🗺️ Jalan / OSM",
        overlay=False,
        control=True,
    ).add_to(m)

    Fullscreen(
        position="topright",
        title="Fullscreen",
        title_cancel="Tutup fullscreen",
    ).add_to(m)

    if not df.empty:
        points = []

        for idx, row in df.reset_index(drop=True).iterrows():
            lat = float(row["latitude"])
            lon = float(row["longitude"])

            points.append([lat, lon])

            color = _color(row)
            visual = _visual(
                row.get("confidence")
            )

            conf = row.get("confidence")

            if conf is None or pd.isna(conf):
                conf_text = "Tidak tersedia"
            else:
                conf_text = str(
                    int(float(conf))
                )

            popup = f"""
            <div style="
                font-family:Arial;
                width:250px;
                color:#172b43;
            ">
                <div style="
                    font-size:15px;
                    font-weight:800;
                    margin-bottom:8px;
                ">
                    🔥 {row.get('KABUPATEN','-')}
                </div>

                <div style="font-size:11px">
                    <b>Kecamatan:</b>
                    {row.get('KECAMATAN','-')}
                </div>

                <div style="font-size:11px">
                    <b>Koordinat:</b>
                    {lat:.5f}, {lon:.5f}
                </div>

                <div style="font-size:11px">
                    <b>Confidence:</b>
                    {conf_text}
                </div>

                <div style="font-size:11px">
                    <b>Satelit:</b>
                    {row.get('SATELIT','-')}
                </div>

                <div style="font-size:11px">
                    <b>Waktu:</b>
                    {row.get('TANGGAL(WIB)','-')}
                    {row.get('WAKTU(WIB)','')}
                </div>
            </div>
            """

            if idx == selected:
                folium.Circle(
                    [lat, lon],
                    radius=1200,
                    color="#1976d2",
                    weight=4,
                    fill=False,
                ).add_to(m)

            folium.CircleMarker(
                [lat, lon],
                radius=10 if idx == selected else 7,
                color="white",
                weight=2,
                fill=True,
                fill_color=color,
                fill_opacity=.96,
                tooltip=(
                    f"{row.get('KABUPATEN','-')} · "
                    f"{row.get('KECAMATAN','-')} · "
                    f"{visual}"
                ),
                popup=folium.Popup(
                    popup,
                    max_width=320,
                ),
            ).add_to(m)

        # JANGAN fit_bounds ke titik hotspot.
        # Peta harus tetap menampilkan wilayah Provinsi Gorontalo
        # dengan ukuran/zoom yang konsisten seperti dashboard contoh.

    # Fokus tetap pada seluruh Provinsi Gorontalo.
    # Padding kecil membuat garis tepi wilayah tidak terlalu mepet.
    m.fit_bounds(
        GORONTALO_BOUNDS,
        padding=(8, 8),
    )

    # Scale bar seperti pada contoh: tampilkan metric + imperial.
    # Dengan lebar maksimum 150 px, pada zoom Provinsi Gorontalo
    # label akan berada di sekitar 50 km / 30 mi.
    scale_script = folium.Element(
        f"""
        <script>
        L.control.scale({{
            maxWidth: 150,
            metric: true,
            imperial: true,
            updateWhenIdle: false
        }}).addTo({m.get_name()});
        </script>
        """
    )
    m.get_root().html.add_child(scale_script)

    folium.LayerControl(
        collapsed=False,
        position="topright",
    ).add_to(m)

    return m.get_root().render()


# ============================================================
# DETAIL
# ============================================================

def _detail(row: pd.Series):
    conf = row.get("confidence")

    if conf is None or pd.isna(conf):
        confidence_text = (
            "Tidak tersedia pada produk Himawari"
        )
    else:
        confidence_text = str(
            int(float(conf))
        )

    mode = row.get(
        "source_mode",
        "-",
    )

    source = (
        row.get("SATELIT", "-")
        if mode == "POLAR"
        else row.get("SATELLITE", "-")
    )

    detected = row.get("detected")

    if detected is None or pd.isna(detected):
        waktu = "-"
    else:
        dt = pd.to_datetime(
            detected
        )

        waktu = dt.strftime(
            "%d %B %Y %H:%M"
        )

        if mode == "POLAR":
            waktu += " WIB"

    st.markdown(
        """
        <div class="hs-panel">
            <div class="hs-head">
                <div class="hs-panel-title">
                    📍 Informasi Detail
                </div>
                <div class="hs-panel-sub">
                    Data hotspot yang sedang dipilih
                </div>
            </div>
            <div style="padding:14px">
        """,
        unsafe_allow_html=True,
    )

    items = [
        (
            "LOKASI",
            f"{row.get('KECAMATAN','-')}, "
            f"{row.get('KABUPATEN','-')}<br>"
            "Gorontalo",
        ),
        (
            "KOORDINAT",
            f"{float(row['latitude']):.5f}, "
            f"{float(row['longitude']):.5f}",
        ),
        (
            "KEPERCAYAAN BMKG",
            confidence_text,
        ),
        (
            "SUMBER / SATELIT",
            source,
        ),
        (
            "WAKTU TERDETEKSI",
            waktu,
        ),
        (
            "RADIUS KEMUNGKINAN",
            row.get(
                "RADIUS KEMUNGKINAN",
                "-"
            ),
        ),
        (
            "TIPE",
            row.get(
                "TIPE",
                "GeoHotspot",
            ),
        ),
    ]

    for label, value in items:
        st.markdown(
            f"""
            <div class="hs-detail-label">
                {label}
            </div>
            <div class="hs-detail-value">
                {value}
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        "</div></div>",
        unsafe_allow_html=True,
    )


# ============================================================
# FILTER
# ============================================================

def _filter(
    df: pd.DataFrame,
    prefix: str,
):
    if df.empty:
        return df

    search = st.text_input(
        "🔎 Cari Kabupaten / Kecamatan",
        placeholder="Contoh: Limboto, Tibawa, Kabila...",
        key=f"{prefix}_search",
    )

    c1, c2 = st.columns(2)

    with c1:
        kabupaten = sorted(
            df["KABUPATEN"]
            .astype(str)
            .unique()
            .tolist()
        )

        selected_kab = st.multiselect(
            "Kabupaten",
            kabupaten,
            default=kabupaten,
            key=f"{prefix}_kab",
        )

    with c2:
        sat_col = (
            "SATELIT"
            if "SATELIT" in df.columns
            else "SATELLITE"
        )

        satellites = sorted(
            df[sat_col]
            .astype(str)
            .unique()
            .tolist()
        )

        selected_sat = st.multiselect(
            "Satelit",
            satellites,
            default=satellites,
            key=f"{prefix}_sat",
        )

    result = df.copy()

    if search.strip():
        q = search.strip().lower()

        result = result[
            result["KABUPATEN"]
            .astype(str)
            .str.lower()
            .str.contains(q, na=False)
            |
            result["KECAMATAN"]
            .astype(str)
            .str.lower()
            .str.contains(q, na=False)
        ]

    result = result[
        result["KABUPATEN"].isin(
            selected_kab
        )
    ]

    result = result[
        result[sat_col].isin(
            selected_sat
        )
    ]

    if "detected" in result.columns:
        result = result.sort_values(
            "detected",
            ascending=False,
            na_position="last",
        )

    return result.reset_index(drop=True)


# ============================================================
# MAIN
# ============================================================

def render_hotspot():
    _css()

    # Header
    h1, h2 = st.columns([3.3, 1])

    with h1:
        st.markdown(
            '<div class="hs-title">🔥 Hotspot</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="hs-sub">
                Monitoring Sebaran Titik Panas ·
                Stasiun Meteorologi Kelas I Djalaluddin Gorontalo
            </div>
            """,
            unsafe_allow_html=True,
        )

    with h2:
        st.markdown(
            '<div style="text-align:right">'
            '<span class="hs-live">'
            '● DATA TXT BMKG'
            '</span></div>',
            unsafe_allow_html=True,
        )

    # --------------------------------------------------------
    # PILIH SUMBER
    # --------------------------------------------------------
    source = st.radio(
        "Pilih sumber hotspot",
        [
            "🛰️ POLAR — TXT BMKG",
            "☁️ HIMAWARI — TXT BMKG",
        ],
        horizontal=True,
        key="hs_source",
    )

    mode = (
        "POLAR"
        if source.startswith("🛰️")
        else "HIMAWARI"
    )

    # Reset selected ketika berganti source.
    if st.session_state.get(
        "hs_source_last"
    ) != mode:
        st.session_state["hs_source_last"] = mode
        st.session_state["hs_selected"] = 0

    # --------------------------------------------------------
    # REFRESH
    # --------------------------------------------------------
    _, refresh_col = st.columns([4, 1])

    with refresh_col:
        if st.button(
            "🔄 Refresh",
            use_container_width=True,
        ):
            get_polar.clear()
            get_himawari.clear()
            st.session_state["hs_selected"] = 0
            st.rerun()

    # --------------------------------------------------------
    # AMBIL SUMBER YANG DIPILIH SAJA
    # --------------------------------------------------------
    if mode == "POLAR":
        with st.spinner(
            "Membaca Hotspot_Indonesia.txt BMKG..."
        ):
            data, error = get_polar()

    else:
        with st.spinner(
            "Membaca H08_GH_Indonesia.txt BMKG..."
        ):
            data, error = get_himawari()

    # --------------------------------------------------------
    # DIAGNOSTIC
    # --------------------------------------------------------
    if error:
        st.warning(error)

    if data.empty:
        st.error(
            "Data hotspot Gorontalo tidak berhasil "
            "ditampilkan dari TXT BMKG."
        )
        st.info(
            "Tidak digunakan data dummy. "
            "Periksa koneksi ke server BMKG atau tekan Refresh."
        )
        return

    # --------------------------------------------------------
    # FILTER
    # --------------------------------------------------------
    with st.expander(
        "🔎 Filter & Pencarian",
        expanded=False,
    ):
        filtered = _filter(
            data,
            mode.lower(),
        )

    if filtered.empty:
        st.info(
            "Filter tidak menghasilkan data hotspot."
        )
        return

    # --------------------------------------------------------
    # KPI
    # --------------------------------------------------------
    total = len(filtered)

    if mode == "POLAR":
        confidence = pd.to_numeric(
            filtered["confidence"],
            errors="coerce",
        )

        conf9 = int(
            (confidence >= 9).sum()
        )

        conf8 = int(
            (confidence == 8).sum()
        )

        sat_count = (
            filtered["SATELIT"]
            .astype(str)
            .nunique()
        )

        kpi = [
            ("TOTAL HOTSPOT", total),
            ("CONFIDENCE 9", conf9),
            ("CONFIDENCE 8", conf8),
            ("SATELIT", sat_count),
        ]

    else:
        sat_count = (
            filtered["SATELLITE"]
            .astype(str)
            .nunique()
        )

        latest = (
            filtered["detected"]
            .max()
        )

        latest_text = (
            pd.to_datetime(
                latest
            ).strftime("%H:%M")
            if not pd.isna(latest)
            else "-"
        )

        kpi = [
            ("TOTAL HOTSPOT", total),
            ("UPDATE TERBARU", latest_text),
            ("SATELIT", sat_count),
            ("SUMBER", "TXT BMKG"),
        ]

    cols = st.columns(4)

    for col, (label, value) in zip(
        cols,
        kpi,
    ):
        with col:
            st.markdown(
                f"""
                <div class="hs-kpi">
                    <div class="hs-kpi-label">
                        {label}
                    </div>
                    <div class="hs-kpi-value">
                        {value}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        "<div style='height:10px'></div>",
        unsafe_allow_html=True,
    )

    # --------------------------------------------------------
    # SELECTED
    # --------------------------------------------------------
    selected = int(
        st.session_state.get(
            "hs_selected",
            0,
        )
    )

    if selected >= len(filtered):
        selected = 0
        st.session_state["hs_selected"] = 0

    # --------------------------------------------------------
    # 3 COLUMNS
    # --------------------------------------------------------
    left, center, right = st.columns(
        [0.95, 1.7, 0.95],
        gap="small",
    )

    # LEFT: LIST
    with left:
        st.markdown(
            f"""
            <div class="hs-panel">
                <div class="hs-head">
                    <div class="hs-panel-title">
                        🔥 Daftar Hotspot
                    </div>
                    <div class="hs-panel-sub">
                        {len(filtered)} titik ·
                        {mode} TXT BMKG
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for idx, row in filtered.iterrows():
            conf = row.get("confidence")

            if conf is not None and not pd.isna(conf):
                badge = (
                    f"CONF {int(float(conf))}"
                )
            else:
                badge = "HIMAWARI"

            card = st.container(
                border=True
            )

            with card:
                st.markdown(
                    f"**{row.get('KABUPATEN','-')}**"
                )

                st.caption(
                    f"Gorontalo · "
                    f"{row.get('KECAMATAN','-')}"
                )

                st.caption(
                    f"◷ {_age_text(row.get('detected'))}"
                    f" · {row.get('SATELIT','-')}"
                )

                if st.button(
                    (
                        "✓ Sedang dipilih"
                        if idx == selected
                        else "Lihat detail"
                    ),
                    key=f"hs_btn_{mode}_{idx}",
                    use_container_width=True,
                ):
                    st.session_state[
                        "hs_selected"
                    ] = int(idx)
                    st.rerun()

    # CENTER: MAP
    with center:
        st.markdown(
            """
            <div class="hs-panel">
                <div class="hs-head">
                    <div class="hs-panel-title">
                        🗺️ Sebaran Hotspot Gorontalo
                    </div>
                    <div class="hs-panel-sub">
                        🛰️ Basemap satelit ·
                        titik = data TXT BMKG
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.components.v1.html(
            _make_map(
                filtered,
                selected,
            ),
            height=610,
            scrolling=False,
        )

    # RIGHT: DETAIL
    with right:
        _detail(
            filtered.iloc[selected]
        )

    # --------------------------------------------------------
    # CITRA
    # --------------------------------------------------------
    with st.expander(
        "🛰️ Produk Citra Sumber",
        expanded=False,
    ):
        if mode == "POLAR":
            st.link_button(
                "🌐 Buka Polar Hotspot BMKG",
                URL_POLAR_PAGE,
                use_container_width=True,
            )
        else:
            st.image(
                URL_HIMAWARI_IMAGE,
                caption=(
                    "Himawari GeoHotspot Gorontalo"
                ),
                use_container_width=True,
            )

    # --------------------------------------------------------
    # EXPORT
    # --------------------------------------------------------
    export = filtered.copy()

    if "detected" in export.columns:
        export["detected"] = pd.to_datetime(
            export["detected"],
            errors="coerce",
        ).astype(str)

    csv_data = export.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "⬇️ Export Data Hotspot Gorontalo (CSV)",
        data=csv_data,
        file_name=(
            f"hotspot_gorontalo_"
            f"{mode.lower()}_"
            f"{date.today().isoformat()}.csv"
        ),
        mime="text/csv",
        use_container_width=True,
    )

    # --------------------------------------------------------
    # NOTE
    # --------------------------------------------------------
    st.markdown(
        """
        <div class="hs-note">
            <b>Sumber:</b> TXT produk BMKG Inderaja.
            Mode Polar membaca
            <code>Hotspot_Indonesia.txt</code>.
            Mode Himawari membaca
            <code>H08_GH_Indonesia.txt</code>.
            Tidak digunakan data dummy, ArcGIS, atau produk
            Himawari 24 jam. Confidence Polar ditampilkan sebagai
            nilai asli dari TXT BMKG.
        </div>
        """,
        unsafe_allow_html=True,
    )


def _age_text(value) -> str:
    if value is None or pd.isna(value):
        return "-"

    try:
        delta = (
            datetime.now()
            - pd.to_datetime(value).to_pydatetime()
        )

        minutes = max(
            0,
            int(
                delta.total_seconds()
                / 60
            ),
        )

        if minutes < 60:
            return f"{minutes} menit lalu"

        hours = minutes // 60

        if hours < 24:
            return f"{hours} jam lalu"

        return f"{hours // 24} hari lalu"

    except Exception:
        return "-"


if __name__ == "__main__":
    render_hotspot()
