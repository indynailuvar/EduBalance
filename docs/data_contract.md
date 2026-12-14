# EduBalance - Data Contract

## 1. Dataset Information

Nama dataset:
Sekolah, Murid, Guru, dan Rasio Murid Guru
Menurut Jenjang Pendidikan per Kecamatan.

Sumber:
Satu Data Surabaya - Dinas Pendidikan.

Format:
CSV dengan delimiter titik koma (;).

Jumlah data awal:
1.829 baris dan 25 kolom.

Cakupan wilayah:
31 kecamatan di Kota Surabaya.

Periode data:
2022-2026 (kelengkapan perlu diperiksa).

## 2. Data Quality Rules

### A. Completeness
- Kode wilayah dan informasi periode harus tersedia.
- Missing value harus diperiksa dan dicatat.
- Periode tanpa data harus didokumentasikan.

### B. Uniqueness
- Kombinasi kode kecamatan, periode, dan tahun harus unik.
- Duplikasi harus terdeteksi.

### C. Validity
- Tahun dan periode harus menggunakan format yang valid.
- Jumlah sekolah, murid, dan guru tidak boleh negatif.
- Rasio tidak boleh negatif.
- Format angka harus dipastikan sebelum dikonversi.

### D. Consistency
- Nama kecamatan harus sesuai dengan kode wilayah.
- Jumlah murid dan guru harus diperiksa konsistensinya.
- Rasio murid-guru harus diperiksa berdasarkan perhitungan.

### E. Zero Value Handling
- Nilai nol tidak otomatis dianggap tidak valid.
- Jumlah murid positif dengan guru nol harus diperiksa.
- Tidak adanya sekolah pada suatu jenjang dapat menjadi kondisi yang valid.

## 3. Known Data Issues

Berdasarkan Data Profiling:

- Terdapat 273 missing values pada kolom rasio.
- Penulisan Kecamatan Asemrowo tidak konsisten.
- Periode Juli 2024 tidak tersedia.
- Terdapat nilai nol pada beberapa kolom pendidikan.
- Terdapat indikasi ketidaksesuaian nilai rasio.
- Format angka jumlah murid masih perlu diverifikasi.

## 4. Data Handling Rules

- Dataset asli tidak boleh diubah.
- Data bermasalah harus diperiksa dan dicatat.
- Data tidak valid dapat dipisahkan ke folder quarantine.
- Setiap data yang ditolak harus memiliki alasan.
- Missing value tidak boleh diisi tanpa dasar.
- Rasio asli tetap dipertahankan.
- Rasio hasil perhitungan disimpan secara terpisah.

## 5. Pending Verification

- Memastikan format angka jumlah murid.
- Memastikan skala dan format rasio sumber.
- Memverifikasi nama resmi kecamatan.
- Memeriksa ketentuan penggunaan dataset.

## 6. Final Objective

Menghasilkan dataset pendidikan yang konsisten,
terstruktur, dapat diuji, dan siap digunakan
untuk penyimpanan analitik serta analisis EduBalance.
