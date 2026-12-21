AMARA versi Penyempurnaan Konsep "Game Pelaporan KDRT"

## 0. Ringkasan Keputusan Inti

| No | Keputusan | Alasan |
|----|-----------|--------|
| 1 | AMARA adalah **dua lapis**: game publik + ruang aman rahasia | Satu aplikasi tidak bisa sekaligus menjadi game yang jujur dan alat keselamatan yang andal tanpa pemisahan tegas |
| 2 | Lapis publik adalah **game cozy yang benar-benar bisa dimainkan**, bukan kulit tipis | Penyamaran harus wajar; game yang buruk justru mencurigakan |
| 3 | Fitur pelaporan **tidak boleh mengklaim terkirim** tanpa integrasi nyata | Klaim palsu menciptakan rasa aman yang berbahaya |
| 4 | Duress PIN membuka **decoy**, bukan menghapus bukti asli | Menghapus bukti merugikan korban dan menghilangkan kendali |
| 5 | Akses ruang aman lewat **ritual diegetik**, bukan dialog "masukkan PIN" yang mencolok | PIN dialog mudah ditemukan/diintip abuser |
| 6 | Enkripsi harus nyata (AES-GCM + KDF) atau diberi label **SIMULASI** | Base64 bukan enkripsi; klaim keamanan palsu berbahaya |
| 7 | Desain **trauma-informed**: pemain bukan pelaku, bukan korban yang dipaksa relive | Mengurangi retraumatisasi dan trivialisasi |
| 8 | **Mobile-first** untuk produk; desktop Python hanya untuk prototipe akademik | Korban memakai ponsel; WASD desktop tidak realistis untuk produk |

### 0.1 Keputusan yang Disepakati

| Aspek | Keputusan | Konsekuensi |
|-------|-----------|-------------|
| Tujuan | Prototipe akademik | Fokus nilai OOP, demo, dokumentasi; bukan klaim alat darurat produksi |
| Platform | Desktop Python | Pertahankan Python; implementasi tkinter murni; belum port mobile |
| Pelaporan | Simulasi lokal + tautan layanan | Jurnal terenkripsi lokal; tombol telepon/WA; tidak ada pengiriman nyata; label SIMULASI |
| Prioritas | Vertical slice seimbang | Game, keamanan dasar, dan etika dikerjakan bersamaan |

**Definisi selesai vertical slice:**
1. Satu peta desa + satu interior rumah.
2. Tiga NPC dengan dialog dan satu quest.
3. Collision, kamera, dan interaksi kontekstual.
4. Save/load progress game.
5. Jurnal rahasia dengan rencana aman dan direktori layanan.
6. Duress decoy dan quick exit.
7. Disclaimer, content warning, dan label simulasi.
8. Minimal 10 unit test untuk domain.
9. Tidak ada data sensitif plaintext di disk.
10. Bisa dimainkan 10 menit tanpa bug kritis.

---

## 1. Diagnosis Draft Saat Ini

### 1.1 Yang Sudah Kuat

- Backend OOP rapi: abstract base class, inheritance, polymorphism, composition, dataclass, custom exception. Ini nilai akademik yang jelas.
- Ide penyamaran game + PIN ganda + vault + direktori mitra + SOS adalah inti yang kuat.
- Kontras "desa cozy" dengan "ruang rahasia" punya potensi emosional: game menjadi grounding, bukan sekadar kamuflase.
- Pemisahan folder `models/`, `services/`, `gui/`, `exceptions/` sudah benar secara arah.

### 1.2 Masalah Kritis

#### A. Keselamatan dan Etika

1. **Klaim "sinyal terkirim senyap" palsu.** Saat ini tidak ada pengiriman nyata. Ini bahaya nyata bagi korban.
2. **Duress menghapus bukti asli.** `trigger_quick_exit_wipe()` menghapus vault. Bukti justru aset berharga korban.
3. **Klaim "100% anonim" tidak benar.** Metadata perangkat, file lokal, stalkerware, dan screenshot tetap bisa membocorkan.
4. **Rekaman audio senyap tanpa persetujuan.** Berisiko etis dan legal; di Indonesia perekaman tanpa consent bisa bermasalah.
5. **PIN hardcoded** di `main_gui.py` (`250826`, `911911`). Tidak ada setup, tidak ada hashing.
6. **Base64 disebut enkripsi.** Itu encoding, bukan enkripsi. Siapa pun bisa membuka `session_vault.enc`.
7. **Tidak ada threat model, disclaimer, content warning, atau jalur untuk pengguna berisiko tinggi.**
8. **Dialog "Kode Izin Wali Kota" mencolok.** Abuser yang melihat sekali bisa menebak ada ruang rahasia.
9. **Hadiah game untuk Duress PIN** (`+500 koin`) terasa janggal dan mengaburkan fungsi darurat.
10. **Tidak ada solusi untuk perangkat yang dipantau.** Semua fitur mengasumsikan perangkat aman.

#### B. Game Design

1. Loop terlalu tipis: perah susu, panen gandum, jual. Cepat habis.
2. NPC statis, tanpa dialog, tanpa relasi, tanpa memori.
3. Tidak ada collision; pemain menembus bangunan dan pagar.
4. Hanya satu layar statis: tidak ada kamera, interior, siklus waktu, cuaca.
5. Progression dangkal; stamina menghukum tanpa alasan bermakna.
6. Tidak ada quest, konflik, atau cerita yang mengikat.
7. HUD padat; teks melayang tumpang tindih; emoji dipakai sebagai ikon utama.
8. Tidak ada save/load; progress hilang saat aplikasi ditutup.
9. Input desktop-only (WASD/klik); tidak cocok untuk ponsel.
10. Tidak ada onboarding/tutorial.

#### C. Teknis

1. Seluruh logika game ada di GUI (637 baris), sulit diuji dan dikembangkan.
2. Fisika bergantung frame rate; tidak ada delta time.
3. Data NPC, peta, dan mitra hardcoded.
4. Tidak ada test sama sekali.
5. Suara memakai `winsound` (Windows-only) dan berbunyi tiba-tiba; bisa menarik perhatian.
6. Tidak ada penanganan error yang ramah pengguna.
7. Tidak ada pemisahan save game dan vault sensitif.

#### D. Presentasi

1. Nama "Sunnyvale Chronicles" terasa impor dan tidak berakar pada konteks Indonesia.
2. Visual masih kumpulan bentuk datar; belum terasa seperti game yang selesai.
3. Belum ada dokumen desain yang menjelaskan keputusan, sehingga sulit dievaluasi.

### 1.3 Pertanyaan Identitas yang Harus Dijawab

Ada tiga kemungkinan produk yang sangat berbeda:

| Arah | Isi | Konsekuensi |
|------|-----|-------------|
| A. Alat keselamatan nyata | Pelaporan, SOS, vault, direktori | Butuh mitra resmi, audit keamanan, tanggung jawab hukum |
| B. Serious game / awareness | Cerita interaktif, edukasi, validasi | Tidak mengirim laporan; fokus empati dan informasi |
| C. Hybrid | Game + ruang aman | Paling sesuai visi, tetapi paling berisiko dan paling mahal |

**Rekomendasi:** bangun C secara bertahap. Untuk prototipe akademik, posisikan sebagai B+ (game + alat lokal) dengan label simulasi yang jujur. Untuk produk, baru naik ke A setelah ada mitra dan audit.

---

## 2. Benchmark: Game dan Aplikasi Sejenis

### 2.1 Tabel Perbandingan

| Referensi | Kekuatan | Risiko/Kegagalan | Pelajaran untuk AMARA |
|-----------|----------|------------------|-----------------------|
| **Aspire News** | Penyamaran sebagai aplikasi berita; SOS tiga ketuk; quick exit ke halaman acak | Kebocoran 4.000 rekaman suara di server tak terlindungi | Penyamaran + transmisi nyata menuntut keamanan serius; jangan simpan bukti sensitif sembarangan |
| **Bright Sky** | Direktori layanan, edukasi, deteksi tanda bahaya | Tidak menyamar; mudah ditemukan | Direktori dan edukasi harus akurat, terverifikasi, dan luring |
| **myPlan** | Penilaian risiko + rencana tindakan; untuk korban dan teman | Bukan pengganti layanan darurat | Sertakan rencana aman yang actionable, bukan hanya formulir |
| **Noonlight / Silent Beacon** | Tahan tombol untuk alert; PIN untuk membatalkan | Salah tekan / alarm palsu | Gestur darurat harus rendah friksi, tetapi punya mekanisme batal yang aman |
| **VictimsVoice** | Dokumentasi bukti; PWA berpassword | Data tetap bisa diakses jika perangkat dikuasai | Jurnal bukti harus bisa diekspor dan dipakai untuk pendampingan hukum |
| **A Beautiful Story** | Metafora penguin; siklus kekerasan; keluar adalah bagian paling berbahaya; tidak menyalahkan korban | Bisa terlalu abstrak | Kamuflase emosional bekerja; jangan modelkan kekerasan grafis; sediakan tautan bantuan |
| **Umfeld** | Desa fiktif; perspektif lingkungan sosial; jaringan sekutu | Fokus pada saksi, bukan korban | Latar desa bisa dipakai untuk menunjukkan kontrol sosial dan dukungan komunitas |
| **Wednesdays** | Game dalam game (taman); pemain memerankan keluarga, bukan korban; aksesibilitas | Topik berat tetap bisa memicu distress | Jangan jadikan pemain sebagai korban; sediakan jeda dan peringatan konten |
| **Last Call** | Tugas biasa (memaket barang) sebagai kendaraan emosi; harapan | Sangat personal, sulit digeneralisasi | Aktivitas domestik bisa membawa makna; akhiri dengan harapan, bukan kekalahan |
| **The Wreck** | Trauma, ingatan non-linear, pilihan dialog | Fokus pada drama, bukan alat | Mekanik bisa menjadi metafora kontrol dan agensi |
| **Stardew Valley** | Loop pertanian yang saling terkait; relasi; misteri di bawah permukaan; agency tinggi | Grind; relasi jadi checklist hadiah | Buat loop saling mengisi; relasi lewat konsistensi, bukan gift spam |
| **Animal Crossing** | Ritme harian lembut; tanpa kekalahan; ekspresi diri | Tidak ada tekanan naratif | Game publik harus benar-benar nyaman dan tanpa hukuman |
| **Cozy Grove** | Tugas harian pendek; suasana melankolis yang hangat | Loop repetitif | Sesi 10-15 menit; jangan paksa grinding |
| **Florence / Celeste** | Mekanik sebagai metafora hubungan dan kesehatan mental | Bukan alat keselamatan | Gunakan mekanik untuk menyampaikan emosi, bukan ceramah |

### 2.2 Pola yang Harus Diambil

1. **Penyamaran wajar** (Aspire, Serene): aplikasi harus terlihat dan berfungsi seperti produk biasa.
2. **Quick exit yang benar-benar cepat** (Aspire): satu aksi, kembali ke layar netral, tanpa jejak visual.
3. **Decoy / plausible deniability** (calculator vault apps): vault palsu yang meyakinkan.
4. **Rencana aman dan penilaian risiko** (myPlan): nilai nyata bagi korban.
5. **Direktori terverifikasi** (Bright Sky): nomor dan layanan yang benar, bisa diakses luring.
6. **Game dalam game** (Wednesdays): lapisan rahasia bisa dibingkai sebagai fitur game biasa.
7. **Harapan, bukan kekalahan** (A Beautiful Story, Last Call): tidak ada ending yang menyalahkan korban.
8. **Cozy sebagai grounding** (Stardew, Animal Crossing): game publik harus menenangkan, bukan sekadar kamuflase.

### 2.3 Pola yang Harus Dihindari

1. **Klaim keamanan berlebihan** ("100% anonim", "zero footprint") tanpa dasar.
2. **Menyimpan bukti sensitif di server tanpa enkripsi dan kontrol akses.**
3. **Rekaman audio/GPS otomatis tanpa consent.**
4. **Menghapus bukti saat duress.**
5. **Menjadikan pemain sebagai korban yang tidak berdaya.**
6. **Skor atau "game over" untuk trauma.**
7. **Dialog PIN yang mencolok di menu utama.**
8. **Notifikasi, suara, atau getaran yang bisa menarik perhatian abuser.**
9. **Game yang jelas-jelas cuma kedok** (loop kosong, aset asal-asalan).

---

## 3. Arah Konsep yang Disempurnakan

### 3.1 Dua Lapis, Satu Aplikasi

```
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

### 3.2 Pilar Desain

1. **Keselamatan dulu, estetika kemudian.** Setiap fitur diuji dengan pertanyaan: "Apa yang terjadi jika abuser melihat ini?"
2. **Jujur, jangan menipu.** Lebih baik menampilkan "Simulasi" daripada memberi rasa aman palsu.
3. **Korban memegang kendali.** Tidak ada auto-upload, auto-hapus, atau auto-rekam.
4. **Tidak menghakimi.** Tidak ada pesan "kenapa tidak pergi"; tidak ada ending buruk karena bertahan.
5. **Penyamaran wajar.** Game publik harus cukup baik sehingga tidak terasa seperti kedok.
6. **Lembut dan bisa dijeda.** Konten berat selalu punya tombol jeda, lewati, dan keluar.
7. **Lokal dan terverifikasi.** Bahasa Indonesia, layanan lokal, nomor yang dicek berkala.
8. **Sederhana di bawah tekanan.** Target: akses bantuan < 15 detik; quick exit < 1 detik.

### 3.3 Threat Model

| Ancaman | Skenario | Mitigasi | Risiko Sisa |
|---------|----------|----------|-------------|
| Abuser melihat aplikasi | Melihat ikon/nama di ponsel | Ikon/nama menyamar; pilihan profil penyamaran; tidak ada notifikasi | Tetap terlihat jika dibuka |
| Abuser memainkan game | Menemukan ruang rahasia | Ritual tidak terlihat; decoy; tidak ada petunjuk di UI; akses butuh PIN | Abuser teknis bisa menemukan |
| Abuser tahu PIN | Memaksa korban membuka | Duress PIN → decoy; data asli tidak dihapus; alert opsional | Korban tetap dalam bahaya |
| Abuser memantau jaringan | Melihat trafik | Offline-first; tanpa telemetri; tanpa cloud default | Stalkerware di perangkat |
| Stalkerware terpasang | Keylogging/screen capture | Peringatan; saran pakai perangkat aman; mode sesi singkat | Tidak bisa dijamin dari dalam aplikasi |
| Perangkat dipakai bersama | Anak/keluarga membuka | Kunci aplikasi; decoy; sembunyikan dari recents | Bisa terlihat |
| Korban dalam bahaya langsung | Butuh bantuan segera | Quick exit; hotline satu ketuk; SOS | Tergantung sinyal dan situasi |
| Bukti untuk pengadilan | Butuh dokumentasi | Jurnal + ekspor + rantai bukti sederhana | Tidak menjamin diterima pengadilan |
| Kebocoran data | Server/cloud diserang | Minimalkan data; enkripsi; tanpa server di MVP | Bug perangkat lunak |
| Alarm palsu | SOS tidak sengaja | Konfirmasi lembut; batal 10 detik; decoy | Tetap bisa salah |

### 3.4 Batasan yang Harus Diakui Terbuka

Aplikasi tidak bisa menjamin keselamatan jika:
- perangkat dipantau stalkerware;
- abuser memaksa membuka aplikasi;
- perangkat di-root/jailbreak;
- korban tidak punya perangkat aman;
- tidak ada sinyal/jaringan;
- data sudah tersinkron ke cloud.

Onboarding harus menyatakan ini dengan bahasa manusia, bukan jargon.

---

## 4. Desain Lapis Publik: "Lembah Amara"

### 4.1 Setting

Lembah Amara adalah desa fiktif Indonesia yang sedang pulih dari "musim dingin panjang". Pemain mewarisi kebun kecil dan rumah tua, lalu membantu warga menghidupkan kembali desa. Tema: merawat, komunitas, membangun ulang, harapan. Tidak ada kekerasan di lapis publik.

Nama "Amara" dalam KBBI berarti kemalangan; ini bisa jadi ironi puitis, tetapi untuk produk keselamatan sebaiknya diuji ke pengguna. Alternatif nama publik: "Lembah Sekar", "Desa Cerah", "Rumah Kita". Nama "Sunnyvale" terasa impor dan sebaiknya diganti.

### 4.2 Core Loop (Bertingkat)

| Skala Waktu | Aktivitas | Umpan Balik |
|-------------|-----------|-------------|
| 15 detik | Bergerak, berinteraksi, memanen, memberi hadiah | Suara lembut, animasi, teks melayang |
| 5 menit | Menyelesaikan tugas NPC, membuka resep, upgrade alat | XP, koin, dialog baru |
| 30 menit (1 hari game) | Siklus pagi-siang-malam, cuaca, jadwal NPC | Perubahan dunia, acara kecil |
| Jangka panjang | Memulihkan desa, membangun rumah, membuka area, misteri mercusuar | Progres visual, hubungan, cerita |

Prinsip:
- Tidak ada "game over".
- Energi opsional; kehabisan energi hanya mengakhiri hari, bukan menghukum.
- Semua aktivitas opsional; pemain memilih ritmenya.
- Loop saling mengisi: berkebun menghasilkan bahan untuk memasak; memasak meningkatkan hubungan; hubungan membuka resep; resep membuka dekorasi.

### 4.3 Dunia dan Progresi

Peta minimum untuk vertical slice:
- Rumah pemain (interior) — tempat jurnal rahasia.
- Kebun — tanaman, hewan, crafting.
- Alun-alun desa — warung, balai desa, NPC.
- Satu area tambahan — hutan/danau/mercusuar.

Fitur world:
- Collision AABB sederhana.
- Kamera mengikuti pemain; peta lebih besar dari layar.
- Siklus waktu dan pencahayaan.
- Jadwal NPC.
- Interaksi kontekstual (tekan/tap saat dekat).
- Simpan otomatis saat tidur/keluar.

### 4.4 NPC

Enam NPC inti, masing-masing punya:
- Keinginan, ketakutan, rahasia kecil, arc.
- Jadwal harian.
- Preferensi hadiah (bukan satu-satunya jalan).
- Dialog yang berubah berdasarkan trust dan kejadian.
- Satu NPC yang bisa "didengarkan" (mekanik mendengarkan tanpa memberi solusi).

Contoh peran:
- Pak RT: penjaga norma desa; bisa membantu atau menghalangi.
- Bu Warung: sumber informasi informal; jaringan sosial.
- Sari: sahabat; storyline di ruang aman.
- Pak Guru: edukasi dan perspektif anak.
- Dokter desa: kesehatan dan rujukan.
- Nelayan tua: metafora mercusuar dan harapan.

Hindari stereotip gender dan pastikan korban laki-laki, lansia, anak, dan disabilitas terwakili secara hati-hati.

### 4.5 Narasi Publik

Misteri ringan: mengapa mercusuar desa padam? Apa yang terjadi pada "musim dingin panjang"? Cerita diungkap lewat potongan surat, dialog, dan benda. Tidak ada kekerasan grafis. Nada: hangat, sedikit melankolis, penuh harapan.

### 4.6 Seni dan Audio

- Gaya: 2D pixel art atau vector hand-painted; satu palet konsisten.
- Portrait NPC ekspresif untuk dialog.
- Ikon kustom, bukan emoji.
- Latar Indonesia: arsitektur, tanaman, kain, musik gamelan ringan (opsional).
- Animasi idle, walk, interact.
- Audio: musik adaptif lembut; **default senyap**; efek suara opt-in; tidak ada suara tiba-tiba.
- Aksesibilitas: kontras, ukuran teks, colorblind-safe, reduced motion, subtitle.

### 4.7 UX dan Platform

- Mobile-first: tap-to-move + virtual joystick; tombol besar; satu tangan.
- Desktop: WASD/klik sebagai alternatif.
- Simpan di mana saja; jeda; keluar cepat.
- Onboarding 5 menit yang terasa seperti tutorial game biasa.
- Tidak ada iklan, tidak ada energi berbayar, tidak ada monetisasi.

---

## 5. Desain Lapis Aman: "Ruang Amara"

### 5.1 Akses Diegetik

Jangan tampilkan dialog "Masukkan PIN" di menu. Gunakan ritual yang terasa seperti fitur game:

Contoh:
1. Pemain mendekati meja tulis di rumah.
2. Muncul aksi "Baca buku harian".
3. Buku harian terbuka; ada ikon gembok kecil (wajar untuk game).
4. Masukkan PIN.
5. Jika benar: ruang aman. Jika salah: buku harian berisi catatan desa biasa.

Alternatif: kombinasi tiga benda di rak, atau "resep keluarga" yang hanya diketahui pengguna. Ritual harus:
- tidak terdaftar di petunjuk;
- tidak menampilkan teks "KDRT", "laporan", atau "bantuan";
- bisa dilakukan dalam < 10 detik;
- punya decoy yang meyakinkan.

### 5.2 Isi Ruang Aman

| Fitur | Nama Diegetik | Fungsi |
|-------|---------------|--------|
| Jurnal Kejadian | "Catatan Harian" | Dokumentasi insiden: tanggal, jenis, deskripsi, media opsional |
| Rencana Aman | "Peta Perjalanan" | Daftar kontak tepercaya, tempat aman, dokumen, tas siaga, kata sandi, anak/hewan |
| Direktori Layanan | "Buku Alamat Desa" | Layanan terverifikasi, tombol telepon/WA, cache luring |
| SOS | "Mercusuar" | Tahan 3 detik; kirim ke kontak tepercaya (jika dikonfigurasi) |
| Vault Bukti | "Kotak Kenangan" | Simpan media terenkripsi; ekspor |
| Grounding | "Taman Tenang" | Pernapasan, berkebun, hewan peliharaan |
| Edukasi | "Perpustakaan Desa" | Kartu singkat: KDRT, kontrol koersif, hak, proses hukum |
| Pengaturan | "Ruang Tukang" | PIN, duress, decoy, ekspor, hapus, mode senyap |

Perbedaan penting: **jurnal bukan laporan resmi**. Beri label jelas: "Catatan pribadi. Bukan laporan polisi."

### 5.3 Duress dan Decoy

- **PIN utama** → ruang aman asli.
- **Duress PIN** → decoy vault yang meyakinkan:
  - berisi catatan biasa, beberapa tautan umum, dan "fitur premium" game;
  - tidak menampilkan data asli;
  - tidak menghapus data asli;
  - opsional mengirim notifikasi senyap ke kontak tepercaya (default mati, karena bisa memperburuk situasi jika abuser hadir).
- **Panic wipe** → aksi terpisah, konfirmasi ganda, peringatan bahwa bukti akan hilang. Tidak terikat ke duress.
- **PIN salah** → tampil sebagai buku harian biasa; tidak ada pesan "PIN salah" yang mencolok; rate limit senyap.

### 5.4 Quick Exit

- Satu tombol/gestur: langsung ke layar game netral (misalnya kebun).
- Tidak ada toast "sesi ditutup".
- Tidak menghapus data.
- Menutup overlay sensitif dan membersihkan clipboard jika perlu.
- Di mobile, pertimbangkan blur di app switcher dan shortcut darurat.

### 5.5 Onboarding

Urutan yang disarankan:
1. Layar pertama: game biasa. Tidak ada konten sensitif.
2. Di pengaturan game (tersembunyi): "Aktifkan ruang tenang" dengan peringatan keselamatan.
3. Setup: PIN, duress PIN, kontak tepercaya (input manual, tanpa akses kontak), izin lokasi hanya saat dibutuhkan, preferensi konten.
4. Tes notifikasi opsional, label jelas.
5. Selalu ada opsi "Main saja dulu".

Peringatan yang harus muncul sebelum setup:
- "Jika perangkat ini dipantau seseorang, gunakan perangkat lain yang lebih aman."
- "Aplikasi ini tidak dapat menjamin anonimitas."
- "Dalam darurat, hubungi 112/110/129."

### 5.6 Discovery oleh Korban

Masalah nyata: jika penyamaran terlalu sempurna, korban tidak tahu cara mengakses. Solusi:
- Mitra (UPTD PPA, LBH APIK, SAPA 129) memberi tahu ritual akses secara lisan.
- Situs web AMARA punya halaman tersembunyi yang hanya dibagikan mitra.
- Kode akses bisa diberikan lewat komunitas, bukan di app store.
- Jangan mencantumkan fitur KDRT di deskripsi toko aplikasi jika strategi penyamaran dipilih.

---

## 6. Etika, Keamanan, dan Legal

### 6.1 Kejujuran Produk

- Jangan pernah menampilkan "Terkirim" jika tidak ada integrasi nyata.
- Untuk prototipe: label "SIMULASI" di mana pun status pengiriman ditampilkan.
- Jangan klaim "100% anonim" atau "zero footprint". Ganti dengan penjelasan konkret:
  - "Data disimpan terenkripsi di perangkat ini."
  - "Kami tidak mengirim data ke server."
  - "Jika perangkat dipantau, data tetap bisa terlihat."

### 6.2 Kriptografi

Untuk produk nyata:
- AES-256-GCM untuk data at rest.
- Argon2id atau scrypt untuk key derivation dari PIN.
- Salt acak per instalasi; nonce acak per enkripsi.
- Kunci disimpan di OS keystore/keychain, bukan di source code.
- Jangan roll your own crypto; gunakan library teraudit.
- Pahami batas secure delete di flash storage/SSD; jangan janjikan penghapusan sempurna.
- Lindungi dari screenshot, clipboard, backup, dan memory dump sejauh mungkin.

Untuk prototipe akademik:
- Jika tetap memakai base64, beri label "simulasi enkripsi" di kode dan dokumen.
- Lebih baik implementasikan AES-GCM sederhana dengan library `cryptography`.

### 6.3 Privasi

- Data minimization: hanya minta yang perlu.
- Tanpa akun, tanpa analytics, tanpa iklan, tanpa SDK pihak ketiga.
- Offline-first; tidak ada network call kecuali aksi eksplisit pengguna.
- Tanpa akses kontak; input kontak manual.
- Tanpa lokasi latar belakang; lokasi hanya saat SOS.
- Kebijakan retensi dan penghapusan yang jelas.
- Patuhi UU PDP jika diproduksi.

### 6.4 Keamanan Konten

- Content warning di awal ruang aman.
- Tombol "Lewati", "Jeda", "Aku butuh istirahat" di setiap scene berat.
- Tidak ada depiction kekerasan grafis.
- Tidak ada POV pelaku.
- Tidak ada ending yang menyalahkan korban.
- Tidak ada skor untuk trauma.
- Libatkan penyintas dan praktisi dalam co-design dan review.
- Sertakan beragam pengalaman: perempuan, laki-laki, anak, lansia, disabilitas, LGBTQ+.
- Sediakan tautan bantuan di akhir setiap alur berat.

### 6.5 Rekaman dan Bukti

- Jangan rekam audio secara diam-diam sebagai default.
- Jelaskan bahwa hukum perekaman berbeda-beda dan bukti mungkin tidak diterima.
- Untuk jurnal bukti: catat waktu, deskripsi, media opsional, dan asal bukti.
- Sediakan ekspor terenkripsi untuk pendamping hukum.
- Jangan klaim rantai bukti yang sempurna.

### 6.6 Mitra dan Verifikasi

- Nomor layanan harus dicek berkala dan diberi tanggal verifikasi.
- Jangan memalsukan afiliasi dengan SAPA 129, UPTD PPA, atau LBH APIK.
- Untuk produksi: MoU, pelatihan, protokol eskalasi, dan perjanjian data.
- Sediakan fallback jika layanan tidak tersedia.

---

## 7. Arsitektur Teknis

### 7.1 Prinsip

- Domain tidak boleh bergantung pada GUI.
- Konten tidak boleh hardcoded; simpan di JSON/YAML.
- Logika game dan logika keamanan dipisah.
- Semua fitur sensitif dapat diuji tanpa membuka jendela.

### 7.2 Struktur Target

```
app/
  domain/
    entities/        # Player, NPC, Item, Quest, EvidenceEntry, SafetyPlan
    value_objects/   # Location, PIN, TimeOfDay, TrustLevel
    services/        # AuthService, ReportService, DirectoryService, CryptoService
    events/          # GameEvent, SafetyEvent
  application/
    use_cases/       # StartSession, SaveEvidence, TriggerSOS, PanicExit
  infrastructure/
    storage/         # GameSaveRepo, EncryptedVaultRepo
    crypto/          # AesGcmCipher, KeyDerivation
    clock/           # RealClock, FakeClock
    location/        # LocationProvider
  presentation/
    scenes/          # Boot, Loading, Title, Game, Dialog, SafeRoom, Panic
    render/          # Renderer, Camera, Sprite
    input/           # Keyboard, Touch, Gesture
    widgets/         # HUD, Journal, DialogBox
  content/
    npcs.json
    quests.json
    dialogues/
    partners.json
    resources.json
  tests/
    unit/
    integration/
    content_lint/
```

### 7.3 State Machine

```
BOOT -> LOADING -> TITLE -> GAME
GAME <-> DIALOG
GAME <-> SAFE_ROOM
GAME -> PANIC -> GAME
SAFE_ROOM -> PANIC -> GAME
```

Aturan:
- Layar publik tidak boleh menyimpan state sensitif.
- Transisi ke SAFE_ROOM selalu lewat autentikasi.
- PANIC selalu membersihkan overlay dan kembali ke layar netral.

### 7.4 Game Loop

- Fixed timestep untuk simulasi; render interpolasi.
- Delta time untuk animasi.
- Collision AABB.
- Camera dengan clamping.
- Pathfinding sederhana (grid/A*) untuk NPC.
- Event bus untuk quest dan dialog.

### 7.5 Save dan Vault

- `savegame.json`: progress game, tidak sensitif, boleh plaintext.
- `vault.enc`: data sensitif, terenkripsi, terpisah.
- Jangan pernah mencampur keduanya.
- Auto-save game saat tidur/keluar; vault disimpan manual atau saat aksi.
- Ekspor vault terenkripsi dengan password.

### 7.6 Testing

- Unit: PIN, validasi, crypto roundtrip, storage, pencarian mitra, transisi state.
- Integration: duress → decoy, panic exit, save/load.
- Security: tidak ada secret di log, tidak ada plaintext di disk, tidak ada network default.
- Content lint: semua dialog punya kunci terjemahan; semua mitra punya tanggal verifikasi.
- Manual: usability test dengan pengguna, termasuk penyintas jika memungkinkan.

### 7.7 Pilihan Stack

| Konteks | Stack | Alasan |
|---------|-------|--------|
| Prototipe akademik | Python + tkinter murni (canvas 2D + widget standar) | Cepat, OOP jelas, tanpa dependensi GUI eksternal, mudah didemokan |
| Produk mobile | Flutter atau React Native + SQLCipher + OS keystore | Lintas platform, akses storage aman, UI mobile |
| Produk web/PWA | Svelte/React + encrypted IndexedDB + WebCrypto | Bisa diakses dari perangkat aman tanpa instalasi |
| Backend | Hanya jika ada pelaporan nyata; minimal, terenkripsi, teraudit | Mengurangi permukaan serangan |

Rekomendasi: untuk saat ini, rapikan Python dan pisahkan engine/renderer. Jika targetnya produk, jangan paksakan tkinter.

---

## 8. Perubahan Konkret pada Kode Saat Ini

### 8.1 Keep

- Struktur OOP `models/`, `services/`, `exceptions/`.
- Konsep `BaseReport` (ABC) dan polymorphism.
- Konsep dual PIN.
- Konsep vault lokal (dengan kripto yang benar).
- Konsep direktori mitra.
- Konsep game desa sebagai penyamaran.

### 8.2 Change

| Area | Perubahan |
|------|-----------|
| `services/storage_handler.py` | Ganti base64 dengan AES-GCM + KDF; atau label simulasi |
| `services/security_manager.py` | Duress tidak menghapus data; tambah decoy vault; PIN di-hash |
| `gui/village_gui.py` | Pisahkan game loop/render/state; tambah collision, kamera, NPC, quest, save |
| `main_gui.py` | Hapus PIN hardcoded; buat setup flow |
| `services/game_service.py` | Tambah state game, quest, inventory, trust; jangan campur dengan auth |
| `models/` | Tambah `EvidenceEntry`, `SafetyPlan`, `TrustedContact`, `NPC`, `Quest`, `GameState` |
| `exceptions/` | Tambah exception domain baru (mis. `VaultLockedError`, `SOSNotConfiguredError`) |
| UI | Ganti emoji dengan ikon; perbaiki layout; tambah aksesibilitas |
| Audio | Default senyap; cross-platform; opt-in |
| Konten | Pindahkan NPC, dialog, mitra ke JSON |
| Testing | Tambah unit test untuk domain |

### 8.3 Remove

- Klaim "terkirim senyap" tanpa integrasi.
- `trigger_quick_exit_wipe()` pada duress.
- Hadiah koin untuk duress.
- Rekaman audio otomatis.
- Klaim "100% anonim" dan "zero footprint".
- Penggunaan `winsound` yang berbunyi tiba-tiba.
- Hardcoded PIN di entry point.

### 8.4 Quick Wins untuk Demo

1. Tambah disclaimer dan label simulasi.
2. Ganti duress wipe dengan decoy.
3. Tambah collision dan kamera.
4. Tambah dialog NPC dan satu quest.
5. Tambah save/load.
6. Ganti emoji dengan ikon sederhana.
7. Tambah satu layar pengaturan (mode senyap, ukuran teks).
8. Tambah unit test untuk PIN, validasi, dan storage.
9. Pisahkan `GameEngine` dari `VillageGUI`.
10. Tambah onboarding singkat yang terasa seperti tutorial game.

---

## 9. Roadmap

### Fase 0 — Keputusan dan Batas (1-2 hari)

- Tentukan: prototipe akademik atau produk.
- Tentukan platform: desktop demo atau mobile.
- Tentukan: pelaporan simulasi atau integrasi nyata.
- Susun threat model final.
- Kumpulkan pertanyaan untuk praktisi/penyintas.

### Fase 1 — Vertical Slice (2 minggu)

Target demo:
- Satu peta desa + satu interior.
- Tiga NPC dengan dialog dan satu quest.
- Loop berkebun/berinteraksi yang memuaskan.
- Jurnal rahasia dengan rencana aman dan direktori.
- Duress decoy dan quick exit.
- Save/load.
- Disclaimer dan label simulasi.
- 10 unit test.

Kriteria selesai:
- Bisa dimainkan 10 menit tanpa bug kritis.
- Quick exit < 1 detik.
- Tidak ada data sensitif plaintext.
- Semua klaim di UI jujur.

### Fase 2 — Polishing dan Konten (2-4 minggu)

- Tiga area tambahan.
- Enam NPC dengan arc.
- Sistem relasi dan hadiah yang bermakna.
- Siklus waktu dan cuaca.
- Aksesibilitas dasar.
- Ekspor vault.
- Konten edukasi singkat.
- Pengujian usability awal.

### Fase 3 — Produksi (jika dilanjutkan)

- Port mobile.
- Audit keamanan dan penetrasi.
- MoU dengan mitra.
- Integrasi alert nyata (jika aman).
- Uji dengan penyintas.
- Review hukum dan privasi.
- Strategi distribusi dan discovery.

---

## 10. Metrik Keberhasilan

| Dimensi | Metrik | Target |
|---------|--------|--------|
| Keselamatan | Waktu quick exit | < 1 detik |
| Keselamatan | Waktu menemukan hotline | < 15 detik |
| Kegunaan | Setup ruang aman | < 5 menit |
| Pemahaman | Pengguna paham disclaimer | > 90% |
| Emosi | Tidak ada eskalasi distress dalam uji | 0 insiden serius |
| Game | Sesi rata-rata | 10-20 menit |
| Game | Kembali bermain dalam 7 hari | > 30% |
| Teknis | Test pass rate | 100% |
| Privasi | Data sensitif plaintext di disk | 0 |
| Privasi | Network call default | 0 |

---

## 11. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| Trivialisasi trauma | Kehilangan kepercayaan; menyakiti penyintas | Co-design, review ahli, konten non-grafis, tanpa skor |
| Rasa aman palsu | Korban mengambil risiko berbahaya | Kejujuran fitur, label simulasi, disclaimer |
| Ditemukan abuser | Bahaya fisik | Ritual tidak mencolok, decoy, quick exit, saran perangkat aman |
| Retraumatisasi | Distress | Content warning, jeda, lewati, grounding, tautan bantuan |
| Tanggung jawab hukum | Tuntutan | Review hukum, disclaimer, tanpa klaim berlebihan |
| Kebocoran data | Bahaya bagi korban | Enkripsi, minimisasi data, audit, tanpa cloud default |
| Scope creep | Proyek tidak selesai | Vertical slice, fitur inti dulu |
| Data mitra kedaluwarsa | Rujukan salah | Tanggal verifikasi, proses pembaruan |
| Aksesibilitas buruk | Sebagian korban tidak terbantu | Uji aksesibilitas, desain inklusif |
| Ketergantungan pada satu PIN | Kunci hilang/terlupa | Recovery aman, pertanyaan keamanan, ekspor |

---

## 12. Keputusan yang Perlu Diambil Sebelum Eksekusi

1. **Tujuan:** prototipe akademik (nilai OOP) atau produk nyata untuk korban?
2. **Platform:** desktop Python (sekarang) atau mobile-first?
3. **Pelaporan:** simulasi lokal + tautan layanan, atau integrasi nyata dengan mitra?
4. **Audiens:** korban, masyarakat umum, atau keduanya?
5. **Sumber daya:** berapa lama dan siapa yang mengerjakan?
6. **Keterlibatan ahli:** apakah akan melibatkan penyintas/praktisi untuk review?
7. **Gaya seni:** pixel art, vector, atau tetap bentuk sederhana untuk demo?

---

## 13. Catatan Penutup

Kekuatan konsep Anda ada pada kontras: game yang hangat dan ruang aman yang serius. Jangan buang itu. Tetapi saat ini kontras tersebut belum aman karena beberapa fitur memberi rasa aman palsu dan menghapus kendali korban. Penyempurnaan utama bukan menambah fitur, melainkan:

1. memisahkan game dan alat dengan jelas;
2. membuat semua klaim jujur;
3. mengganti wipe dengan decoy;
4. membuat akses rahasia tidak mencolok;
5. memperdalam game agar penyamaran wajar;
6. menambahkan lapisan keselamatan, etika, dan pengujian.

Dengan itu, AMARA bisa menjadi prototipe yang kuat secara akademik sekaligus bertanggung jawab secara etis.

## Lampiran: Referensi
- Aspire News / aplikasi penyamaran: https://www.domesticshelters.org/resources/mobile-apps-for-victims-and-survivors
- Kebocoran Aspire: https://techcrunch.com/2020/06/25/aspire-app-dr-phil
- Panduan NNEDV untuk pengembang aplikasi keselamatan: https://www.techsafety.org/blog/2017/9/6/so-you-wanna-build-an-app-app-security
- Bright Sky: https://us.bright-sky.org/en/home
- myPlan: https://myplanapp.org
- A Beautiful Story: https://deep-games-lab.itch.io/the-beautiful-story
- Umfeld: https://auswege.itch.io/umfeld-pilot-deutsch
- Wednesdays: https://artefrance.notion.site/presskit-wednesdays
- Last Call: https://www.gamedeveloper.com/design/experiencing-story-survival-last-call
- The Wreck: https://thewreckgame.com
- Stardew Valley design analysis: https://datafield.dev/video-game-design/part-02/chapter-06/case-study-02.html
- Cozy games principles: https://lostgarden.com/2018/01/24/cozy-games
- SAPA 129: https://laporsapa129.kemenpppa.go.id
- Direktori Layanan PPA: https://direktorilayananppa.kemenpppa.go.id
- UU PKDRT No. 23 Tahun 2004: https://peraturan.bpk.go.id
