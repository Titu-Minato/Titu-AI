"""
Clap detection module for Titu AI.
Runs in a background thread and triggers a callback on clap detection.
Uses PyAudio to detect sudden loud sounds (claps/snaps).
"""
import pyaudio
import struct
import math
import threading

INITIAL_TAP_THRESHOLD = 0.1
FORMAT = pyaudio.paInt16
SHORT_NORMALIZE = 1.0 / 32768.0
CHANNELS = 1  # Mono is more reliable
RATE = 44100
INPUT_BLOCK_TIME = 0.05
INPUT_FRAMES_PER_BLOCK = int(RATE * INPUT_BLOCK_TIME)
OVERSENSITIVE = 15.0 / INPUT_BLOCK_TIME
UNDERSENSITIVE = 120.0 / INPUT_BLOCK_TIME
MAX_TAP_BLOCKS = 0.15 / INPUT_BLOCK_TIME


def _get_rms(block):
    """Calculate root mean square of audio block."""
    count = len(block) // 2
    fmt = "%dh" % count
    try:
        shorts = struct.unpack(fmt, block)
    except struct.error:
        return 0
    sum_squares = sum((s * SHORT_NORMALIZE) ** 2 for s in shorts)
    return math.sqrt(sum_squares / max(count, 1))


class ClapDetector:
    """Detects clap sounds from the microphone in a background thread."""

    def __init__(self, on_clap=None):
        self.on_clap = on_clap  # callback function
        self._running = False
        self._thread = None
        self.pa = None
        self.stream = None
        self.tap_threshold = INITIAL_TAP_THRESHOLD
        self.noisycount = MAX_TAP_BLOCKS + 1
        self.quietcount = 0
        self.clap_count = 0

    def _find_input_device(self):
        """Find the best microphone input device."""
        for i in range(self.pa.get_device_count()):
            devinfo = self.pa.get_device_info_by_index(i)
            for keyword in ["mic", "input"]:
                if keyword in devinfo["name"].lower():
                    return i
        return None  # Use default

    def _open_stream(self):
        """Open the microphone audio stream."""
        self.pa = pyaudio.PyAudio()
        device_index = self._find_input_device()

        # Try mono first, fallback to stereo
        for channels in [1, 2]:
            try:
                self.stream = self.pa.open(
                    format=FORMAT,
                    channels=channels,
                    rate=RATE,
                    input=True,
                    input_device_index=device_index,
                    frames_per_buffer=INPUT_FRAMES_PER_BLOCK,
                )
                return True
            except Exception:
                continue
        return False

    def _listen_loop(self):
        """Main listening loop — runs in a background thread."""
        if not self._open_stream():
            print("  ✗ Clap detector: could not open microphone")
            self._running = False
            return

        print("  ✓ Clap detector active — listening for claps")
        while self._running:
            try:
                block = self.stream.read(INPUT_FRAMES_PER_BLOCK, exception_on_overflow=False)
            except Exception:
                continue

            amplitude = _get_rms(block)

            if amplitude > self.tap_threshold:
                self.quietcount = 0
                self.noisycount += 1
                if self.noisycount > OVERSENSITIVE:
                    self.tap_threshold *= 1.1
            else:
                if 1 <= self.noisycount <= MAX_TAP_BLOCKS:
                    # Clap detected!
                    self.clap_count += 1
                    print(f"  👏 Clap #{self.clap_count} detected!")
                    if self.on_clap:
                        self.on_clap()
                self.noisycount = 0
                self.quietcount += 1
                if self.quietcount > UNDERSENSITIVE:
                    self.tap_threshold *= 0.998  # Slowly re-sensitize

        # Cleanup
        try:
            self.stream.close()
            self.pa.terminate()
        except Exception:
            pass

    def start(self):
        """Start clap detection in a background thread."""
        if self._running:
            return False
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        """Stop clap detection."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        return True

    @property
    def is_running(self):
        return self._running
