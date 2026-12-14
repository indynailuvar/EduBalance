
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil

import pandas as pd


# ============================================================
# EDUBALANCE - DATA INGESTION
# Batch Ingestion from CSV
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "new-sekolah-murid-guru-dan-rasio-murid-guru-menurut-jenjang-pendidikan-per-kecamatan.csv"
)

LANDING_DIR = PROJECT_ROOT / "data" / "landing"

STAGED_FILE = LANDING_DIR / "education_source.csv"

REPORT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "ingestion_report.json"
)

DELIMITER = ";"

REQUIRED_COLUMNS = [
    "kode_provinsi",
    "nama_provinsi",
    "kode_kota",
    "nama_kota",
    "kode_kecamatan_kemendagri",
    "kode_kecamatan_bps",
    "kecamatan",
    "sd_sekolah",
    "sd_murid",
    "sd_guru",
    "sd_rasio",
    "smp_sekolah",
    "smp_murid",
    "smp_guru",
    "smp_rasio",
    "mi_sekolah",
    "mi_murid",
    "mi_guru",
    "mi_rasio",
    "mts_sekolah",
    "mts_murid",
    "mts_guru",
    "mts_rasio",
    "periode",
    "tahun",
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def calculate_sha256(file_path):
    """Menghitung checksum untuk memastikan integritas file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def inspect_source_file():
    """Memeriksa file sumber sebelum proses ingestion."""

    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Dataset sumber tidak ditemukan: {SOURCE_FILE}"
        )

    if SOURCE_FILE.stat().st_size == 0:
        raise ValueError("Dataset sumber kosong.")

    try:
        df = pd.read_csv(
            SOURCE_FILE,
            sep=DELIMITER,
            encoding="utf-8-sig",
            dtype="string",
        )
    except Exception as error:
        raise ValueError(
            f"Dataset gagal dibaca: {error}"
        ) from error

    if df.empty:
        raise ValueError(
            "Dataset tidak memiliki baris data."
        )

    if not df.columns.is_unique:
        raise ValueError(
            "Terdapat nama kolom yang duplikat."
        )

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {missing_columns}"
        )

    return df


def stage_source_file(source_hash):
    """
    Menyalin file sumber ke landing directory.
    Jika file dengan checksum yang sama sudah tersedia,
    proses penyalinan dilewati.
    """

    LANDING_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if STAGED_FILE.exists():

        staged_hash = calculate_sha256(STAGED_FILE)

        if staged_hash == source_hash:
            return "UNCHANGED_SKIP_COPY"

        action = "UPDATED"

    else:
        action = "CREATED"

    temporary_file = LANDING_DIR / "education_source.csv.tmp"

    try:
        shutil.copy2(
            SOURCE_FILE,
            temporary_file,
        )

        temporary_hash = calculate_sha256(
            temporary_file
        )

        if temporary_hash != source_hash:
            raise ValueError(
                "Checksum file hasil salinan tidak sesuai."
            )

        # Mengganti file tujuan setelah salinan berhasil diperiksa
        temporary_file.replace(STAGED_FILE)

    finally:
        if temporary_file.exists():
            temporary_file.unlink()

    return action


# ============================================================
# MAIN INGESTION PROCESS
# ============================================================

def main():

    print("=" * 65)
    print("EDUBALANCE - DATA INGESTION")
    print("=" * 65)

    # 1. Memeriksa dataset
    df = inspect_source_file()

    print("\nSOURCE DATA INFORMATION")
    print(f"Nama file       : {SOURCE_FILE.name}")
    print(f"Jumlah baris    : {len(df)}")
    print(f"Jumlah kolom    : {len(df.columns)}")
    print(f"Delimiter       : {DELIMITER}")

    # 2. Menghitung checksum sumber
    source_hash = calculate_sha256(
        SOURCE_FILE
    )

    # 3. Memasukkan dataset ke landing
    action = stage_source_file(source_hash)

    # 4. Memastikan hasil ingestion dapat dibaca
    if not STAGED_FILE.exists():
        raise FileNotFoundError(
            "File hasil ingestion tidak ditemukan."
        )

    staged_df = pd.read_csv(
        STAGED_FILE,
        sep=DELIMITER,
        encoding="utf-8-sig",
        dtype="string",
    )

    staged_hash = calculate_sha256(
        STAGED_FILE
    )

    if source_hash != staged_hash:
        raise ValueError(
            "Integritas data gagal: checksum berbeda."
        )

    if len(df) != len(staged_df):
        raise ValueError(
            "Jumlah baris sumber dan hasil ingestion berbeda."
        )

    if list(df.columns) != list(staged_df.columns):
        raise ValueError(
            "Struktur kolom sumber dan hasil ingestion berbeda."
        )

    # 5. Menyusun metadata ingestion
    metadata = {
        "project": "EduBalance",
        "dataset_name": (
            "Sekolah, Murid, Guru, dan Rasio Murid Guru "
            "Menurut Jenjang Pendidikan per Kecamatan"
        ),
        "ingestion_mode": "batch_csv",
        "source_file": str(SOURCE_FILE.relative_to(PROJECT_ROOT)),
        "staged_file": str(STAGED_FILE.relative_to(PROJECT_ROOT)),
        "delimiter": DELIMITER,
        "row_count": len(staged_df),
        "column_count": len(staged_df.columns),
        "file_size_bytes": STAGED_FILE.stat().st_size,
        "sha256": staged_hash,
        "ingestion_action": action,
        "ingestion_timestamp_utc": (
            datetime.now(timezone.utc).isoformat()
        ),
        "status": "SUCCESS",
    }

    # 6. Menyimpan laporan ingestion
    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_report = REPORT_FILE.with_name(
        REPORT_FILE.name + ".tmp"
    )

    try:
        temporary_report.write_text(
            json.dumps(
                metadata,
                indent=4,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        temporary_report.replace(REPORT_FILE)

    finally:
        if temporary_report.exists():
            temporary_report.unlink()

    # 7. Menampilkan hasil
    print("\nINGESTION RESULT")
    print(f"Status          : {metadata['status']}")
    print(f"Aksi            : {action}")
    print(f"Jumlah baris    : {len(staged_df)}")
    print(f"Jumlah kolom    : {len(staged_df.columns)}")
    print("Checksum        : MATCH")
    print("Struktur kolom  : MATCH")
    print("Jumlah baris    : MATCH")

    print("\nOUTPUT FILE")
    print(f"Dataset : {STAGED_FILE}")
    print(f"Report  : {REPORT_FILE}")

    print("\n" + "=" * 65)
    print("DATA INGESTION BERHASIL")
    print("=" * 65)


if __name__ == "__main__":
    main()
