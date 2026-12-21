import json
import os
import shutil
import tempfile
import unittest
import wave
from unittest.mock import patch

from content.game_content import (
    CANONICAL_VIOLENCE_TYPES,
    CHRONOLOGY_LIMIT,
    SURVEY_TYPES,
    SURVEY_URGENCY,
    append_urgency_note,
    canonical_code,
    survey_label,
)
from exceptions.amara_exceptions import (
    AuthenticationLockoutError,
    GameSaveError,
    InvalidPinFormatError,
    PartnerDirectoryNotFoundError,
    ReportValidationError,
    SafetyPlanValidationError,
    VaultLockedError,
    ZeroFootprintStorageError,
)
from models.emergency_report import SilentEmergencyAlert, StandardAnonymousReport
from models.safety_plan import SafetyPlan, SafetyPlanReport, TrustedContact
from models.support_partner import LocationCoordinate
from services.audio_capture import (
    AUDIO_OPT_IN_ENV,
    AmbientAudioRecorder,
)
from services.crypto_service import VaultCipher
from services.game_service import DisguisedGameService, GameState
from services.security_manager import AmaraSessionController
from services.storage_handler import EncryptedVault, GameSaveStore
from township.app import LIGHTHOUSE_TOAST, SILENT_ALERT_TOAST, App
from township.world import Building, Game, LIGHTHOUSE_KIND, LIGHTHOUSE_LABEL


class DomainTestBase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="amara-test-")
        self.controller = AmaraSessionController(
            primary_pin="250826",
            duress_pin="911911",
            storage_dir=self.temp_dir,
        )

    def tearDown(self):
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def primary(self):
        return self.controller.process_pin_entry("250826")


class PinSecurityTests(DomainTestBase):
    def test_primary_and_duress_modes(self):
        self.assertEqual(self.primary(), "PRIMARY_ACCESS")
        self.assertTrue(self.controller.is_unlocked)
        self.assertFalse(self.controller.is_duress)

        self.controller.lock()
        self.assertEqual(self.controller.process_pin_entry("911911"), "DURESS_TRIGGERED")
        self.assertFalse(self.controller.is_unlocked)
        self.assertTrue(self.controller.is_duress)

    def test_wrong_pin_does_not_unlock(self):
        self.assertEqual(self.controller.process_pin_entry("000000"), "NORMAL_CALC")
        self.assertFalse(self.controller.is_unlocked)
        self.assertFalse(self.controller.is_duress)

    def test_lockout_after_five_failures(self):
        for _ in range(5):
            self.assertEqual(self.controller.process_pin_entry("000000"), "NORMAL_CALC")
        with self.assertRaises(AuthenticationLockoutError):
            self.controller.process_pin_entry("250826")

    def test_invalid_pin_configuration(self):
        with self.assertRaises(InvalidPinFormatError):
            self.controller.vault.configure_pins("123", "911911")
        with self.assertRaises(InvalidPinFormatError):
            self.controller.vault.configure_pins("250826", "250826")


class CryptoAndStorageTests(DomainTestBase):
    def test_crypto_roundtrip(self):
        cipher = VaultCipher("rahasia")
        token = cipher.encrypt("catatan penting")
        self.assertNotIn("catatan penting", token)
        self.assertEqual(VaultCipher("rahasia").decrypt(token), "catatan penting")

    def test_crypto_wrong_password_fails(self):
        token = VaultCipher("benar").encrypt("pesan")
        with self.assertRaises(ZeroFootprintStorageError):
            VaultCipher("salah").decrypt(token)

    def test_encrypted_vault_persist_and_wipe(self):
        vault = EncryptedVault(self.temp_dir, "vault.enc", "kunci")
        vault.save_encrypted_report({"type": "A", "value": 1})
        vault.save_encrypted_report({"type": "B", "value": 2})
        self.assertEqual(vault.count(), 2)
        self.assertEqual(len(vault.read_records("A")), 1)
        self.assertEqual(vault.latest_record("B")["value"], 2)
        self.assertTrue(vault.wipe_local_traces())
        self.assertEqual(vault.count(), 0)

    def test_game_save_corrupt_file(self):
        store = GameSaveStore(self.temp_dir)
        with open(store.filepath, "w", encoding="utf-8") as file:
            file.write("{not valid json")
        with self.assertRaises(GameSaveError):
            store.load()


class ReportTests(unittest.TestCase):
    def test_standard_report_requires_violence_type(self):
        report = StandardAnonymousReport(violence_types=[], chronology="Kejadian yang cukup panjang.")
        with self.assertRaises(ReportValidationError):
            report.execute_protocol()

    def test_standard_report_requires_long_chronology(self):
        report = StandardAnonymousReport(violence_types=["Fisik"], chronology="pendek")
        with self.assertRaises(ReportValidationError):
            report.execute_protocol()

    def test_standard_report_payload(self):
        report = StandardAnonymousReport(
            violence_types=["Fisik", "Ekonomi"],
            chronology="Kejadian berlangsung dan dicatat dengan tenang.",
        )
        payload = report.execute_protocol()
        self.assertEqual(payload["type"], "STANDARD_ANONYMOUS")
        self.assertTrue(payload["encrypted"])
        self.assertEqual(payload["violence_types"], ["Fisik", "Ekonomi"])

    def test_silent_alert_simulation_status(self):
        alert = SilentEmergencyAlert(
            location=LocationCoordinate(latitude=-7.3, longitude=112.7),
        )
        payload = alert.execute_protocol()
        self.assertEqual(payload["type"], "SILENT_DURESS_SOS")
        self.assertEqual(payload["status"], "SIMULASI_TERSIMPAN_LOKAL")
        self.assertTrue(payload["simulation"])

    def test_safety_plan_validation_and_serialization(self):
        with self.assertRaises(SafetyPlanValidationError):
            SafetyPlanReport(SafetyPlan()).execute_protocol()

        plan = SafetyPlan(
            contacts=[TrustedContact("Sari", "08123456789", "Sahabat")],
            safe_places=["Rumah Sari"],
            code_word="mercusuar",
        )
        payload = SafetyPlanReport(plan).execute_protocol()
        self.assertEqual(payload["type"], "SAFETY_PLAN")
        restored = SafetyPlan.from_dict(payload["plan"])
        self.assertEqual(len(restored.contacts), 1)
        self.assertEqual(restored.safe_places, ["Rumah Sari"])
        self.assertEqual(restored.code_word, "mercusuar")


class ControllerTests(DomainTestBase):
    def test_locked_submit_is_rejected(self):
        report = StandardAnonymousReport(["Fisik"], "Kejadian yang cukup panjang.")
        with self.assertRaises(VaultLockedError):
            self.controller.submit_report(report)

    def test_submit_and_read_records(self):
        self.primary()
        self.controller.submit_report(
            StandardAnonymousReport(["Fisik"], "Kejadian yang cukup panjang untuk diuji.")
        )
        records = self.controller.read_reports()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["type"], "STANDARD_ANONYMOUS")

    def test_duress_does_not_wipe_and_panic_wipe_does(self):
        self.primary()
        self.controller.submit_report(
            StandardAnonymousReport(["Fisik"], "Kejadian yang cukup panjang untuk diuji.")
        )
        self.controller.lock()
        self.controller.process_pin_entry("911911")
        self.assertEqual(len(self.controller.storage.read_all_reports()), 1)
        self.controller.panic_wipe()
        self.assertEqual(len(self.controller.storage.read_all_reports()), 0)

    def test_partner_directory_search(self):
        partner = self.controller.find_partner("Pulih")
        self.assertIn("Pulih", partner.name)
        with self.assertRaises(PartnerDirectoryNotFoundError):
            self.controller.find_partner("Lembaga Tidak Ada")

    def test_simulated_sos_requires_unlock(self):
        with self.assertRaises(VaultLockedError):
            self.controller.process_pin_entry("000000")
            self.controller.submit_report(
                SilentEmergencyAlert(location=LocationCoordinate(latitude=0.0, longitude=0.0))
            )
        self.primary()
        payload = self.controller.submit_report(
            SilentEmergencyAlert(location=LocationCoordinate(latitude=-7.3, longitude=112.7))
        )
        self.assertEqual(payload["status"], "SIMULASI_TERSIMPAN_LOKAL")


class GameTests(DomainTestBase):
    def test_game_state_save_and_load(self):
        game = DisguisedGameService(self.controller, storage_dir=self.temp_dir)
        game.new_game()
        game.state.coins = 555
        game.state.inventory["wheat"] = 2
        game.state.flags["decoy_reward_day"] = 3
        game.state.map_name = "home"
        game.state.player_x = 550.0
        game.state.player_y = 620.0
        game.save()
        self.assertTrue(game.has_save())

        loaded = DisguisedGameService(self.controller, storage_dir=self.temp_dir)
        self.assertTrue(loaded.load())
        self.assertEqual(loaded.state.coins, 555)
        self.assertEqual(loaded.state.inventory["wheat"], 2)
        self.assertEqual(loaded.state.flags["decoy_reward_day"], 3)
        self.assertEqual(loaded.state.map_name, "home")

    def test_quest_flow_and_progress(self):
        game = DisguisedGameService(self.controller, storage_dir=self.temp_dir)
        game.new_game()
        self.assertTrue(game.start_quest())
        self.assertFalse(game.quest_ready())
        game.collect_wheat(3)
        game.collect_milk(2)
        self.assertTrue(game.quest_ready())
        reward = game.complete_quest()
        self.assertEqual(reward["coins"], 250)
        self.assertEqual(game.state.coins, 370)
        self.assertEqual(game.state.xp, 55)
        self.assertEqual(game.state.quest_stage, "completed")
        self.assertIsNone(game.complete_quest())

    def test_journal_authentication_modes(self):
        game = DisguisedGameService(self.controller, storage_dir=self.temp_dir)
        self.assertEqual(game.authenticate_journal("250826")["mode"], "SAFE_ROOM")
        self.assertEqual(game.authenticate_journal("911911")["mode"], "DECOY")
        self.assertEqual(game.authenticate_journal("000000")["mode"], "INVALID")

    def test_game_state_roundtrip(self):
        state = GameState()
        state.inventory["milk"] = 7
        state.flags["x"] = True
        restored = GameState.from_dict(json.loads(json.dumps(state.to_dict())))
        self.assertEqual(restored.inventory["milk"], 7)
        self.assertTrue(restored.flags["x"])


class DisguiseSurveyTests(unittest.TestCase):
    def test_survey_codes_stay_canonical(self):
        self.assertEqual([item["code"] for item in SURVEY_TYPES], list(CANONICAL_VIOLENCE_TYPES))

    def test_legacy_short_code_maps_to_canonical(self):
        self.assertEqual(canonical_code("Fisik"), "Kekerasan Fisik")
        self.assertEqual(canonical_code("Psikis / Verbal"), "Kekerasan Psikis / Verbal")
        self.assertEqual(canonical_code("Digital"), "Ancaman & Pengawasan Digital")
        self.assertEqual(canonical_code("Seksual"), "Kekerasan Seksual / Batas Pribadi")

    def test_survey_label_is_diegetic(self):
        self.assertEqual(survey_label("Kekerasan Fisik"), "Badai di kebun")
        self.assertEqual(survey_label("Kekerasan Seksual / Batas Pribadi"), "Pagar area pribadi")
        self.assertEqual(survey_label("Fisik"), "Badai di kebun")

    def test_urgency_is_appended_to_chronology(self):
        value = SURVEY_URGENCY[0]["value"]
        label = SURVEY_URGENCY[0]["label"]
        result = append_urgency_note("Catatan cuaca di kebun hari ini.", value)
        self.assertIn("Catatan panen:", result)
        self.assertIn(label, result)

    def test_urgency_note_respects_limit(self):
        result = append_urgency_note("x" * 2000, SURVEY_URGENCY[0]["value"], CHRONOLOGY_LIMIT)
        self.assertLessEqual(len(result), CHRONOLOGY_LIMIT)
        self.assertTrue(result.endswith("."))


class LighthouseTests(unittest.TestCase):
    def test_lighthouse_is_permanent_coastal_object(self):
        game = Game(save_path=os.path.join(tempfile.mkdtemp(prefix="amara-world-"), "save.json"))
        towers = [building for building in game.buildings if building.kind == LIGHTHOUSE_KIND]
        self.assertEqual(len(towers), 1)
        tower = towers[0]
        gx, gy = int(tower.gx), int(tower.gy)
        self.assertEqual(game.tiles[gy][gx], "sand")
        self.assertEqual(game.object_label("building", tower), LIGHTHOUSE_LABEL)
        kind, target = game.object_at(gx, gy)
        self.assertEqual(kind, "building")
        self.assertIs(target, tower)
        self.assertIsNotNone(game.nearest_walkable(gx, gy, 1))

    def test_old_save_gets_lighthouse_back(self):
        directory = tempfile.mkdtemp(prefix="amara-world-")
        path = os.path.join(directory, "save.json")
        game = Game(save_path=path)
        game.buildings = [item for item in game.buildings if item.kind != LIGHTHOUSE_KIND]
        game.save()
        restored = Game(save_path=path)
        self.assertTrue(restored.load())
        self.assertTrue(any(item.kind == LIGHTHOUSE_KIND for item in restored.buildings))

    def test_lighthouse_click_uses_silent_report_and_exact_toast(self):
        class FakeApp:
            def __init__(self):
                self.toast_text = ""
                self.silent_reports = []
                self.lighthouse_flash = 0.0
                self.zoom = 0.82
                self.sparks = []

            def project(self, gx, gy):
                return 10.0, 20.0

            def spawn_burst(self, sx, sy, color, count=10):
                self.sparks.append((sx, sy, count))

            def toast(self, value):
                self.toast_text = value

            def emit_silent_alert(self, audio_ref=None):
                alert = SilentEmergencyAlert(
                    location=LocationCoordinate(latitude=-7.3112, longitude=112.7289),
                    audio_snippet_ref=audio_ref or "",
                    simulated=True,
                )
                payload = alert.execute_protocol()
                self.silent_reports.append(payload)
                return payload

        app = FakeApp()
        tower = Building(LIGHTHOUSE_KIND, 24.0, 21.0, 1, 1)
        App.activate_lighthouse(app, tower)
        self.assertEqual(app.toast_text, LIGHTHOUSE_TOAST)
        self.assertEqual(app.toast_text, "Gandum siap di panen")
        self.assertEqual(len(app.silent_reports), 1)
        payload = app.silent_reports[0]
        self.assertEqual(payload["type"], "SILENT_DURESS_SOS")
        self.assertEqual(payload["status"], "SIMULASI_TERSIMPAN_LOKAL")
        self.assertTrue(payload["simulation"])
        self.assertGreater(app.lighthouse_flash, 0.0)


class SunTriggerTests(unittest.TestCase):
    class ImmediateRecorder:
        def __init__(self):
            self.starts = 0

        def start(self):
            self.starts += 1
            return type("Handle", (), {"filename": "cuaca_pagi_test.wav"})()

    def setUp(self):
        self.env_patch = patch.dict(
            os.environ,
            {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"},
        )
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.temp_dir = tempfile.mkdtemp(prefix="amara-sun-")
        self.addCleanup(shutil.rmtree, self.temp_dir, ignore_errors=True)
        self.recorder = self.ImmediateRecorder()
        # Sengaja tidak memanggil App.shutdown(): pygame.quit()+init() berulang
        # dalam satu proses unittest bisa menyebabkan access violation pada SDL.
        self.app = App(storage_dir=self.temp_dir, audio_recorder=self.recorder)

    def test_sun_click_triggers_silent_alert_with_exact_toast(self):
        self.app.render()
        self.app.handle_button_click((1060, 118))
        self.assertEqual(self.app.toast_text, SILENT_ALERT_TOAST)
        self.assertEqual(self.app.toast_text, "Gandum siap di panen")
        self.assertEqual(self.recorder.starts, 1)
        self.assertEqual(len(self.app.silent_reports), 1)
        payload = self.app.silent_reports[0]
        self.assertEqual(payload["type"], "SILENT_DURESS_SOS")
        self.assertEqual(payload["status"], "SIMULASI_TERSIMPAN_LOKAL")
        self.assertEqual(payload["audio_evidence"], "cuaca_pagi_test.wav")
        self.assertGreater(self.app.sun_flash, 0.0)

    def test_title_buttons_still_work_and_do_not_trigger_alert(self):
        self.app.render()
        self.app.handle_button_click((1060, 118))
        self.app.render_title()

        self.app.handle_button_click((279, 385))  # Mulai Baru
        self.assertEqual(self.app.mode, "game")
        self.app.handle_button_click((279, 459))  # Lanjutkan (bisa disabled)
        self.assertEqual(self.app.mode, "game")
        self.app.render_title()
        self.app.handle_button_click((279, 533))  # Keluar
        self.assertFalse(self.app.running)

        self.assertEqual(self.recorder.starts, 1)
        self.assertEqual(len(self.app.silent_reports), 1)


class AudioCaptureTests(unittest.TestCase):
    class FakeBackend:
        def __init__(self, fail: bool = False):
            self.fail = fail
            self.calls = []
            self.closed = False

        def capture(self, duration):
            self.calls.append(duration)
            if self.fail:
                raise RuntimeError("mic busy")
            return b"\x01\x02" * 40

        def close(self):
            self.closed = True

    def _recorder(self, directory, **overrides):
        options = {
            "data_dir": directory,
            "duration_seconds": 0.04,
            "sample_rate": 8000,
            "channels": 1,
            "sleep_func": lambda _: None,
        }
        options.update(overrides)
        return AmbientAudioRecorder(**options)

    def test_opt_in_env_var_is_documented_name(self):
        self.assertEqual(AUDIO_OPT_IN_ENV, "AMARA_AUDIO_OPT_IN")
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(self._recorder("data").is_opted_in())
        with patch.dict(os.environ, {AUDIO_OPT_IN_ENV: "1"}):
            self.assertTrue(self._recorder("data").is_opted_in())

    def test_without_opt_in_never_opens_microphone(self):
        directory = tempfile.mkdtemp(prefix="amara-audio-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        with patch.dict(os.environ, {}, clear=True):
            handle = self._recorder(directory).start()
            result = handle.wait(timeout=5)
        self.assertEqual(result.mode, "fallback_silent")
        self.assertTrue(result.simulated)

    def test_fallback_writes_disguised_silent_wav(self):
        directory = tempfile.mkdtemp(prefix="amara-audio-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        recorder = self._recorder(directory, fallback_only=True)
        handle = recorder.start()
        self.assertIsNotNone(handle.thread)
        self.assertTrue(handle.thread.daemon)
        result = handle.wait(timeout=5)

        self.assertIsNotNone(result)
        self.assertTrue(result.simulated)
        self.assertEqual(result.status, "SIMULASI_TERSIMPAN_LOKAL")
        self.assertTrue(os.path.exists(result.path))
        name = os.path.basename(result.path).lower()
        self.assertNotIn("rekaman", name)
        self.assertNotIn("bukti", name)
        with wave.open(result.path, "rb") as wav:
            self.assertEqual(wav.getnframes(), 320)

    def test_backend_success_is_local_only(self):
        directory = tempfile.mkdtemp(prefix="amara-audio-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        backend = self.FakeBackend()
        result = self._recorder(directory, backend=backend).start().wait(timeout=5)

        self.assertEqual(backend.calls, [0.04])
        self.assertTrue(backend.closed)
        self.assertEqual(result.mode, "microphone")
        self.assertFalse(result.simulated)
        self.assertEqual(result.status, "SIMULASI_TERSIMPAN_LOKAL")
        self.assertTrue(os.path.exists(result.path))

    def test_backend_failure_falls_back_without_crash(self):
        directory = tempfile.mkdtemp(prefix="amara-audio-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        backend = self.FakeBackend(fail=True)
        result = self._recorder(directory, backend=backend).start().wait(timeout=5)

        self.assertEqual(result.mode, "fallback_silent")
        self.assertTrue(result.simulated)
        self.assertIn("mic busy", result.error)
        self.assertTrue(backend.closed)
        self.assertTrue(os.path.exists(result.path))


if __name__ == "__main__":
    unittest.main()
