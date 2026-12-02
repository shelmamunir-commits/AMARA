from models.support_partner import LocationCoordinate
from models.emergency_report import StandardAnonymousReport, SilentEmergencyAlert
from services.security_manager import AmaraSessionController
from services.calculator_service import DisguisedCalculatorService
from exceptions.amara_exceptions import AmaraBaseError


def run_checkpoint1_demo():
    print("=== SIMULASI BACKEND OOP AMARA (CHECKPOINT 1) ===\n")

    # 1. Inisialisasi Controller (Composition) & Calculator Service
    amara_ctrl = AmaraSessionController(primary_pin="250826", duress_pin="911911")
    calc_service = DisguisedCalculatorService(amara_ctrl)

    # 2. Simulasi Mode Penyamaran (Kalkulator Normal)
    res_calc = calc_service.evaluate_input("15000 + 25000")
    print(f"[1] Input Kalkulator '15000 + 25000' -> Mode: {res_calc['mode']} | Layar: {res_calc['display']}")

    # 3. Simulasi Custom Exception saat validasi PIN & Laporan gagal
    try:
        amara_ctrl.vault.configure_pins("123", "123")
    except AmaraBaseError as err:
        print(f"[2] Custom Exception Tertangkap (PIN): {err}")

    try:
        invalid_report = StandardAnonymousReport(violence_types=[], chronology="pendek")
        amara_ctrl.submit_report(invalid_report)
    except AmaraBaseError as err:
        print(f"[3] Custom Exception Tertangkap (Laporan): {err}")

    # 4. Simulasi Login PIN Utama & Pembuatan Laporan Anonim + Duress Alert (Polymorphism)
    res_login = calc_service.evaluate_input("250826")
    print(f"\n[4] Input PIN Utama -> Mode: {res_login['mode']} | Terbuka: {amara_ctrl.is_unlocked}")

    laporan_1 = StandardAnonymousReport(
        violence_types=["Kekerasan Psikologis", "Kekerasan Ekonomi"],
        chronology="Pelaku menahan seluruh akses keuangan dan mengancam saat ponsel diperiksa.",
    )
    darurat_1 = SilentEmergencyAlert(
        location=LocationCoordinate(latitude=-7.3112, longitude=112.7289),
        audio_snippet_ref="mic_capture_20261202.enc",
    )

    # Eksekusi Polimorfik pada dua tipe objek turunan BaseReport
    for item in [laporan_1, darurat_1]:
        hasil = amara_ctrl.submit_report(item)
        print(f"    -> Tersimpan ({hasil['type']}): ID={hasil['report_id']} | Encrypted={hasil['encrypted']}")

    # 5. Cek File Handling (Baca laporan terenkripsi dari disk)
    saved_items = amara_ctrl.storage.read_all_reports()
    print(f"\n[5] Jumlah record terenkripsi di disk ({amara_ctrl.storage.filepath}): {len(saved_items)}")

    # 6. Akses Direktori Mitra Terverifikasi (@dataclass)
    mitra = amara_ctrl.find_partner("Pulih")
    print(f"[6] Pencarian Mitra: {mitra.get_summary()}")

    # 7. Simulasi Duress PIN / Quick Exit -> Zero-Footprint Wipe
    res_duress = calc_service.evaluate_input("911911")
    print(f"\n[7] Duress PIN Dipicu -> Mode: {res_duress['mode']} | Layar tetap: {res_duress['display']}")
    print(f"    -> Sisa file lokal setelah Zero-Footprint wipe: {len(amara_ctrl.storage.read_all_reports())} record")


if __name__ == "__main__":
    run_checkpoint1_demo()