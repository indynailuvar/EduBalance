from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = PROJECT_ROOT / "data" / "processed" / "edubalance.duckdb"
DEFAULT_OUTPUT = PROJECT_ROOT / "reports" / "education_analysis"

REQUIRED_COLUMNS = {
    "kode_kecamatan_bps",
    "nama_kecamatan",
    "tahun",
    "periode",
    "urutan_bulan",
    "jenjang_pendidikan_kode",
    "jenjang_pendidikan",
    "jenjang_urutan",
    "jumlah_sekolah",
    "jumlah_murid",
    "jumlah_guru",
    "rasio_murid_guru_sumber",
    "rasio_murid_guru_hitung",
}

COUNT_COLUMNS = ["jumlah_sekolah", "jumlah_murid", "jumlah_guru"]
RATIO_COLUMNS = ["rasio_murid_guru_sumber", "rasio_murid_guru_hitung"]
MONTH_NAMES = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Analisis statistik data pendidikan EduBalance dari DuckDB. "
            "Script menghasilkan tabel analisis, grafik, dan laporan Markdown."
        )
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help="Lokasi database DuckDB (default: data/processed/edubalance.duckdb).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Folder keluaran analisis (default: reports/education_analysis).",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=5,
        help="Jumlah kecamatan teratas/terbawah yang ditampilkan pada laporan.",
    )
    return parser.parse_args()


def load_fact_data(database_path: Path) -> pd.DataFrame:
    """Membaca fact table dan dimensi tanpa mengubah database sumber."""
    if not database_path.is_file():
        raise FileNotFoundError(
            f"Database DuckDB tidak ditemukan: {database_path}"
        )

    query = """
        SELECT
            l.kode_kecamatan_bps,
            l.nama_kecamatan,
            t.tahun,
            t.periode,
            t.urutan_bulan,
            e.jenjang_pendidikan_kode,
            e.jenjang_pendidikan,
            e.jenjang_urutan,
            f.jumlah_sekolah,
            f.jumlah_murid,
            f.jumlah_guru,
            f.rasio_murid_guru_sumber,
            f.rasio_murid_guru_hitung
        FROM fact_education AS f
        INNER JOIN dim_location AS l
            ON f.location_key = l.location_key
        INNER JOIN dim_time AS t
            ON f.time_key = t.time_key
        INNER JOIN dim_education_level AS e
            ON f.education_key = e.education_key
        ORDER BY
            t.tahun,
            t.urutan_bulan,
            l.nama_kecamatan,
            e.jenjang_urutan
    """

    with duckdb.connect(str(database_path), read_only=True) as connection:
        table_count = connection.execute(
            "SELECT COUNT(*) FROM fact_education"
        ).fetchone()[0]
        data = connection.execute(query).df()

    if len(data) != table_count:
        raise ValueError(
            "Jumlah baris hasil JOIN dimensi tidak sama dengan fact_education. "
            f"Fact table: {table_count:,}; hasil JOIN: {len(data):,}. "
            "Periksa relasi foreign key pada database."
        )

    return data


def validate_analysis_data(data: pd.DataFrame) -> pd.DataFrame:
    missing_columns = sorted(REQUIRED_COLUMNS - set(data.columns))
    if missing_columns:
        raise ValueError(
            f"Kolom wajib untuk analisis tidak tersedia: {missing_columns}"
        )
    if data.empty:
        raise ValueError("Fact table kosong; analisis tidak dapat dilakukan.")

    result = data.copy()
    numeric_columns = [
        "tahun",
        "urutan_bulan",
        "jenjang_urutan",
        *COUNT_COLUMNS,
        *RATIO_COLUMNS,
    ]
    for column in numeric_columns:
        result[column] = pd.to_numeric(result[column], errors="coerce")

    if result[["tahun", "urutan_bulan", "jenjang_urutan"]].isna().any().any():
        raise ValueError("Ditemukan tahun, bulan, atau urutan jenjang yang kosong.")

    if not result["urutan_bulan"].between(1, 12).all():
        raise ValueError("Terdapat urutan bulan di luar rentang 1 sampai 12.")

    return result


def build_overview(data: pd.DataFrame) -> pd.DataFrame:
    period_count = data[["tahun", "urutan_bulan"]].drop_duplicates().shape[0]
    overview = {
        "jumlah_baris_fact": len(data),
        "jumlah_kecamatan": data["kode_kecamatan_bps"].nunique(),
        "jumlah_periode_bulanan": period_count,
        "jumlah_jenjang": data["jenjang_pendidikan_kode"].nunique(),
        "tahun_awal": int(data["tahun"].min()),
        "tahun_akhir": int(data["tahun"].max()),
        "rasio_hitung_tersedia": int(data["rasio_murid_guru_hitung"].notna().sum()),
        "rasio_sumber_tersedia": int(data["rasio_murid_guru_sumber"].notna().sum()),
    }
    return pd.DataFrame([overview])


def build_quality_summary(data: pd.DataFrame) -> pd.DataFrame:
    keys = [
        "kode_kecamatan_bps",
        "tahun",
        "urutan_bulan",
        "jenjang_pendidikan_kode",
    ]
    duplicate_rows = int(data.duplicated(subset=keys, keep=False).sum())
    metrics: list[dict[str, object]] = [
        {
            "pemeriksaan": "Baris fact table",
            "jumlah": len(data),
            "keterangan": "Jumlah observasi pada fact_education.",
        },
        {
            "pemeriksaan": "Duplikasi grain",
            "jumlah": duplicate_rows,
            "keterangan": "Baris yang mengulang kombinasi kecamatan, waktu, dan jenjang.",
        },
    ]

    for column in [*COUNT_COLUMNS, *RATIO_COLUMNS]:
        metrics.append(
            {
                "pemeriksaan": f"Missing - {column}",
                "jumlah": int(data[column].isna().sum()),
                "keterangan": "Jumlah nilai kosong pada kolom terkait.",
            }
        )

    for column in COUNT_COLUMNS:
        metrics.extend(
            [
                {
                    "pemeriksaan": f"Nilai nol - {column}",
                    "jumlah": int(data[column].eq(0).sum()),
                    "keterangan": "Nol dipertahankan sebagai nilai, bukan otomatis dianggap missing.",
                },
                {
                    "pemeriksaan": f"Nilai negatif - {column}",
                    "jumlah": int(data[column].lt(0).sum()),
                    "keterangan": "Nilai negatif perlu diperiksa terhadap aturan data contract.",
                },
            ]
        )

    positive_students_zero_teachers = (
        data["jumlah_murid"].gt(0) & data["jumlah_guru"].eq(0)
    ).sum()
    metrics.append(
        {
            "pemeriksaan": "Murid positif dengan guru nol",
            "jumlah": int(positive_students_zero_teachers),
            "keterangan": "Kondisi khusus; rasio hitung tidak dapat ditentukan jika guru nol.",
        }
    )
    return pd.DataFrame(metrics)


def build_period_coverage(data: pd.DataFrame) -> pd.DataFrame:
    periods = data[["tahun", "urutan_bulan", "periode"]].drop_duplicates()
    rows: list[dict[str, object]] = []

    for year in sorted(periods["tahun"].unique()):
        available = set(
            periods.loc[periods["tahun"].eq(year), "urutan_bulan"].astype(int)
        )
        missing = [month for month in range(1, 13) if month not in available]
        rows.append(
            {
                "tahun": int(year),
                "bulan_tersedia": len(available),
                "bulan_tidak_tersedia": len(missing),
                "periode_tidak_tersedia": ", ".join(
                    MONTH_NAMES[month] for month in missing
                ),
            }
        )
    return pd.DataFrame(rows)


def build_education_summary(data: pd.DataFrame) -> pd.DataFrame:
    summary = (
        data.groupby(
            ["jenjang_pendidikan_kode", "jenjang_pendidikan", "jenjang_urutan"],
            as_index=False,
        )
        .agg(
            jumlah_observasi=("rasio_murid_guru_hitung", "size"),
            rasio_valid=("rasio_murid_guru_hitung", "count"),
            rata_rata_rasio_distrik_bulan=("rasio_murid_guru_hitung", "mean"),
            median_rasio=("rasio_murid_guru_hitung", "median"),
            standar_deviasi=("rasio_murid_guru_hitung", "std"),
            minimum_rasio=("rasio_murid_guru_hitung", "min"),
            maksimum_rasio=("rasio_murid_guru_hitung", "max"),
        )
        .sort_values("jenjang_urutan")
    )
    return summary


def build_monthly_and_annual_trend(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    group_columns = [
        "tahun",
        "urutan_bulan",
        "periode",
        "jenjang_pendidikan_kode",
        "jenjang_pendidikan",
        "jenjang_urutan",
    ]
    monthly = (
        data.groupby(group_columns, as_index=False)
        .agg(
            jumlah_murid=("jumlah_murid", lambda values: values.sum(min_count=1)),
            jumlah_guru=("jumlah_guru", lambda values: values.sum(min_count=1)),
            jumlah_kecamatan=("kode_kecamatan_bps", "nunique"),
        )
        .sort_values(["tahun", "urutan_bulan", "jenjang_urutan"])
    )
    monthly["rasio_agregat_bulanan"] = (
        monthly["jumlah_murid"] / monthly["jumlah_guru"]
    ).where(monthly["jumlah_guru"].gt(0))

    annual = (
        monthly.groupby(
            ["tahun", "jenjang_pendidikan_kode", "jenjang_pendidikan", "jenjang_urutan"],
            as_index=False,
        )
        .agg(
            bulan_dengan_rasio_valid=("rasio_agregat_bulanan", "count"),
            rata_rata_rasio_agregat_bulanan=("rasio_agregat_bulanan", "mean"),
            median_rasio_agregat_bulanan=("rasio_agregat_bulanan", "median"),
            minimum_rasio_agregat_bulanan=("rasio_agregat_bulanan", "min"),
            maksimum_rasio_agregat_bulanan=("rasio_agregat_bulanan", "max"),
        )
        .sort_values(["tahun", "jenjang_urutan"])
    )
    return monthly, annual


def build_latest_snapshot(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    latest = data[["tahun", "urutan_bulan"]].drop_duplicates().sort_values(
        ["tahun", "urutan_bulan"]
    ).iloc[-1]
    year = int(latest["tahun"])
    month = int(latest["urutan_bulan"])
    latest_data = data.loc[
        data["tahun"].eq(year) & data["urutan_bulan"].eq(month)
    ].copy()

    latest_data["peringkat_rasio_dalam_jenjang"] = (
        latest_data.groupby("jenjang_pendidikan_kode")["rasio_murid_guru_hitung"]
        .rank(method="min", ascending=False)
    )
    latest_data = latest_data.sort_values(
        ["jenjang_urutan", "peringkat_rasio_dalam_jenjang", "nama_kecamatan"]
    )

    city_rows: list[dict[str, object]] = []
    for (code, name, order), group in latest_data.groupby(
        ["jenjang_pendidikan_kode", "jenjang_pendidikan", "jenjang_urutan"]
    ):
        total_students = group["jumlah_murid"].sum(min_count=1)
        total_teachers = group["jumlah_guru"].sum(min_count=1)
        aggregate_ratio = (
            total_students / total_teachers
            if pd.notna(total_teachers) and total_teachers > 0
            else np.nan
        )
        city_rows.append(
            {
                "tahun": year,
                "periode": MONTH_NAMES[month],
                "jenjang_pendidikan_kode": code,
                "jenjang_pendidikan": name,
                "jenjang_urutan": int(order),
                "jumlah_kecamatan": group["kode_kecamatan_bps"].nunique(),
                "total_murid_observasi": total_students,
                "total_guru_observasi": total_teachers,
                "rasio_agregat_kota": aggregate_ratio,
                "rata_rata_rasio_kecamatan": group[
                    "rasio_murid_guru_hitung"
                ].mean(),
            }
        )

    latest_city = pd.DataFrame(city_rows).sort_values("jenjang_urutan")
    return latest_data, latest_city


def build_district_average(data: pd.DataFrame) -> pd.DataFrame:
    result = (
        data.groupby(
            [
                "kode_kecamatan_bps",
                "nama_kecamatan",
                "jenjang_pendidikan_kode",
                "jenjang_pendidikan",
                "jenjang_urutan",
            ],
            as_index=False,
        )
        .agg(
            jumlah_periode_valid=("rasio_murid_guru_hitung", "count"),
            rata_rata_rasio_periode=("rasio_murid_guru_hitung", "mean"),
            median_rasio_periode=("rasio_murid_guru_hitung", "median"),
            standar_deviasi_rasio=("rasio_murid_guru_hitung", "std"),
            rasio_terendah=("rasio_murid_guru_hitung", "min"),
            rasio_tertinggi=("rasio_murid_guru_hitung", "max"),
        )
    )
    result["peringkat_rata_rata_dalam_jenjang"] = (
        result.groupby("jenjang_pendidikan_kode")["rata_rata_rasio_periode"]
        .rank(method="min", ascending=False)
    )
    return result.sort_values(
        ["jenjang_urutan", "peringkat_rata_rata_dalam_jenjang"]
    )


def save_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def create_charts(
    data: pd.DataFrame,
    monthly: pd.DataFrame,
    latest_district: pd.DataFrame,
    latest_city: pd.DataFrame,
    figure_dir: Path,
) -> list[Path]:
    figure_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []

    # 1. Tren rasio agregat bulanan per jenjang pendidikan.
    trend_path = figure_dir / "01_tren_rasio_bulanan_per_jenjang.png"
    fig, ax = plt.subplots(figsize=(12, 6))
    for level, group in monthly.groupby("jenjang_pendidikan"):
        dates = pd.to_datetime(
            group["tahun"].astype(int).astype(str)
            + "-"
            + group["urutan_bulan"].astype(int).astype(str).str.zfill(2)
            + "-01"
        )
        ax.plot(dates, group["rasio_agregat_bulanan"], marker="o", markersize=3, label=level)
    ax.set_title("Tren Rasio Murid-Guru Agregat per Bulan dan Jenjang")
    ax.set_xlabel("Periode")
    ax.set_ylabel("Total murid / total guru")
    ax.grid(True, alpha=0.3)
    ax.legend(title="Jenjang pendidikan")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(trend_path, dpi=160)
    plt.close(fig)
    outputs.append(trend_path)

    # 2. Perbandingan rasio agregat kota pada periode terbaru.
    level_path = figure_dir / "02_rasio_agregat_kota_per_jenjang_terbaru.png"
    fig, ax = plt.subplots(figsize=(9, 5))
    plot_data = latest_city.sort_values("rasio_agregat_kota", ascending=False)
    ax.bar(plot_data["jenjang_pendidikan"], plot_data["rasio_agregat_kota"])
    ax.set_title(
        "Rasio Murid-Guru Agregat Kota pada Periode Terbaru\n"
        f"{latest_city['periode'].iloc[0]} {int(latest_city['tahun'].iloc[0])}"
    )
    ax.set_xlabel("Jenjang pendidikan")
    ax.set_ylabel("Total murid / total guru")
    ax.tick_params(axis="x", rotation=15)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(level_path, dpi=160)
    plt.close(fig)
    outputs.append(level_path)

    # 3. Heatmap rasio kecamatan dan jenjang pada periode terbaru.
    heatmap_path = figure_dir / "03_heatmap_kecamatan_dan_jenjang.png"
    matrix = latest_district.pivot_table(
        index="nama_kecamatan",
        columns="jenjang_pendidikan",
        values="rasio_murid_guru_hitung",
        aggfunc="mean",
    ).sort_index()
    fig_height = max(8, len(matrix) * 0.28)
    fig, ax = plt.subplots(figsize=(10, fig_height))
    image = ax.imshow(matrix.to_numpy(dtype=float), aspect="auto")
    ax.set_title("Heatmap Rasio Murid-Guru per Kecamatan dan Jenjang\nPeriode Terbaru")
    ax.set_xlabel("Jenjang pendidikan")
    ax.set_ylabel("Kecamatan")
    ax.set_xticks(range(len(matrix.columns)), matrix.columns, rotation=15, ha="right")
    ax.set_yticks(range(len(matrix.index)), matrix.index)
    fig.colorbar(image, ax=ax, label="Rasio murid-guru")
    fig.tight_layout()
    fig.savefig(heatmap_path, dpi=160)
    plt.close(fig)
    outputs.append(heatmap_path)

    # 4. Distribusi rasio menurut jenjang sepanjang periode pengamatan.
    distribution_path = figure_dir / "04_distribusi_rasio_per_jenjang.png"
    levels = list(data["jenjang_pendidikan"].drop_duplicates())
    distributions = [
        data.loc[
            data["jenjang_pendidikan"].eq(level), "rasio_murid_guru_hitung"
        ].dropna().to_numpy()
        for level in levels
    ]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.boxplot(distributions, tick_labels=levels, showfliers=False)
    ax.set_title("Distribusi Rasio Murid-Guru per Jenjang (Tanpa Titik Pencilan pada Grafik)")
    ax.set_xlabel("Jenjang pendidikan")
    ax.set_ylabel("Rasio murid-guru hasil perhitungan")
    ax.grid(axis="y", alpha=0.3)
    ax.tick_params(axis="x", rotation=15)
    fig.tight_layout()
    fig.savefig(distribution_path, dpi=160)
    plt.close(fig)
    outputs.append(distribution_path)

    return outputs


def format_value(value: object) -> str:
    if pd.isna(value):
        return "-"
    if isinstance(value, (float, np.floating)):
        return f"{value:,.2f}"
    if isinstance(value, (int, np.integer)):
        integer_value = int(value)
        if 1900 <= integer_value <= 2100:
            return str(integer_value)
        return f"{integer_value:,}"
    return str(value).replace("|", "\\|").replace("\n", " ")


def markdown_table(frame: pd.DataFrame, columns: list[str] | None = None) -> str:
    selected = frame if columns is None else frame[columns]
    if selected.empty:
        return "_Tidak ada data untuk ditampilkan._"
    headers = [str(column) for column in selected.columns]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in selected.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(format_value(value) for value in row) + " |")
    return "\n".join(lines)


def write_report(
    output_path: Path,
    data: pd.DataFrame,
    overview: pd.DataFrame,
    quality: pd.DataFrame,
    coverage: pd.DataFrame,
    level_summary: pd.DataFrame,
    monthly: pd.DataFrame,
    annual: pd.DataFrame,
    latest_district: pd.DataFrame,
    latest_city: pd.DataFrame,
    district_average: pd.DataFrame,
    top_n: int,
) -> None:
    latest_year = int(latest_district["tahun"].iloc[0])
    latest_month = int(latest_district["urutan_bulan"].iloc[0])
    latest_label = f"{MONTH_NAMES[latest_month]} {latest_year}"
    top_level = level_summary.sort_values(
        "rata_rata_rasio_distrik_bulan", ascending=False
    ).iloc[0]

    trend_insights: list[str] = []
    for level in annual["jenjang_pendidikan"].drop_duplicates():
        level_trend = annual.loc[
            annual["jenjang_pendidikan"].eq(level)
        ].dropna(subset=["rata_rata_rasio_agregat_bulanan"]).sort_values("tahun")
        if len(level_trend) >= 2:
            first = level_trend.iloc[0]
            last = level_trend.iloc[-1]
            first_value = float(first["rata_rata_rasio_agregat_bulanan"])
            last_value = float(last["rata_rata_rasio_agregat_bulanan"])
            difference = last_value - first_value
            direction = "menurun" if difference < 0 else "meningkat" if difference > 0 else "relatif tetap"
            percentage = (
                difference / first_value * 100
                if first_value != 0
                else np.nan
            )
            trend_insights.append(
                f"- **{level}:** {direction} dari {format_value(first_value)} "
                f"({int(first['tahun'])}) menjadi {format_value(last_value)} "
                f"({int(last['tahun'])}); perubahan {format_value(percentage)}%."
            )

    top_sections: list[str] = []
    for level in latest_district["jenjang_pendidikan"].drop_duplicates():
        subset = latest_district.loc[
            latest_district["jenjang_pendidikan"].eq(level)
        ].dropna(subset=["rasio_murid_guru_hitung"])
        subset = subset.sort_values("rasio_murid_guru_hitung", ascending=False).head(top_n)
        if not subset.empty:
            top_sections.append(f"### {level}\n\n" + markdown_table(
                subset,
                ["nama_kecamatan", "jumlah_murid", "jumlah_guru", "rasio_murid_guru_hitung"],
            ))

    historical_sections: list[str] = []
    for level in district_average["jenjang_pendidikan"].drop_duplicates():
        subset = district_average.loc[
            district_average["jenjang_pendidikan"].eq(level)
        ].dropna(subset=["rata_rata_rasio_periode"])
        subset = subset.sort_values(
            "rata_rata_rasio_periode", ascending=False
        ).head(top_n)
        if not subset.empty:
            historical_sections.append(
                f"### {level}\n\n"
                + markdown_table(
                    subset,
                    [
                        "nama_kecamatan",
                        "jumlah_periode_valid",
                        "rata_rata_rasio_periode",
                        "median_rasio_periode",
                    ],
                )
            )

    latest_table = latest_city[
        [
            "jenjang_pendidikan",
            "jumlah_kecamatan",
            "total_murid_observasi",
            "total_guru_observasi",
            "rasio_agregat_kota",
        ]
    ]
    overview_table = overview.T.reset_index()
    overview_table.columns = ["indikator", "nilai"]

    report = f"""# Laporan Analisis Sains Data EduBalance

## 1. Tujuan dan pertanyaan analitik

Analisis ini menggunakan data pada `fact_education` dan tabel dimensi DuckDB untuk menjawab pertanyaan:

**Bagaimana perkembangan dan perbedaan rasio murid terhadap guru berdasarkan kecamatan dan jenjang pendidikan di Kota Surabaya selama periode data yang tersedia (2022–2026 pada snapshot proyek)?**

Analisis menggunakan statistik deskriptif, perbandingan antarjenjang dan kecamatan, serta tren bulanan. Analisis ini tidak dimaksudkan untuk menyimpulkan hubungan sebab-akibat atau mengukur kualitas pendidikan secara langsung.

## 2. Cakupan data yang dibaca

{markdown_table(overview_table)}

Database dibaca dalam mode read-only. Data diambil melalui JOIN `fact_education`, `dim_location`, `dim_time`, dan `dim_education_level`. Jumlah baris hasil JOIN diperiksa agar sama dengan jumlah baris pada fact table.

## 3. Pemeriksaan kualitas data untuk analisis

{markdown_table(quality)}

Ringkasan ketersediaan periode:

{markdown_table(coverage)}

Nilai nol dipertahankan sebagai nilai. Rasio yang tidak dapat dihitung, misalnya ketika jumlah guru nol atau data jumlah tidak tersedia, tidak dipaksakan menjadi nol.

## 4. Statistik deskriptif menurut jenjang pendidikan

Rata-rata pada tabel berikut adalah rata-rata rasio hasil perhitungan pada seluruh observasi kecamatan-bulan yang tersedia, bukan rasio agregat seluruh Kota Surabaya.

{markdown_table(level_summary, ["jenjang_pendidikan", "jumlah_observasi", "rasio_valid", "rata_rata_rasio_distrik_bulan", "median_rasio", "standar_deviasi", "minimum_rasio", "maksimum_rasio"])}

Berdasarkan definisi tersebut, jenjang dengan rata-rata rasio kecamatan-bulan tertinggi pada seluruh periode adalah **{top_level['jenjang_pendidikan']}**, dengan rata-rata **{format_value(top_level['rata_rata_rasio_distrik_bulan'])}**. Temuan ini menunjukkan perbedaan rasio murid-guru pada data yang diamati; bukan penilaian langsung terhadap mutu pembelajaran atau kinerja guru.

## 5. Tren bulanan dan tahunan

Rasio agregat bulanan dihitung dengan rumus:

`total jumlah murid pada bulan tersebut / total jumlah guru pada bulan tersebut`

Rasio tahunan pada tabel adalah rata-rata dari rasio agregat bulanan pada tahun terkait. Kolom `bulan_dengan_rasio_valid` menghitung bulan yang rasio agregatnya dapat dihitung; nilainya dapat lebih rendah daripada jumlah bulan yang tersedia apabila total guru pada bulan tersebut nol atau tidak tersedia. Ketersediaan bulan sumber ditampilkan terpisah pada tabel cakupan periode.

{markdown_table(annual, ["tahun", "jenjang_pendidikan", "bulan_dengan_rasio_valid", "rata_rata_rasio_agregat_bulanan", "median_rasio_agregat_bulanan", "minimum_rasio_agregat_bulanan", "maksimum_rasio_agregat_bulanan"])}

Grafik tren bulanan: `figures/01_tren_rasio_bulanan_per_jenjang.png`.

## 6. Perubahan rasio antara tahun awal dan akhir

Perubahan berikut membandingkan rata-rata rasio agregat bulanan pada tahun paling awal dan paling akhir yang tersedia untuk setiap jenjang. Angka persentase merupakan perubahan deskriptif, bukan bukti penyebab perubahan.

{chr(10).join(trend_insights) if trend_insights else "Belum tersedia cukup tahun untuk membandingkan tren."}

## 7. Perbandingan pada periode terbaru

Periode terbaru yang tersedia pada database adalah **{latest_label}**. Rasio agregat kota dihitung dari total murid dibagi total guru pada periode dan jenjang yang sama.

{markdown_table(latest_table)}

Grafik perbandingan jenjang: `figures/02_rasio_agregat_kota_per_jenjang_terbaru.png`.

## 8. Kecamatan dengan rasio tertinggi pada periode terbaru

{chr(10).join(top_sections)}

Daftar ini merupakan peringkat berdasarkan rasio hasil perhitungan pada periode terbaru yang tersedia. Rasio lebih tinggi berarti jumlah murid per guru lebih besar pada observasi tersebut. Nilai ini perlu dibaca bersama konteks jumlah sekolah, karakteristik jenjang, dan kelengkapan data; tidak dapat digunakan sendirian untuk menyimpulkan kualitas pendidikan.

Heatmap kecamatan dan jenjang: `figures/03_heatmap_kecamatan_dan_jenjang.png`.

## 9. Perbandingan rata-rata kecamatan sepanjang periode

Rata-rata berikut menghitung setiap periode bulanan valid sebagai satu observasi untuk masing-masing kecamatan dan jenjang.

{chr(10).join(historical_sections)}

Grafik distribusi: `figures/04_distribusi_rasio_per_jenjang.png`.

## 10. Interpretasi dan batasan

1. Rasio dihitung dari jumlah murid dibagi jumlah guru. Rasio sumber tetap dipisahkan dan digunakan untuk pemeriksaan, bukan dicampur dengan rasio hasil perhitungan.
2. Rata-rata rasio kecamatan-bulan berbeda dari rasio agregat kota. Keduanya menjawab pertanyaan yang berbeda dan tidak boleh dipertukarkan.
3. Periode yang tidak tersedia tidak diisi dengan nol. Jumlah bulan yang digunakan ditampilkan pada `period_coverage.csv`.
4. Nilai guru nol membuat rasio tidak dapat dihitung. Observasi tersebut tetap tercatat pada ringkasan kualitas data.
5. Rasio murid-guru hanya menggambarkan perbandingan jumlah murid terhadap jumlah guru. Rasio tidak mengukur kualitas pengajaran, kompetensi guru, ukuran kelas, atau hasil belajar.
6. Normalisasi 77 nilai jumlah murid bertitik pada Juni 2022 menggunakan asumsi pemisah ribuan yang didokumentasikan pada data contract; asumsi tersebut perlu konfirmasi penerbit data.
7. Analisis ini bersifat deskriptif. Tidak dilakukan uji kausalitas atau generalisasi di luar cakupan data yang tersedia.

## 11. File keluaran

- `analysis_overview.csv` — ringkasan cakupan data.
- `data_quality_summary.csv` — missing value, nilai nol/negatif, dan grain duplikat.
- `period_coverage.csv` — jumlah bulan tersedia per tahun.
- `education_level_summary.csv` — statistik rasio per jenjang.
- `monthly_aggregate_trend.csv` — rasio agregat setiap bulan dan jenjang.
- `annual_trend_by_level.csv` — ringkasan tren tahunan.
- `latest_district_comparison.csv` — perbandingan kecamatan pada periode terbaru.
- `latest_education_level_summary.csv` — rasio agregat kota pada periode terbaru per jenjang.
- `district_average_ratio.csv` — statistik rasio setiap kecamatan sepanjang periode.
- `figures/` — empat grafik analisis.

---

_Laporan dibuat otomatis dari database EduBalance pada saat script dijalankan. Angka dan temuan di atas dihitung dari isi database, bukan nilai yang ditulis secara manual._
"""
    output_path.write_text(report, encoding="utf-8")


def run_analysis(database_path: Path, output_dir: Path, top_n: int) -> None:
    if top_n < 1:
        raise ValueError("--top-n harus bernilai minimal 1.")

    print("=" * 68)
    print("EDUBALANCE - DATA SCIENCE ANALYSIS")
    print("=" * 68)
    print(f"Database : {database_path}")
    print(f"Output   : {output_dir}")

    data = validate_analysis_data(load_fact_data(database_path))
    overview = build_overview(data)
    quality = build_quality_summary(data)
    coverage = build_period_coverage(data)
    level_summary = build_education_summary(data)
    monthly, annual = build_monthly_and_annual_trend(data)
    latest_district, latest_city = build_latest_snapshot(data)
    district_average = build_district_average(data)

    figure_dir = output_dir / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)

    outputs = {
        "analysis_overview.csv": overview,
        "data_quality_summary.csv": quality,
        "period_coverage.csv": coverage,
        "education_level_summary.csv": level_summary,
        "monthly_aggregate_trend.csv": monthly,
        "annual_trend_by_level.csv": annual,
        "latest_district_comparison.csv": latest_district,
        "latest_education_level_summary.csv": latest_city,
        "district_average_ratio.csv": district_average,
    }
    for filename, frame in outputs.items():
        save_csv(frame, output_dir / filename)

    figures = create_charts(
        data,
        monthly,
        latest_district,
        latest_city,
        figure_dir,
    )
    report_path = output_dir / "education_analysis_report.md"
    write_report(
        report_path,
        data,
        overview,
        quality,
        coverage,
        level_summary,
        monthly,
        annual,
        latest_district,
        latest_city,
        district_average,
        top_n,
    )

    print("\nRINGKASAN ANALISIS")
    print(f"Jumlah baris fact       : {len(data):,}")
    print(f"Jumlah kecamatan        : {data['kode_kecamatan_bps'].nunique():,}")
    print(f"Jumlah periode          : {data[['tahun', 'urutan_bulan']].drop_duplicates().shape[0]:,}")
    print(f"Jumlah jenjang          : {data['jenjang_pendidikan_kode'].nunique():,}")
    print(f"Periode terbaru         : {latest_city['periode'].iloc[0]} {int(latest_city['tahun'].iloc[0])}")
    print(f"Laporan                 : {report_path}")
    print(f"Folder grafik           : {figure_dir}")
    print(f"File CSV dibuat         : {len(outputs)}")
    print(f"Grafik dibuat           : {len(figures)}")
    print("\nSTATUS: ANALISIS SAINS DATA SELESAI")


def main() -> None:
    args = parse_args()
    run_analysis(args.db, args.output_dir, args.top_n)


if __name__ == "__main__":
    main()
