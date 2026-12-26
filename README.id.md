# Mihbarah Alignment Validator

[English](README.md) · Bahasa Indonesia

[![Pengujian validator](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/actions/workflows/tests.yml)

**[Buka validator di peramban](https://y4gtt996r5-rgb.github.io/mihbarah-alignment-validator/)** untuk memeriksa terjemahan Arab–Indonesia di perangkat Anda tanpa memasang aplikasi, membuat akun, atau mengunggah naskah.

## Memeriksa terjemahan di peramban

1. Pilih bahasa Indonesia atau Inggris melalui **ID / EN**. Pilih **Coba contoh**, buka berkas CSV atau TSV berformat UTF-8, atau pilih **Tempel teks** dan masukkan satu pasang teks per baris.
2. Pilih **Periksa terjemahan** lalu tinjau bagian teks, angka, dan istilah yang ditandai. Anda dapat mengunduh daftar temuan dalam format CSV atau laporan dalam format JSON. Keduanya menggunakan label berbahasa Indonesia.

Batas masukan di peramban adalah 10 MB, 25.000 baris data, dan 131.072 karakter per sel. Untuk memeriksa folder berisi berkas JSON per bab Mihbarah, gunakan perintah Python di bawah.

Untuk bekerja tanpa internet, [unduh cabang utama](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/archive/refs/heads/main.zip), ekstrak berkas ZIP, lalu buka `docs/index.html`. Jika peramban membatasi akses berkas lokal, jalankan `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs` dari folder proyek hasil ekstraksi dan buka [localhost](http://127.0.0.1:8000/). Di Windows, ganti `python3` dengan `py -3`.

## Kalimat yang muncul satu halaman terlalu awal

Dalam contoh buatan ini, Maryam membaca tiga buku di halaman pertama dan menulis tujuh catatan di halaman kedua. Frasa *Ia menulis 7 catatan* muncul satu halaman terlalu awal. Pembaca yang memeriksa rujukan halaman kedua hanya akan menemukan penggalan akhir kalimatnya.

| Halaman | Teks Arab | Terjemahan bahasa Indonesia |
| --- | --- | --- |
| 1 | قرأت مريم ٣ كتب في المكتبة. | Maryam membaca 3 buku di perpustakaan. Ia menulis 7 catatan |
| 2 | وكتبت ٧ ملاحظات في دفترها. | di buku tulisnya. |

Kedua halaman dalam [contoh JSON](examples/shifted/001.json) berstatus `PASS`. Alat ini membandingkan kedua teks secara langsung dan menandai angka yang bergeser.

## Mencoba dua contoh dengan Python

**[Unduh versi terminal v0.2.0 (ZIP)](https://github.com/y4gtt996r5-rgb/mihbarah-alignment-validator/archive/refs/tags/v0.2.0.zip)** lalu ekstrak berkasnya. Alat ini berjalan tanpa internet dengan Python 3.10 atau versi yang lebih baru dan pustaka standarnya.

Buka terminal di folder yang berisi `validasi.py`. Pilih nama folder keluaran yang belum ada setiap kali menjalankan perintah. Perintah pertama sengaja menggunakan contoh yang menghasilkan kode keluar 1 agar Anda dapat melihat cara `--strict` menandai kemungkinan pergeseran.

### Windows PowerShell

```powershell
py -3 validasi.py examples/shifted.csv --out review-shifted-csv --strict
py -3 validasi.py examples/corrected.csv --out review-corrected-csv --strict
```

### macOS atau Linux

```sh
python3 validasi.py examples/shifted.csv --out review-shifted-csv --strict
python3 validasi.py examples/corrected.csv --out review-corrected-csv --strict
```

Buka berkas `batas.csv` di kedua folder keluaran dan bandingkan hasilnya.

| Masukan | Hasil yang diharapkan | Kode keluar |
| --- | --- | --- |
| [shifted.csv](examples/shifted.csv) | `TINJAU` dengan petunjuk `angka ← 7` berarti angka 7 dalam terjemahan muncul satu baris terlalu awal. | 1 |
| [corrected.csv](examples/corrected.csv) | `TANPA_SINYAL` berarti alat ini tidak menemukan tanda pergeseran. | 0 |

## Memeriksa data sendiri

### CSV atau TSV

Isi setiap baris dengan satu pasang teks sesuai urutan baca. Simpan berkas dalam format UTF-8 dengan atau tanpa BOM. Gunakan koma sebagai pemisah untuk `.csv` dan tab untuk `.tsv`. Apit isi sel dengan tanda petik ganda jika memuat karakter pemisah atau baris baru. Gunakan nama kolom berikut dalam urutan apa pun.

| Nama kolom | Isi |
| --- | --- |
| `arabic` | Teks Arab asli, wajib diisi |
| `indonesian` | Terjemahan bahasa Indonesia, wajib diisi |
| `id` | Opsional. Jika kolom ini ada, setiap baris harus memiliki ID yang unik. Jika kolom ini dihilangkan, alat akan membuat ID `row-0001`, `row-0002`, dan seterusnya. |
| `page` | Label halaman untuk laporan, opsional |

Kolom lain diabaikan. Ganti nama berkas contoh pada perintah di atas dengan lokasi berkas Anda. Alat ini membandingkan baris yang bersebelahan sesuai urutan dalam berkas. Simpan teks yang tidak berkaitan dalam berkas terpisah.

### JSON Mihbarah

Gunakan [contoh bab yang sudah diperbaiki](examples/corrected/001.json) sebagai acuan. Beri nama berkas sesuai nomor bab, misalnya `001.json`, `002.json`, dan seterusnya. Buat laporan di luar folder masukan. Di Windows, ganti `python3` dengan `py -3`.

```sh
python3 validasi.py examples/shifted --book 101 --akhir 1 --out review-shifted
python3 validasi.py examples/corrected --book 101 --akhir 1 --out review-corrected
```

Opsi `--book` (nomor buku, bawaan 8565), `--awal` dan `--akhir` (rentang bab, bawaan 1–67), serta `--katalog` (katalog acuan opsional) hanya berlaku untuk folder JSON. Alat ini juga memeriksa ID bagian, metadata halaman, serta celah dan tumpang tindih dalam penomoran paragraf. Saat berganti bab, alat ini memeriksa judul bab dalam kedua bahasa secara terpisah.

## Membaca laporan dari versi terminal

Pada kedua format masukan, `--check-numbers` menandai rangkaian angka yang hilang atau muncul terlalu sering dalam terjemahan tiap baris atau bagian. Hasilnya tercatat di `makna.csv`. Alat ini mengenali angka Arab, Persia, dan Barat (٧, ۷, 7). Bilangan yang ditulis dengan huruf atau perbedaan format angka dapat memicu peringatan keliru.

Berkas sumber tetap utuh. Berkas `hasil.json` memuat seluruh hasil pemeriksaan. Setiap kelompok hasil yang berisi data juga disimpan dalam berkas CSV tersendiri.

| Berkas | Isi |
| --- | --- |
| `bab.csv` | Ringkasan berkas atau bab dan nilai SHA-256 berkas sumber |
| `batas.csv` | Pasangan baris atau bagian yang berurutan beserta petunjuk pergeseran |
| `struktur.csv` | Kesalahan struktur dan hal yang perlu ditinjau |
| `makna.csv` | Peringatan tentang istilah, tag dalam teks, dan angka jika opsi pemeriksaan angka diaktifkan |
| `antarbab.csv` | Peralihan antarbab beserta cuplikan teks sumber, khusus JSON |

Dalam mode biasa, kode keluar tetap 0 meskipun ada bagian yang perlu ditinjau. Gunakan `--strict` untuk menghasilkan kode 1 jika ada temuan semacam itu. Data yang tidak sah, kesalahan struktur yang fatal, atau penggunaan argumen yang keliru menghasilkan kode 2.

## Penggunaan dan keterbatasan

Dalam audit internal Mihbarah atas satu kitab, alat ini digunakan untuk memeriksa 67 bab yang terdiri atas 694 bagian. Pemeriksaan mencakup 627 batas antarbagian dalam bab dan mencatat 66 peralihan antarbab. Belum ada pengukuran independen atas akurasinya untuk kitab lain.

Alat ini membandingkan angka, beberapa pasangan kata Arab–Indonesia, tanda baca, dan pemenggalan kutipan pada baris yang bersebelahan atau bagian yang berurutan dalam satu bab. Angka yang berulang dan parafrasa dapat memicu peringatan keliru. Kesalahan juga bisa luput meskipun hasilnya `TANPA_SINYAL`. Penyunting tetap perlu membandingkan kedua teks. Sebelum memeriksa teks dari bidang lain, tinjau kosakata dalam `LEX` dan aturan dalam fungsi `meaning()`.

## Privasi dan kontribusi

Laporan dapat memuat ID, label halaman, dan cuplikan teks sumber. Simpan data asli, laporan hasil pemeriksaan, dan katalog pribadi di luar repositori publik. Baca [panduan kontribusi](CONTRIBUTING.md) untuk mengetahui cara menjalankan pengujian dan melaporkan masalah.

## Pengelola dan lisensi

Ahmad Fauzan mengelola proyek ini. Perangkat lunak ini menggunakan [Lisensi Apache 2.0](LICENSE).
