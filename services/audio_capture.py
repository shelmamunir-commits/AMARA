"""Perekaman audio lokal AMARA dengan fallback aman.

Default: modul ini TIDAK membuka mikrofon. Klik matahari tetap menghasilkan
file WAV hening selama 15 detik sebagai simulasi lokal; tidak ada upload,
tidak ada klaim terkirim, dan tidak ada nama file "rekaman"/"bukti".

Mikrofon asli bersifat opt-in eksplisit lewat env var:

    # PowerShell
    $env:AMARA_AUDIO_OPT_IN = "1"; python main_township.py

    # CMD
    set AMARA_AUDIO_OPT_IN=1 && python main_township.py

    # Bash
    AMARA_AUDIO_OPT_IN=1 python main_township.py

Jika env var tidak diset, atau library/microphone tidak tersedia, backend
fallback menulis WAV hening dan thread tetap berjalan selama durasi yang
diminta. Status laporan tetap SIMULASI_TERSIMPAN_LOKAL.
"""

import os
import threading
import time
import uuid
import wave
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Optional

AUDIO_OPT_IN_ENV = "AMARA_AUDIO_OPT_IN"
DEFAULT_DURATION_SECONDS = 15.0
DEFAULT_SAMPLE_RATE = 16000
DEFAULT_CHANNELS = 1
FILENAME_PREFIX = "cuaca_pagi"
TRANSMISSION_STATUS = "SIMULASI_TERSIMPAN_LOKAL"
_OPT_IN_VALUES = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AudioCaptureResult:
    path: str
    filename: str
    mode: str
    simulated: bool
    duration_seconds: float
    status: str = TRANSMISSION_STATUS
    error: Optional[str] = None


@dataclass
class CaptureHandle:
    path: str
    filename: str
    thread: Optional[threading.Thread] = None
    result: Optional[AudioCaptureResult] = None
    error: Optional[str] = None
    _event: threading.Event = field(default_factory=threading.Event)

    def wait(self, timeout: Optional[float] = None) -> Optional[AudioCaptureResult]:
        self._event.wait(timeout)
        return self.result

    @property
    def done(self) -> bool:
        return self._event.is_set()


class SoundDeviceBackend:
    """Backend mikrofon opsional; hanya dipakai saat opt-in dan terpasang."""

    def __init__(self, sample_rate: int, channels: int) -> None:
        try:
            import sounddevice
        except Exception as error:  # pragma: no cover - bergantung environment
            raise RuntimeError("sounddevice tidak tersedia") from error
        self._sounddevice = sounddevice
        self.sample_rate = sample_rate
        self.channels = channels

    def capture(self, duration_seconds: float) -> bytes:
        frames = int(duration_seconds * self.sample_rate)
        data = self._sounddevice.rec(
            frames,
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="int16",
        )
        self._sounddevice.wait()
        return data.tobytes()


class PyAudioBackend:
    """Backend mikrofon cadangan; juga hanya dipakai saat opt-in."""

    def __init__(self, sample_rate: int, channels: int) -> None:
        try:
            import pyaudio
        except Exception as error:  # pragma: no cover - bergantung environment
            raise RuntimeError("pyaudio tidak tersedia") from error
        self._pyaudio = pyaudio.PyAudio()
        self._format = self._pyaudio.get_format_from_width(2)
        self.sample_rate = sample_rate
        self.channels = channels

    def capture(self, duration_seconds: float) -> bytes:
        chunk = max(1, int(self.sample_rate * 0.1))
        stream = self._pyaudio.open(
            format=self._format,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=chunk,
        )
        collected = []
        deadline = time.monotonic() + duration_seconds
        try:
            while time.monotonic() < deadline:
                collected.append(stream.read(chunk, exception_on_overflow=False))
        finally:
            stream.stop_stream()
            stream.close()
        return b"".join(collected)

    def close(self) -> None:
        self._pyaudio.terminate()


class AmbientAudioRecorder:
    """Jalankan simulasi/perekaman lokal di background thread yang aman."""

    def __init__(
        self,
        data_dir: str = "data",
        duration_seconds: float = DEFAULT_DURATION_SECONDS,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        channels: int = DEFAULT_CHANNELS,
        backend: Any = None,
        fallback_only: bool = False,
        sleep_func: Callable[[float], None] = time.sleep,
        opt_in_env: str = AUDIO_OPT_IN_ENV,
    ) -> None:
        self.data_dir = data_dir
        self.duration_seconds = float(duration_seconds)
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)
        self.backend = backend
        self.fallback_only = fallback_only
        self.sleep_func = sleep_func
        self.opt_in_env = opt_in_env
        self.handles: list[CaptureHandle] = []

    def is_opted_in(self) -> bool:
        return os.getenv(self.opt_in_env, "").strip().lower() in _OPT_IN_VALUES

    def start(self) -> CaptureHandle:
        os.makedirs(self.data_dir, exist_ok=True)
        filename = self._disguised_filename()
        path = os.path.join(self.data_dir, filename)
        handle = CaptureHandle(path=path, filename=filename)
        backend = self._select_backend()
        handle.thread = threading.Thread(
            target=self._run,
            args=(handle, backend),
            name="amara-audio-local",
            daemon=True,
        )
        self.handles.append(handle)
        handle.thread.start()
        return handle

    def _select_backend(self) -> Any:
        if self.fallback_only:
            return None
        if self.backend is not None:
            return self.backend
        if not self.is_opted_in():
            return None
        for factory in (SoundDeviceBackend, PyAudioBackend):
            try:
                return factory(self.sample_rate, self.channels)
            except Exception:
                continue
        return None

    def _run(self, handle: CaptureHandle, backend: Any) -> None:
        result: Optional[AudioCaptureResult] = None
        try:
            if backend is None:
                self.sleep_func(self.duration_seconds)
                pcm = self._silence()
                mode = "fallback_silent"
                simulated = True
                error = None
            else:
                try:
                    pcm = backend.capture(self.duration_seconds)
                    mode = "microphone"
                    simulated = False
                    error = None
                except Exception as capture_error:
                    self.sleep_func(self.duration_seconds)
                    pcm = self._silence()
                    mode = "fallback_silent"
                    simulated = True
                    error = "{}: {}".format(type(capture_error).__name__, capture_error)
            self._write_wav(handle.path, self._fit(pcm))
            result = AudioCaptureResult(
                path=handle.path,
                filename=handle.filename,
                mode=mode,
                simulated=simulated,
                duration_seconds=self.duration_seconds,
                error=error,
            )
        except Exception as error:  # jangan pernah biarkan thread menggagalkan UI
            fallback_error = None
            try:
                self._write_wav(handle.path, self._silence())
            except Exception as write_error:
                fallback_error = "{}: {}".format(type(write_error).__name__, write_error)
            result = AudioCaptureResult(
                path=handle.path,
                filename=handle.filename,
                mode="fallback_silent",
                simulated=True,
                duration_seconds=self.duration_seconds,
                error=fallback_error or "{}: {}".format(type(error).__name__, error),
            )
        finally:
            if backend is not None and hasattr(backend, "close"):
                try:
                    backend.close()
                except Exception:
                    pass
            handle.result = result
            handle.error = result.error if result else None
            handle._event.set()

    def _write_wav(self, path: str, pcm: bytes) -> None:
        temporary = path + ".tmp"
        with wave.open(temporary, "wb") as output:
            output.setnchannels(self.channels)
            output.setsampwidth(2)
            output.setframerate(self.sample_rate)
            output.writeframes(pcm)
        os.replace(temporary, path)

    def _silence(self) -> bytes:
        return b"\x00" * self._expected_bytes()

    def _expected_bytes(self) -> int:
        return int(self.duration_seconds * self.sample_rate) * self.channels * 2

    def _fit(self, pcm: bytes) -> bytes:
        expected = self._expected_bytes()
        if len(pcm) >= expected:
            return pcm[:expected]
        return pcm + (b"\x00" * (expected - len(pcm)))

    def _disguised_filename(self) -> str:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        token = uuid.uuid4().hex[:6]
        return "{}_{}_{}.wav".format(FILENAME_PREFIX, stamp, token)
