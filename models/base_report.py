from abc import ABC, abstractmethod
from datetime import datetime
import uuid


class BaseReport(ABC):
    """Abstract Base Class untuk seluruh mekanisme pelaporan AMARA."""

    def __init__(self, reporter_alias: str = "Anonim"):
        self.__report_id: str = f"AMR-{uuid.uuid4().hex[:8].upper()}"
        self.__created_at: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._reporter_alias: str = reporter_alias
        self._is_encrypted: bool = False

    @property
    def report_id(self) -> str:
        """Getter untuk ID laporan (read-only)."""
        return self.__report_id

    @property
    def created_at(self) -> str:
        return self.__created_at

    @property
    def is_encrypted(self) -> bool:
        return self._is_encrypted

    def mark_as_encrypted(self) -> None:
        self._is_encrypted = True

    @abstractmethod
    def validate(self) -> bool:
        """Wajib di-override oleh subclass untuk memvalidasi kelengkapan laporan."""
        pass

    @abstractmethod
    def execute_protocol(self) -> dict:
        """Wajib di-override untuk mengeksekusi alur pengiriman (Polymorphism)."""
        pass