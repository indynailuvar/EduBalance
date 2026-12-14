
import os
from pathlib import Path

import pandas as pd


# =====================================================
# PROJECT CONFIGURATION
# =====================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_REJECTED_FILE = (
    PROJECT_ROOT
    / "data"
    / "quarantine"
    / "validation_rejected.csv"
)

# Environment variable hanya digunakan untuk pengujian.
# Secara normal script membaca file hasil validasi utama.
REJECTED_FILE = Path(
    os.getenv(
        "EDUBALANCE_REJECTED_FILE",
        str(DEFAULT_REJECTED_FILE)
    )
)


# =====================================================
# QUALITY GATE
# =====================================================

def main():

    print("\n" + "=" * 60)
    print("EDUBALANCE - VALIDATION QUALITY GATE")
    print("=" * 60)

    # Memastikan file hasil validasi tersedia
    if not REJECTED_FILE.exists():
        raise FileNotFoundError(
            f"File REJECTED tidak ditemukan: {REJECTED_FILE}"
        )

    # Membaca data REJECTED
    rejected_df = pd.read_csv(
        REJECTED_FILE,
        sep=";",
        dtype=str
    )

    rejected_count = len(rejected_df)

    print(f"Rejected file : {REJECTED_FILE}")
    print(f"Rejected rows : {rejected_count}")

    # Menghentikan pipeline jika ada data REJECTED
    if rejected_count > 0:

        print("\nQUALITY GATE FAILED")
        print(
            f"Ditemukan {rejected_count} data REJECTED."
        )
        print(
            "Pipeline dihentikan sebelum proses cleaning."
        )

        raise SystemExit(1)

    # Jika tidak ada data REJECTED
    print("\nQUALITY GATE PASSED")
    print(
        "Tidak ditemukan data REJECTED."
    )
    print(
        "Pipeline dapat melanjutkan ke proses berikutnya."
    )

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
