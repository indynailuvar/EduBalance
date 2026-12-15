# Laporan Analisis Sains Data EduBalance

## 1. Tujuan dan pertanyaan analitik

Analisis ini menggunakan data pada `fact_education` dan tabel dimensi DuckDB untuk menjawab pertanyaan:

**Bagaimana perkembangan dan perbedaan rasio murid terhadap guru berdasarkan kecamatan dan jenjang pendidikan di Kota Surabaya selama periode data yang tersedia (2022–2026 pada snapshot proyek)?**

Analisis menggunakan statistik deskriptif, perbandingan antarjenjang dan kecamatan, serta tren bulanan. Analisis ini tidak dimaksudkan untuk menyimpulkan hubungan sebab-akibat atau mengukur kualitas pendidikan secara langsung.

## 2. Cakupan data yang dibaca

| indikator | nilai |
| --- | --- |
| jumlah_baris_fact | 7,316 |
| jumlah_kecamatan | 31 |
| jumlah_periode_bulanan | 59 |
| jumlah_jenjang | 4 |
| tahun_awal | 2022 |
| tahun_akhir | 2026 |
| rasio_hitung_tersedia | 6,601 |
| rasio_sumber_tersedia | 7,043 |

Database dibaca dalam mode read-only. Data diambil melalui JOIN `fact_education`, `dim_location`, `dim_time`, dan `dim_education_level`. Jumlah baris hasil JOIN diperiksa agar sama dengan jumlah baris pada fact table.

## 3. Pemeriksaan kualitas data untuk analisis

| pemeriksaan | jumlah | keterangan |
| --- | --- | --- |
| Baris fact table | 7,316 | Jumlah observasi pada fact_education. |
| Duplikasi grain | 0 | Baris yang mengulang kombinasi kecamatan, waktu, dan jenjang. |
| Missing - jumlah_sekolah | 0 | Jumlah nilai kosong pada kolom terkait. |
| Missing - jumlah_murid | 0 | Jumlah nilai kosong pada kolom terkait. |
| Missing - jumlah_guru | 0 | Jumlah nilai kosong pada kolom terkait. |
| Missing - rasio_murid_guru_sumber | 273 | Jumlah nilai kosong pada kolom terkait. |
| Missing - rasio_murid_guru_hitung | 715 | Jumlah nilai kosong pada kolom terkait. |
| Nilai nol - jumlah_sekolah | 657 | Nol dipertahankan sebagai nilai, bukan otomatis dianggap missing. |
| Nilai negatif - jumlah_sekolah | 0 | Nilai negatif perlu diperiksa terhadap aturan data contract. |
| Nilai nol - jumlah_murid | 678 | Nol dipertahankan sebagai nilai, bukan otomatis dianggap missing. |
| Nilai negatif - jumlah_murid | 0 | Nilai negatif perlu diperiksa terhadap aturan data contract. |
| Nilai nol - jumlah_guru | 715 | Nol dipertahankan sebagai nilai, bukan otomatis dianggap missing. |
| Nilai negatif - jumlah_guru | 0 | Nilai negatif perlu diperiksa terhadap aturan data contract. |
| Murid positif dengan guru nol | 37 | Kondisi khusus; rasio hitung tidak dapat ditentukan jika guru nol. |

Ringkasan ketersediaan periode:

| tahun | bulan_tersedia | bulan_tidak_tersedia | periode_tidak_tersedia |
| --- | --- | --- | --- |
| 2022 | 12 | 0 |  |
| 2023 | 12 | 0 |  |
| 2024 | 11 | 1 | Juli |
| 2025 | 12 | 0 |  |
| 2026 | 12 | 0 |  |

Nilai nol dipertahankan sebagai nilai. Rasio yang tidak dapat dihitung, misalnya ketika jumlah guru nol atau data jumlah tidak tersedia, tidak dipaksakan menjadi nol.

## 4. Statistik deskriptif menurut jenjang pendidikan

Rata-rata pada tabel berikut adalah rata-rata rasio hasil perhitungan pada seluruh observasi kecamatan-bulan yang tersedia, bukan rasio agregat seluruh Kota Surabaya.

| jenjang_pendidikan | jumlah_observasi | rasio_valid | rata_rata_rasio_distrik_bulan | median_rasio | standar_deviasi | minimum_rasio | maksimum_rasio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sekolah Dasar | 1,829 | 1,827 | 20.31 | 19.92 | 2.96 | 11.51 | 34.86 |
| Sekolah Menengah Pertama | 1,829 | 1,827 | 18.47 | 17.62 | 4.51 | 8.73 | 41.32 |
| Madrasah Ibtidaiyah | 1,829 | 1,673 | 16.65 | 15.61 | 6.79 | 3.00 | 60.00 |
| Madrasah Tsanawiyah | 1,829 | 1,274 | 12.23 | 11.50 | 5.27 | 1.19 | 31.22 |

Berdasarkan definisi tersebut, jenjang dengan rata-rata rasio kecamatan-bulan tertinggi pada seluruh periode adalah **Sekolah Dasar**, dengan rata-rata **20.31**. Temuan ini menunjukkan perbedaan rasio murid-guru pada data yang diamati; bukan penilaian langsung terhadap mutu pembelajaran atau kinerja guru.

## 5. Tren bulanan dan tahunan

Rasio agregat bulanan dihitung dengan rumus:

`total jumlah murid pada bulan tersebut / total jumlah guru pada bulan tersebut`

Rasio tahunan pada tabel adalah rata-rata dari rasio agregat bulanan pada tahun terkait. Kolom `bulan_dengan_rasio_valid` menghitung bulan yang rasio agregatnya dapat dihitung; nilainya dapat lebih rendah daripada jumlah bulan yang tersedia apabila total guru pada bulan tersebut nol atau tidak tersedia. Ketersediaan bulan sumber ditampilkan terpisah pada tabel cakupan periode.

| tahun | jenjang_pendidikan | bulan_dengan_rasio_valid | rata_rata_rasio_agregat_bulanan | median_rasio_agregat_bulanan | minimum_rasio_agregat_bulanan | maksimum_rasio_agregat_bulanan |
| --- | --- | --- | --- | --- | --- | --- |
| 2022 | Sekolah Dasar | 12 | 20.66 | 20.54 | 20.50 | 21.08 |
| 2022 | Sekolah Menengah Pertama | 12 | 19.60 | 19.61 | 19.12 | 20.84 |
| 2022 | Madrasah Ibtidaiyah | 12 | 20.25 | 20.44 | 19.82 | 20.52 |
| 2022 | Madrasah Tsanawiyah | 11 | 14.02 | 13.98 | 13.78 | 14.31 |
| 2023 | Sekolah Dasar | 12 | 20.88 | 20.75 | 17.12 | 21.84 |
| 2023 | Sekolah Menengah Pertama | 12 | 19.67 | 19.67 | 18.95 | 19.95 |
| 2023 | Madrasah Ibtidaiyah | 12 | 18.72 | 18.66 | 16.28 | 19.71 |
| 2023 | Madrasah Tsanawiyah | 12 | 13.32 | 13.37 | 12.52 | 13.85 |
| 2024 | Sekolah Dasar | 11 | 22.54 | 23.21 | 19.85 | 23.37 |
| 2024 | Sekolah Menengah Pertama | 11 | 19.89 | 20.69 | 13.94 | 20.88 |
| 2024 | Madrasah Ibtidaiyah | 11 | 17.67 | 17.65 | 15.35 | 18.30 |
| 2024 | Madrasah Tsanawiyah | 11 | 12.30 | 12.53 | 8.65 | 12.96 |
| 2025 | Sekolah Dasar | 12 | 18.90 | 18.68 | 15.90 | 23.43 |
| 2025 | Sekolah Menengah Pertama | 12 | 15.99 | 16.00 | 10.83 | 20.84 |
| 2025 | Madrasah Ibtidaiyah | 12 | 16.70 | 16.75 | 14.39 | 17.20 |
| 2025 | Madrasah Tsanawiyah | 12 | 11.82 | 12.04 | 8.43 | 12.37 |
| 2026 | Sekolah Dasar | 12 | 18.70 | 18.85 | 15.74 | 19.28 |
| 2026 | Sekolah Menengah Pertama | 12 | 15.83 | 16.11 | 10.93 | 16.69 |
| 2026 | Madrasah Ibtidaiyah | 12 | 16.10 | 16.32 | 13.77 | 16.46 |
| 2026 | Madrasah Tsanawiyah | 12 | 11.55 | 11.60 | 8.08 | 12.43 |

Grafik tren bulanan: `figures/01_tren_rasio_bulanan_per_jenjang.png`.

## 6. Perubahan rasio antara tahun awal dan akhir

Perubahan berikut membandingkan rata-rata rasio agregat bulanan pada tahun paling awal dan paling akhir yang tersedia untuk setiap jenjang. Angka persentase merupakan perubahan deskriptif, bukan bukti penyebab perubahan.

- **Sekolah Dasar:** menurun dari 20.66 (2022) menjadi 18.70 (2026); perubahan -9.49%.
- **Sekolah Menengah Pertama:** menurun dari 19.60 (2022) menjadi 15.83 (2026); perubahan -19.26%.
- **Madrasah Ibtidaiyah:** menurun dari 20.25 (2022) menjadi 16.10 (2026); perubahan -20.46%.
- **Madrasah Tsanawiyah:** menurun dari 14.02 (2022) menjadi 11.55 (2026); perubahan -17.63%.

## 7. Perbandingan pada periode terbaru

Periode terbaru yang tersedia pada database adalah **Desember 2026**. Rasio agregat kota dihitung dari total murid dibagi total guru pada periode dan jenjang yang sama.

| jenjang_pendidikan | jumlah_kecamatan | total_murid_observasi | total_guru_observasi | rasio_agregat_kota |
| --- | --- | --- | --- | --- |
| Sekolah Dasar | 31 | 207,753 | 10,777 | 19.28 |
| Sekolah Menengah Pertama | 31 | 105,125 | 6,297 | 16.69 |
| Madrasah Ibtidaiyah | 31 | 37,222 | 2,282 | 16.31 |
| Madrasah Tsanawiyah | 31 | 10,116 | 872 | 11.60 |

Grafik perbandingan jenjang: `figures/02_rasio_agregat_kota_per_jenjang_terbaru.png`.

## 8. Kecamatan dengan rasio tertinggi pada periode terbaru

### Sekolah Dasar

| nama_kecamatan | jumlah_murid | jumlah_guru | rasio_murid_guru_hitung |
| --- | --- | --- | --- |
| KENJERAN | 9,708 | 393 | 24.70 |
| TAMBAKSARI | 12,222 | 552 | 22.14 |
| GUBENG | 10,390 | 483 | 21.51 |
| BULAK | 4,050 | 190 | 21.32 |
| ASEMROWO | 1978 | 93 | 21.27 |
### Sekolah Menengah Pertama

| nama_kecamatan | jumlah_murid | jumlah_guru | rasio_murid_guru_hitung |
| --- | --- | --- | --- |
| KENJERAN | 7,024 | 330 | 21.28 |
| ASEMROWO | 1,288 | 63 | 20.44 |
| BULAK | 1,857 | 94 | 19.76 |
| BENOWO | 2,115 | 114 | 18.55 |
| RUNGKUT | 3,265 | 181 | 18.04 |
### Madrasah Ibtidaiyah

| nama_kecamatan | jumlah_murid | jumlah_guru | rasio_murid_guru_hitung |
| --- | --- | --- | --- |
| KREMBANGAN | 2,344 | 90 | 26.04 |
| KENJERAN | 7,211 | 315 | 22.89 |
| PABEAN CANTIAN | 685 | 38 | 18.03 |
| WIYUNG | 252 | 14 | 18.00 |
| BULAK | 1,437 | 81 | 17.74 |
### Madrasah Tsanawiyah

| nama_kecamatan | jumlah_murid | jumlah_guru | rasio_murid_guru_hitung |
| --- | --- | --- | --- |
| RUNGKUT | 909 | 46 | 19.76 |
| LAKARSANTRI | 1,248 | 68 | 18.35 |
| SUKOLILO | 1,036 | 59 | 17.56 |
| KREMBANGAN | 541 | 38 | 14.24 |
| BENOWO | 876 | 63 | 13.90 |

Daftar ini merupakan peringkat berdasarkan rasio hasil perhitungan pada periode terbaru yang tersedia. Rasio lebih tinggi berarti jumlah murid per guru lebih besar pada observasi tersebut. Nilai ini perlu dibaca bersama konteks jumlah sekolah, karakteristik jenjang, dan kelengkapan data; tidak dapat digunakan sendirian untuk menyimpulkan kualitas pendidikan.

Heatmap kecamatan dan jenjang: `figures/03_heatmap_kecamatan_dan_jenjang.png`.

## 9. Perbandingan rata-rata kecamatan sepanjang periode

Rata-rata berikut menghitung setiap periode bulanan valid sebagai satu observasi untuk masing-masing kecamatan dan jenjang.

### Sekolah Dasar

| nama_kecamatan | jumlah_periode_valid | rata_rata_rasio_periode | median_rasio_periode |
| --- | --- | --- | --- |
| KENJERAN | 59 | 26.43 | 25.85 |
| ASEMROWO | 57 | 23.69 | 24.78 |
| TAMBAKSARI | 59 | 23.60 | 23.74 |
| GUBENG | 59 | 23.16 | 23.57 |
| SAWAHAN | 59 | 22.70 | 23.08 |
### Sekolah Menengah Pertama

| nama_kecamatan | jumlah_periode_valid | rata_rata_rasio_periode | median_rasio_periode |
| --- | --- | --- | --- |
| BENOWO | 59 | 27.18 | 30.14 |
| KENJERAN | 59 | 26.52 | 29.54 |
| BULAK | 59 | 24.40 | 27.94 |
| ASEMROWO | 57 | 22.38 | 24.58 |
| RUNGKUT | 59 | 21.80 | 23.53 |
### Madrasah Ibtidaiyah

| nama_kecamatan | jumlah_periode_valid | rata_rata_rasio_periode | median_rasio_periode |
| --- | --- | --- | --- |
| KREMBANGAN | 59 | 33.10 | 31.46 |
| KENJERAN | 59 | 23.75 | 23.34 |
| PABEAN CANTIAN | 59 | 23.38 | 21.79 |
| WIYUNG | 59 | 21.63 | 18.13 |
| SAMBIKEREP | 59 | 21.28 | 21.11 |
### Madrasah Tsanawiyah

| nama_kecamatan | jumlah_periode_valid | rata_rata_rasio_periode | median_rasio_periode |
| --- | --- | --- | --- |
| RUNGKUT | 58 | 20.29 | 19.76 |
| SUKOLILO | 58 | 19.76 | 20.48 |
| BULAK | 58 | 19.53 | 17.73 |
| KREMBANGAN | 58 | 17.11 | 16.63 |
| LAKARSANTRI | 58 | 17.01 | 17.85 |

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
