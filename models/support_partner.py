from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class LocationCoordinate:
    """Data class untuk menyimpan titik koordinat GPS korban saat mode darurat."""
    latitude: float
    longitude: float
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def format_gps(self) -> str:
        return f"Lat: {self.latitude}, Lon: {self.longitude} (Waktu: {self.timestamp})"


@dataclass
class SupportInstitution:
    """Data class untuk entitas lembaga pendamping terverifikasi AMARA."""
    name: str
    category: str
    contact: str
    is_24_hours: bool = True

    def get_summary(self) -> str:
        status = "24 Jam" if self.is_24_hours else "Jam Kerja"
        return f"[{self.category}] {self.name} - Kontak: {self.contact} ({status})"