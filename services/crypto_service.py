import base64
import hashlib
import hmac
import json
import secrets

from exceptions.amara_exceptions import ZeroFootprintStorageError

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    HAS_AESGCM = True
except Exception:
    AESGCM = None
    HAS_AESGCM = False

SCRYPT_N = 2 ** 14
SCRYPT_R = 8
SCRYPT_P = 1
PBKDF2_ITERATIONS = 200000
KEY_LEN = 64
HAS_SCRYPT = hasattr(hashlib, "scrypt")
KDF_NAME = "scrypt" if HAS_SCRYPT else "pbkdf2"


def _b64_encode(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _b64_decode(value: str) -> bytes:
    return base64.b64decode(value.encode("ascii"))


class VaultCipher:
    def __init__(self, password: str):
        if not password:
            raise ValueError("Kata sandi vault tidak boleh kosong.")
        self.__password = password.encode("utf-8")

    def _derive(self, salt: bytes, kdf_name: str, iterations: int = PBKDF2_ITERATIONS) -> bytes:
        if kdf_name == "scrypt":
            if not HAS_SCRYPT:
                raise ZeroFootprintStorageError("KDF scrypt tidak tersedia pada sistem ini.")
            return hashlib.scrypt(
                self.__password,
                salt=salt,
                n=SCRYPT_N,
                r=SCRYPT_R,
                p=SCRYPT_P,
                dklen=KEY_LEN,
            )
        if kdf_name == "pbkdf2":
            return hashlib.pbkdf2_hmac(
                "sha256",
                self.__password,
                salt,
                iterations,
                dklen=KEY_LEN,
            )
        raise ZeroFootprintStorageError("KDF vault tidak dikenali.")

    @staticmethod
    def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
        output = bytearray()
        counter = 0
        while len(output) < length:
            block = hashlib.sha256(key + nonce + counter.to_bytes(8, "big")).digest()
            output.extend(block)
            counter += 1
        return bytes(output[:length])

    def encrypt(self, plaintext: str) -> str:
        salt = secrets.token_bytes(16)
        key_material = self._derive(salt, KDF_NAME)
        enc_key = key_material[:32]
        mac_key = key_material[32:]

        if HAS_AESGCM:
            nonce = secrets.token_bytes(12)
            ciphertext = AESGCM(enc_key).encrypt(nonce, plaintext.encode("utf-8"), None)
            packet = {
                "v": 1,
                "alg": "AES-256-GCM",
                "kdf": KDF_NAME,
                "iter": PBKDF2_ITERATIONS,
                "salt": _b64_encode(salt),
                "nonce": _b64_encode(nonce),
                "ct": _b64_encode(ciphertext),
            }
        else:
            nonce = secrets.token_bytes(16)
            data = plaintext.encode("utf-8")
            stream = self._keystream(enc_key, nonce, len(data))
            ciphertext = bytes(a ^ b for a, b in zip(data, stream))
            tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
            packet = {
                "v": 1,
                "alg": "SHA256-CTR-HMAC",
                "kdf": KDF_NAME,
                "iter": PBKDF2_ITERATIONS,
                "salt": _b64_encode(salt),
                "nonce": _b64_encode(nonce),
                "ct": _b64_encode(ciphertext),
                "tag": _b64_encode(tag),
            }

        raw_packet = json.dumps(packet, separators=(",", ":")).encode("utf-8")
        return _b64_encode(raw_packet)

    def decrypt(self, token: str) -> str:
        try:
            raw_packet = _b64_decode(token)
            packet = json.loads(raw_packet.decode("utf-8"))
            salt = _b64_decode(packet["salt"])
            nonce = _b64_decode(packet["nonce"])
            ciphertext = _b64_decode(packet["ct"])
            kdf_name = packet.get("kdf", "scrypt")
            iterations = int(packet.get("iter", PBKDF2_ITERATIONS))
            key_material = self._derive(salt, kdf_name, iterations)
            enc_key = key_material[:32]
            mac_key = key_material[32:]

            if packet.get("alg") == "AES-256-GCM":
                if AESGCM is None:
                    raise ValueError("AES-GCM tidak tersedia pada sistem ini.")
                plaintext = AESGCM(enc_key).decrypt(nonce, ciphertext, None)
            elif packet.get("alg") == "SHA256-CTR-HMAC":
                tag = _b64_decode(packet["tag"])
                expected = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
                if not hmac.compare_digest(tag, expected):
                    raise ValueError("Tag autentikasi tidak cocok.")
                stream = self._keystream(enc_key, nonce, len(ciphertext))
                plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream))
            else:
                raise ValueError("Algoritma vault tidak dikenali.")

            return plaintext.decode("utf-8")
        except Exception as exc:
            raise ZeroFootprintStorageError(
                "Vault tidak dapat dibuka. Kata sandi salah atau data rusak."
            ) from exc
