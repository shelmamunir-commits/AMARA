class AmaraBaseError(Exception):
    def __init__(self, message: str = "Terjadi kesalahan pada sistem AMARA."):
        self.message = message
        super().__init__(self.message)

class InvalidPinFormatError(AmaraBaseError):
    def __init__(self, message: str = "Format PIN tidak valid. PIN harus terdiri dari 6 digit angka dan berbeda antara PIN Utama dan Duress PIN."):
        super().__init__(message)

class AuthenticationLockoutError(AmaraBaseError):
    def __init__(self, message: str = "Akses ditolak. Sistem tetap terkunci dalam mode kalkulator."):
        super().__init__(message)

class ReportValidationError(AmaraBaseError):
    def __init__(self, field_name: str, reason: str = "tidak boleh kosong"):
        self.field_name = field_name
        message = f"Validasi laporan gagal pada bagian '{field_name}': {reason}."
        super().__init__(message)

class ZeroFootprintStorageError(AmaraBaseError):
    def __init__(self, message: str = "Gagal memproses penyimpanan terenkripsi atau penghapusan jejak lokal."):
        super().__init__(message)

class PartnerDirectoryNotFoundError(AmaraBaseError):
    def __init__(self, institution_name: str):
        message = f"Lembaga pendamping '{institution_name}' tidak ditemukan dalam direktori terverifikasi."
        super().__init__(message)

class VaultLockedError(AmaraBaseError):
    def __init__(self, message: str = "Ruang aman masih terkunci. Buka dengan PIN terlebih dahulu."):
        super().__init__(message)

class SafetyPlanValidationError(AmaraBaseError):
    def __init__(self, message: str = "Rencana aman belum berisi informasi apa pun."):
        super().__init__(message)

class GameSaveError(AmaraBaseError):
    def __init__(self, message: str = "Progress game tidak dapat disimpan atau dibaca."):
        super().__init__(message)