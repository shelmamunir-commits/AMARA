# Progress Project AMARA

## Deskripsi
AMARA adalah prototipe aplikasi keselamatan untuk korban KDRT yang disamarkan sebagai permainan desa cozy bernama Sunnyvale Chronicles. Lapisan publik berisi eksplorasi desa, dialog NPC, misi, dan pertanian. Lapisan privat berupa ruang aman yang dibuka dari buku harian di meja rumah.

## Teknologi
Python 3.9, tkinter, OOP (inheritance, polymorphism, encapsulation, composition, abstract base class, dataclass), file handling terenkripsi, JSON save, dan custom exception.

## Keputusan Desain
1. Prototipe akademik, bukan layanan darurat produksi.
2. Desktop Python, tanpa dependensi GUI eksternal.
3. Semua pengiriman laporan dan sinyal darurat adalah simulasi lokal.
4. Duress PIN membuka decoy, bukan menghapus bukti.
5. PIN salah juga membuka decoy.
6. Quick exit mengembalikan pengguna ke permainan tanpa wipe.
7. Penghapusan data hanya melalui panic wipe eksplisit dengan konfirmasi ganda.
8. Ruang aman tidak memiliki menu KDRT yang terlihat; akses bersifat diegetik melalui meja buku harian.

## Fitur yang Sudah Diimplementasikan
1. Permainan desa: peta desa dan rumah, kamera, collision, gerak WASD/panah dan klik, NPC, dialog bercabang, misi pasar, panen gandum, perah susu, tidur, HUD, dan save/load.
2. Lapisan penyamaran: layar loading, judul, tentang, pause menu, decoy diary, hadiah harian, dan transisi desa-rumah.
3. Ruang aman: catatan kekerasan, rencana aman dengan kontak tepercaya, direktori layanan, simulasi SOS Mercusuar, latihan napas, dan halaman tentang.
4. Keamanan: PIN di-hash dengan scrypt atau PBKDF2 fallback, lockout 5 percobaan, vault terenkripsi AES-GCM atau SHA256-CTR-HMAC fallback, dan pemisahan data permainan dari data sensitif.
5. Direktori layanan: SAPA 129, Komnas Perempuan, LBH APIK, Yayasan Pulih, UPTD PPA, dan Kepolisian, lengkap dengan tautan dan catatan verifikasi.
6. Demo backend `main.py` dan 22 unit test domain untuk PIN, kripto, storage, laporan, rencana aman, direktori, game state, dan alur misi.

## Struktur Utama
- `gui/village_gui.py`: shell aplikasi, layar game, HUD, journal lock, safe room, decoy, pause.
- `gui/safe_room.py`: ruang aman, decoy diary, dialog PIN buku harian.
- `gui/world.py`: peta, render, collision, kamera.
- `gui/theme.py`: komponen tkinter bertema.
- `services/game_service.py`: state permainan, misi, save/load, autentikasi jurnal, simulasi SOS.
- `services/security_manager.py`: PIN, sesi, direktori mitra, panic wipe.
- `services/storage_handler.py`: vault terenkripsi dan JSON store.
- `services/crypto_service.py`: enkripsi vault dengan fallback KDF.
- `models/`: model laporan, rencana aman, mitra, dan base report.
- `content/`: data permainan dan direktori layanan.

## Batasan Prototipe
1. Tidak ada pengiriman laporan, SOS, atau GPS nyata.
2. Tidak ada jaminan anonimitas atau ketahanan terhadap perangkat yang dipantau.
3. Enkripsi lokal belum menggunakan secure hardware atau key management produksi.
4. Nomor layanan perlu diverifikasi ulang sebelum digunakan.
5. GUI belum diuji pada semua ukuran layar dan platform.

## Pengembangan Selanjutnya
1. Uji manual GUI di desktop dan perbaiki detail tata letak.
2. Tambah ekspor catatan terenkripsi dan pencadangan aman.
3. Integrasi API mitra nyata hanya setelah kajian etika, keamanan, dan perlindungan data.
4. Tingkatkan aset visual, aksesibilitas, dan dukungan pembaca layar.
5. Audit keamanan, threat model produksi, dan uji kegunaan bersama pendamping.
