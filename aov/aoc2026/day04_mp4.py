"""MP4 version of day04 visualization with 8-bit sounds."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import subprocess
import tempfile

from aov.utils.sounds import SoundTrack, sound_scan, sound_error, sound_success, sound_phase
from aov.aoc2026.day04 import generate_frames, INPUT_PATH

OUTPUT_PATH = Path("docs") / "visualizations" / "2026" / "day04.mp4"
FPS = 30


def visualize_mp4(barcode, out_path):
    """Generate an MP4 with sound from the shared frame generator."""
    frames = generate_frames(barcode)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"  Generating {len(frames)} frames...")

    # Map sound types to sound generators
    sound_map = {
        'scan': sound_scan,
        'error': sound_error,
        'phase': sound_phase,
        'success': sound_success,
    }

    # Build soundtrack
    soundtrack = SoundTrack()
    current_time_ms = 0
    for _, duration_ms, sound_type in frames:
        if sound_type and sound_type in sound_map:
            soundtrack.add(current_time_ms, sound_map[sound_type]())
        current_time_ms += duration_ms

    ms_per_frame = 1000 / FPS

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Rebuild soundtrack with corrected timing
        corrected_soundtrack = SoundTrack()
        video_time_ms = 0
        original_time_ms = 0

        sound_times = {t: s for t, s in soundtrack.events}

        frame_idx = 0
        for img, duration_ms, _ in frames:
            if original_time_ms in sound_times:
                corrected_soundtrack.add(video_time_ms, sound_times[original_time_ms])

            num_copies = max(1, round(duration_ms / ms_per_frame))
            for _ in range(num_copies):
                img.save(tmpdir / f"frame_{frame_idx:05d}.png")
                frame_idx += 1

            video_time_ms += num_copies * ms_per_frame
            original_time_ms += duration_ms

        audio_path = tmpdir / "audio.wav"
        corrected_soundtrack.save_wav(audio_path, video_time_ms)

        cmd = [
            'ffmpeg', '-y',
            '-framerate', str(FPS),
            '-i', str(tmpdir / "frame_%05d.png"),
            '-i', str(audio_path),
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k',
            '-shortest',
            str(out_path)
        ]

        print(f"  Running ffmpeg...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"ffmpeg error: {result.stderr}")
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    if not INPUT_PATH.exists():
        print(f"Input not found: {INPUT_PATH}")
    else:
        print(f"Generating {OUTPUT_PATH.name}...")
        data = INPUT_PATH.read_text().strip()
        visualize_mp4(data, OUTPUT_PATH)
        print("done")
