
from pathlib import Path

import duckdb
import pandas as pd


# ============================================================
# EDUBALANCE - ANALYTICAL STORAGE
# Build DuckDB Database and Star Schema
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "education_cleaned_long.csv"
)

DB_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "edubalance.duckdb"
)

REPORT_FILE = (
    PROJECT_ROOT
    / "reports"
    / "analytical_storage_report.txt"
)

MONTH_ORDER = {
    "Januari": 1,
    "Februari": 2,
    "Maret": 3,
    "April": 4,
    "Mei": 5,
    "Juni": 6,
    "Juli": 7,
    "Agustus": 8,
    "September": 9,
    "Oktober": 10,
    "November": 11,
    "Desember": 12,
}

LOCATION_COLUMNS = [
    "kode_provinsi",
    "nama_provinsi",
    "kode_kota",
    "nama_kota",
    "kode_kecamatan_kemendagri",
    "kode_kecamatan_bps",
    "kecamatan_bersih",
]

REQUIRED_COLUMNS = [
    "source_row_number",
    "kode_kecamatan_bps",
    "periode",
    "tahun",
    "jenjang_pendidikan_kode",
    "jenjang_pendidikan",
    "jenjang_urutan",
    "jumlah_sekolah",
    "jumlah_murid",
    "jumlah_guru",
    "rasio_murid_guru_sumber",
    "rasio_murid_guru_hitung",
] + LOCATION_COLUMNS


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def to_python_value(value):
    """Mengubah nilai Pandas/Numpy menjadi nilai Python biasa."""

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def insert_dataframe(con, table_name, columns, dataframe):
    """Memasukkan isi DataFrame ke tabel DuckDB."""

    placeholders = ", ".join(["?"] * len(columns))
    column_names = ", ".join(columns)

    query = (
        f"INSERT INTO {table_name} "
        f"({column_names}) VALUES ({placeholders})"
    )

    records = [
        tuple(to_python_value(value) for value in row)
        for row in dataframe[columns].itertuples(
            index=False,
            name=None,
        )
    ]

    if records:
        con.executemany(query, records)


def validate_input(df):
    """Memeriksa struktur dan kunci dataset sebelum dimuat."""

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Kolom wajib tidak ditemukan: {missing}"
        )

    if df.empty:
        raise ValueError("Dataset hasil transformasi kosong.")

    key_columns = [
        "kode_kecamatan_bps",
        "periode",
        "tahun",
        "jenjang_pendidikan_kode",
    ]

    if df[key_columns].isna().any().any():
        raise ValueError(
            "Terdapat nilai kosong pada kunci data."
        )

    if df.duplicated(subset=key_columns).any():
        raise ValueError(
            "Ditemukan kombinasi kunci data duplikat."
        )

    for column in LOCATION_COLUMNS:
        if df[column].isna().any():
            raise ValueError(
                f"Terdapat nilai kosong pada {column}."
            )

    unknown_months = set(df["periode"].unique()) - set(
        MONTH_ORDER
    )

    if unknown_months:
        raise ValueError(
            f"Periode tidak dikenali: {unknown_months}"
        )


# ============================================================
# PREPARE DIMENSION TABLES
# ============================================================

def build_dimensions(df):

    # DIM_LOCATION
    location_columns = [
        "kode_provinsi",
        "nama_provinsi",
        "kode_kota",
        "nama_kota",
        "kode_kecamatan_kemendagri",
        "kode_kecamatan_bps",
        "kecamatan_bersih",
    ]

    dim_location = (
        df[location_columns]
        .drop_duplicates()
        .copy()
    )

    if dim_location["kode_kecamatan_bps"].duplicated().any():
        raise ValueError(
            "Satu kode kecamatan memiliki lebih dari satu identitas lokasi."
        )

    # Kode wilayah merupakan identitas, bukan ukuran numerik.
    code_columns = [
        "kode_provinsi",
        "kode_kota",
        "kode_kecamatan_kemendagri",
        "kode_kecamatan_bps",
    ]

    for column in code_columns:
        dim_location[column] = (
            dim_location[column].astype("string")
        )

    dim_location = dim_location.sort_values(
        "kode_kecamatan_bps"
    ).reset_index(drop=True)

    dim_location.insert(
        0,
        "location_key",
        range(1, len(dim_location) + 1),
    )

    dim_location = dim_location.rename(
        columns={
            "kecamatan_bersih": "nama_kecamatan"
        }
    )

    # DIM_TIME
    dim_time = (
        df[["tahun", "periode"]]
        .drop_duplicates()
        .copy()
    )

    dim_time["urutan_bulan"] = (
        dim_time["periode"].map(MONTH_ORDER)
    )

    dim_time = dim_time.sort_values(
        ["tahun", "urutan_bulan"]
    ).reset_index(drop=True)

    dim_time.insert(
        0,
        "time_key",
        range(1, len(dim_time) + 1),
    )

    dim_time["tahun"] = dim_time["tahun"].astype(int)
    dim_time["urutan_bulan"] = (
        dim_time["urutan_bulan"].astype(int)
    )

    # DIM_EDUCATION_LEVEL
    dim_education = (
        df[
            [
                "jenjang_pendidikan_kode",
                "jenjang_pendidikan",
                "jenjang_urutan",
            ]
        ]
        .drop_duplicates()
        .copy()
    )

    if dim_education["jenjang_pendidikan_kode"].duplicated().any():
        raise ValueError(
            "Kode jenjang memiliki lebih dari satu identitas."
        )

    dim_education = dim_education.sort_values(
        "jenjang_urutan"
    ).reset_index(drop=True)

    dim_education.insert(
        0,
        "education_key",
        range(1, len(dim_education) + 1),
    )

    return dim_location, dim_time, dim_education


# ============================================================
# PREPARE FACT TABLE
# ============================================================

def build_fact_table(
    df,
    dim_location,
    dim_time,
    dim_education,
):

    fact = df[
        [
            "source_row_number",
            "kode_kecamatan_bps",
            "periode",
            "tahun",
            "jenjang_pendidikan_kode",
            "jumlah_sekolah",
            "jumlah_murid",
            "jumlah_guru",
            "rasio_murid_guru_sumber",
            "rasio_murid_guru_hitung",
        ]
    ].copy()

    # Membuat mapping natural key ke surrogate key
    location_map = dict(
        zip(
            dim_location["kode_kecamatan_bps"],
            dim_location["location_key"],
        )
    )

    time_map = {
        (int(row.tahun), row.periode): int(row.time_key)
        for row in dim_time.itertuples()
    }

    education_map = dict(
        zip(
            dim_education["jenjang_pendidikan_kode"],
            dim_education["education_key"],
        )
    )

    # Menghubungkan data ke tiga dimensi
    fact["location_key"] = (
        fact["kode_kecamatan_bps"]
        .astype("string")
        .map(location_map)
    )

    fact["time_key"] = [
        time_map.get((int(year), period))
        for year, period in zip(
            fact["tahun"],
            fact["periode"],
        )
    ]

    fact["education_key"] = (
        fact["jenjang_pendidikan_kode"]
        .map(education_map)
    )

    foreign_keys = [
        "location_key",
        "time_key",
        "education_key",
    ]

    if fact[foreign_keys].isna().any().any():
        raise ValueError(
            "Terdapat foreign key yang tidak berhasil dipetakan."
        )

    # Memastikan kolom jumlah pendidikan merupakan bilangan bulat
    count_columns = [
        "jumlah_sekolah",
        "jumlah_murid",
        "jumlah_guru",
    ]

    for column in count_columns:
        numeric = pd.to_numeric(
            fact[column],
            errors="coerce",
        )

        invalid = fact[column].notna() & numeric.isna()

        if invalid.any():
            raise ValueError(
                f"Nilai nonnumerik ditemukan pada {column}."
            )

        if (numeric.dropna() % 1 != 0).any():
            raise ValueError(
                f"Nilai desimal tidak valid pada {column}."
            )

        fact[column] = numeric.astype("Int64")

    fact["source_row_number"] = (
        fact["source_row_number"].astype(int)
    )

    ratio_columns = [
        "rasio_murid_guru_sumber",
        "rasio_murid_guru_hitung",
    ]

    for column in ratio_columns:
        fact[column] = pd.to_numeric(
            fact[column],
            errors="raise",
        )

    # Menentukan ID unik setiap baris fakta
    fact = fact.sort_values(
        ["location_key", "time_key", "education_key"]
    ).reset_index(drop=True)

    fact.insert(
        0,
        "fact_id",
        range(1, len(fact) + 1),
    )

    fact = fact[
        [
            "fact_id",
            "source_row_number",
            "location_key",
            "time_key",
            "education_key",
            "jumlah_sekolah",
            "jumlah_murid",
            "jumlah_guru",
            "rasio_murid_guru_sumber",
            "rasio_murid_guru_hitung",
        ]
    ]

    return fact


# ============================================================
# CREATE DATABASE SCHEMA
# ============================================================

def create_schema(con):

    # Menghapus tabel lama agar proses rebuild dapat dijalankan ulang.
    # Tabel fakta dihapus terlebih dahulu karena bergantung pada dimensi.

    con.execute("DROP TABLE IF EXISTS fact_education")
    con.execute("DROP TABLE IF EXISTS dim_location")
    con.execute("DROP TABLE IF EXISTS dim_time")
    con.execute("DROP TABLE IF EXISTS dim_education_level")

    con.execute("""
        CREATE TABLE dim_location (
            location_key INTEGER PRIMARY KEY,
            kode_provinsi VARCHAR NOT NULL,
            nama_provinsi VARCHAR NOT NULL,
            kode_kota VARCHAR NOT NULL,
            nama_kota VARCHAR NOT NULL,
            kode_kecamatan_kemendagri VARCHAR NOT NULL,
            kode_kecamatan_bps VARCHAR NOT NULL UNIQUE,
            nama_kecamatan VARCHAR NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE dim_time (
            time_key INTEGER PRIMARY KEY,
            tahun INTEGER NOT NULL,
            periode VARCHAR NOT NULL,
            urutan_bulan INTEGER NOT NULL,
            UNIQUE (tahun, periode)
        )
    """)

    con.execute("""
        CREATE TABLE dim_education_level (
            education_key INTEGER PRIMARY KEY,
            jenjang_pendidikan_kode VARCHAR NOT NULL UNIQUE,
            jenjang_pendidikan VARCHAR NOT NULL,
            jenjang_urutan INTEGER NOT NULL UNIQUE
        )
    """)

    con.execute("""
        CREATE TABLE fact_education (
            fact_id BIGINT PRIMARY KEY,
            source_row_number INTEGER NOT NULL,
            location_key INTEGER NOT NULL,
            time_key INTEGER NOT NULL,
            education_key INTEGER NOT NULL,

            jumlah_sekolah BIGINT,
            jumlah_murid BIGINT,
            jumlah_guru BIGINT,

            rasio_murid_guru_sumber DOUBLE,
            rasio_murid_guru_hitung DOUBLE,

            UNIQUE (
                location_key,
                time_key,
                education_key
            ),

            FOREIGN KEY (location_key)
                REFERENCES dim_location(location_key),

            FOREIGN KEY (time_key)
                REFERENCES dim_time(time_key),

            FOREIGN KEY (education_key)
                REFERENCES dim_education_level(education_key)
        )
    """)


# ============================================================
# DATABASE VERIFICATION
# ============================================================

def verify_database(con):

    expected = {
        "dim_location": 31,
        "dim_time": 59,
        "dim_education_level": 4,
        "fact_education": 7316,
    }

    results = []

    print("\n" + "=" * 65)
    print("ANALYTICAL STORAGE VERIFICATION")
    print("=" * 65)

    for table_name, expected_count in expected.items():

        actual_count = con.execute(
            f"SELECT COUNT(*) FROM {table_name}"
        ).fetchone()[0]

        passed = actual_count == expected_count

        status = "PASS" if passed else "FAIL"

        print(
            f"{status}: {table_name} "
            f"({actual_count}/{expected_count} baris)"
        )

        results.append(passed)

    # Memeriksa orphan foreign key
    orphan_count = con.execute("""
        SELECT COUNT(*)
        FROM fact_education f
        LEFT JOIN dim_location l
            ON f.location_key = l.location_key
        LEFT JOIN dim_time t
            ON f.time_key = t.time_key
        LEFT JOIN dim_education_level e
            ON f.education_key = e.education_key
        WHERE
            l.location_key IS NULL
            OR t.time_key IS NULL
            OR e.education_key IS NULL
    """).fetchone()[0]

    print(
        f"{'PASS' if orphan_count == 0 else 'FAIL'}: "
        f"Relasi foreign key ({orphan_count} data tanpa pasangan)"
    )

    results.append(orphan_count == 0)

    # Memeriksa duplikasi kombinasi kunci fakta
    duplicate_count = con.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT
                location_key,
                time_key,
                education_key
            FROM fact_education
            GROUP BY
                location_key,
                time_key,
                education_key
            HAVING COUNT(*) > 1
        ) duplicates
    """).fetchone()[0]

    print(
        f"{'PASS' if duplicate_count == 0 else 'FAIL'}: "
        f"Keunikan kombinasi kunci fakta ({duplicate_count} duplikat)"
    )

    results.append(duplicate_count == 0)

    return all(results), expected


# ============================================================
# MAIN EXECUTION
# ============================================================

def main():

    print("=" * 65)
    print("EDUBALANCE - BUILD ANALYTICAL STORAGE")
    print("=" * 65)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {INPUT_FILE}"
        )

    # Membaca dataset hasil transformasi
    df = pd.read_csv(
        INPUT_FILE,
        sep=";",
        encoding="utf-8",
    )

    print(f"\nDataset input: {len(df)} baris")

    # Validasi input
    validate_input(df)

    # Menyiapkan tiga tabel dimensi
    dim_location, dim_time, dim_education = (
        build_dimensions(df)
    )

    # Menyiapkan tabel fakta
    fact = build_fact_table(
        df,
        dim_location,
        dim_time,
        dim_education,
    )

    # Membuat direktori output
    DB_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    con = duckdb.connect(str(DB_FILE))

    try:
        con.execute("BEGIN TRANSACTION")

        # Membuat struktur Star Schema
        create_schema(con)

        # Memuat tiga tabel dimensi
        insert_dataframe(
            con,
            "dim_location",
            list(dim_location.columns),
            dim_location,
        )

        insert_dataframe(
            con,
            "dim_time",
            list(dim_time.columns),
            dim_time,
        )

        insert_dataframe(
            con,
            "dim_education_level",
            list(dim_education.columns),
            dim_education,
        )

        # Memuat tabel fakta
        insert_dataframe(
            con,
            "fact_education",
            list(fact.columns),
            fact,
        )

        # Memeriksa hasil pemuatan sebelum commit
        verification_passed, counts = verify_database(con)

        if not verification_passed:
            raise RuntimeError(
                "Verifikasi database gagal."
            )

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.close()

    # Membuat laporan
    report_lines = [
        "EDUBALANCE - ANALYTICAL STORAGE REPORT",
        "=" * 60,
        "",
        f"Database: {DB_FILE}",
        "",
        "JUMLAH BARIS SETIAP TABEL:",
    ]

    for table_name, count in counts.items():
        report_lines.append(
            f"- {table_name}: {count}"
        )

    report_lines.extend([
        "",
        "MODEL DATA: STAR SCHEMA",
        "Tabel dimensi: 3",
        "Tabel fakta: 1",
        "",
        "STATUS: ANALYTICAL STORAGE BERHASIL",
    ])

    REPORT_FILE.write_text(
        "\n".join(report_lines),
        encoding="utf-8",
    )

    print("\n" + "=" * 65)
    print("DATABASE BERHASIL DIBANGUN")
    print("=" * 65)

    print(f"Database : {DB_FILE}")
    print(f"Laporan  : {REPORT_FILE}")


if __name__ == "__main__":
    main()
