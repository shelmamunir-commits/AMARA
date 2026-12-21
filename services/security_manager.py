import base64
import hashlib
import hmac
import json
import os
import secrets
from typing import List

from exceptions.amara_exceptions import (
    AuthenticationLockoutError,
    InvalidPinFormatError,
    PartnerDirectoryNotFoundError,
    VaultLockedError,
)
from models.base_report import BaseReport
from models.support_partner import SupportInstitution
from services.storage_handler import EncryptedVault

PIN_SCRYPT_N = 2 ** 14
PIN_SCRYPT_R = 8
PIN_SCRYPT_P = 1
PIN_KEY_LEN = 32
PIN_PBKDF2_ITERATIONS = 200000
HAS_SCRYPT = hasattr(hashlib, "scrypt")
MAX_FAILED_ATTEMPTS = 5


def _b64_encode(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _b64_decode(value: str) -> bytes:
    return base64.b64decode(value.encode("ascii"))


def _hash_pin(pin: str) -> str:
    salt = secrets.token_bytes(16)
    if HAS_SCRYPT:
        digest = hashlib.scrypt(
            pin.encode("utf-8"),
            salt=salt,
            n=PIN_SCRYPT_N,
            r=PIN_SCRYPT_R,
            p=PIN_SCRYPT_P,
            dklen=PIN_KEY_LEN,
        )
        return "scrypt${}${}${}${}${}".format(
            PIN_SCRYPT_N,
            PIN_SCRYPT_R,
            PIN_SCRYPT_P,
            _b64_encode(salt),
            _b64_encode(digest),
        )
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode("utf-8"),
        salt,
        PIN_PBKDF2_ITERATIONS,
        dklen=PIN_KEY_LEN,
    )
    return "pbkdf2${}${}${}".format(
        PIN_PBKDF2_ITERATIONS,
        _b64_encode(salt),
        _b64_encode(digest),
    )


def _verify_pin(pin: str, stored: str) -> bool:
    try:
        parts = stored.split("$")
        algorithm = parts[0]
        if algorithm == "scrypt":
            _, n, r, p, salt_b64, digest_b64 = parts
            salt = _b64_decode(salt_b64)
            expected = _b64_decode(digest_b64)
            actual = hashlib.scrypt(
                pin.encode("utf-8"),
                salt=salt,
                n=int(n),
                r=int(r),
                p=int(p),
                dklen=len(expected),
            )
        elif algorithm == "pbkdf2":
            _, iterations, salt_b64, digest_b64 = parts
            salt = _b64_decode(salt_b64)
            expected = _b64_decode(digest_b64)
            actual = hashlib.pbkdf2_hmac(
                "sha256",
                pin.encode("utf-8"),
                salt,
                int(iterations),
                dklen=len(expected),
            )
        else:
            return False
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


class SecurityVault:
    def __init__(self, primary_pin: str, duress_pin: str):
        self.__primary_hash: str = ""
        self.__duress_hash: str = ""
        self.__failed_attempts: int = 0
        self.configure_pins(primary_pin, duress_pin)

    @staticmethod
    def _is_valid_pin(pin: str) -> bool:
        return pin.isdigit() and len(pin) == 6

    def configure_pins(self, primary_pin: str, duress_pin: str) -> None:
        if not self._is_valid_pin(primary_pin) or not self._is_valid_pin(duress_pin):
            raise InvalidPinFormatError()
        if primary_pin == duress_pin:
            raise InvalidPinFormatError("PIN Utama dan Duress PIN tidak boleh sama.")
        self.__primary_hash = _hash_pin(primary_pin)
        self.__duress_hash = _hash_pin(duress_pin)

    def authenticate(self, entered_pin: str) -> str:
        if self.__failed_attempts >= MAX_FAILED_ATTEMPTS:
            raise AuthenticationLockoutError()

        if _verify_pin(entered_pin, self.__primary_hash):
            self.__failed_attempts = 0
            return "PRIMARY_ACCESS"

        if _verify_pin(entered_pin, self.__duress_hash):
            self.__failed_attempts = 0
            return "DURESS_TRIGGERED"

        if self._is_valid_pin(entered_pin):
            self.__failed_attempts += 1
        return "NORMAL_CALC"

    @property
    def failed_attempts(self) -> int:
        return self.__failed_attempts


class AmaraSessionController:
    def __init__(
        self,
        primary_pin: str = "123456",
        duress_pin: str = "999999",
        storage_dir: str = "data",
    ):
        self.vault = SecurityVault(primary_pin, duress_pin)
        self.storage = EncryptedVault(storage_dir, "vault.enc", password=primary_pin)
        self.__active_reports: List[BaseReport] = []
        self.__is_unlocked: bool = False
        self.__is_duress: bool = False
        self.__partners: List[SupportInstitution] = self._load_partners()

    @property
    def is_unlocked(self) -> bool:
        return self.__is_unlocked

    @property
    def is_duress(self) -> bool:
        return self.__is_duress

    @staticmethod
    def _base_dir() -> str:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _load_partners(self) -> List[SupportInstitution]:
        path = os.path.join(self._base_dir(), "content", "partners.json")
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                partners = []
                for item in data:
                    partners.append(
                        SupportInstitution(
                            name=item.get("name", "Layanan"),
                            category=item.get("category", "Pendampingan"),
                            contact=item.get("contact", "112"),
                            is_24_hours=bool(item.get("is_24_hours", True)),
                            whatsapp=item.get("whatsapp"),
                            url=item.get("url", ""),
                            verified_at=item.get("verified_at", ""),
                            notes=item.get("notes", ""),
                        )
                    )
                if partners:
                    return partners
            except (OSError, ValueError, TypeError):
                pass

        return [
            SupportInstitution(
                name="SAPA 129",
                category="Hotline Nasional",
                contact="129",
                is_24_hours=True,
                whatsapp="628111129129",
                url="https://laporsapa129.kemenpppa.go.id/",
                verified_at="2026-12",
                notes="Telepon 129 atau WhatsApp 08111-129-129.",
            ),
            SupportInstitution(
                name="Komnas Perempuan",
                category="Pengaduan dan Pendampingan",
                contact="021-3903963",
                is_24_hours=False,
                url="https://komnasperempuan.go.id/",
                verified_at="2026-12",
                notes="Pengaduan dapat dilakukan melalui telepon atau surel.",
            ),
            SupportInstitution(
                name="LBH APIK",
                category="Bantuan Hukum",
                contact="0813-8882-2669",
                is_24_hours=False,
                url="https://lbhapik.or.id/",
                verified_at="2026-12",
                notes="Bantuan hukum dan pendampingan bagi korban.",
            ),
            SupportInstitution(
                name="UPTD PPA Setempat",
                category="Layanan Perlindungan Terpadu",
                contact="112",
                is_24_hours=True,
                url="https://direktorilayananppa.kemenpppa.go.id/",
                verified_at="2026-12",
                notes="Cari UPTD PPA di kotamu melalui direktori resmi.",
            ),
            SupportInstitution(
                name="Kepolisian",
                category="Darurat",
                contact="110",
                is_24_hours=True,
                verified_at="2026-12",
                notes="Gunakan 110 untuk keadaan darurat.",
            ),
        ]

    def process_pin_entry(self, pin_input: str) -> str:
        status = self.vault.authenticate(pin_input)
        if status == "PRIMARY_ACCESS":
            self.__is_unlocked = True
            self.__is_duress = False
        elif status == "DURESS_TRIGGERED":
            self.__is_unlocked = False
            self.__is_duress = True
        return status

    def submit_report(self, report: BaseReport) -> dict:
        if not self.__is_unlocked:
            raise VaultLockedError()
        self.__active_reports.append(report)
        payload = report.execute_protocol()
        self.storage.save_encrypted_report(payload)
        return payload

    def read_reports(self) -> List[dict]:
        if not self.__is_unlocked:
            raise VaultLockedError()
        return self.storage.read_all_reports()

    def read_report_type(self, record_type: str) -> List[dict]:
        if not self.__is_unlocked:
            raise VaultLockedError()
        return self.storage.read_records(record_type)

    def get_all_partners(self) -> List[SupportInstitution]:
        return list(self.__partners)

    def find_partner(self, keyword: str) -> SupportInstitution:
        keyword_lower = keyword.lower()
        for partner in self.__partners:
            haystack = f"{partner.name} {partner.category}".lower()
            if keyword_lower in haystack:
                return partner
        raise PartnerDirectoryNotFoundError(keyword)

    def lock(self) -> None:
        self.__is_unlocked = False
        self.__is_duress = False

    def panic_wipe(self) -> None:
        self.__is_unlocked = False
        self.__is_duress = False
        self.__active_reports.clear()
        self.storage.wipe_local_traces()
