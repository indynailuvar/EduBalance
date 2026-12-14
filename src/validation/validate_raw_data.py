
from pathlib import Path
import re
from collections import Counter

import pandas as pd


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "landing"
    / "education_source.csv"
)

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
QUARANTINE_DIR = PROJECT_ROOT / "data" / "quarantine"
REPORTS_DIR = PROJECT_ROOT / "reports"

LEVELS = ["sd", "smp", "mi", "mts"]

MONTHS = [
    "Januari", "Februari", "Maret", "April",
    "Mei", "Juni", "Juli", "Agustus",
    "September", "Oktober", "November", "Desember"
]

REQUIRED_COLUMNS = [
    "kode_provinsi",
    "nama_provinsi",
    "kode_kota",
    "nama_kota",
    "kode_kecamatan_kemendagri",
    "kode_kecamatan_bps",
    "kecamatan",
    "sd_sekolah", "sd_murid", "sd_guru", "sd_rasio",
    "smp_sekolah", "smp_murid", "smp_guru", "smp_rasio",
    "mi_sekolah", "mi_murid", "mi_guru", "mi_rasio",
    "mts_sekolah", "mts_murid", "mts_guru", "mts_rasio",
    "periode",
    "tahun",
]

IDENTITY_FIELDS = [
    "kode_provinsi",
    "nama_provinsi",
    "kode_kota",
    "nama_kota",
    "kode_kecamatan_kemendagri",
    "kode_kecamatan_bps",
    "kecamatan",
    "periode",
    "tahun",
]

CODE_COLUMNS = [
    "kode_provinsi",
    "kode_kota",
    "kode_kecamatan_kemendagri",
    "kode_kecamatan_bps",
]

COUNT_COLUMNS = [
    f"{level}_{metric}"
    for level in LEVELS
    for metric in ["sekolah", "murid", "guru"]
]

RATIO_COLUMNS = [
    f"{level}_rasio"
    for level in LEVELS
]

KEY_COLUMNS = [
    "kode_kecamatan_bps",
    "periode",
    "tahun",
]


# ==========================================================
# 2. HELPER FUNCTIONS
# ==========================================================

def is_blank(value):
    """Memeriksa apakah suatu nilai kosong."""

    return (
        pd.isna(value)
        or str(value).strip().lower()
        in {"", "nan", "none", "null", "na"}
    )


def add_issue(container, row_index, message):
    """Mencatat alasan kesalahan atau pemeriksaan."""

    container[row_index].append(message)


def summarize_issues(issue_lists):
    """Menghitung jumlah setiap jenis permasalahan."""

    counter = Counter()

    for issues in issue_lists:
        for issue in issues:
            category = issue.split(":", 1)[0]
            counter[category] += 1

    return counter


# ==========================================================
# 3. MAIN VALIDATION PROCESS
# ==========================================================

def main():

    print("=" * 60)
    print("EDUBALANCE - DATA VALIDATION")
    print("=" * 60)

    # Memastikan dataset tersedia
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_FILE}"
        )

    # Membaca data sebagai teks agar nilai asli tetap terjaga
    df = pd.read_csv(
        DATA_FILE,
        sep=";",
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig"
    )

    df.columns = df.columns.str.strip()

    total_rows = len(df)

    print(f"\nDataset berhasil dibaca: {total_rows} baris")

    # Memeriksa kolom wajib
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {missing_columns}"
        )

    # Menyiapkan daftar alasan setiap baris
    errors = [[] for _ in range(total_rows)]
    reviews = [[] for _ in range(total_rows)]

    # ======================================================
    # 4. COMPLETENESS CHECK
    # ======================================================

    print("\nMemeriksa kelengkapan data...")

    for col in IDENTITY_FIELDS:

        for i, value in enumerate(df[col]):

            if is_blank(value):
                add_issue(
                    errors,
                    i,
                    f"Kolom wajib kosong: {col}"
                )

    # ======================================================
    # 5. CODE FORMAT CHECK
    # ======================================================

    print("Memeriksa format kode wilayah...")

    for col in CODE_COLUMNS:

        for i, value in enumerate(df[col]):

            value = str(value).strip()

            if value and not re.fullmatch(r"\d+", value):

                add_issue(
                    errors,
                    i,
                    f"Format kode tidak valid: {col}"
                )

    # ======================================================
    # 6. PERIOD AND YEAR CHECK
    # ======================================================

    print("Memeriksa periode dan tahun...")

    for i, value in enumerate(df["periode"]):

        if not is_blank(value):

            if str(value).strip() not in MONTHS:

                add_issue(
                    errors,
                    i,
                    f"Periode tidak valid: {value}"
                )

    for i, value in enumerate(df["tahun"]):

        value = str(value).strip()

        if not re.fullmatch(r"\d{4}", value):

            add_issue(
                errors,
                i,
                "Format tahun tidak valid"
            )

        elif not 2022 <= int(value) <= 2026:

            add_issue(
                errors,
                i,
                f"Tahun di luar cakupan: {value}"
            )

    # ======================================================
    # 7. DUPLICATE CHECK
    # ======================================================

    print("Memeriksa duplikasi data...")

    duplicate_mask = df.duplicated(
        subset=KEY_COLUMNS,
        keep=False
    )

    for i in duplicate_mask[duplicate_mask].index:

        add_issue(
            errors,
            i,
            "Duplikasi kecamatan-periode-tahun"
        )

    # ======================================================
    # 8. EDUCATION COUNT VALIDATION
    # ======================================================

    print("Memeriksa jumlah sekolah, murid, dan guru...")

    for col in COUNT_COLUMNS:

        for i, value in enumerate(df[col]):

            value = str(value).strip()

            if is_blank(value):

                add_issue(
                    reviews,
                    i,
                    f"Nilai jumlah kosong: {col}"
                )

            elif re.fullmatch(r"\d+", value):
                # Bilangan bulat tanpa tanda pemisah
                pass

            elif re.fullmatch(r"\d+\.\d+", value):

                # Format angka masih perlu diverifikasi
                add_issue(
                    reviews,
                    i,
                    f"Format angka perlu diperiksa: {col}"
                )

            elif re.fullmatch(r"-\d+(?:\.\d+)?", value):

                add_issue(
                    errors,
                    i,
                    f"Nilai negatif: {col}"
                )

            else:

                add_issue(
                    errors,
                    i,
                    f"Format angka tidak valid: {col}"
                )

    # ======================================================
    # 9. RATIO VALIDATION
    # ======================================================

    print("Memeriksa rasio murid-guru...")

    for col in RATIO_COLUMNS:

        for i, value in enumerate(df[col]):

            value = str(value).strip()

            if is_blank(value):

                add_issue(
                    reviews,
                    i,
                    f"Rasio sumber kosong: {col}"
                )

                continue

            try:
                number = float(value)

            except ValueError:

                add_issue(
                    errors,
                    i,
                    f"Format rasio tidak valid: {col}"
                )

                continue

            if number < 0:

                add_issue(
                    errors,
                    i,
                    f"Rasio negatif: {col}"
                )

            elif number > 100:

                add_issue(
                    reviews,
                    i,
                    f"Skala rasio perlu diperiksa: {col}"
                )

    # ======================================================
    # 10. REGION NAME CONSISTENCY
    # ======================================================

    print("Memeriksa konsistensi nama kecamatan...")

    normalized_names = (
        df["kecamatan"]
        .str.strip()
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
    )

    region_data = pd.DataFrame({
        "kode": df["kode_kecamatan_bps"],
        "nama": normalized_names
    })

    name_counts = (
        region_data.groupby("kode")["nama"]
        .nunique()
    )

    inconsistent_codes = set(
        name_counts[name_counts > 1].index
    )

    for i, code in enumerate(df["kode_kecamatan_bps"]):

        if code in inconsistent_codes:

            add_issue(
                reviews,
                i,
                f"Nama kecamatan tidak konsisten: {code}"
            )

    # ======================================================
    # 11. POSITIVE STUDENTS WITH ZERO TEACHERS
    # ======================================================

    print("Memeriksa jumlah siswa dan guru...")

    for level in LEVELS:

        students = pd.to_numeric(
            df[f"{level}_murid"],
            errors="coerce"
        )

        teachers = pd.to_numeric(
            df[f"{level}_guru"],
            errors="coerce"
        )

        suspicious_mask = (
            (students > 0)
            & (teachers == 0)
        )

        for i in suspicious_mask[suspicious_mask].index:

            add_issue(
                reviews,
                i,
                f"Murid positif tetapi guru nol: {level}"
            )

    # ======================================================
    # 12. DETERMINE VALIDATION STATUS
    # ======================================================

    statuses = []

    for i in range(total_rows):

        if errors[i]:
            statuses.append("REJECTED")

        elif reviews[i]:
            statuses.append("REVIEW")

        else:
            statuses.append("VALID")

    result = df.copy()

    result["validation_errors"] = [
        " | ".join(items)
        for items in errors
    ]

    result["review_notes"] = [
        " | ".join(items)
        for items in reviews
    ]

    result["validation_status"] = statuses

    valid_df = result[
        result["validation_status"] == "VALID"
    ].copy()

    review_df = result[
        result["validation_status"] == "REVIEW"
    ].copy()

    rejected_df = result[
        result["validation_status"] == "REJECTED"
    ].copy()

    # ======================================================
    # 13. PERIOD COMPLETENESS
    # ======================================================

    print("Memeriksa kelengkapan periode...")

    coverage = []

    # Menggunakan set agar setiap tahun hanya diperiksa sekali
    years = sorted({
        int(str(value).strip())
        for value in df["tahun"]
        if re.fullmatch(r"\d{4}", str(value).strip())
    })

    total_regions = df["kode_kecamatan_bps"].nunique()

    for year in years:

        for month in MONTHS:

            subset = df[
                (df["tahun"] == str(year))
                & (df["periode"] == month)
            ]

            region_count = (
                subset["kode_kecamatan_bps"].nunique()
            )

            if subset.empty:

                coverage.append(
                    f"{month} {year}: tidak ada data"
                )

            elif region_count < total_regions:

                coverage.append(
                    f"{month} {year}: "
                    f"{region_count}/{total_regions} kecamatan"
                )

    # ======================================================
    # 14. SAVE VALIDATION RESULTS
    # ======================================================

    print("Menyimpan hasil validasi...")

    for folder in [
        PROCESSED_DIR,
        QUARANTINE_DIR,
        REPORTS_DIR
    ]:
        folder.mkdir(
            parents=True,
            exist_ok=True
        )

    valid_df.to_csv(
        PROCESSED_DIR / "validation_pass.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    review_df.to_csv(
        QUARANTINE_DIR / "validation_review.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    rejected_df.to_csv(
        QUARANTINE_DIR / "validation_rejected.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    # ======================================================
    # 15. CREATE VALIDATION REPORT
    # ======================================================

    valid_count = len(valid_df)
    review_count = len(review_df)
    rejected_count = len(rejected_df)

    def percentage(value):
        if total_rows == 0:
            return 0.0

        return value / total_rows * 100

    error_summary = summarize_issues(errors)
    review_summary = summarize_issues(reviews)

    report = [
        "=" * 60,
        "EDUBALANCE - DATA VALIDATION REPORT",
        "=" * 60,
        "",
        "1. VALIDATION SUMMARY",
        f"Total data sumber : {total_rows}",
        f"VALID             : {valid_count} ({percentage(valid_count):.2f}%)",
        f"REVIEW            : {review_count} ({percentage(review_count):.2f}%)",
        f"REJECTED          : {rejected_count} ({percentage(rejected_count):.2f}%)",
        "",
        "2. VALIDATION ERROR SUMMARY",
    ]

    if error_summary:

        for category, count in error_summary.most_common():
            report.append(f"{category}: {count}")

    else:
        report.append("Tidak ditemukan pelanggaran aturan wajib.")

    report.extend([
        "",
        "3. REVIEW ISSUE SUMMARY",
    ])

    if review_summary:

        for category, count in review_summary.most_common():
            report.append(f"{category}: {count}")

    else:
        report.append("Tidak ada data yang memerlukan review.")

    report.extend([
        "",
        "4. PERIOD COMPLETENESS",
    ])

    if coverage:

        for item in coverage:
            report.append(item)

    else:
        report.append("Seluruh periode memiliki data.")

    report.extend([
        "",
        "5. VALIDATION NOTES",
        "- VALID berarti lolos aturan yang diterapkan.",
        "- REVIEW berarti masih memerlukan pemeriksaan.",
        "- REJECTED berarti melanggar aturan wajib.",
        "- Dataset asli tidak diubah.",
        "- Format angka yang belum pasti tidak dikonversi.",
        "",
        "6. OUTPUT FILES",
        "data/processed/validation_pass.csv",
        "data/quarantine/validation_review.csv",
        "data/quarantine/validation_rejected.csv",
    ])

    report_path = REPORTS_DIR / "validation_report.txt"

    report_path.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    # ======================================================
    # 16. PRINT FINAL RESULTS
    # ======================================================

    print("\n" + "\n".join(report))

    print("\n" + "=" * 60)
    print("VALIDATION BERHASIL DIJALANKAN")
    print("=" * 60)

    print(f"\nLaporan: {report_path}")


if __name__ == "__main__":
    main()
