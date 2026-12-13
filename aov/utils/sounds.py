"""Simple 8-bit sound effects library using numpy and wave."""

import numpy as np
import wave
import io
import random
from pathlib import Path

SAMPLE_RATE = 22050


def _generate_wave(freq, duration, volume=0.3, wave_type="square"):
    """Generate a basic waveform."""
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)

    if wave_type == "square":
        wave = np.sign(np.sin(2 * np.pi * freq * t))
    elif wave_type == "sine":
        wave = np.sin(2 * np.pi * freq * t)
    elif wave_type == "saw":
        wave = 2 * (t * freq % 1) - 1
    elif wave_type == "noise":
        wave = np.random.uniform(-1, 1, len(t))
    else:
        wave = np.sign(np.sin(2 * np.pi * freq * t))

    # Apply envelope (attack/decay)
    attack = int(0.01 * SAMPLE_RATE)
    decay = int(0.05 * SAMPLE_RATE)
    envelope = np.ones(len(wave))
    if attack < len(envelope):
        envelope[:attack] = np.linspace(0, 1, attack)
    if decay < len(envelope):
        envelope[-decay:] = np.linspace(1, 0, decay)

    wave = wave * envelope * volume
    return (wave * 32767).astype(np.int16)


def _to_bytes(samples):
    """Convert numpy array to bytes."""
    return samples.tobytes()


def sound_step(pitch_var=0.15, progress=0.0):
    """Short blip for movement/step. Randomized pitch.

    progress: 0.0 to 1.0, increases frequency as we progress.
    """
    # Base frequency increases with progress (220 Hz to 1320 Hz range - 2 octaves)
    base_freq = 220 + 1100 * progress
    freq = base_freq * (1 + random.uniform(-pitch_var, pitch_var))
    # Duration gets slightly shorter as we progress (0.03 to 0.012)
    duration = 0.03 - 0.018 * progress
    return _to_bytes(_generate_wave(freq, duration, volume=0.15, wave_type="square"))


def sound_repair(pitch_var=0.1, progress=0.0):
    """Quick repair/fix sound. Randomized pitch.

    progress: 0.0 to 1.0, increases frequency as we progress through repairs.
    """
    # Base frequency increases with progress (220 Hz to 880 Hz range)
    base_freq = 220 + 660 * progress
    freq = base_freq * (1 + random.uniform(-pitch_var, pitch_var))
    # Duration gets slightly shorter as we progress (0.04 to 0.025)
    duration = 0.04 - 0.015 * progress
    samples1 = _generate_wave(freq, duration, volume=0.2, wave_type="square")
    samples2 = _generate_wave(freq * 1.25, duration, volume=0.2, wave_type="square")
    return _to_bytes(np.concatenate([samples1, samples2]))


def sound_success():
    """Success/completion fanfare."""
    freqs = [523, 659, 784, 1047]  # C5, E5, G5, C6
    samples = []
    for f in freqs:
        samples.append(_generate_wave(f, 0.1, volume=0.25, wave_type="square"))
    return _to_bytes(np.concatenate(samples))


def sound_error():
    """Error/conflict sound."""
    samples1 = _generate_wave(200, 0.1, volume=0.25, wave_type="square")
    samples2 = _generate_wave(150, 0.15, volume=0.2, wave_type="square")
    return _to_bytes(np.concatenate([samples1, samples2]))


def sound_flash(pitch_var=0.05):
    """Flash/highlight sound. Randomized pitch."""
    base_freq = 880
    freq = base_freq * (1 + random.uniform(-pitch_var, pitch_var))
    return _to_bytes(_generate_wave(freq, 0.02, volume=0.1, wave_type="sine"))


def sound_phase():
    """Phase/level transition sound."""
    freqs = [330, 440, 550]
    samples = []
    for f in freqs:
        samples.append(_generate_wave(f, 0.08, volume=0.2, wave_type="square"))
    return _to_bytes(np.concatenate(samples))


def sound_scan(pitch_var=0.1):
    """Scanning/checking sound. Randomized pitch."""
    base_freq = 300
    freq = base_freq * (1 + random.uniform(-pitch_var, pitch_var))
    return _to_bytes(_generate_wave(freq, 0.025, volume=0.1, wave_type="sine"))


def silence(duration):
    """Generate silence for given duration in seconds."""
    samples = np.zeros(int(SAMPLE_RATE * duration), dtype=np.int16)
    return samples.tobytes()


class SoundTrack:
    """Builds an audio track by adding sounds at specific times."""

    def __init__(self):
        self.events = []  # (time_ms, sound_bytes)

    def add(self, time_ms, sound_bytes):
        """Add a sound at the given time (milliseconds)."""
        self.events.append((time_ms, sound_bytes))

    def render(self, total_duration_ms):
        """Render all sounds into a single audio track."""
        total_samples = int(SAMPLE_RATE * total_duration_ms / 1000)
        track = np.zeros(total_samples, dtype=np.float32)

        for time_ms, sound_bytes in self.events:
            start_sample = int(SAMPLE_RATE * time_ms / 1000)
            sound_array = np.frombuffer(sound_bytes, dtype=np.int16).astype(np.float32)
            end_sample = min(start_sample + len(sound_array), total_samples)
            actual_len = end_sample - start_sample
            if actual_len > 0 and start_sample < total_samples:
                track[start_sample:end_sample] += sound_array[:actual_len]

        # Normalize to prevent clipping
        max_val = np.max(np.abs(track))
        if max_val > 32767:
            track = track * (32767 / max_val)

        return track.astype(np.int16)

    def to_wav_bytes(self, total_duration_ms):
        """Render to WAV format in memory."""
        audio = self.render(total_duration_ms)
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(audio.tobytes())
        return buffer.getvalue()

    def save_wav(self, path, total_duration_ms):
        """Save to a WAV file."""
        audio = self.render(total_duration_ms)
        with wave.open(str(path), 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(audio.tobytes())
