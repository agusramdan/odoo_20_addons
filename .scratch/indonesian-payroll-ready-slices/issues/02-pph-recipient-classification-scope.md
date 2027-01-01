# Tentukan cakupan klasifikasi penerima PPh

Map: [Empat slice payroll dengan batas hukum yang jelas](../map.md)
Type: grilling
Blocked by: None
Status: resolved

## Question

Apa cakupan “klasifikasi PPh” pada spesifikasi baru: pertahankan kalkulator PPh 21 yang sekarang untuk pegawai tetap dan tidak tetap dalam negeri, atau promosikan jalur klasifikasi dan pemotongan eksplisit PMK 168/2023 untuk kategori tambahan juga?

Kategori yang perlu diputuskan meliputi non-residen/PPh 26, komisaris atau pengawas dengan imbalan tidak teratur, Bukan Pegawai, peserta kegiatan, penerima pensiun atau penarikan dana pensiun tertentu, dan mantan pegawai. Bedakan data klasifikasi penerima dari ketersediaan metode hitung, bukti pendukung, dan rekonsiliasi pajak. Status residensi pajak harus eksplisit dan tidak boleh ditebak dari kewarganegaraan. Fasilitas DTP tetap di luar slice ini.

**Rekomendasi:** masukkan kategori penerima dan metode pemotongan yang secara eksplisit ditentukan PMK 168/2023, termasuk jalur PPh 26 dan tarif perjanjian pajak bila ada bukti; beri tiap kategori aturan dan bukti sendiri, tanpa memperluasnya menjadi fasilitas pajak atau rezim pesangon.

## Answer

Dipilih cakupan klasifikasi penerima dan metode yang eksplisit di PMK 168/2023, termasuk PPh 26 dan perlakuan treaty rate hanya dengan bukti. Residency harus eksplisit dan tidak diturunkan dari kewarganegaraan; kategori tanpa metode/input yang jelas diblokir, bukan ditebak. Route domestik yang sudah shipped dipertahankan; PPh 26 diperluas di luar route pegawai bulanan yang ada. Bila residensi berubah dalam tahun pajak, snapshot PPh 26 tetap terpisah dan tidak otomatis dikreditkan pada rekonsiliasi PPh 21 pemberi kerja. DTP, pesangon, dan pajak THR terpisah setelah hubungan kerja berakhir tetap di luar. Lihat [spec](../spec.md) dan [tiket implementasi](06-pph-recipient-classification.md).
