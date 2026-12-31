# Tetapkan apakah THR standar memakai baseline yang sudah ada

Map: [Empat slice payroll dengan batas hukum yang jelas](../map.md)
Type: grilling
Blocked by: None
Status: resolved

## Question

Untuk cakupan THR standar, apakah peta ini mempertahankan spesifikasi dan kemampuan THR yang sudah ada sebagai baseline, atau membuka kembali desain THR sebagai pekerjaan baru?

Baseline yang ada mencakup pekerja langsung PKWTT/PKWT, ambang masa kerja dan prorata, wage basis bulanan, rata-rata pekerja harian, hourly part-time, unit-result dengan jendela riwayat yang didukung, occurrence hari raya, snapshot, pembayaran, dan rekonsiliasi. Kasus unit-result dengan riwayat pendek yang tidak ditetapkan aturan serta pajak THR terpisah setelah hubungan kerja berakhir sudah dibatasi.

**Rekomendasi:** pakai spek dan implementasi THR saat ini sebagai baseline; hanya ubah bagian yang ternyata bertentangan dengan sumber hukum atau keputusan baru untuk klasifikasi PPh. Jangan menduplikasi alur THR yang sudah shipped.

## Answer

Spesifikasi dan implementasi THR saat ini menjadi baseline. Perubahan hanya untuk konflik dengan sumber hukum terverifikasi atau kebutuhan eksplisit pada bridge klasifikasi PPh. Alur occurrence, snapshot, pembayaran, dan rekonsiliasi tidak diduplikasi. Lihat [spec](../spec.md) dan [tiket implementasi](07-standard-thr-baseline.md).
