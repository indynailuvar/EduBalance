from pathlib import Path

import pandas as pd

# Lokasi utama proyek
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Lokasi dataset asli
DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "new-sekolah-murid-guru-dan-rasio-murid-guru-menurut-jenjang-pendidikan-per-kecamatan.csv"
)

# Lokasi laporan profiling
REPORT_FILE = PROJECT_ROOT / "reports" / "data_profile.txt"

MONTHS = [
    "Januari", "Februari", "Maret", "April",
    "Mei", "Juni", "Juli", "Agustus",
    "September", "Oktober", "November", "Desember"
]

LEVELS = ["sd", "smp", "mi", "mts"]


def main():

    # Membaca dataset asli
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_FILE}"
        )

    df = pd.read_csv(
        DATA_FILE,
        sep=";",
        encoding="utf-8-sig"
    )

    report = []

    def add(text=""):
        report.append(str(text))

    add("=" * 65)
    add("EDUBALANCE - DATA PROFILING REPORT")
    add("=" * 65)

    # 1. Informasi umum
    add("\n1. DATASET OVERVIEW")
    add(f"Jumlah baris       : {len(df)}")
    add(f"Jumlah kolom       : {len(df.columns)}")
    add(
        "Jumlah kecamatan   : "
        f"{df['kode_kecamatan_bps'].nunique()}"
    )
    add(
        f"Tahun data         : "
        f"{df['tahun'].min()} - {df['tahun'].max()}"
    )

    # 2. Struktur dan tipe data
    add("\n2. COLUMN STRUCTURE")
    for col, dtype in df.dtypes.items():
        add(f"{col}: {dtype}")

    # 3. Missing values
    add("\n3. MISSING VALUES")
    missing = df.isna().sum()
    missing = missing[missing > 0]

    if missing.empty:
        add("Tidak ditemukan missing values.")
    else:
        for col, count in missing.items():
            add(f"{col}: {count}")

    # 4. Duplicate data
    add("\n4. DUPLICATE DATA")
    add(f"Duplikasi seluruh baris: {df.duplicated().sum()}")

    duplicate_keys = df.duplicated(
        subset=[
            "kode_kecamatan_bps",
            "periode",
            "tahun"
        ]
    ).sum()

    add(f"Duplikasi wilayah-periode-tahun: {duplicate_keys}")

    # 5. Konsistensi nama kecamatan
    add("\n5. REGION NAME CONSISTENCY")

    name_variants = (
        df.groupby("kode_kecamatan_bps")["kecamatan"]
        .nunique()
    )

    inconsistent = name_variants[name_variants > 1]

    if inconsistent.empty:
        add("Tidak ditemukan perbedaan nama kecamatan.")
    else:
        for code in inconsistent.index:
            names = df.loc[
                df["kode_kecamatan_bps"] == code,
                "kecamatan"
            ].value_counts()

            add(f"Kode kecamatan {code}: {names.to_dict()}")

    # 6. Kelengkapan periode
    add("\n6. PERIOD COMPLETENESS")

    expected_regions = df["kode_kecamatan_bps"].nunique()

    for year in sorted(df["tahun"].unique()):
        for month in MONTHS:

            subset = df[
                (df["tahun"] == year)
                & (df["periode"] == month)
            ]

            region_count = subset["kode_kecamatan_bps"].nunique()

            if region_count < expected_regions:
                add(
                    f"{month} {year}: "
                    f"{len(subset)} baris, "
                    f"{region_count}/{expected_regions} kecamatan"
                )

    # 7. Pemeriksaan setiap jenjang pendidikan
    add("\n7. EDUCATION LEVEL CHECK")

    for level in LEVELS:

        students = df[f"{level}_murid"]
        teachers = df[f"{level}_guru"]
        schools = df[f"{level}_sekolah"]
        source_ratio = df[f"{level}_rasio"]

        # Rasio hasil perhitungan sendiri
        calculated_ratio = students.div(
            teachers.where(teachers > 0)
        )

        valid = (
            source_ratio.notna()
            & calculated_ratio.notna()
            & (calculated_ratio > 0)
        )

        difference = (
            (source_ratio[valid] - calculated_ratio[valid]).abs()
            / calculated_ratio[valid]
            * 100
        )

        add(f"\nJenjang: {level.upper()}")
        add(f"Jumlah sekolah nol : {(schools == 0).sum()}")
        add(f"Jumlah murid nol   : {(students == 0).sum()}")
        add(f"Jumlah guru nol    : {(teachers == 0).sum()}")
        add(f"Rasio kosong       : {source_ratio.isna().sum()}")
        add(
            "Murid positif, guru nol: "
            f"{((students > 0) & (teachers == 0)).sum()}"
        )
        add(
            "Rasio berbeda >5%: "
            f"{(difference > 5).sum()}"
        )

    # 8. Pemeriksaan nilai negatif
    add("\n8. NEGATIVE VALUES")

    numeric_df = df.select_dtypes(include="number")
    negative = (numeric_df < 0).sum()
    negative = negative[negative > 0]

    if negative.empty:
        add("Tidak ditemukan nilai negatif.")
    else:
        for col, count in negative.items():
            add(f"{col}: {count}")

    # Menyimpan hasil laporan
    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n".join(report))
    print("\nLaporan berhasil disimpan:")
    print(REPORT_FILE)


if __name__ == "__main__":
    main()
