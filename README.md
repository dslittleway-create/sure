# sure

Untuk membantu — repo ini dikonfigurasi untuk me-render video MP4
menggunakan GitHub Actions dan FFmpeg.

## Cara render

Ada dua cara:

1. **Manual (dispatch):** buka tab **Actions** → **Render video** →
   **Run workflow**, isi teks dan pengaturan video, lalu jalankan.
2. **Lewat Muse:** Muse memperbarui `render-request.json` dan
   push ke branch `main`. Push itu otomatis menjalankan workflow
   **Render video**.

Hasil render tersedia sebagai artifact bernama **rendered-video**
di halaman run GitHub Actions, dan disimpan selama 14 hari.

## Pengaturan

`render-request.json` berisi:

- `text` — teks yang tampil di video
- `duration_seconds` — durasi video (1–300 detik)
- `width` dan `height` — ukuran video dalam piksel
- `fps` — frame per detik
- `background_color` dan `text_color` — warna hex, misalnya `#111827`
- `output_name` — nama file MP4 hasil render

Saat workflow dijalankan manual, input di halaman Actions menimpa
nilai di `render-request.json`.
