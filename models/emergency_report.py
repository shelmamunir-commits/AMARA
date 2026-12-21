from typing import List, Optional
from models.base_report import BaseReport
from models.support_partner import LocationCoordinate
from exceptions.amara_exceptions import ReportValidationError


class StandardAnonymousReport(BaseReport):
    """Sub-class untuk pelaporan anonim bertahap (Step 1-5)."""

    def __init__(self, violence_types: List[str], chronology: str, reporter_alias: str = "Anonim"):
        super().__init__(reporter_alias)
        self.__violence_types: List[str] = violence_types
        self.__chronology: str = chronology

    @property
    def violence_types(self) -> List[str]:
        return self.__violence_types

    @property
    def chronology(self) -> str:
        return self.__chronology

    @chronology.setter
    def chronology(self, new_text: str) -> None:
        if not new_text or len(new_text.strip()) < 10:
            raise ReportValidationError("chronology", "narasi kronologi minimal 10 karakter")
        self.__chronology = new_text.strip()

    def validate(self) -> bool:
        if not self.__violence_types:
            raise ReportValidationError("violence_types", "pilih minimal satu jenis kekerasan")
        if not self.__chronology or len(self.__chronology.strip()) < 10:
            raise ReportValidationError("chronology", "narasi kronologi minimal 10 karakter")
        return True

    def execute_protocol(self) -> dict:
        """Polymorphism: Validasi narasi dan siapkan payload terenkripsi."""
        self.validate()
        self.mark_as_encrypted()
        return {
            "report_id": self.report_id,
            "type": "STANDARD_ANONYMOUS",
            "timestamp": self.created_at,
            "alias": self._reporter_alias,
            "violence_types": self.__violence_types,
            "chronology": self.__chronology,
            "encrypted": self.is_encrypted,
        }


class SilentEmergencyAlert(BaseReport):
    """Sub-class untuk pemicu darurat senyap saat Duress PIN atau tombol SOS ditekan."""

    def __init__(
        self,
        location: LocationCoordinate,
        audio_snippet_ref: Optional[str] = None,
        simulated: bool = True,
    ):
        super().__init__(reporter_alias="DARURAT_SENYAP")
        self.__location: LocationCoordinate = location
        self.__audio_snippet_ref: str = audio_snippet_ref or ""
        self.__simulated: bool = simulated

    @property
    def simulated(self) -> bool:
        return self.__simulated

    def validate(self) -> bool:
        if self.__location is None:
            raise ReportValidationError("location", "koordinat GPS gagal dikunci")
        return True

    def execute_protocol(self) -> dict:
        """Polymorphism: Kirim koordinat & bukti audio secara senyap tanpa antarmuka krisis."""
        self.validate()
        self.mark_as_encrypted()
        status = "SIMULASI_TERSIMPAN_LOKAL" if self.__simulated else "TERKIRIM_SENYAP_KE_MITRA"
        return {
            "report_id": self.report_id,
            "type": "SILENT_DURESS_SOS",
            "timestamp": self.created_at,
            "gps": self.__location.format_gps(),
            "audio_evidence": self.__audio_snippet_ref,
            "status": status,
            "simulation": self.__simulated,
            "encrypted": self.is_encrypted,
        }