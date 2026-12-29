# BPJS employer exchange channels

Checked 2026-12-29. This report uses BPJS Kesehatan and BPJS Ketenagakerjaan primary sources. It covers private-employer PPU administration. Findings about absent interfaces mean that I did not find a public BPJS-owned specification; they do not prove that no private bilateral arrangement exists.

## Summary

| Agency | Documented employer route | File exchange | Public employer API evidence |
|---|---|---|---|
| BPJS Kesehatan | e-Dabu Badan Usaha, with collective administration through a BPJS-provided information system | BPJS's service guide also describes a signed EDIPE form submitted for migration at a BPJS office. Current public file-upload schemas and formats were not verified. | No public employer API or technical specification found. |
| BPJS Ketenagakerjaan | SIPP web portal for company, worker, wage, contribution and monthly reporting; EPS for payment codes and payment monitoring | SIPP's public FAQ documents mass worker upload and an Excel wage template upload. SIPP's older desktop-channel page also mentions uploading an output file, without specifying its format. | No public employer API or general partner onboarding specification found. Official sources describe bank-to-BPJS payment H2H and institution-to-institution H2H; a 2026 HRIS H2H announcement is a possible collaboration, not a documented generally available employer API. |

For both agencies, the supported interface evidenced publicly is an employer-facing portal and, where documented, a human-prepared file upload. Payment-network H2H should not be read as payroll-system submission access.

## BPJS Kesehatan

### Employer and participant records

BPJS Kesehatan's current public website lists **e-Dabu Badan Usaha** as a service. Its older public service guide says private companies can register PPU workers collectively through the information system BPJS provides. As an alternative, the company may complete the EDIPE (Formulir Daftar Isian Peserta Elektronik), have it approved by the company leader, and submit it to a BPJS office for migration. The guide also says employers must provide worker and family identities and wage data, and report changes to company, worker, family and wage data. The current homepage confirms e-Dabu is still listed, but does not confirm whether the EDIPE fallback is still available. [BPJS Kesehatan homepage](https://www.bpjs-kesehatan.go.id/), [Panduan Layanan JKN-KIS, PPU company registration and employer duties](https://www.bpjs-kesehatan.go.id/uploads/information/4bd28c6ea8f022040f6eb93cfcd6e723.pdf#page=19), [same guide, PPU business registration](https://www.bpjs-kesehatan.go.id/uploads/information/4bd28c6ea8f022040f6eb93cfcd6e723.pdf#page=35)

A BPJS Kesehatan Semarang Segmen Usaha tutorial shows a logged-in e-Dabu business user opening **Peserta → Input Data**, looking up the worker by NIK, then choosing the family-addition mutation and relationship. This is evidence of a direct, interactive portal workflow for that change. It does not establish an unattended submission route. [BPJS Kesehatan Semarang Segmen Usaha, family addition in e-Dabu (2024)](https://www.youtube.com/watch?v=9crbOBvra_k)

The service guide identifies collective submission through the BPJS system, but it does not publish a current e-Dabu data dictionary, a versioned upload template, or supported CSV/XLS/XLSX/fixed-width schemas. The EDIPE route is a signed form for branch-side migration, not a documented direct API. I could not verify a current BPJS-owned public source describing e-Dabu mass-import limits, validation results, exact wage-change upload steps, export formats, or a technical employer API. Treat those details as unknown; do not infer a supported integration from the presence of e-Dabu itself.

Participants also have Mobile JKN self-service flows for supported enrollment and data changes. The official user manual describes app-based screens and PIN/OTP verification. Those are participant-authenticated flows, separate from an employer's PPU reporting channel and not evidence of a payroll batch/API interface. [BPJS Kesehatan Mobile JKN administration manual](https://www.bpjs-kesehatan.go.id/user-manual-mobile-jkn/administrasi%20JKN.html)

### Bills, payments and reconciliation

BPJS Kesehatan's public service guide says a private-sector PPU employer pays worker and family contributions through a cooperating payment channel using the business entity's virtual account (VA). That is a partner-payment flow after the employer has registered/reported its data; it is not documented as a payroll-to-BPJS payment API. [Panduan Layanan JKN-KIS, PPU payment](https://web.bpjs-kesehatan.go.id/uploads/information/4bd28c6ea8f022040f6eb93cfcd6e723.pdf#page=59)

The public guide confirms a VA-based payment path, but I could not verify a current BPJS-owned public specification for e-Dabu billing downloads, a payment-status callback, reconciliation file formats, or automatic bank-to-payroll matching. The exact current portal steps for the bill, receipt, and paid-status review therefore remain unknown from public official documentation. The guide is an older public service document; confirm current VA partner and portal behavior inside the employer's e-Dabu account.

### Authorization and automation limits

The public BPJS guide assigns collective PPU administration to the employer/PIC and requires the EDIPE alternative to be authorized by the company leader. It also makes the employer responsible for correct worker/family and wage data. Public current e-Dabu materials do not describe its user-role matrix, account approval steps, delegated API credentials, rate limits, or a bot policy. An authenticated employer portal and an approved paper-form route are documented; unattended automation and direct system-to-system submission are not.

## BPJS Ketenagakerjaan

### SIPP enrollment, changes and wage reporting

SIPP is the official online company participant-reporting site. BPJS describes its scope as company data, worker data, wage data and contribution calculation. Its public FAQ lists worker additions, worker changes/deactivation, wage changes, contribution monitoring, contribution payment and penalties among its functions. The FAQ is not version-dated, so account screens and templates should be treated as version-sensitive. It names the authorized company administrator as the user and distinguishes company, personnel and payroll roles. [SIPP portal](https://sipp.bpjsketenagakerjaan.go.id/), [BPJS Ketenagakerjaan SIPP FAQ](https://www.bpjsketenagakerjaan.go.id/search.html)

For direct portal entry, the FAQ describes adding a worker individually by confirming an existing BPJS participant card number or filling out a worker profile, adding family details where relevant, reviewing and saving. It also documents a mass-upload option for workers. The exact participant-upload template name, extension, sheet/column schema and row/size limits are not stated in the public FAQ. [SIPP FAQ, worker add and upload steps](https://www.bpjsketenagakerjaan.go.id/search.html)

For wage reporting, the FAQ describes a manual file-exchange path: the logged-in employer chooses **Upload Upah**, downloads the portal's template, fills it, chooses the file, uploads it, and waits for validation. It explicitly calls the template an Excel file, but does not identify an extension, sheet names, column list, version, or batch limit. It says the upload format should be text and worker birth date must not be blank. This is manual preparation and upload into SIPP, not direct submission from payroll software. [SIPP FAQ, wage upload and validation](https://www.bpjsketenagakerjaan.go.id/search.html)

The SIPP site separately says users of **Kanal Pelaporan Data Perusahaan Desktop** can upload an output file to the web portal. It does not publish that file's format or current compatibility details. Keep this distinct from the SIPP Excel wage template; neither statement documents a direct API. [SIPP portal, scope and desktop upload note](https://sipp.bpjsketenagakerjaan.go.id/)

Monthly data is finalized in SIPP after a recalculation. BPJS's FAQ says that after finalization, worker counts, wages and worker reports for that period cannot be changed; the next month's input follows approval and reconciliation by the company's Account Relationship (AR) officer. The FAQ describes company, personnel and payroll roles: one company-level officer, with additional payroll/personnel users; personnel can add/remove workers but not change wages, while payroll can change wages and finalize but not change worker records. It also says additional NPP access requires AR approval. [SIPP FAQ, roles, finalization and NPP access](https://www.bpjsketenagakerjaan.go.id/search.html)

Current SIPP account onboarding requires the company's NPP and division, user login details, and an existing participant-card identity (KPJ), followed by phone OTP and email activation. SIPP's user terms say the account holder must be authorized within the company to report participant data and is responsible for the account and participant-data confidentiality. [SIPP user guide](https://sipp.bpjsketenagakerjaan.go.id/panduan-pengguna), [SIPP terms and privacy notice](https://sipp.bpjsketenagakerjaan.go.id/)

### Bills, payment and reconciliation

BPJS says an employer contribution code can be generated in EPS, generated automatically by SIPP after worker mutations are completed, or sent by SMS to employers enrolled in Payment Reminder System (PRS). The official payment page describes the code as an 11-digit random number and lists payment through bank counters, ATMs and internet/online banking. [BPJS Ketenagakerjaan contribution payment channels](https://www.bpjsketenagakerjaan.go.id/cara-membayar-iuran.html)

EPS is the employer payment and monitoring portal. Its official guide shows company selection, creating a payment code for an iuran period, entering contribution and any penalty amounts, confirming, and viewing/printing the resulting invoice. Its transaction list shows company/division, period, amount and unpaid/paid status. The FAQ permits correction/deletion only while a code is unpaid; if a bank receipt exists but EPS still says unpaid, the employer is directed to the bank or AR, and is told not to correct the code. [EPS user manual](https://eps.bpjsketenagakerjaan.go.id/user-manual.pdf), [BPJS Ketenagakerjaan FAQ, EPS](https://www.bpjsketenagakerjaan.go.id/search.html)

BPJS's official FAQ says electronic reminders/claims can be sent by email, PRS and other BPJS-designated channels. It says a PRS reminder can reflect the prior month's contribution or newer worker/wage mutations that are ready for reconciliation; unresolved differences should be raised through SIPP or the BPJS branch officer. This documents a portal/manual reconciliation path with AR escalation, not a published reconciliation file or payroll API. [BPJS Ketenagakerjaan FAQ, billing notices and PRS differences](https://www.bpjsketenagakerjaan.go.id/search.html)

EPS describes H2H as a bank-to-BPJS payment and monitoring channel. Its registration is for company officers authorized to pay contributions, with NPP and a company-user email. This is a payment rail between participating banks and BPJS, not a public payroll submission API. [EPS portal](https://eps.bpjsketenagakerjaan.go.id/), [BPJS Ketenagakerjaan FAQ, EPS authorization](https://www.bpjsketenagakerjaan.go.id/search.html)

### APIs, partners and automation limits

BPJS Ketenagakerjaan's 2024 integrated report describes secure API-gateway/closed H2H links to ministries and agencies and calls out direct H2H exchange for JKP between BPJS and the Ministry of Manpower. These are government/agency connections, not a published employer API. In a 2026 announcement, BPJS and Telkom describe HRIS H2H as a collaboration opportunity that could be developed and a hoped-for model; that announcement does not publish partner eligibility, protocol, schema, or a generally available payroll interface. [BPJS Ketenagakerjaan 2024 Integrated Report](https://www.bpjsketenagakerjaan.go.id/assets/uploads/laporan_tahunan/Laporan_Terintegrasi_BPJS_Ketenagakerjaan_2024_5mb_publish.pdf#page=134), [BPJS Ketenagakerjaan–Telkom announcement](https://www.bpjsketenagakerjaan.go.id/berita/29630/Perluas-Pelindungan-Pekerja%2C-Bpjs-Ketenagakerjaan-Gandeng-Telkom-Indonesia)

No public employer-facing SIPP API specification, OAuth/service-account flow, webhook, sandbox, partner enrollment process, or permission to automate the portal was found. The official service requires named employer users, OTP/email activation, login, explicit uploads and finalization, and assigns data/account responsibility to the employer user. BPJS does not publicly state a general bot prohibition or allowlist in the sources reviewed, so policy on browser automation remains unknown; the documented support boundary is the interactive portal, its manual upload templates, and separate bank payment channels.

## Unknowns to keep visible

- BPJS Kesehatan: current e-Dabu upload formats/limits, wage-upload workflow, bill and receipt export formats, payment-status integration, user-role/authorization detail, and any private employer API or partner process.
- BPJS Ketenagakerjaan: exact SIPP participant/wage template schemas and limits, desktop output-file format, downloadable reconciliation schema, employer API/private H2H onboarding, and an explicit automation policy.
- For both agencies, public documentation does not support assuming that browser access, bank H2H, or government H2H can be reused as a payroll integration endpoint.
