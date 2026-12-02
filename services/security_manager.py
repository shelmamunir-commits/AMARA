from typing import List, Optional
from models.base_report import BaseReport
from models.support_partner import SupportInstitution
from services.storage_handler import ZeroFootprintStorage
from exceptions.amara_exceptions import (
    InvalidPinFormatError,
    AuthenticationLockoutError,
    PartnerDirectoryNotFoundError,
)


class SecurityVault:
    """Mengelola PIN Utama dan Duress PIN dengan enkapsulasi ketat."""

    def __init__(self, primary_pin: str, duress_pin: str):
        self.__primary_pin: str = ""
        self.__duress_pin: str = ""
        self.__failed_attempts: int = 0
        self.configure_pins(primary_pin, duress_pin)

    def _is_valid_pin(self, pin: str) -> bool:
        return pin.isdigit() and len(pin) == 6

    def configure_pins(self, primary_pin: str, duress_pin: str) -> None:
        if not self._is_valid_pin(primary_pin) or not self._is_valid_pin(duress_pin):
            raise InvalidPinFormatError("PIN Utama dan Duress PIN harus berupa 6 digit angka.")
        if primary_pin == duress_pin:
            raise InvalidPinFormatError("PIN Utama dan Duress PIN tidak boleh sama.")
        self.__primary_pin = primary_pin
        self.__duress_pin = duress_pin

    def authenticate(self, entered_pin: str) -> str:
        """Mengembalikan status mode: 'PRIMARY_ACCESS', 'DURESS_TRIGGERED', atau 'NORMAL_CALC'."""
        if self.__failed_attempts >= 5:
            raise AuthenticationLockoutError()

        if entered_pin == self.__primary_pin:
            self.__failed_attempts = 0
            return "PRIMARY_ACCESS"
        elif entered_pin == self.__duress_pin:
            self.__failed_attempts = 0
            return "DURESS_TRIGGERED"
        else:
            if entered_pin.isdigit() and len(entered_pin) == 6:
                self.__failed_attempts += 1
            return "NORMAL_CALC"


class AmaraSessionController:
    """
    Class utama dengan penerapan COMPOSITION:
    Memiliki (has-a) SecurityVault, ZeroFootprintStorage, daftar BaseReport, dan SupportInstitution.
    """

    def __init__(self, primary_pin: str = "123456", duress_pin: str = "999999"):
        self.vault = SecurityVault(primary_pin, duress_pin)
        self.storage = ZeroFootprintStorage()
        self.__active_reports: List[BaseReport] = []
        self.__is_unlocked: bool = False
        self.__partners: List[SupportInstitution] = self._load_default_partners()

    def _load_default_partners(self) -> List[SupportInstitution]:
        return [
            SupportInstitution("Hotline SAPA KemenPPPA", "Darurat Nasional", "129", True),
            SupportInstitution("Yayasan Pulih", "Konseling Psikologis", "021-78842580", False),
            SupportInstitution("LBH APIK", "Bantuan Hukum", "0813-8882-2669", False),
            SupportInstitution("UPTD PPA Setempat", "Layanan Perlindungan Terpadu", "112", True),
        ]

    @property
    def is_unlocked(self) -> bool:
        return self.__is_unlocked

    def process_pin_entry(self, pin_input: str) -> str:
        status = self.vault.authenticate(pin_input)
        if status == "PRIMARY_ACCESS":
            self.__is_unlocked = True
        elif status == "DURESS_TRIGGERED":
            self.__is_unlocked = False
            self.trigger_quick_exit_wipe()
        return status

    def submit_report(self, report: BaseReport) -> dict:
        """Memproses laporan secara polimorfik dan menyimpannya dalam bentuk terenkripsi."""
        self.__active_reports.append(report)
        payload = report.execute_protocol()
        self.storage.save_encrypted_report(payload)
        return payload

    def get_all_partners(self) -> List[SupportInstitution]:
        return self.__partners

    def find_partner(self, keyword: str) -> SupportInstitution:
        for partner in self.__partners:
            if keyword.lower() in partner.name.lower():
                return partner
        raise PartnerDirectoryNotFoundError(keyword)

    def trigger_quick_exit_wipe(self) -> None:
        """Mengunci sesi dan menghapus jejak lokal secara instan (Quick Exit / Zero-Footprint)."""
        self.__is_unlocked = False
        self.__active_reports.clear()
        self.storage.wipe_local_traces()