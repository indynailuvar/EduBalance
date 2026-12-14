
# EduBalance Data Lineage Documentation

## 1. Overview

Dokumentasi ini menjelaskan alur perpindahan dan pengolahan data dalam sistem EduBalance, mulai dari dataset mentah yang diperoleh dari Satu Data Surabaya hingga menjadi data terstruktur yang tersimpan dalam analytical database DuckDB.

Data lineage digunakan untuk mengetahui sumber data, proses transformasi, lokasi penyimpanan, serta output yang dihasilkan pada setiap tahapan pipeline.

## 2. Data Source

| Informasi | Keterangan |
|---|---|
| Nama dataset | Sekolah, Murid, Guru, dan Rasio Murid Guru Menurut Jenjang Pendidikan per Kecamatan |
| Sumber | Satu Data Surabaya - Dinas Pendidikan |
| Format | CSV |
| Delimiter | Semicolon (;) |
| Jumlah baris awal | 1.829 |
| Jumlah kolom awal | 25 |
| Cakupan wilayah | 31 kecamatan |
| Periode data | 2022–2026 |

File sumber disimpan pada:

`data/raw/new-sekolah-murid-guru-dan-rasio-murid-guru-menurut-jenjang-pendidikan-per-kecamatan.csv`

Catatan: Informasi lisensi atau izin penggunaan dataset masih perlu diverifikasi kepada sumber data.

## 3. Data Flow Overview

Alur utama pengolahan data EduBalance:

```mermaid
flowchart TD
    A["Satu Data Surabaya<br/>Raw CSV"]
    B["Ingestion Process"]
    C["Landing Data<br/>education_source.csv"]
    D["Data Validation"]
    E["Validation Pass"]
    F["Validation Review"]
    G["Validation Rejected"]
    H["Quality Gate"]
    I["Data Cleaning"]
    J["Cleaned Wide Dataset"]
    K["Reshape to Long"]
    L["Transformation Verification"]
    M["Analytical Storage<br/>DuckDB"]
    
    A --> B --> C --> D
    D --> E
    D --> F
    D --> G
    E --> H
    F --> H
    G --> H
    H --> I --> J --> K --> L --> M
```

Catatan: Diagram menunjukkan alur kontrol validasi. Dalam implementasi saat ini, script cleaning membaca dataset dari landing, sedangkan hasil validation pass, review, dan rejected disimpan sebagai artefak pemeriksaan. Quality gate memastikan tidak ada baris REJECTED sebelum proses cleaning dilanjutkan.

## 4. Detailed Data Lineage

### 4.1 Data Ingestion

**Script:**

`src/ingestion/ingest_education_data.py`

**Input:**

`data/raw/new-sekolah-murid-guru-dan-rasio-murid-guru-menurut-jenjang-pendidikan-per-kecamatan.csv`

**Proses:**

- Membaca dataset mentah berformat CSV.
- Memeriksa delimiter dan struktur kolom.
- Memeriksa jumlah baris dan kolom.
- Menghitung checksum SHA256 untuk identifikasi perubahan file.
- Menyalin data ke area landing apabila sumber mengalami perubahan.

**Output:**

- `data/landing/education_source.csv`
- `reports/ingestion_report.json`

Ingestion menggunakan mekanisme pemeriksaan checksum untuk menghindari penyalinan ulang ketika file sumber tidak mengalami perubahan.

### 4.2 Data Validation

**Script:**

`src/validation/validate_raw_data.py`

**Input:**

`data/landing/education_source.csv`

**Proses:**

- Memeriksa kelengkapan dan struktur dataset.
- Memeriksa format nilai numerik.
- Memeriksa konsistensi nama kecamatan.
- Memeriksa kondisi nilai jumlah sekolah, murid, dan guru.
- Mengidentifikasi ketidaksesuaian rasio murid-guru.
- Mengelompokkan data berdasarkan status validasi.

**Output:**

- `data/processed/validation_pass.csv`
- `data/quarantine/validation_review.csv`
- `data/quarantine/validation_rejected.csv`
- `reports/validation_report.txt`

Status validasi terdiri dari:

| Status | Keterangan |
|---|---|
| VALID | Data memenuhi aturan validasi. |
| REVIEW | Data memerlukan pemeriksaan lebih lanjut. |
| REJECTED | Data tidak memenuhi ketentuan dan tidak boleh melanjutkan pipeline. |

### 4.3 Validation Quality Gate

**Script:**

`src/validation/check_validation_quality_gate.py`

**Input:**

`data/quarantine/validation_rejected.csv`

**Proses:**

Quality gate memeriksa jumlah data dengan status REJECTED.

- Jika tidak ditemukan data REJECTED, pipeline dapat dilanjutkan.
- Jika terdapat data REJECTED, proses dihentikan dengan kode keluar bukan nol.

Data dengan status REVIEW masih dapat dilanjutkan sesuai kebijakan pengolahan data EduBalance, tetapi tetap dicatat untuk pemeriksaan.

### 4.4 Data Cleaning

**Script:**

`src/transformation/clean_education_data.py`

**Input:**

`data/landing/education_source.csv`

**Proses:**

- Menstandarkan nama kecamatan.
- Membersihkan format jumlah sekolah, murid, dan guru.
- Menangani format angka yang tidak konsisten.
- Mempertahankan nilai nol.
- Mempertahankan kolom rasio dari sumber.
- Menghitung rasio murid-guru berdasarkan jumlah murid dan guru.
- Menghasilkan nilai rasio kosong apabila jumlah guru bernilai nol.

**Output utama:**

`data/processed/education_cleaned_wide.csv`

**Output pendukung:**

- `reports/cleaning_report.txt`
- `reports/cleaning_issues.csv`

### 4.5 Data Transformation

**Script:**

`src/transformation/reshape_education_data.py`

**Input:**

`data/processed/education_cleaned_wide.csv`

**Proses:**

Mengubah struktur data dari format wide menjadi long agar data lebih mudah dianalisis berdasarkan kecamatan, waktu, dan jenjang pendidikan.

**Output:**

`data/processed/education_cleaned_long.csv`

Hasil transformasi terdiri dari 7.316 baris data, dengan empat jenjang pendidikan, yaitu SD, SMP, MI, dan MTs.

### 4.6 Transformation Verification

**Script:**

`src/transformation/verify_transformation.py`

**Input:**

- `data/processed/education_cleaned_wide.csv`
- `data/processed/education_cleaned_long.csv`

**Proses:**

- Memeriksa kesesuaian data wide dan long.
- Memeriksa kelengkapan empat jenjang pendidikan.
- Memeriksa duplikasi berdasarkan grain data.
- Memeriksa nilai negatif.
- Memastikan nilai nol tetap dipertahankan.

**Output:**

`reports/transformation_verification_report.txt`

### 4.7 Analytical Storage

**Script:**

`src/analytics/build_analytical_storage.py`

**Input:**

`data/processed/education_cleaned_long.csv`

**Proses:**

Menyusun data ke dalam struktur Star Schema dan menyimpannya menggunakan DuckDB.

**Output:**

`data/processed/edubalance.duckdb`

Struktur tabel:

| Tabel | Jumlah Record |
|---|---:|
| dim_location | 31 |
| dim_time | 59 |
| dim_education_level | 4 |
| fact_education | 7.316 |

Fact table menyimpan informasi pendidikan berdasarkan kombinasi kecamatan, periode waktu, dan jenjang pendidikan.

## 5. Airflow Orchestration

Seluruh tahapan pipeline utama dikelola menggunakan Apache Airflow melalui DAG:

`edubalance_education_pipeline`

DAG terdiri dari delapan task:

1. ingest_source_data
2. validate_source_data
3. validation_quality_gate
4. clean_education_data
5. verify_cleaned_data
6. reshape_education_data
7. verify_transformation
8. build_analytical_storage

Dependency antartask diatur secara berurutan untuk memastikan setiap tahapan hanya berjalan setelah tahapan sebelumnya berhasil.

## 6. Data Quality and Lineage Considerations

Beberapa hal yang perlu diperhatikan dalam pengolahan data:

- Data mentah dipertahankan sebagai sumber awal.
- Hasil validasi disimpan sebagai artefak pemeriksaan.
- Data REVIEW tidak otomatis dihapus.
- Nilai nol tetap dipertahankan.
- Rasio dari sumber dan rasio hasil perhitungan dibedakan.
- Rasio hasil perhitungan tidak diisi apabila jumlah guru bernilai nol.
- Hasil analytical storage dapat dibangun ulang melalui proses pipeline.

## 7. Final Data Flow

Secara keseluruhan, alur data EduBalance adalah:

**Raw Data → Ingestion → Landing → Validation → Quality Gate → Cleaning → Transformation → Verification → DuckDB Analytical Storage**

Dokumentasi ini digunakan sebagai acuan untuk memahami asal-usul, perubahan, dan perpindahan data pada setiap tahapan pipeline EduBalance.
