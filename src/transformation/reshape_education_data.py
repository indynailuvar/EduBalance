
from pathlib import Path

import pandas as pd


# ============================================================
# EDUBALANCE - DATA TRANSFORMATION
# Wide Format to Long Format
# ============================================================

# Menentukan direktori utama proyek
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "education_cleaned_wide.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "education_cleaned_long.csv"
)

REPORT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "transformation_report.txt"
)


# ============================================================
# KONFIGURASI JENJANG PENDIDIKAN
# ============================================================

EDUCATION_LEVELS = [
    {
        "code": "sd",
        "name": "Sekolah Dasar",
        "order": 1,
    },
    {
        "code": "smp",
        "name": "Sekolah Menengah Pertama",
        "order": 2,
    },
    {
        "code": "mi",
        "name": "Madrasah Ibtidaiyah",
        "order": 3,
    },
    {
        "code": "mts",
        "name": "Madrasah Tsanawiyah",
        "order": 4,
    },
]


# ============================================================
# KOLOM IDENTITAS YANG DIPERTAHANKAN
# ============================================================

IDENTITY_COLUMNS = [
    "source_row_number",
    "kode_provinsi",
    "nama_provinsi",
    "kode_kota",
    "nama_kota",
    "kode_kecamatan_kemendagri",
    "kode_kecamatan_bps",
    "kecamatan",
    "kecamatan_bersih",
    "periode",
    "tahun",
    "cleaning_notes",
]


# ============================================================
# FUNGSI PEMERIKSAAN NUMERIK
# ============================================================

def convert_numeric(series, column_name):
    """
    Memastikan nilai dapat dibaca sebagai angka.
    Nilai kosong tetap dipertahankan sebagai missing value.
    """

    result = pd.to_numeric(series, errors="coerce")

    invalid = series.notna() & result.isna()

    if invalid.any():
        examples = series[invalid].head(5).tolist()

        raise ValueError(
            f"Kolom {column_name} memiliki nilai nonnumerik: "
            f"{examples}"
        )

    return result


def convert_integer(series, column_name):
    """
    Mengubah jumlah sekolah, murid, dan guru
    menjadi bilangan bulat dengan dukungan nilai kosong.
    """

    result = convert_numeric(series, column_name)

    fractional = result.dropna() % 1 != 0

    if fractional.any():
        raise ValueError(
            f"Kolom {column_name} memiliki nilai desimal "
            "yang tidak diperbolehkan."
        )

    return result.astype("Int64")


# ============================================================
# FUNGSI UTAMA TRANSFORMASI
# ============================================================

def transform_to_long(wide):
    """
    Mengubah satu baris data wide menjadi empat baris
    berdasarkan jenjang pendidikan.
    """

    missing_columns = [
        column
        for column in IDENTITY_COLUMNS
        if column not in wide.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom identitas tidak ditemukan: {missing_columns}"
        )

    if wide["source_row_number"].duplicated().any():
        raise ValueError(
            "source_row_number tidak unik pada dataset wide."
        )

    transformed_parts = []

    for level in EDUCATION_LEVELS:

        code = level["code"]

        # Memeriksa kolom yang diperlukan untuk setiap jenjang
        required_level_columns = [
            f"{code}_sekolah",
            f"{code}_murid",
            f"{code}_guru",
            f"{code}_sekolah_bersih",
            f"{code}_murid_bersih",
            f"{code}_guru_bersih",
            f"{code}_rasio_sumber",
            f"{code}_rasio_hitung",
        ]

        missing = [
            column
            for column in required_level_columns
            if column not in wide.columns
        ]

        if missing:
            raise ValueError(
                f"Kolom jenjang {code.upper()} tidak ditemukan: {missing}"
            )

        # Mempertahankan identitas wilayah dan waktu
        part = wide[IDENTITY_COLUMNS].copy()

        # Menambahkan identitas jenjang pendidikan
        part["jenjang_pendidikan_kode"] = level["code"]
        part["jenjang_pendidikan"] = level["name"]
        part["jenjang_urutan"] = level["order"]

        # Mempertahankan nilai dari kolom sumber
        part["jumlah_sekolah_sumber"] = wide[
            f"{code}_sekolah"
        ].to_numpy()

        part["jumlah_murid_sumber"] = wide[
            f"{code}_murid"
        ].to_numpy()

        part["jumlah_guru_sumber"] = wide[
            f"{code}_guru"
        ].to_numpy()

        # Mengambil jumlah pendidikan yang sudah dibersihkan
        part["jumlah_sekolah"] = convert_integer(
            wide[f"{code}_sekolah_bersih"],
            f"{code}_sekolah_bersih",
        ).to_numpy()

        part["jumlah_murid"] = convert_integer(
            wide[f"{code}_murid_bersih"],
            f"{code}_murid_bersih",
        ).to_numpy()

        part["jumlah_guru"] = convert_integer(
            wide[f"{code}_guru_bersih"],
            f"{code}_guru_bersih",
        ).to_numpy()

        # Mempertahankan rasio sumber dan rasio hasil perhitungan
        part["rasio_murid_guru_sumber"] = convert_numeric(
            wide[f"{code}_rasio_sumber"],
            f"{code}_rasio_sumber",
        ).to_numpy()

        part["rasio_murid_guru_hitung"] = convert_numeric(
            wide[f"{code}_rasio_hitung"],
            f"{code}_rasio_hitung",
        ).to_numpy()

        transformed_parts.append(part)

    # Menggabungkan hasil empat jenjang pendidikan
    long = pd.concat(
        transformed_parts,
        ignore_index=True,
    )

    # Mengurutkan data berdasarkan baris sumber dan jenjang
    long = long.sort_values(
        by=["source_row_number", "jenjang_urutan"]
    ).reset_index(drop=True)

    return long


# ============================================================
# EKSEKUSI PROGRAM
# ============================================================

def main():

    print("=" * 65)
    print("EDUBALANCE - WIDE TO LONG DATA TRANSFORMATION")
    print("=" * 65)

    # Memastikan file input tersedia
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset hasil cleaning tidak ditemukan: {INPUT_FILE}"
        )

    # Membaca dataset hasil cleaning
    wide = pd.read_csv(
        INPUT_FILE,
        sep=";",
        encoding="utf-8",
    )

    print(f"\nJumlah baris data wide : {len(wide)}")
    print(f"Jumlah kolom data wide : {len(wide.columns)}")

    # Menjalankan transformasi
    long = transform_to_long(wide)

    # Memeriksa jumlah baris hasil transformasi
    expected_rows = len(wide) * len(EDUCATION_LEVELS)

    if len(long) != expected_rows:
        raise ValueError(
            f"Jumlah baris hasil tidak sesuai. "
            f"Target: {expected_rows}, hasil: {len(long)}"
        )

    # Memastikan setiap baris sumber memiliki empat jenjang
    level_counts = long.groupby(
        "source_row_number"
    )["jenjang_pendidikan_kode"].nunique()

    if not (level_counts == 4).all():
        raise ValueError(
            "Tidak semua baris sumber memiliki empat jenjang pendidikan."
        )

    # Memastikan kombinasi wilayah, waktu, dan jenjang unik
    unique_key = [
        "kode_kecamatan_bps",
        "periode",
        "tahun",
        "jenjang_pendidikan_kode",
    ]

    duplicate_count = long.duplicated(
        subset=unique_key
    ).sum()

    if duplicate_count > 0:
        raise ValueError(
            f"Ditemukan {duplicate_count} kombinasi data duplikat."
        )

    # Memeriksa nilai jumlah pendidikan negatif
    count_columns = [
        "jumlah_sekolah",
        "jumlah_murid",
        "jumlah_guru",
    ]

    negative_count = sum(
        (long[column].dropna() < 0).sum()
        for column in count_columns
    )

    if negative_count > 0:
        raise ValueError(
            f"Ditemukan {negative_count} nilai jumlah pendidikan negatif."
        )

    # Menyimpan hasil transformasi
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    long.to_csv(
        OUTPUT_FILE,
        index=False,
        sep=";",
        encoding="utf-8",
    )

    # Membuat laporan transformasi
    level_summary = (
        long["jenjang_pendidikan"]
        .value_counts()
        .reindex(
            [level["name"] for level in EDUCATION_LEVELS]
        )
    )

    report_lines = [
        "EDUBALANCE - DATA TRANSFORMATION REPORT",
        "=" * 55,
        "",
        f"Jumlah baris input       : {len(wide)}",
        f"Jumlah kolom input       : {len(wide.columns)}",
        f"Jumlah jenjang           : {len(EDUCATION_LEVELS)}",
        f"Jumlah baris output      : {len(long)}",
        f"Target jumlah baris      : {expected_rows}",
        f"Kombinasi duplikat       : {duplicate_count}",
        f"Jumlah nilai negatif     : {negative_count}",
        "",
        "JUMLAH DATA PER JENJANG:",
    ]

    for name, count in level_summary.items():
        report_lines.append(f"- {name}: {count}")

    report_lines.extend([
        "",
        "FILE OUTPUT:",
        str(OUTPUT_FILE),
        "",
        "STATUS: TRANSFORMASI BERHASIL",
    ])

    REPORT_FILE.write_text(
        "\n".join(report_lines),
        encoding="utf-8",
    )

    # Menampilkan hasil ke terminal
    print("\n" + "=" * 65)
    print("TRANSFORMATION RESULT")
    print("=" * 65)

    print(f"Jumlah baris input       : {len(wide)}")
    print(f"Jumlah kolom input       : {len(wide.columns)}")
    print(f"Jumlah jenjang           : {len(EDUCATION_LEVELS)}")
    print(f"Jumlah baris output      : {len(long)}")
    print(f"Target jumlah baris      : {expected_rows}")
    print(f"Kombinasi duplikat       : {duplicate_count}")
    print(f"Jumlah nilai negatif     : {negative_count}")

    print("\nJUMLAH DATA PER JENJANG:")

    for name, count in level_summary.items():
        print(f"- {name}: {count}")

    print("\nFILE OUTPUT:")
    print(OUTPUT_FILE)

    print("\nLAPORAN:")
    print(REPORT_FILE)

    print("\n" + "=" * 65)
    print("WIDE TO LONG TRANSFORMATION BERHASIL")
    print("=" * 65)


if __name__ == "__main__":
    main()
