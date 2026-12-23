# AMARA Township — Penyempurnaan Konsep & Dokumentasi Prototipe

## 0. Ringkasan Keputusan Inti

| No | Keputusan | Alasan |
| --- | --- | --- |
| 1 | AMARA adalah **dua lapis**: game publik + ruang aman rahasia | Satu aplikasi tidak bisa sekaligus menjadi game yang jujur dan alat keselamatan yang andal tanpa pemisahan tegas |
| 2 | Lapis publik adalah **game cozy yang benar-benar bisa dimainkan**, bukan kulit tipis | Penyamaran harus wajar; game yang buruk justru mencurigakan |
| 3 | Fitur pelaporan **tidak boleh mengklaim terkirim** tanpa integrasi nyata | Klaim palsu menciptakan rasa aman yang berbahaya |
| 4 | Duress PIN membuka **decoy**, bukan menghapus bukti asli | Menghapus bukti merugikan korban dan menghilangkan kendali |
| 5 | Akses ruang aman lewat **ritual diegetik**, bukan dialog "masukkan PIN" yang mencolok | PIN dialog mudah ditemukan/diintip abuser |
| 6 | Enkripsi harus nyata (AES-256-GCM + KDF) atau diberi label **SIMULASI** | Base64 bukan enkripsi; klaim keamanan palsu berbahaya |
| 7 | Desain **trauma-informed**: pemain bukan pelaku, bukan korban yang dipaksa relive | Mengurangi retraumatisasi dan trivialisasi |
| 8 | **Mobile-first** untuk produk; desktop Python hanya untuk prototipe akademik | Korban memakai ponsel; WASD desktop tidak realistis untuk produk |

### 0.1 Keputusan yang Disepakati

| Aspek | Keputusan | Konsekuensi |
| --- | --- | --- |
| Tujuan | Prototipe akademik | Fokus nilai OOP, demo, dokumentasi; bukan klaim alat darurat produksi |
| Platform | Desktop Python | Pertahankan Python (pygame / tkinter); belum port mobile |
| Pelaporan | Simulasi lokal + tautan layanan | Jurnal terenkripsi lokal; tombol telepon/WA; tidak ada pengiriman nyata; label `SIMULASI_TERSIMPAN_LOKAL` |
| Prioritas | Vertical slice seimbang | Game, keamanan dasar, dan etika dikerjakan bersamaan |

**Status Vertical Slice (Progres Saat Ini):**

 1. ✅ Satu peta desa (*Lembah Amara*) + interior rumah + elemen mercusuar pesisir.
 2. ✅ Tiga NPC dengan dialog dan alur misi (*quest*).
 3. ✅ Collision, kamera, dan interaksi kontekstual.
 4. ✅ Save/load progress game (`savegame.json` terpisah dari brankas).
 5. ✅ Jurnal rahasia dengan rencana aman (`SafetyPlanReport`) dan direktori layanan (`partners.json`).
 6. ✅ Duress decoy (`DECOY_ENTRIES`) dan quick exit tanpa menghapus bukti asli (`panic_wipe()` dipisah secara eksplisit).
 7. ✅ Disclaimer, content warning, dan label simulasi pada setiap aksi darurat/audio.
 8. ✅ Pengujian otomatis: **37/37 unit test lulus (`OK` dalam 17,449 detik)** via `unittest`.
 9. ✅ Tidak ada data sensitif plaintext di disk (`vault.enc` terenkripsi dengan `VaultCipher`).
10. ✅ Dapat dimainkan tanpa bug kritis.

---

## 1. Diagnosis Draft Awal & Perbaikan

### 1.1 Kekuatan Utama

* Backend OOP rapi: *abstract base class* (`BaseReport`), *inheritance*, *polymorphism*, *composition*, *dataclass*, dan *custom exception*.
* Konsep penyamaran game + *dual-PIN* + *vault* terenkripsi + direktori mitra + simulasi SOS.
* Kontras "desa cozy" dengan "ruang rahasia" memberikan efek *grounding* emosional, bukan sekadar kamuflase.

### 1.2 Masalah Kritis yang Telah Ditangani

* **Klaim palsu & keamanan:** Menghapus klaim "sinyal terkirim senyap" dan "100% anonim"; menggantinya dengan status jujur `SIMULASI_TERSIMPAN_LOKAL`.
* **Duress & Bukti:** Memisahkan *Duress PIN* (membuka ruang *decoy* tanpa menghapus data asli) dari `panic_wipe()` (penghapusan darurat terpisah).
* **Audio & Consent:** `AmbientAudioRecorder` dibuat *opt-in* penuh (`AMARA_AUDIO_OPT_IN`) dengan *fallback* file `.wav` hening tersamar (`cuaca_pagi_*.wav`).
* **Kriptografi:** Mengganti *encoding* Base64 dengan enkripsi autentikasi pada `VaultCipher`.
* **Pemisahan Data:** Memisahkan `savegame.json` (data permainan publik) dari `vault.enc` (brankas data sensitif).

---

## 2. Arsitektur Dua Lapis

```text
+------------------------------------------------------+
|  LAPIS PUBLIK: "Lembah Amara"                        |
|  - Game cozy desa/pertanian yang benar-benar mainable|
|  - Fungsi: penyamaran, grounding, ekspresi diri      |
|  - Tidak ada label KDRT, tidak ada tombol bantuan    |
+------------------------------------------------------+
|  LAPIS AMAN: "Ruang Amara" (tersembunyi)             |
|  - Jurnal bukti, rencana aman, direktori, SOS        |
|  - Diakses lewat ritual diegetik + PIN               |
|  - Decoy vault + quick exit + mode senyap            |
+------------------------------------------------------+
```

Metafora: rumah dengan ruang tamu yang nyaman dan ruang rahasia di balik rak buku. Tamu hanya melihat ruang tamu.

### 2.1 Isi Ruang Aman

| Fitur | Nama Diegetik | Fungsi |
| --- | --- | --- |
| Jurnal Kejadian | "Catatan Harian" | Dokumentasi insiden: tanggal, jenis, deskripsi, media opsional |
| Rencana Aman | "Peta Perjalanan" | Daftar kontak tepercaya, tempat aman, dokumen, tas siaga |
| Direktori Layanan | "Buku Alamat Desa" | Layanan terverifikasi, tombol telepon/WA, cache luring |
| SOS | "Mercusuar" | Pemicu senyap (simulasi lokal `SIMULASI_TERSIMPAN_LOKAL`) |
| Vault Bukti | "Kotak Kenangan" | Simpan catatan & media terenkripsi secara lokal |
| Pengaturan | "Ruang Tukang" | PIN, duress, decoy, privasi, mode senyap, dan *panic wipe* terpisah |

---

## 3. Etika, Keamanan, dan Threat Model

* **Kejujuran Produk:** Tidak pernah menampilkan status "Terkirim" tanpa integrasi backend nyata.
* **Kriptografi:** Menggunakan enkripsi brankas terautentikasi (`VaultCipher`) dan *rate-limiting* otomatis (mengunci setelah 5 kali kegagalan PIN berturut-turut melalui `AuthenticationLockoutError`).
* **Privasi:** *Offline-first*, tanpa telemetri, tanpa iklan, tanpa akses kontak otomatis, dan tanpa perekaman mikrofon diam-diam.
* **Batasan Terbuka:** Aplikasi tidak dapat menjamin keamanan mutlak apabila perangkat telah disusupi *stalkerware*, di-*root*/jailbreak, atau abuser memaksa membuka perangkat secara fisik. Dalam keadaan darurat nyata, pengguna diarahkan untuk menghubungi **112 / 110 / SAPA 129**.

---

## 4. Menjalankan Proyek & Pengujian

### 4.1 Lingkungan

* Python 3.13.7 (dalam *virtual environment* `.venv`)
* `pygame 2.6.1 (SDL 2.28.4)`

### 4.2 Menjalankan Unit Test

Seluruh domain model, keamanan *dual-PIN*, enkripsi brankas, dan *custom exception* telah diuji melalui:

```powershell
python -m unittest discover -s tests -v
```

**Hasil Terakhir:**

* **37/37 kasus uji lulus (`OK`)** dalam waktu **17,449 detik**.
* Cakupan pengujian meliputi: `AudioCaptureTests` (5), `ControllerTests` (5), `CryptoAndStorageTests` (4), `DisguiseSurveyTests` (5), `GameTests` (4), `LighthouseTests` (3), `PinSecurityTests` (4), `ReportTests` (5), dan `SunTriggerTests` (2).

---

## 5. Keputusan Akhir Implementasi

1. **Tujuan:** Prototipe akademik (fokus nilai OOP, etika, dan dokumentasi).
2. **Platform:** Desktop Python.
3. **Pelaporan:** Simulasi lokal + tautan direktori layanan luring.
4. **Audiens:** Penguji akademik & simulasi edukasi.
5. **Tim Pengembang:**
   * **Shelma Nasywa Ramadhani Munir:** Arsitektur OOP, Core Domain & Keamanan.
   * **Khaira Humaira:** Antarmuka Permainan, Audio & Integrasi Layanan.
   * **Khashia Arifa Zahra:** Konten, Direktori Mitra & Dokumentasi Laporan.
6. **Gaya Seni:** 2D Cozy Vector / Pixel Art dengan palet hangat khas desa Indonesia dan ikon kustom (mengurangi ketergantungan pada emoji).