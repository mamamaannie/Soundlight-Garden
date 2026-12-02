"""Read and smooth live microphone sound."""

import time

import sounddevice as sd


SOUND_RANGE = 0.02  # Mean amplitude above background for full light.
WINDOW_COUNT = 5   # Smooth the latest five 0.1-second block levels.
CALIBRATION_SECONDS = 2.0


def mean_absolute(samples):
    if len(samples) == 0:
        return 0.0
    total = 0.0
    for sample in samples:
        total += abs(float(sample))
    return total / len(samples)


class SoundInput:

    def __init__(self):
        self.stream = None
        self.latest = (0, 0.0, 0.0, "")
        self.sequence = 0
        self.last_sequence = 0
        self.history = []
        self.calibration_levels = []
        self.started_at = 0.0
        self.noise_floor = 0.0
        self.volume = 0.0
        self.sunlight = 0.0
        self.ready = False
        self.message = "Enable mic, then stay quiet."

    def _capture(self, data, frames, timing, status):
        """Publish one complete block level from the audio callback thread."""
        # Keep only the most recent average; no audio buffer is retained.
        level = mean_absolute(data[:, 0])
        self.sequence += 1
        self.latest = (self.sequence, level, time.monotonic(), str(status))

    def start(self):
        """Open the default input, reporting recoverable audio errors."""
        self.close()
        self.__init__()
        try:
            device = sd.query_devices(kind="input")
            sample_rate = int(device["default_samplerate"])
            self.stream = sd.InputStream(
                samplerate=sample_rate, channels=1, dtype="float32",
                blocksize=int(sample_rate * 0.1), callback=self._capture,
            )
            self.stream.start()
            self.started_at = time.monotonic()
            self.message = "Calibrating: stay quiet (2 s)."
        except (sd.PortAudioError, OSError, ValueError) as error:
            self.close()
            self.message = "Mic unavailable. Check access, retry."
            print("Microphone error:", error)

    def process_level(self, level):
        """Smooth recent levels and map amplitude to continuous sunlight."""
        self.history.append(level)
        self.history = self.history[-WINDOW_COUNT:]
        self.volume = sum(self.history) / len(self.history)
        self.sunlight = max(0.0, min(1.0, (self.volume - self.noise_floor) / SOUND_RANGE))

    def poll(self, now):
        """Consume fresh data and detect a stopped or stale microphone."""
        if self.stream is None:
            return
        sequence, level, measured_at, status = self.latest
        if not self.stream.active or now - max(measured_at, self.started_at) > 2.0:
            self.ready = False
            self.sunlight = 0.0
            self.message = "Mic stopped. Check access, retry."
            return
        if sequence == self.last_sequence:
            return
        self.last_sequence = sequence
        if status:
            self.ready = False
            self.sunlight = 0.0
            self.message = "Audio interrupted. Recalibrate."
            return
        if now - self.started_at < CALIBRATION_SECONDS:
            self.calibration_levels.append(level)
            return
        if not self.ready:
            if not self.calibration_levels:
                self.message = "No calibration data. Retry mic."
                return
            self.noise_floor = sum(self.calibration_levels) / len(self.calibration_levels)
            self.history = []
            self.ready = True
        self.process_level(level)
        self.message = "Speak or hum to add sunlight."

    def close(self):
        if self.stream is not None:
            self.stream.close()
            self.stream = None
        self.ready = False
        self.sunlight = 0.0
