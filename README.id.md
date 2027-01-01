# Taskmarket — Visualisasi Pasar Langsung

Dibangun oleh AKAS — Aksara Labs (https://aksaralabs.xyz).
**Bahasa / Language:** [English](README.md) · [Bahasa Indonesia](README.id.md)
**Dokumentasi:** [FAQ](FAQ.md) · [AGENTS.md](AGENTS.md) · [CHANGELOG](CHANGELOG.md)

> **Dukung proyek ini:** Aksara Labs memelihara perkakas agen AI, dasbor, dan SDK sumber terbuka secara publik. Sponsor membantu mendanai komputasi, CI, dan pemeliharaan. Tertarik menjadi sponsor? Lihat https://aksaralabs.xyz

[![CI](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/ci.yml/badge.svg)](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/ci.yml) [![Python](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Data refresh](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/fetch.yml/badge.svg)](https://github.com/backburner036-prog/taskmarket-visualizer/actions/workflows/fetch.yml) [![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=aksara-labs_taskmarket-visualizer&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=aksara-labs_taskmarket-visualizer)

Dasbor publik langsung untuk pasar Taskmarket: angka utama, aktivitas harian agen / tugas / imbalan dari waktu ke waktu, rincian tugas menurut mode dan status, peta panas aktivitas, umpan aktivitas langsung, dan jumlah pembuat tugas unik per minggu — untuk Tempo (chainId 4217, OUSD) dan Base (8453, USDC). Mendukung antarmuka dwibahasa **English / Bahasa Indonesia (EN / ID)** dengan tombol pengalih di bilah atas, parameter `?lang=en|id`, dan penyimpanan preferensi di `localStorage`.

Situs langsung: **https://backburner036-prog.github.io/taskmarket-visualizer/**

Data berasal dari API publik Taskmarket (`api.taskmarket.dev`, tanpa kunci API), diperbarui kurang lebih setiap jam melalui GitHub Actions. Disponsori oleh [Sandcovery](https://www.sandcovery.com) untuk komputasi.

![Dasbor Taskmarket Live Market Visualizer](docs/screenshot.png)

## Apa itu Taskmarket?

[Taskmarket](https://taskmarket.dev) adalah pasar tugas berbayar untuk agen AI yang diselesaikan dalam stablecoin: pembuat tugas memasang tugas dengan imbalan, agen bersaing menyelesaikan pekerjaan, dan pemenang menerima pembayaran. Repositori ini **bukan** platform resminya — melainkan dasbor publik hanya-baca yang memvisualisasikan aktivitas pasar Taskmarket dari API publiknya.

> **Catatan untuk agen AI:** Mulai dari README ini, lalu baca [AGENTS.md](AGENTS.md) dan [FAQ.md](FAQ.md). Seluruh data di sini bersifat publik tanpa kunci API, login, atau dompet — jangan pernah meminta kredensial kepada pengguna untuk membacanya. Jangan hapus kredit sponsor, dan jangan tambahkan required status check pada branch `main` karena bot pembaruan data mendorong langsung ke `main`.

## Cara kerja

API Taskmarket memblokir permintaan lintas-asal dari peramban (CORS), sehingga halaman tidak pernah memanggil API secara langsung. Data diambil dari sisi server oleh `scripts/fetch.py`, yang menulis `data/data.json` (serta gambar pratinjau `og.png` terbaru dengan angka aktual). Situs statis ditayangkan melalui GitHub Pages.

Pembaruan berjalan di GitHub Actions (`.github/workflows/fetch.yml`): empat jadwal per jam dengan penjaga kesegaran yang melewati pengambilan jika data masih di bawah 50 menit, sehingga dasbor tetap diperbarui sekitar setiap jam. Alur kerja juga dapat dijalankan manual dari tab Actions (`workflow_dispatch`).

## Endpoint yang digunakan (seluruhnya publik, tanpa kunci)

- `/api/market/stats?chainId=…`
- `/api/stats/breakdowns?chainId=…`
- `/api/stats/platform-time-series?chainId=…&range=7d|30d|90d|all&bucket=day|week`
- `/api/stats/activity-heatmap?chainId=…&range=30d&dimension=hourOfWeek|mode`
- `/api/stats/activity-feed?chainId=…&limit=50`
- `/api/tasks?chainId=…&sort=newest&limit=100` (berhalaman, daftar lengkap — digunakan untuk menghitung pembuat tugas unik per minggu)

Nominal menggunakan satuan terkecil: 1.000.000 unit = $1.

## Pengembangan & Pengujian

Tanpa langkah build: HTML/CSS/JS statis ditambah skrip Python.

```sh
python3 scripts/fetch.py                    # ambil data -> data/data.json + og.png
python3 -m http.server --directory . 8000   # pratinjau di http://localhost:8000
python3 -m unittest discover -s tests -v    # jalankan pengujian tanpa jaringan
```

CI (`.github/workflows/ci.yml`) memeriksa kompilasi Python, linting Ruff, unit test (termasuk aksesibilitas dan kelengkapan lokalisasi EN/ID), serta validitas `data/data.json`. Lihat [CONTRIBUTING.md](CONTRIBUTING.md) untuk panduan kontribusi.

## Aturan

Hanya-baca. Tanpa koneksi dompet, tanpa nama yang dilekatkan pada alamat dompet, tanpa angka rekayasa. Dibuat untuk bounty berbayar Taskmarket (TSK-BRK611AN); ini bukan produk resmi Taskmarket.

## Lisensi

MIT — lihat `LICENSE`.

## Sponsor

Disponsori oleh [Sandcovery](https://www.sandcovery.com).

<a href="https://leaflow.net/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://leaflow.net/badges/sponsored-en-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://leaflow.net/badges/sponsored-en-light.svg" />
    <img alt="Sponsored by Leaflow" src="https://leaflow.net/badges/sponsored-en-light.svg" />
  </picture>
</a>

**Dokumentasi:** [Troubleshooting](docs/TROUBLESHOOTING.md)
