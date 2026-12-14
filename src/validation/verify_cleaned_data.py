
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import pandas as pd


# =====================================================
# 1. PROJECT CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "new-sekolah-murid-guru-dan-rasio-murid-guru-menurut-jenjang-pendidikan-per-kecamatan.csv"
)

CLEAN_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "education_cleaned_wide.csv"
)

REPORT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "post_cleaning_verification.txt"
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


def expected_ratio(student, teacher):
    """
    Menghitung rasio dengan aturan yang sama
    seperti program Data Cleaning.
    """

    return (
        Decimal(int(student)) / Decimal(int(teacher))
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# =====================================================
# 3. MAIN VERIFICATION PROCESS
# =====================================================

def main():

    print("=" * 60)
    print("EDUBALANCE - POST CLEANING VERIFICATION")
    print("=" * 60)

    if not RAW_FILE.exists():
        raise FileNotFoundError(RAW_FILE)

    if not CLEAN_FILE.exists():
        raise FileNotFoundError(CLEAN_FILE)

    # Membaca data asli dan hasil cleaning sebagai teks
    raw = pd.read_csv(
        RAW_FILE,
        sep=";",
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig"
    )

    clean = pd.read_csv(
        CLEAN_FILE,
        sep=";",
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig"
    )

    results = []

    def check(name, condition, detail=""):

        status = "PASS" if condition else "FAIL"

        results.append({
            "name": name,
            "status": status,
            "detail": detail
        })

        print(
            f"{status}: {name} {detail}"
        )

    # =================================================
    # 4. ROW COUNT VERIFICATION
    # =================================================

    check(
        "Jumlah baris tetap",
        len(raw) == len(clean),
        f"({len(raw)} -> {len(clean)})"
    )

    # =================================================
    # 5. ORIGINAL DATA VERIFICATION
    # =================================================

    original_columns = list(raw.columns)

    columns_preserved = all(
        col in clean.columns
        and raw[col].reset_index(drop=True).equals(
            clean[col].reset_index(drop=True)
        )
        for col in original_columns
    )

    check(
        "Data kolom sumber tidak berubah",
        columns_preserved
    )

    # =================================================
    # 6. NORMALIZATION VERIFICATION
    # =================================================

    total_converted = 0
    conversion_correct = True

    for level in LEVELS:

        column = f"{level}_murid"

        dotted_mask = raw[column].str.contains(
            ".", regex=False
        )

        for i in raw.index[dotted_mask]:

            source_value = raw.at[i, column]

            year = raw.at[i, "tahun"]
            period = raw.at[i, "periode"]

            # Seluruh format bertitik harus berasal
            # dari Juni 2022 sesuai aturan cleaning.
            if year != "2022" or period != "Juni":

                conversion_correct = False
                continue

            try:

                expected = int(
                    Decimal(source_value) * Decimal("1000")
                )

                actual = clean.at[
                    i, f"{column}_bersih"
                ]

                if is_blank(actual) or int(actual) != expected:

                    conversion_correct = False

                total_converted += 1

            except (InvalidOperation, ValueError):

                conversion_correct = False

    check(
        "Normalisasi angka sesuai aturan",
        conversion_correct and total_converted == 77,
        f"({total_converted}/77 nilai)"
    )

    # =================================================
    # 7. REGION NAME VERIFICATION
    # =================================================

    asemrowo = clean.loc[
        clean["kode_kecamatan_bps"] == "3578270",
        "kecamatan_bersih"
    ].unique()

    name_correct = (
        len(asemrowo) == 1
        and asemrowo[0] == "ASEMROWO"
    )

    check(
        "Nama Asemrowo konsisten",
        name_correct
    )

    # =================================================
    # 8. EDUCATION COUNT VERIFICATION
    # =================================================

    count_correct = True
    negative_count = 0

    for level in LEVELS:

        for metric in ["sekolah", "murid", "guru"]:

            column = f"{level}_{metric}_bersih"

            for value in clean[column]:

                if is_blank(value):
                    continue

                try:
                    number = Decimal(str(value))

                    if number != number.to_integral_value():
                        count_correct = False

                    if number < 0:
                        negative_count += 1

                except InvalidOperation:
                    count_correct = False

    check(
        "Jumlah pendidikan berupa bilangan bulat",
        count_correct
    )

    check(
        "Tidak terdapat jumlah pendidikan negatif",
        negative_count == 0,
        f"({negative_count} nilai)"
    )

    # =================================================
    # 9. RATIO VERIFICATION
    # =================================================

    ratio_correct = True
    ratio_checked = 0
    ratio_missing_correct = True

    for level in LEVELS:

        student_column = f"{level}_murid_bersih"
        teacher_column = f"{level}_guru_bersih"
        ratio_column = f"{level}_rasio_hitung"

        for i in clean.index:

            student_value = clean.at[
                i, student_column
            ]

            teacher_value = clean.at[
                i, teacher_column
            ]

            actual_value = clean.at[
                i, ratio_column
            ]

            # Data tidak cukup untuk menghitung rasio
            if (
                is_blank(student_value)
                or is_blank(teacher_value)
                or int(teacher_value) <= 0
            ):

                if not is_blank(actual_value):
                    ratio_missing_correct = False

                continue

            try:

                expected = expected_ratio(
                    int(student_value),
                    int(teacher_value)
                )

                if is_blank(actual_value):

                    ratio_correct = False

                else:

                    actual = Decimal(
                        str(actual_value)
                    )

                    if actual != expected:
                        ratio_correct = False

                ratio_checked += 1

            except (
                InvalidOperation,
                ValueError
            ):

                ratio_correct = False

    check(
        "Perhitungan ulang rasio konsisten",
        ratio_correct,
        f"({ratio_checked} perhitungan)"
    )

    check(
        "Rasio tidak dihitung pada data yang tidak memenuhi syarat",
        ratio_missing_correct
    )

    # =================================================
    # 10. SAVE VERIFICATION REPORT
    # =================================================

    all_pass = all(
        item["status"] == "PASS"
        for item in results
    )

    report = [
        "=" * 60,
        "EDUBALANCE - POST CLEANING VERIFICATION",
        "=" * 60,
        "",
        f"Jumlah baris raw     : {len(raw)}",
        f"Jumlah baris cleaned: {len(clean)}",
        f"Jumlah kolom cleaned: {len(clean.columns)}",
        f"Nilai dinormalisasi : {total_converted}",
        "",
        "HASIL PEMERIKSAAN",
    ]

    for item in results:

        report.append(
            f'{item["status"]}: '
            f'{item["name"]} {item["detail"]}'
        )

    report.extend([
        "",
        "=" * 60,
        (
            "VERIFICATION RESULT: ALL CHECKS PASSED"
            if all_pass
            else "VERIFICATION RESULT: CHECKS NEED REVIEW"
        ),
        "=" * 60,
    ])

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print(
        "VERIFICATION RESULT: "
        + ("ALL CHECKS PASSED" if all_pass else "CHECKS NEED REVIEW")
    )

    print("=" * 60)

    print(f"\nLaporan disimpan: {REPORT_FILE}")

    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
