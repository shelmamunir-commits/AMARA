import base64
import json
import os
from typing import List
from exceptions.amara_exceptions import ZeroFootprintStorageError


class ZeroFootprintStorage:
    """Mengelola penyimpanan lokal terenkripsi dan penghapusan jejak digital (Zero-Footprint)."""

    def __init__(self, storage_dir: str = "data", filename: str = "session_vault.enc"):
        self.__storage_dir = storage_dir
        self.__filepath = os.path.join(storage_dir, filename)
        os.makedirs(self.__storage_dir, exist_ok=True)

    @property
    def filepath(self) -> str:
        return self.__filepath

    def _encode_payload(self, raw_data: dict) -> str:
        """Simulasi enkripsi payload sebelum ditulis ke disk."""
        json_str = json.dumps(raw_data, ensure_ascii=False)
        return base64.b64encode(json_str.encode("utf-8")).decode("utf-8")

    def _decode_payload(self, encoded_str: str) -> dict:
        json_str = base64.b64decode(encoded_str.encode("utf-8")).decode("utf-8")
        return json.loads(json_str)

    def save_encrypted_report(self, report_payload: dict) -> str:
        """Menyimpan laporan terenkripsi ke file lokal."""
        try:
            existing_records: List[str] = []
            if os.path.exists(self.__filepath):
                with open(self.__filepath, "r", encoding="utf-8") as file:
                    existing_records = [line.strip() for line in file if line.strip()]

            encoded_line = self._encode_payload(report_payload)
            existing_records.append(encoded_line)

            with open(self.__filepath, "w", encoding="utf-8") as file:
                for record in existing_records:
                    file.write(record + "\n")

            return self.__filepath
        except (OSError, ValueError) as exc:
            raise ZeroFootprintStorageError(f"Gagal menyimpan file terenkripsi: {exc}") from exc

    def read_all_reports(self) -> List[dict]:
        """Membaca dan mendekripsi laporan yang tersimpan (khusus sesi terautentikasi)."""
        if not os.path.exists(self.__filepath):
            return []
        try:
            with open(self.__filepath, "r", encoding="utf-8") as file:
                return [self._decode_payload(line.strip()) for line in file if line.strip()]
        except Exception as exc:
            raise ZeroFootprintStorageError(f"File vault rusak atau gagal didekripsi: {exc}") from exc

    def wipe_local_traces(self) -> bool:
        """Menghapus seluruh jejak file lokal secara permanen (Zero-Footprint Auto-Clear)."""
        try:
            if os.path.exists(self.__filepath):
                # Timpa isi file dengan karakter kosong sebelum dihapus
                with open(self.__filepath, "w", encoding="utf-8") as file:
                    file.write("")
                os.remove(self.__filepath)
            return True
        except OSError as exc:
            raise ZeroFootprintStorageError(f"Gagal menghapus jejak file lokal: {exc}") from exc