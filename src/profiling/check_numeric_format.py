
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "new-sekolah-murid-guru-dan-rasio-murid-guru-menurut-jenjang-pendidikan-per-kecamatan.csv"
)

REPORT_FILE = PROJECT_ROOT / "reports" / "numeric_format_check.txt"

LEVELS = ["sd", "smp", "mi", "mts"]


def main():

    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    # Membaca seluruh nilai sebagai teks agar format asli terjaga
    df = pd.read_csv(
        DATA_FILE,
        sep=";",
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig"
    )

    report = []

    def add(text=""):
        report.append(str(text))

    add("=" * 65)
    add("EDUBALANCE - RAW NUMERIC FORMAT CHECK")
    add("=" * 65)

    for level in LEVELS:

        student_col = f"{level}_murid"
        teacher_col = f"{level}_guru"
        ratio_col = f"{level}_rasio"

        add(f"\nJENJANG: {level.upper()}")

        # Memeriksa nilai jumlah murid yang mengandung titik
        dot_mask = df[student_col].str.contains(
            ".", regex=False
        )

        add(
            "Jumlah nilai murid dengan tanda titik: "
            f"{dot_mask.sum()}"
        )

        if dot_mask.any():

            examples = df.loc[
                dot_mask,
                [
                    "kecamatan",
                    "periode",
                    "tahun",
                    student_col
                ]
            ]

            add("Contoh nilai asli:")
            add(examples.head(10).to_string(index=False))

        # Memeriksa nilai rasio yang berpotensi tidak wajar
        ratio = pd.to_numeric(
            df[ratio_col],
            errors="coerce"
        )

        high_ratio = ratio > 100

        add(
            "Jumlah rasio dengan nilai di atas 100: "
            f"{high_ratio.sum()}"
        )

        if high_ratio.any():

            examples = df.loc[
                high_ratio,
                [
                    "kecamatan",
                    "periode",
                    "tahun",
                    student_col,
                    teacher_col,
                    ratio_col
                ]
            ]

            add("Contoh nilai yang perlu ditelusuri:")
            add(examples.head(5).to_string(index=False))

        # Membandingkan rasio dengan interpretasi sementara:
        # titik pada jumlah murid dihapus sebagai dugaan
        # pemisah ribuan, bukan langsung diterapkan ke data utama.
        student_candidate = pd.to_numeric(
            df[student_col].str.replace(
                ".", "",
                regex=False
            ),
            errors="coerce"
        )

        teachers = pd.to_numeric(
            df[teacher_col],
            errors="coerce"
        )

        calculated = student_candidate.div(
            teachers.where(teachers > 0)
        )

        valid = (
            calculated.notna()
            & ratio.notna()
            & (calculated > 0)
        )

        difference = (
            (ratio[valid] - calculated[valid]).abs()
            / calculated[valid]
            * 100
        )

        add(
            "Jumlah perbedaan rasio di atas 5% "
            "setelah interpretasi kandidat: "
            f"{(difference > 5).sum()}"
        )

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n".join(report))
    print("\nLaporan tersimpan di:")
    print(REPORT_FILE)


if __name__ == "__main__":
    main()
