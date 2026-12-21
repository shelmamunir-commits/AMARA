import shutil
import tempfile

from exceptions.amara_exceptions import AmaraBaseError
from models.emergency_report import SilentEmergencyAlert, StandardAnonymousReport
from models.support_partner import LocationCoordinate
from services.calculator_service import DisguisedCalculatorService
from services.game_service import DisguisedGameService
from services.security_manager import AmaraSessionController


def run_checkpoint1_demo():
    print("=== SIMULASI BACKEND OOP AMARA (CHECKPOINT 1) ===\n")
    storage_dir = tempfile.mkdtemp(prefix="amara-demo-")
    try:
        amara_ctrl = AmaraSessionController(
            primary_pin="250826",
            duress_pin="911911",
            storage_dir=storage_dir,
        )
        calc_service = DisguisedCalculatorService(amara_ctrl)
        game = DisguisedGameService(amara_ctrl, storage_dir=storage_dir)

        res_calc = calc_service.evaluate_input("15000 + 25000")
        print(f"[1] Kalkulator '15000 + 25000' -> {res_calc['mode']}: {res_calc['display']}")

        try:
            amara_ctrl.vault.configure_pins("123", "123")
        except AmaraBaseError as err:
            print(f"[2] Custom Exception (PIN): {err}")

        try:
            invalid_report = StandardAnonymousReport(violence_types=[], chronology="pendek")
            invalid_report.validate()
        except AmaraBaseError as err:
            print(f"[3] Custom Exception (Laporan): {err}")

        res_login = calc_service.evaluate_input("250826")
        print(f"\n[4] PIN Utama -> {res_login['mode']} | Terbuka: {amara_ctrl.is_unlocked}")

        report = StandardAnonymousReport(
            violence_types=["Kekerasan Psikologis", "Kekerasan Ekonomi"],
            chronology="Pelaku menahan akses keuangan dan mengancam saat ponsel diperiksa.",
        )
        alert = SilentEmergencyAlert(
            location=LocationCoordinate(latitude=-7.3112, longitude=112.7289),
            audio_snippet_ref="mic_capture_20261202.enc",
        )

        for item in [report, alert]:
            result = amara_ctrl.submit_report(item)
            print(f"    -> {result['type']} | ID={result['report_id']} | encrypted={result['encrypted']}")

        print(f"\n[5] Record terenkripsi di disk: {len(amara_ctrl.storage.read_all_reports())}")

        partner = amara_ctrl.find_partner("Pulih")
        print(f"[6] Direktori mitra: {partner.get_summary()}")

        res_duress = calc_service.evaluate_input("911911")
        print(f"\n[7] Duress PIN -> {res_duress['mode']} | Layar: {res_duress['display']}")
        print(f"    -> Data tetap utuh: {len(amara_ctrl.storage.read_all_reports())} record (tanpa wipe)")
        print(f"    -> Mode duress: {amara_ctrl.is_duress} | Terbuka: {amara_ctrl.is_unlocked}")

        journal = game.authenticate_journal("250826")
        print(f"\n[8] Buku harian (PIN Utama) -> {journal['mode']}")
        created = game.start_quest()
        game.collect_wheat(3)
        game.collect_milk(2)
        reward = game.complete_quest()
        print(f"    -> Misi dibuat: {created} | Reward: {reward} | Koin: {game.state.coins}")

        game_duress = game.authenticate_journal("911911")
        print(f"    -> Buku harian (Duress) -> {game_duress['mode']} (decoy, tanpa wipe)")

        amara_ctrl.panic_wipe()
        print(f"\n[9] Panic wipe eksplisit -> sisa record: {len(amara_ctrl.storage.read_all_reports())}")
    finally:
        shutil.rmtree(storage_dir, ignore_errors=True)


if __name__ == "__main__":
    run_checkpoint1_demo()
