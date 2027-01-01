# Putuskan bentuk register data BPJS

Map: [Empat slice payroll dengan batas hukum yang jelas](../map.md)
Type: grilling
Blocked by: None
Status: resolved

## Question

Ketika menyebut “register data BPJS”, apakah yang dimaksud adalah data master efektif perusahaan/peserta yang terpisah dari log perubahan, atau cukup memakai `Statutory employer mapping` dan `BPJS operations record` yang sudah ada?

Kewajiban hukum mencakup data pemberi kerja, pekerja, keluarga yang relevan, pembaruan, serta tindak lanjut pelaporan. Spesifikasi dan addon yang ada sudah menyimpan `Statutory employer mapping`, perubahan peserta/upah, pemilik tugas, tenggat yang terverifikasi, status, referensi agensi, dan bukti portal manual.

Putuskan data minimum per program, sumber nilai efektif, relasi antara current state dan riwayat operasi, serta aturan akses dan retensi. Jangan menyamakan pertukaran data antarlembaga BPJS dengan kewajiban API vendor payroll.

**Rekomendasi:** gunakan mapping pemberi kerja dan record operasi program yang ada; tambahkan data efektif hanya bila dibutuhkan untuk memenuhi kewajiban yang terverifikasi, hindari master paralel, dan tetap gunakan pengiriman portal manual tanpa API atau format file baru.

## Answer

Gunakan `Statutory employer mapping` dan `BPJS operations record` sebagai sumber data; jangan membuat master paralel. Sebelum field baru ditambahkan, petakan data, kewajiban dan sumber resmi per program, periode efektif, provenance, akses, serta retensi. Tambahkan data efektif hanya untuk kewajiban terverifikasi yang belum terwakili. Portal tetap manual tanpa API/format file baru. Lihat [spec](../spec.md) dan [tiket implementasi](08-bpjs-register-data.md).
