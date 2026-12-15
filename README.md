# EduBalance
### End-to-End Data Processing Workflow untuk Analisis Data Pendidikan Kota Surabaya

EduBalance merupakan proyek Final Project Praktikum Data Processing Workflow yang berfokus pada pembangunan pipeline pengolahan data pendidikan dari sumber mentah hingga menjadi data siap analisis.

Proyek ini menggunakan dataset **Sekolah, Murid, Guru, dan Rasio Murid Guru Menurut Jenjang Pendidikan per Kecamatan** dari Satu Data Surabaya. Proses pengolahan mencakup data ingestion, validasi, cleaning, transformasi, penyimpanan analitik, serta orkestrasi menggunakan Apache Airflow.

## 1. Tujuan Proyek

EduBalance dikembangkan untuk:
- Mengolah data pendidikan secara terstruktur dan berulang.
- Memeriksa kualitas serta konsistensi data sebelum digunakan.
- Membersihkan dan mentransformasikan data sesuai kebutuhan analisis.
- Menyimpan data dalam bentuk analytical database menggunakan DuckDB.
- Mengorkestrasi pipeline menggunakan Apache Airflow.
- Menyediakan automated testing dan Continuous Integration melalui GitHub Actions.

## 2. Sumber dan Gambaran Dataset

| Informasi | Keterangan |
|---|---|
| Dataset | Sekolah, Murid, Guru, dan Rasio Murid Guru Menurut Jenjang Pendidikan per Kecamatan |
| Sumber | Satu Data Surabaya |
| Penerbit | Dinas Pendidikan Kota Surabaya |
| Format | CSV dengan delimiter titik koma (`;`) |
| Periode data | 2022–2026 |
| Jumlah kecamatan | 31 |
| Jumlah baris snapshot | 1.829 |
| Jumlah kolom sumber | 25 |

Satu baris data sumber merepresentasikan satu kecamatan pada satu periode dan tahun. Dataset mencakup empat jenjang pendidikan, yaitu SD, SMP, MI, dan MTs.

**Catatan dataset:**
- Juli 2024 tidak tersedia untuk seluruh 31 kecamatan pada snapshot yang digunakan.
- Ditemukan 77 nilai jumlah murid dengan format bertitik pada Juni 2022. Nilai tersebut dinormalisasi dengan asumsi titik merupakan pemisah ribuan. Asumsi ini perlu dikonfirmasi kepada penerbit data.
- Rasio dari sumber tetap dipertahankan dan tidak ditimpa oleh rasio hasil perhitungan.
- Lisensi atau izin redistribusi dataset belum terkonfirmasi. Oleh karena itu, file mentah tidak disertakan dalam repository.

## 3. Arsitektur dan Alur Pipeline

```mermaid
flowchart TD
    A["Dataset CSV - Satu Data Surabaya"]
    B["Data Ingestion"]
    C["Landing Data"]
    D["Data Validation"]
    E["VALID / REVIEW / REJECTED"]
    F["Validation Quality Gate"]
    G["Data Cleaning"]
    H["Cleaned Wide Dataset"]
    I["Verification"]
    J["Reshape Wide to Long"]
    K["Transformation Verification"]
    L["DuckDB - Star Schema"]
    M["Analytical Data"]

    A --> B --> C --> D --> E --> F
    F --> G --> H --> I --> J --> K --> L --> M
```

Pipeline terdiri dari delapan task utama yang dijalankan secara berurutan melalui Airflow:

1. `ingest_source_data`
2. `validate_source_data`
3. `validation_quality_gate`
4. `clean_education_data`
5. `verify_cleaned_data`
6. `reshape_education_data`
7. `verify_transformation`
8. `build_analytical_storage`

## 4. Tahapan Pengolahan dan Hasil Aktual

### 4.1 Data Ingestion

Modul ingestion membaca dataset sumber, memeriksa kolom wajib, dan menyalin data ke folder landing. SHA-256 digunakan untuk memeriksa perubahan file sehingga penyalinan tidak perlu dilakukan kembali jika file sumber tidak berubah.

Output utama:
- `data/landing/education_source.csv`
- `reports/ingestion_report.json`

### 4.2 Data Validation

Validasi dilakukan terhadap struktur kolom, identitas wilayah, nilai jumlah sekolah, murid dan guru, rasio, serta konsistensi periode.

Hasil validasi pada snapshot proyek:

| Status | Jumlah | Persentase |
|---|---:|---:|
| VALID | 1.320 | 72,17% |
| REVIEW | 509 | 27,83% |
| REJECTED | 0 | 0% |
| **Total** | **1.829** | **100%** |

Data dikelompokkan menjadi VALID, REVIEW, dan REJECTED. Baris yang berstatus REVIEW tetap dicatat untuk pemeriksaan lebih lanjut. Quality gate menghentikan pipeline apabila ditemukan baris REJECTED.

### 4.3 Data Cleaning

Cleaning dilakukan dengan:
- Standardisasi nama kecamatan.
- Normalisasi format jumlah sekolah, murid, dan guru.
- Penanganan nilai kosong tanpa menganggap angka nol sebagai missing value.
- Perhitungan rasio murid-guru secara terpisah dari rasio sumber.
- Pencatatan masalah data dalam laporan cleaning.

Hasil aktual:
- Input: 1.829 baris.
- Output: 1.829 baris.
- Nilai jumlah murid yang dinormalisasi: 77.
  - SD: 31.
  - SMP: 31.
  - MI: 14.
  - MTs: 1.
- Rasio hasil perhitungan: 6.601 nilai.

### 4.4 Data Transformation

Data awal memiliki format wide, kemudian diubah menjadi format long agar lebih mudah dianalisis berdasarkan kecamatan, waktu, dan jenjang pendidikan.

| Keterangan | Jumlah |
|---|---:|
| Data wide | 1.829 baris |
| Jenjang pendidikan | 4 |
| Data long | 7.316 baris |

Hasil transformasi mempertahankan identitas wilayah dan waktu serta memisahkan informasi jumlah sekolah, murid, guru, dan rasio berdasarkan jenjang pendidikan.

### 4.5 Analytical Storage

Hasil transformasi disimpan menggunakan DuckDB dengan model Star Schema.

| Tabel | Jumlah Baris |
|---|---:|
| `dim_location` | 31 |
| `dim_time` | 59 |
| `dim_education_level` | 4 |
| `fact_education` | 7.316 |

Hasil verifikasi analytical storage pada 15 Desember 2026:
- Seluruh jumlah baris tabel sesuai.
- Foreign key tanpa pasangan: 0.
- Duplikasi kombinasi kunci fakta: 0.
- Status: **DATABASE BERHASIL DIBANGUN**.

Lokasi database:
`data/processed/edubalance.duckdb`

## 5. Teknologi yang Digunakan

| Teknologi | Fungsi |
|---|---|
| Python 3.12 | Bahasa pemrograman utama |
| Pandas dan NumPy | Pengolahan data |
| DuckDB | Analytical database |
| Apache Airflow 3.4.1 | Orkestrasi pipeline |
| PostgreSQL 16 | Metadata database Airflow |
| Docker dan Docker Compose | Environment dan deployment |
| pytest | Automated testing |
| Ruff | Code quality dan linting |
| GitHub Actions | Continuous Integration |

## 6. Orkestrasi dan Monitoring Airflow

Pipeline utama menggunakan DAG `edubalance_education_pipeline`.

Konfigurasi jadwal:
- Cron: `0 6 * * 1`
- Zona waktu: `Asia/Jakarta`
- Jadwal: setiap Senin pukul 06.00 WIB.
- `catchup=False`
- `max_active_runs=1`

Pipeline dapat dijalankan secara manual melalui tombol Trigger di Airflow Web UI atau secara otomatis mengikuti jadwal.

Monitoring menggunakan callback yang mencatat event retry dan failure dalam format JSONL pada:

`reports/airflow_failures.jsonl`

Dua DAG pengujian tambahan disediakan:
- `edubalance_retry_test` untuk menguji mekanisme retry.
- `edubalance_quality_gate_failure_test` untuk menguji kegagalan quality gate dan penghentian task downstream.

Pengujian sebelumnya menunjukkan pencatatan retry/failure dan keberhasilan menjalankan ulang pipeline setelah penyebab kegagalan uji dihilangkan. Monitoring saat ini berbasis log, belum menggunakan notifikasi eksternal.

## 7. Testing dan Hasil Pengujian

Pengujian otomatis mencakup unit test, data quality test, dan pemeriksaan struktur DAG.

Hasil pengujian lokal terakhir pada 15 Desember 2026:

| Pemeriksaan | Hasil |
|---|---|
| Ruff | All checks passed |
| Pytest | 49 passed |
| Compileall | Berhasil tanpa error |
| Airflow DAG import | No data found |
| Registrasi DAG | 3 DAG terdaftar |

Jalankan pengujian dari root proyek:

```powershell
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pytest tests -v
.\.venv\Scripts\python.exe -m compileall -q src dags tests
```

## 8. GitHub Actions (Continuous Integration)

Workflow CI tersedia pada:

`.github/workflows/ci.yml`

Workflow berjalan secara otomatis ketika:
- Ada push ke branch `main`.
- Ada pull request menuju branch `main`.
- Workflow dijalankan secara manual melalui `workflow_dispatch`.

Tahapan CI:
1. Checkout repository.
2. Setup Python 3.12.
3. Instalasi dependency dari `requirements-lock.txt`.
4. Menjalankan Ruff.
5. Menjalankan seluruh automated test.
6. Memeriksa sintaks Python.

Workflow **EduBalance CI #1** pada commit `4dcb58a` berhasil dijalankan dengan tanda centang hijau di GitHub Actions, dengan durasi sekitar 29 detik.

CI saat ini berfokus pada linting dan testing. Deployment Docker Compose masih dilakukan secara terpisah.

## 9. Instalasi dan Menjalankan Proyek

### 9.1 Clone repository

```powershell
git clone https://github.com/indynailuvar/EduBalance.git
cd EduBalance
```

### 9.2 Setup Python environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-lock.txt
```

### 9.3 Menyiapkan Docker

Untuk instalasi baru, salin template environment jika `.env` belum tersedia:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Isi konfigurasi rahasia pada `.env` sebelum menjalankan Docker. Jangan mengunggah `.env` atau kredensial asli ke GitHub.

Periksa konfigurasi:

```powershell
docker compose config --quiet
```

Jalankan deployment:

```powershell
docker compose up -d --build
```

Periksa status container:

```powershell
docker compose ps
```

Airflow Web UI dapat diakses melalui:

`http://localhost:8081`

### 9.4 Memeriksa DAG

```powershell
docker compose exec airflow-apiserver airflow dags list
docker compose exec airflow-apiserver airflow dags list-import-errors
```

## 10. Struktur Repository

```text
EduBalance/
├── .github/
│   └── workflows/
│       └── ci.yml
├── config/
├── dags/
│   ├── edubalance_pipeline.py
│   ├── edubalance_retry_test.py
│   └── edubalance_quality_gate_failure_test.py
├── data/
│   ├── raw/
│   ├── landing/
│   ├── processed/
│   ├── quarantine/
│   └── sample/
├── docs/
│   ├── data_contract.md
│   └── data_lineage.md
├── notebooks/
├── plugins/
├── reports/
├── src/
│   ├── analytics/
│   ├── ingestion/
│   ├── profiling/
│   ├── transformation/
│   ├── utils/
│   └── validation/
├── tests/
│   ├── dags/
│   ├── data_quality/
│   └── unit/
├── Dockerfile
├── docker-compose.yaml
├── requirements.txt
├── requirements-airflow.txt
├── requirements-lock.txt
└── README.md
```

## 11. Ruang Lingkup Analisis dan Keterbatasan

Analytical storage EduBalance telah menyiapkan data untuk analisis perkembangan rasio murid-guru menurut kecamatan, waktu, dan jenjang pendidikan.

Pertanyaan analitik yang menjadi arah pengembangan:

**Bagaimana perkembangan rasio murid terhadap guru berdasarkan kecamatan dan jenjang pendidikan di Kota Surabaya selama periode 2022–2026?**

Hasil EDA, visualisasi akhir, dan keluaran analitik utama perlu dilengkapi serta diverifikasi menggunakan data hasil pipeline sebelum dinyatakan selesai.

Keterbatasan data yang perlu diperhatikan:
- Periode Juli 2024 tidak tersedia pada snapshot.
- Sebanyak 273 nilai rasio sumber kosong.
- Normalisasi 77 nilai jumlah murid bertitik menggunakan asumsi pemisah ribuan.
- Lisensi dan izin redistribusi dataset belum terkonfirmasi.
- Monitoring belum menggunakan notifikasi eksternal.
- GitHub Actions menguji kode, sedangkan deployment masih dilakukan melalui Docker Compose secara terpisah.

## 12. Dokumentasi Pendukung

- `docs/data_contract.md` — kontrak dan aturan kualitas data.
- `docs/data_lineage.md` — alur perpindahan dan pengolahan data.
- [Satu Data Surabaya](https://ckan.surabaya.go.id/) — portal sumber dataset.

---

**EduBalance | Praktikum Data Processing Workflow**
