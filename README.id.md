# Mihbarah Alignment Validator

[English](README.md) · Bahasa Indonesia · v0.1.0

Alat ini membantu penyunting memeriksa apakah terjemahan bahasa Indonesia berada di halaman yang sama dengan teks Arabnya. Alat ini membaca berkas JSON berformat Mihbarah dan membuat daftar bagian yang perlu ditinjau. Berkas sumber tetap utuh.

Cukup gunakan Python 3.10 atau versi yang lebih baru. Seluruh pemeriksaan berjalan di komputer Anda dengan pustaka standar Python, tanpa koneksi internet, kunci API, atau akun Mihbarah.

## Mengapa halaman berstatus `PASS` masih perlu diperiksa?

Terjemahan dua halaman bisa saja lengkap, tetapi sebagian kalimatnya muncul satu halaman terlalu awal. Pembaca yang memeriksa rujukan halaman itu akan kesulitan menemukan padanannya dalam teks Arab.

Dalam contoh buatan berikut, Maryam membaca tiga buku di halaman pertama dan menulis tujuh catatan di halaman kedua. Kedua halaman berstatus `PASS`, padahal frasa *Ia menulis 7 catatan* muncul di halaman pertama.

| Halaman | Teks Arab | Terjemahan yang bergeser |
| --- | --- | --- |
| 1 | قرأت مريم ٣ كتب في المكتبة. | Maryam membaca 3 buku di perpustakaan. Ia menulis 7 catatan |
| 2 | وكتبت ٧ ملاحظات في دفترها. | di buku tulisnya. |

## Mencoba dua contoh

Buka terminal di folder yang berisi `validasi.py`. Jalankan perintah sesuai sistem operasi Anda. Pilih nama folder keluaran yang belum ada dan letakkan di luar folder masukan. Jika ingin mengulang percobaan, ganti nama folder setelah `--out`.

### Windows PowerShell

```powershell
py -3 -m unittest -v
py -3 validasi.py examples/shifted --book 101 --akhir 1 --out review-shifted
py -3 validasi.py examples/corrected --book 101 --akhir 1 --out review-corrected
```

### macOS atau Linux

```sh
python3 -m unittest -v
python3 validasi.py examples/shifted --book 101 --akhir 1 --out review-shifted
python3 validasi.py examples/corrected --book 101 --akhir 1 --out review-corrected
```

Perintah pertama menjalankan uji otomatis. Dua perintah berikutnya memeriksa contoh sebelum dan sesudah perbaikan. Bandingkan berkas `batas.csv` di kedua folder keluaran.

| Folder | Hasil yang diharapkan | Cara membacanya |
| --- | --- | --- |
| `review-shifted` | `TINJAU` dengan petunjuk `angka ← 7` | Angka ٧ ada di halaman kedua teks Arab, sedangkan angka 7 dalam terjemahan muncul di halaman sebelumnya. |
| `review-corrected` | `TANPA_SINYAL` | Setelah frasa dipindahkan ke halaman kedua, alat ini tidak lagi menemukan tanda pergeseran. |

## Apa saja yang diperiksa?

- **Struktur data.** Alat ini memeriksa teks kosong, ID bagian yang berulang atau tidak berurutan, metadata halaman, serta celah dan tumpang tindih dalam penomoran paragraf.
- **Batas antarbagian dalam satu bab.** Alat ini membandingkan angka, beberapa pasangan kata Arab–Indonesia, tanda baca, dan pemenggalan kutipan pada dua bagian yang berurutan.
- **Pergantian bab.** Alat ini memeriksa keberadaan judul bab dalam kedua bahasa secara terpisah. Pemeriksaan lengkap untuk dua bagian berurutan hanya berlaku dalam satu bab.
- **Istilah dan penanda teks.** Sejumlah aturan khusus menandai kemungkinan kekeliruan pada istilah tertentu dan keberadaan tag yang perlu diperiksa penyunting.

## Memeriksa data sendiri

Gunakan [contoh JSON yang sudah diperbaiki](examples/corrected/001.json) sebagai acuan struktur data. Siapkan satu berkas untuk setiap bab dalam folder masukan. Beri nama sesuai nomor bab, misalnya `001.json`, `002.json`, dan seterusnya.

| Opsi | Kegunaan |
| --- | --- |
| `--book` | Isi dengan bilangan bulat yang sama dengan nilai `book_id` dalam berkas JSON. Nilai bawaan 8565. |
| `--awal` dan `--akhir` | Tentukan bab pertama dan terakhir yang akan diperiksa. Keduanya ikut diperiksa. Rentang bawaan 1–67. |
| `--out` | Tentukan folder baru untuk menyimpan laporan. Opsi ini wajib diisi. |
| `--katalog` | Gunakan katalog acuan jika tersedia. Kedua contoh di atas dapat dijalankan tanpa katalog. |
| `--strict` | Gunakan kode keluar 1 jika ada bagian yang perlu ditinjau. |

Untuk melihat daftar opsi, jalankan `py -3 validasi.py --help` di Windows atau `python3 validasi.py --help` di macOS dan Linux.

## Membaca laporan

Berkas `hasil.json` memuat seluruh hasil pemeriksaan. Setiap kelompok hasil yang berisi data juga disimpan dalam berkas CSV tersendiri.

| Berkas | Isi |
| --- | --- |
| `bab.csv` | Ringkasan setiap bab dan nilai SHA-256 berkas sumber |
| `batas.csv` | Pasangan bagian berurutan dan petunjuk pergeseran |
| `struktur.csv` | Kesalahan struktur dan metadata yang perlu ditinjau |
| `makna.csv` | Peringatan tentang istilah tertentu dan tag dalam teks |
| `antarbab.csv` | Peralihan antarbab beserta cuplikan pendek dari data masukan |

Dalam mode biasa, kode keluar 0 berarti pemeriksaan struktur selesai tanpa kesalahan fatal, meskipun ada bagian yang perlu ditinjau. Dengan `--strict`, contoh `shifted` menghasilkan kode 1 dan contoh `corrected` menghasilkan kode 0. Kesalahan struktur yang fatal atau penggunaan argumen yang keliru menghasilkan kode 2.

## Penggunaan dan keterbatasan

Dalam audit internal Mihbarah atas satu kitab, alat ini digunakan untuk memeriksa 67 bab yang terdiri atas 694 bagian. Pemeriksaan mencakup 627 batas antarbagian dalam bab dan mencatat 66 peralihan antarbab. Belum ada pengukuran independen atas akurasinya untuk kitab lain.

Penyunting tetap perlu membandingkan kedua teks. Angka yang berulang, parafrasa, dan kata dengan beberapa padanan dapat memicu peringatan keliru. Kesalahan juga bisa luput meskipun hasilnya `TANPA_SINYAL`. Sebelum memeriksa teks dari bidang lain, tinjau kosakata dalam `LEX` dan aturan dalam fungsi `meaning()` di `validasi.py`.

## Privasi dan kontribusi

Laporan dapat memuat cuplikan teks sumber. Simpan data asli, laporan hasil pemeriksaan, dan katalog pribadi di luar repositori publik. Saat melaporkan masalah, gunakan contoh buatan yang singkat. Baca [panduan kontribusi](CONTRIBUTING.md) untuk mengetahui informasi yang perlu disertakan.

## Pengelola dan lisensi

Ahmad Fauzan mengelola proyek ini. Perangkat lunak ini menggunakan [Lisensi Apache 2.0](LICENSE).
