# Empat slice payroll dengan batas hukum yang jelas

## Destination

Siapkan amandemen yang review-ready pada spesifikasi payroll kanonis untuk fondasi upah dan bukti lembur, klasifikasi penerima PPh, THR standar, serta register data BPJS. Spesifikasi harus memakai implementasi Odoo Community 20.0 saat ini sebagai baseline dan menetapkan batas yang jelas untuk pekerjaan lanjutan; implementasi kode dilakukan setelah peta selesai.

## Notes

- Ini satu bounded context Payroll Indonesia pada paket dua addon `l10n_id_payroll` dan `l10n_id_payroll_account`; fitur payroll non-akuntansi tetap dapat dipakai tanpa addon akuntansi.
- Fondasi payroll, PPh 21 v1, THR, dan operasi BPJS sudah memiliki spesifikasi atau implementasi di repo. Perbarui spesifikasi kanonis yang ada; jangan menduplikasi kemampuan yang sudah shipped.
- Peta baru ini membuka kembali keluarga klasifikasi penerima PPh yang sebelumnya ditunda di [Prioritize later statutory candidates](../indonesian-payroll-current-release-alignment/issues/02-prioritize-later-statutory-candidates.md); peta ini tidak membuka kembali fasilitas DTP atau pesangon.
- Gunakan [riset dasar hukum backlog](../indonesian-payroll-statutory-roadmap/research/07-later-backlog-legal-basis.md), [audit gap rilis](../indonesian-payroll-salary-configuration/current-release-gap-audit.md), spesifikasi fitur, `GLOSSARY.md`, dan ADR terkait sebagai konteks awal.
- UU 27/2026 menjadi baseline ketenagakerjaan; aturan lama digunakan hanya sejauh selaras dengannya. Jangan mengotomatisasi pilihan hukum yang masih diperselisihkan.
- Untuk tiap slice, bedakan kewajiban hukum dari pilihan workflow atau antarmuka produk.
- Peta ini menghasilkan batas dan spesifikasi siap implementasi, bukan perubahan kode atau hasil tes.

## Decisions so far

- [01: Fondasi upah dan bukti lembur](issues/01-foundation-wage-and-overtime-evidence.md) menetapkan wage basis bulanan/harian/jam/hasil-unit serta bukti lembur; absensi dan hitung otomatis lembur di luar.
- [02: Klasifikasi penerima PPh](issues/02-pph-recipient-classification-scope.md) memasukkan kategori dan metode eksplisit PMK 168/2023; jalur tanpa dasar/input jelas diblokir.
- [03: THR standar](issues/03-standard-thr-baseline.md) mempertahankan baseline yang sudah shipped dan hanya mengubah konflik hukum terverifikasi atau bridge PPh eksplisit.
- [04: Register BPJS](issues/04-bpjs-register-data-boundary.md) memakai mapping dan operations record yang ada; data efektif baru hanya untuk kewajiban terverifikasi.

Implementasi: [spec siap-agent](spec.md), dengan tiket [fondasi upah](issues/05-foundation-wage-overtime.md), [klasifikasi PPh](issues/06-pph-recipient-classification.md), [THR standar](issues/07-standard-thr-baseline.md), dan [register BPJS](issues/08-bpjs-register-data.md).

## Remaining legal gates

- Implement calculation methods only where statutory rules and required inputs are explicit; stop rather than infer ambiguous categories or treaty eligibility.
- Keep PPh 26 snapshots separate from employer PPh 21 final reconciliation after a mid-year residency change until a reviewed transition path is specified.
- Add BPJS effective-dated fields only after a program-specific matrix cites the obligation, source, effective period, provenance, access scope, and retention need.

## Out of scope

- Implementasi kode, migrasi database lama, atau verifikasi tes; semuanya setelah spesifikasi disetujui.
- Otomatisasi jumlah upah lembur sebelum dasar upah lembur yang selaras dengan UU 27/2026 dipastikan.
- Fasilitas DTP dan fasilitas pajak khusus; pesangon dan pembayaran akibat berakhirnya hubungan kerja.
- THR untuk pekerja borongan/hasil dengan masa kerja di bawah 12 bulan ketika kategori hukumnya tidak jelas, serta klasifikasi PPh untuk THR terpisah yang dibayar setelah hubungan kerja berakhir.
- Integrasi file/API payroll ke BPJS dan otomasi portal; aturan yang ditinjau mewajibkan pelaporan data, bukan konektor vendor tertentu.
- Payroll pemerintah/ASN, penggantian mesin payroll umum, dan proses pembayaran bank.
