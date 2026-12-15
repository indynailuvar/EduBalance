import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

# =====================================================
# 1. PROJECT CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "landing"
    / "education_source.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "education_cleaned_wide.csv"
)

REPORT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "cleaning_report.txt"
)

ISSUES_FILE = (
    PROJECT_ROOT
    / "reports"
    / "cleaning_issues.csv"
)

LEVELS = ["sd", "smp", "mi", "mts"]


# =====================================================
# 2. HELPER FUNCTIONS
# =====================================================

def is_blank(value):
    return (
        value is None
        or pd.isna(value)
        or str(value).strip().lower()
        in {"", "nan", "none", "null", "na"}
    )


def parse_count(value, column, year, period):
    """
    Membersihkan nilai jumlah sekolah, murid, dan guru.

    Normalisasi format angka bertitik hanya diterapkan
    pada kolom jumlah murid periode Juni 2022.

    Interpretasi ini mengikuti pola data yang ditemukan
    dan perlu dicatat sebagai asumsi pengolahan.
    """

    text = "" if is_blank(value) else str(value).strip()

    if not text:
        return pd.NA, f"Nilai kosong: {column}"

    # Bilangan bulat normal
    if re.fullmatch(r"\d+", text):
        return int(text), None

    # Normalisasi format ribuan khusus jumlah murid
    if (
        column.endswith("_murid")
        and year == "2022"
        and period == "Juni"
        and re.fullmatch(r"\d+\.\d+", text)
    ):
        try:
            converted = (
                Decimal(text) * Decimal(1000)
            )

            if converted == converted.to_integral_value():

                result = int(converted)

                message = (
                    f"Normalisasi {column}: "
                    f"{text} menjadi {result}"
                )
                return result, message

        except InvalidOperation:
            pass

    # Nilai negatif
    if re.fullmatch(r"-\d+(?:\.\d+)?", text):
        return pd.NA, f"Nilai negatif: {column}={text}"

    # Format belum dapat dipastikan
    return (
        pd.NA,
        f"Format perlu diperiksa: {column}={text}"
    )


def calculate_ratio(student, teacher):
    """
    Menghitung rasio murid-guru menggunakan
    pembulatan ROUND_HALF_UP sebanyak dua desimal.
    """

    result = (
        Decimal(int(student)) / Decimal(int(teacher))
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return float(result)


# =====================================================
# 3. MAIN CLEANING PROCESS
# =====================================================

def main():

    print("=" * 60)
    print("EDUBALANCE - DATA CLEANING")
    print("=" * 60)

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_FILE}"
        )

    # Membaca data asli sebagai teks
    raw = pd.read_csv(
        DATA_FILE,
        sep=";",
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig"
    )

    required_columns = [
        f"{level}_{metric}"
        for level in LEVELS
        for metric in [
            "sekolah", "murid", "guru", "rasio"
        ]
    ]

    required_columns += [
        "kode_kecamatan_bps",
        "kecamatan",
        "periode",
        "tahun"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in raw.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom tidak ditemukan: {missing_columns}"
        )

    # Membuat salinan untuk proses cleaning
    clean = raw.copy()

    clean.insert(
        0,
        "source_row_number",
        range(2, len(raw) + 2)
    )

    notes = [[] for _ in range(len(raw))]

    conversion_counts = {
        level: 0 for level in LEVELS
    }

    # =================================================
    # 4. REGION NAME STANDARDIZATION
    # =================================================

    print("\n[1/4] Menyeragamkan nama kecamatan...")

    clean["kecamatan_bersih"] = (
        raw["kecamatan"].str.strip()
    )

    normalized_name_count = 0

    for i in raw.index:

        code = str(
            raw.at[i, "kode_kecamatan_bps"]
        ).strip()

        original_name = str(
            raw.at[i, "kecamatan"]
        ).strip()

        normalized_key = re.sub(
            r"\s+",
            "",
            original_name.upper()
        )

        if (
            code == "3578270"
            and normalized_key == "ASEMROWO"
        ):

            clean.at[i, "kecamatan_bersih"] = "ASEMROWO"

            if original_name != "ASEMROWO":

                normalized_name_count += 1

                notes[i].append(
                    f"Nama kecamatan distandarkan: "
                    f"{original_name} menjadi ASEMROWO"
                )

    # =================================================
    # 5. EDUCATION COUNT CLEANING
    # =================================================

    print(
        "[2/4] Membersihkan jumlah sekolah, murid, dan guru..."
    )

    for level in LEVELS:

        for metric in ["sekolah", "murid", "guru"]:

            column = f"{level}_{metric}"

            cleaned_values = []

            for i, value in enumerate(raw[column]):

                year = str(
                    raw.at[i, "tahun"]
                ).strip()

                period = str(
                    raw.at[i, "periode"]
                ).strip()

                parsed, note = parse_count(
                    value,
                    column,
                    year,
                    period
                )

                cleaned_values.append(parsed)

                if note:

                    notes[i].append(note)

                    if note.startswith(
                        f"Normalisasi {column}"
                    ):
                        conversion_counts[level] += 1

            clean[f"{column}_bersih"] = pd.array(
                cleaned_values,
                dtype="Int64"
            )

    # =================================================
    # 6. RATIO RECALCULATION
    # =================================================

    print("[3/4] Menghitung ulang rasio murid-guru...")

    calculated_counts = {}
    uncalculated_counts = {}
    zero_teacher_counts = {}

    for level in LEVELS:

        students = clean[
            f"{level}_murid_bersih"
        ]

        teachers = clean[
            f"{level}_guru_bersih"
        ]

        # Mempertahankan rasio asli
        clean[f"{level}_rasio_sumber"] = raw[
            f"{level}_rasio"
        ]

        ratios = []

        calculated = 0
        uncalculated = 0
        zero_teacher = 0

        for i, (student, teacher) in enumerate(
            zip(students, teachers)
        ):

            # Data belum cukup untuk menghitung rasio
            if pd.isna(student) or pd.isna(teacher):

                ratios.append(pd.NA)
                uncalculated += 1

                notes[i].append(
                    f"Rasio {level.upper()} tidak dihitung: "
                    "jumlah murid atau guru tidak tersedia"
                )

            # Jumlah guru nol
            elif teacher <= 0:

                ratios.append(pd.NA)
                uncalculated += 1

                if student > 0:

                    zero_teacher += 1

                    notes[i].append(
                        f"Rasio {level.upper()} tidak dihitung: "
                        "jumlah murid positif tetapi guru nol"
                    )

                else:

                    notes[i].append(
                        f"Rasio {level.upper()} tidak dihitung: "
                        "jumlah guru nol"
                    )

            else:

                ratio = calculate_ratio(
                    student,
                    teacher
                )

                ratios.append(ratio)
                calculated += 1

        clean[f"{level}_rasio_hitung"] = pd.array(
            ratios,
            dtype="Float64"
        )

        calculated_counts[level] = calculated
        uncalculated_counts[level] = uncalculated
        zero_teacher_counts[level] = zero_teacher

    # =================================================
    # 7. CLEANING NOTES
    # =================================================

    clean["cleaning_notes"] = [
        " | ".join(row_notes)
        for row_notes in notes
    ]

    # =================================================
    # 8. SAVE CLEANED DATA
    # =================================================

    print("[4/4] Menyimpan hasil cleaning...")

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    clean.to_csv(
        OUTPUT_FILE,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    # Menyimpan baris yang memiliki catatan
    issue_columns = [
        "source_row_number",
        "kode_kecamatan_bps",
        "kecamatan",
        "kecamatan_bersih",
        "periode",
        "tahun",
        "cleaning_notes"
    ]

    issue_df = clean.loc[
        clean["cleaning_notes"] != "",
        issue_columns
    ]

    issue_df.to_csv(
        ISSUES_FILE,
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    # =================================================
    # 9. CLEANING REPORT
    # =================================================

    report = [
        "=" * 60,
        "EDUBALANCE - DATA CLEANING REPORT",
        "=" * 60,
        "",
        f"Jumlah data sumber : {len(raw)}",
        f"Jumlah data output : {len(clean)}",
        f"Data dipertahankan : {len(clean)}",
        "",
        "1. NORMALISASI JUMLAH MURID",
    ]

    for level, count in conversion_counts.items():

        report.append(
            f"{level.upper()}: {count} nilai dikonversi"
        )

    report.append(
        f"Total nilai dikonversi: "
        f"{sum(conversion_counts.values())}"
    )

    report.extend([
        "",
        "2. STANDARISASI NAMA KECAMATAN",
        (
            f"Nama Asemrowo yang distandarkan: "
            f"{normalized_name_count}"
        ),
        "",
        "3. HASIL PERHITUNGAN RASIO",
    ])

    for level in LEVELS:

        report.append(
            f"{level.upper()}: "
            f"{calculated_counts[level]} berhasil dihitung; "
            f"{uncalculated_counts[level]} tidak dapat dihitung"
        )

        report.append(
            f"{level.upper()}: "
            f"{zero_teacher_counts[level]} "
            "kasus murid positif dengan guru nol"
        )

    report.extend([
        "",
        "4. KETENTUAN PEMBERSIHAN",
        "- Dataset asli tidak diubah.",
        "- Seluruh baris sumber dipertahankan.",
        "- Kolom sumber tetap tersedia.",
        "- Hasil jumlah pendidikan disimpan dengan akhiran _bersih.",
        "- Rasio sumber tetap dipertahankan.",
        "- Rasio hasil hitung disimpan dengan akhiran _rasio_hitung.",
        "- Pembulatan rasio menggunakan ROUND_HALF_UP.",
        "- Nilai nol tidak dihapus secara otomatis.",
        "",
        "5. FILE OUTPUT",
        "data/processed/education_cleaned_wide.csv",
        "reports/cleaning_issues.csv",
    ])

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    # =================================================
    # 10. DISPLAY RESULTS
    # =================================================

    print("\n".join(report))

    print("\n" + "=" * 60)
    print("DATA CLEANING SELESAI")
    print("=" * 60)

    print(f"\nDataset bersih : {OUTPUT_FILE}")
    print(f"Laporan        : {REPORT_FILE}")
    print(f"Catatan        : {ISSUES_FILE}")


if __name__ == "__main__":
    main()
