
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# EDUBALANCE - TRANSFORMATION VERIFICATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

WIDE_FILE = (
    PROJECT_ROOT / "data" / "processed"
    / "education_cleaned_wide.csv"
)

LONG_FILE = (
    PROJECT_ROOT / "data" / "processed"
    / "education_cleaned_long.csv"
)

REPORT_FILE = (
    PROJECT_ROOT / "reports"
    / "transformation_verification_report.txt"
)

LEVELS = {
    "sd": ("Sekolah Dasar", 1),
    "smp": ("Sekolah Menengah Pertama", 2),
    "mi": ("Madrasah Ibtidaiyah", 3),
    "mts": ("Madrasah Tsanawiyah", 4),
}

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
# HELPER FUNCTIONS
# ============================================================

def compare_text(expected, actual):
    """Membandingkan kolom teks beserta nilai kosong."""

    left = expected.astype("string").fillna("<NULL>")
    right = actual.astype("string").fillna("<NULL>")

    return left.reset_index(drop=True).equals(
        right.reset_index(drop=True)
    )


def compare_numeric(expected, actual):
    """Membandingkan angka dan mempertahankan posisi nilai kosong."""

    left = pd.to_numeric(expected, errors="coerce")
    right = pd.to_numeric(actual, errors="coerce")

    invalid_left = expected.notna() & left.isna()
    invalid_right = actual.notna() & right.isna()

    if invalid_left.any() or invalid_right.any():
        return False

    return np.isclose(
        left.to_numpy(dtype=float, na_value=np.nan),
        right.to_numpy(dtype=float, na_value=np.nan),
        rtol=0,
        atol=1e-9,
        equal_nan=True,
    ).all()


# ============================================================
# MAIN VERIFICATION
# ============================================================

def main():

    checks = []

    def record(label, passed, detail=""):
        status = "PASS" if passed else "FAIL"
        message = f"{status}: {label}"

        if detail:
            message += f" ({detail})"

        checks.append(message)
        print(message)

    print("=" * 65)
    print("EDUBALANCE - TRANSFORMATION VERIFICATION")
    print("=" * 65)

    # Memastikan kedua file tersedia
    for file_path in [WIDE_FILE, LONG_FILE]:
        if not file_path.exists():
            raise FileNotFoundError(
                f"File tidak ditemukan: {file_path}"
            )

    wide = pd.read_csv(WIDE_FILE, sep=";")
    long = pd.read_csv(LONG_FILE, sep=";")

    # Memeriksa jumlah baris
    expected_rows = len(wide) * len(LEVELS)

    record(
        "Jumlah baris hasil transformasi",
        len(long) == expected_rows,
        f"{len(wide)} x 4 = {expected_rows}, hasil = {len(long)}",
    )

    # Memeriksa kolom identitas
    missing_identity = [
        col for col in IDENTITY_COLUMNS
        if col not in wide.columns or col not in long.columns
    ]

    record(
        "Ketersediaan kolom identitas",
        not missing_identity,
        str(missing_identity) if missing_identity else "Lengkap",
    )

    # Memeriksa kelengkapan setiap jenjang
    level_counts = long["jenjang_pendidikan_kode"].value_counts()

    all_levels_complete = all(
        level_counts.get(code, 0) == len(wide)
        for code in LEVELS
    )

    record(
        "Jumlah data setiap jenjang",
        all_levels_complete,
        str(level_counts.to_dict()),
    )

    # Memeriksa setiap baris sumber memiliki empat jenjang
    levels_per_source = long.groupby(
        "source_row_number"
    )["jenjang_pendidikan_kode"].nunique()

    all_sources_complete = (
        len(levels_per_source) == len(wide)
        and (levels_per_source == 4).all()
    )

    record(
        "Kelengkapan empat jenjang per baris sumber",
        all_sources_complete,
    )

    # Memeriksa kombinasi kunci
    key_columns = [
        "kode_kecamatan_bps",
        "periode",
        "tahun",
        "jenjang_pendidikan_kode",
    ]

    duplicate_count = long.duplicated(
        subset=key_columns
    ).sum()

    record(
        "Tidak ada kombinasi data duplikat",
        duplicate_count == 0,
        f"{duplicate_count} duplikat",
    )

    # Memeriksa identitas dan seluruh nilai untuk setiap jenjang
    print("\nPERBANDINGAN ISI WIDE DAN LONG:")

    value_mapping = {
        "jumlah_sekolah_sumber": "_sekolah",
        "jumlah_murid_sumber": "_murid",
        "jumlah_guru_sumber": "_guru",
        "jumlah_sekolah": "_sekolah_bersih",
        "jumlah_murid": "_murid_bersih",
        "jumlah_guru": "_guru_bersih",
        "rasio_murid_guru_sumber": "_rasio_sumber",
        "rasio_murid_guru_hitung": "_rasio_hitung",
    }

    value_checks_passed = True

    wide_sorted = wide.sort_values(
        "source_row_number"
    ).reset_index(drop=True)

    for code, (level_name, order) in LEVELS.items():

        level_data = (
            long[
                long["jenjang_pendidikan_kode"] == code
            ]
            .sort_values("source_row_number")
            .reset_index(drop=True)
        )

        level_identity_ok = True
        level_values_ok = True

        if len(level_data) != len(wide_sorted):
            level_identity_ok = False
            level_values_ok = False
        else:
            for column in IDENTITY_COLUMNS:
                if not compare_text(
                    wide_sorted[column],
                    level_data[column],
                ):
                    level_identity_ok = False

            for long_column, wide_suffix in value_mapping.items():
                wide_column = (
                    f"{code}{wide_suffix}"
                )

                if not compare_numeric(
                    wide_sorted[wide_column],
                    level_data[long_column],
                ):
                    level_values_ok = False

        level_metadata_ok = (
            level_data["jenjang_pendidikan"]
            .eq(level_name).all()
            and level_data["jenjang_urutan"]
            .eq(order).all()
        )

        record(
            f"Identitas data - {code.upper()}",
            level_identity_ok,
        )

        record(
            f"Kesetaraan seluruh nilai - {code.upper()}",
            level_values_ok,
        )

        record(
            f"Identitas jenjang - {code.upper()}",
            level_metadata_ok,
        )

        value_checks_passed &= (
            level_identity_ok
            and level_values_ok
            and level_metadata_ok
        )

    # Memeriksa jumlah pendidikan negatif
    count_columns = [
        "jumlah_sekolah",
        "jumlah_murid",
        "jumlah_guru",
    ]

    negative_count = sum(
        (
            pd.to_numeric(long[column], errors="coerce")
            .dropna() < 0
        ).sum()
        for column in count_columns
    )

    record(
        "Tidak ada jumlah pendidikan negatif",
        negative_count == 0,
        f"{negative_count} nilai",
    )

    # Memastikan nilai nol tetap dipertahankan
    zero_preservation_ok = True

    for column in count_columns:
        wide_zero_count = 0
        long_zero_count = 0

        for code in LEVELS:
            wide_column = {
                "jumlah_sekolah": f"{code}_sekolah_bersih",
                "jumlah_murid": f"{code}_murid_bersih",
                "jumlah_guru": f"{code}_guru_bersih",
            }[column]

            wide_zero_count += (
                pd.to_numeric(
                    wide[wide_column], errors="coerce"
                ) == 0
            ).sum()

        long_zero_count += (
            pd.to_numeric(long[column], errors="coerce") == 0
        ).sum()

        if wide_zero_count != long_zero_count:
            zero_preservation_ok = False

    record(
        "Nilai nol tetap dipertahankan",
        zero_preservation_ok,
    )

    # Menyimpan laporan
    failed_checks = [
        check for check in checks
        if check.startswith("FAIL:")
    ]

    report_lines = [
        "EDUBALANCE - TRANSFORMATION VERIFICATION REPORT",
        "=" * 60,
        f"Jumlah baris wide : {len(wide)}",
        f"Jumlah baris long : {len(long)}",
        f"Jumlah pemeriksaan: {len(checks)}",
        f"PASS              : {len(checks) - len(failed_checks)}",
        f"FAIL              : {len(failed_checks)}",
        "",
        *checks,
        "",
        (
            "FINAL RESULT: ALL CHECKS PASSED"
            if not failed_checks
            else "FINAL RESULT: VERIFICATION FAILED"
        ),
    ]

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_FILE.write_text(
        "\n".join(report_lines),
        encoding="utf-8",
    )

    print("\n" + "=" * 65)

    if failed_checks:
        print("VERIFICATION RESULT: FAILED")
    else:
        print("VERIFICATION RESULT: ALL CHECKS PASSED")

    print("=" * 65)

    print(f"\nLaporan disimpan: {REPORT_FILE}")

    if failed_checks:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
