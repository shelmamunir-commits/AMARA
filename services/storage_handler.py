import json
import os
import tempfile
from typing import List, Optional

from exceptions.amara_exceptions import GameSaveError, ZeroFootprintStorageError
from services.crypto_service import VaultCipher


class EncryptedVault:
    def __init__(self, storage_dir: str = "data", filename: str = "vault.enc", password: str = "amara"):
        self.__storage_dir = storage_dir
        self.__filepath = os.path.join(storage_dir, filename)
        os.makedirs(self.__storage_dir, exist_ok=True)
        self.__cipher = VaultCipher(password)

    @property
    def filepath(self) -> str:
        return self.__filepath

    def _read_lines(self) -> List[str]:
        if not os.path.exists(self.__filepath):
            return []
        try:
            with open(self.__filepath, "r", encoding="utf-8") as file:
                return [line.strip() for line in file if line.strip()]
        except OSError as exc:
            raise ZeroFootprintStorageError(f"Gagal membaca vault: {exc}") from exc

    def _write_lines(self, lines: List[str]) -> None:
        try:
            directory = os.path.dirname(self.__filepath) or "."
            fd, temp_path = tempfile.mkstemp(prefix=".vault-", dir=directory)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as file:
                    for line in lines:
                        file.write(line + "\n")
                os.replace(temp_path, self.__filepath)
            except Exception:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                raise
        except OSError as exc:
            raise ZeroFootprintStorageError(f"Gagal menulis vault: {exc}") from exc

    def save_encrypted_report(self, report_payload: dict) -> str:
        raw = json.dumps(report_payload, ensure_ascii=False)
        lines = self._read_lines()
        lines.append(self.__cipher.encrypt(raw))
        self._write_lines(lines)
        return self.__filepath

    def save_record(self, payload: dict) -> str:
        return self.save_encrypted_report(payload)

    def read_all_reports(self) -> List[dict]:
        records = []
        for line in self._read_lines():
            raw = self.__cipher.decrypt(line)
            records.append(json.loads(raw))
        return records

    def read_records(self, record_type: Optional[str] = None) -> List[dict]:
        records = self.read_all_reports()
        if record_type is None:
            return records
        return [record for record in records if record.get("type") == record_type]

    def latest_record(self, record_type: Optional[str] = None) -> Optional[dict]:
        records = self.read_records(record_type)
        return records[-1] if records else None

    def count(self) -> int:
        return len(self._read_lines())

    def wipe_local_traces(self) -> bool:
        try:
            if os.path.exists(self.__filepath):
                with open(self.__filepath, "w", encoding="utf-8") as file:
                    file.write("")
                os.remove(self.__filepath)
            return True
        except OSError as exc:
            raise ZeroFootprintStorageError(f"Gagal menghapus vault: {exc}") from exc


class JsonStore:
    def __init__(self, storage_dir: str = "data", filename: str = "store.json"):
        self.__storage_dir = storage_dir
        self.__filepath = os.path.join(storage_dir, filename)
        os.makedirs(self.__storage_dir, exist_ok=True)

    @property
    def filepath(self) -> str:
        return self.__filepath

    def exists(self) -> bool:
        return os.path.exists(self.__filepath)

    def save(self, data: dict) -> None:
        try:
            directory = os.path.dirname(self.__filepath) or "."
            fd, temp_path = tempfile.mkstemp(prefix=".store-", dir=directory)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=2)
                os.replace(temp_path, self.__filepath)
            except Exception:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                raise
        except OSError as exc:
            raise GameSaveError(f"Gagal menyimpan data: {exc}") from exc

    def load(self) -> Optional[dict]:
        if not os.path.exists(self.__filepath):
            return None
        try:
            with open(self.__filepath, "r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, dict) else None
        except (OSError, ValueError) as exc:
            raise GameSaveError(f"Gagal membaca data: {exc}") from exc

    def delete(self) -> None:
        try:
            if os.path.exists(self.__filepath):
                os.remove(self.__filepath)
        except OSError as exc:
            raise GameSaveError(f"Gagal menghapus data: {exc}") from exc


class GameSaveStore(JsonStore):
    def __init__(self, storage_dir: str = "data", filename: str = "savegame.json"):
        super().__init__(storage_dir, filename)


class ConfigStore(JsonStore):
    def __init__(self, storage_dir: str = "data", filename: str = "config.json"):
        super().__init__(storage_dir, filename)


ZeroFootprintStorage = EncryptedVault
