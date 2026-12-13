"""MP4 version of day09 visualization with 8-bit sounds."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from math import ceil
from PIL import Image, ImageDraw, ImageFont, ImageColor
import subprocess
import tempfile

from aov.utils.sounds import SoundTrack, sound_repair, sound_success, sound_phase, sound_flash

# Settings from day09
INPUT_PATH = Path(__file__).parent / "inputs" / "day09.txt"
OUTPUT_PATH = Path("docs") / "visualizations" / "2026" / "day09.mp4"

PICO8 = {
    "black": "#000000", "dark_blue": "#1D2B53", "dark_purple": "#7E2553",
    "dark_green": "#008751", "brown": "#AB5236", "dark_gray": "#5F574F",
    "light_gray": "#C2C3C7", "white": "#FFF1E8", "red": "#FF004D",
    "orange": "#FFA300", "yellow": "#FFEC27", "green": "#00E436",
    "blue": "#29ADFF", "lavender": "#83769C", "pink": "#FF77A8", "peach": "#FFCCAA",
    "dim_red": "#990030", "dim_orange": "#996200", "dim_yellow": "#998D17",
    "dim_green": "#005C16", "dim_blue": "#196899", "dim_pink": "#994764",
}

EVERY = 50
BATCH_BY_ROW = False
TIME_SCALE = 1.0
FRAME_MS = 60
START_MS = 700
PART1_COMPLETE_MS = 1200
PART2_START_MS = 1000
FLASH_ON_MS = 150
FLASH_OFF_MS = 150
FLASH_COUNT = 3
END_MS = 2200
GRID_SCALE = 1
CELL = 6
TRACE_WIDTH = 2
OBSTRUCTION_INSET = 1
DAMAGED_SIZE = 2
HIGHLIGHT_STYLE = "outline"
FONT_PATH = Path(__file__).parent.parent / "fonts" / "PressStart2P-Regular.ttf"
FONT_SIZE = 16
LINE_SPACING = 6
PADDING = 12
TEXT_TOP = 9
HEADER_EXTRA = 20
WHITE_ON_DONE = True
TITLE_LABEL = "Day 9: Peaceful Parlor"
PART1_LABEL = "Part 1: Trace Deduction"
PART2_LABEL = "Part 2: Cycle Prevention"
COMPONENT_COLORS = ("green", "red", "orange", "yellow", "blue", "pink")
DIM_COLORS = {"red": "dim_red", "orange": "dim_orange", "yellow": "dim_yellow",
              "green": "dim_green", "blue": "dim_blue", "pink": "dim_pink"}
ROW_MAJOR = True

UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
SHAPES = {
    "|": {UP, DOWN}, "-": {LEFT, RIGHT}, "F": {DOWN, RIGHT},
    "7": {DOWN, LEFT}, "L": {UP, RIGHT}, "J": {UP, LEFT},
}


class UnionFind:
    def __init__(self, items):
        self.parent = {x: x for x in items}
        self.count = len(self.parent)
        self.size = dict.fromkeys(self.parent, 1)

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, x, y):
        x, y = self.find(x), self.find(y)
        if x != y:
            if self.size[x] > self.size[y]:
                x, y = y, x
            self.parent[x] = y
            self.size[y] += self.size[x]
            self.count -= 1
            return y, x
        return None


def solve(data, on_event=None):
    def emit(event, pos=None, trace=None):
        if on_event:
            on_event(event, pos, trace)

    damaged_traces, traces = set(), {}
    for r, row in enumerate(data.splitlines()):
        for c, e in enumerate(row):
            if e == ".":
                damaged_traces.add((r, c))
            elif e != "#":
                traces[r, c] = e

    microseconds = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
    def print_time():
        return sum(microseconds[t] * (1 + r + 1000*c) for (r, c), t in traces.items())

    def get_adjs(pos, directions):
        r, c = pos
        return [(r+dr, c+dc) for dr, dc in directions]

    def build_disjoint_components():
        uf = UnionFind(traces.keys() | damaged_traces)
        for pos, trace in traces.items():
            for adj in get_adjs(pos, SHAPES[trace]):
                uf.union(pos, adj)
        return uf

    def get_damaged_trace_connections(pos):
        required, available = set(), set()
        r, c = pos
        for dr, dc in (UP, DOWN, LEFT, RIGHT):
            adj = (r+dr, c+dc)
            if adj in damaged_traces:
                available.add((dr, dc))
            elif adj in traces and (-dr, -dc) in SHAPES[traces[adj]]:
                required.add((dr, dc))
                available.add((dr, dc))
        return required, available

    def creates_small_cycle(pos, new_connections, uf):
        joined = {uf.find(pos)}
        for adj in get_adjs(pos, new_connections):
            root = uf.find(adj)
            if root in joined and len(joined) != uf.count:
                return True
            joined.add(root)
        return False

    def deduce_damaged_trace(pos, uf):
        required, available = get_damaged_trace_connections(pos)
        candidates = []
        for trace, directions in SHAPES.items():
            if not required <= directions <= available:
                continue
            if uf is not None and creates_small_cycle(pos, directions - required, uf):
                continue
            candidates.append(trace)
        return candidates[0] if len(candidates) == 1 else None

    def deduce(uf=None):
        changed = True
        while changed:
            changed = False
            cells = sorted(damaged_traces) if ROW_MAJOR else list(damaged_traces)
            for pos in cells:
                if pos not in damaged_traces:
                    continue
                trace = deduce_damaged_trace(pos, uf)
                if trace is None:
                    continue
                traces[pos] = trace
                damaged_traces.remove(pos)
                changed = True
                if uf is not None:
                    for adj in get_adjs(pos, SHAPES[trace]):
                        uf.union(pos, adj)
                emit("repair", pos, trace)

    emit("start")
    deduce()
    part1 = print_time()
    emit("phase2")
    uf = build_disjoint_components()
    deduce(uf)
    part2 = print_time()
    emit("done" if not damaged_traces else "incomplete")
    return part1, part2


def visualize_mp4(data, out_path):
    rows = data.splitlines()
    R, C = len(rows), len(rows[0])
    cell = CELL * GRID_SCALE
    trace_width = TRACE_WIDTH * GRID_SCALE
    damaged_size = DAMAGED_SIZE * GRID_SCALE

    font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    line_height = FONT_SIZE + LINE_SPACING
    header_height = 4 * FONT_SIZE + 3 * LINE_SPACING + TEXT_TOP + HEADER_EXTRA

    sample_stats = "Components: 9999  Damaged: 99999"
    sample_time = "Print Time: 9999999999"
    text_width = ceil(max(font.getlength(TITLE_LABEL), font.getlength(PART1_LABEL),
                          font.getlength(PART2_LABEL), font.getlength(sample_stats), font.getlength(sample_time)))
    W = max(text_width + 2*PADDING, C*cell + 2*PADDING)
    H = R*cell + header_height + PADDING
    # Ensure dimensions are even for H.264 encoding
    if W % 2 == 1:
        W += 1
    if H % 2 == 1:
        H += 1
    x0, y0 = (W - C*cell)//2, header_height
    width = max(1, cell//3) if trace_width is None else trace_width
    highlight_width = max(1, cell//5)

    total = sum(row.count(".") for row in rows)
    every = EVERY or 1

    # Frame duration decreases as progress increases (60ms -> 20ms)
    MIN_FRAME_MS = 20
    MAX_FRAME_MS = FRAME_MS

    colors = {name: PICO8[name] for name in PICO8}
    grid = {(r, c): t for r, row in enumerate(rows) for c, t in enumerate(row)}
    visible = {pos: t for pos, t in grid.items() if t in SHAPES}
    uf = UnionFind(pos for pos, t in grid.items() if t != "#")

    def connect(pos, trace):
        r, c = pos
        for dr, dc in SHAPES[trace]:
            adj = (r + dr, c + dc)
            if adj in uf.parent:
                yield uf.union(pos, adj)

    for pos, trace in visible.items():
        for _ in connect(pos, trace):
            pass

    members = {}
    for pos in sorted(uf.parent):
        members.setdefault(uf.find(pos), set()).add(pos)
    roots = sorted(members, key=lambda root: -len(members[root]))
    root_colors = {}
    root_dim_colors = {}
    for i, root in enumerate(roots):
        cn = COMPONENT_COLORS[i % len(COMPONENT_COLORS)]
        root_colors[root] = colors[cn]
        root_dim_colors[root] = colors[DIM_COLORS[cn]]

    microseconds = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
    def calc_print_time():
        return sum(microseconds[t] * (1 + r + 1000*c) for (r, c), t in visible.items())

    def rect(pos):
        r, c = pos
        x, y = x0 + c*cell, y0 + r*cell
        return x, y, x+cell-1, y+cell-1

    def draw_cell(d, pos, trace, color):
        x, y, x1, y1 = rect(pos)
        cx, cy = x + cell//2, y + cell//2
        d.rectangle((x, y, x1, y1), fill=colors["black"])
        if trace == "#":
            inset = OBSTRUCTION_INSET
            d.rectangle((x+inset, y+inset, x1-inset, y1-inset), fill=colors["dark_blue"])
        elif trace == ".":
            half = damaged_size // 2
            d.rectangle((cx-half, cy-half, cx-half+damaged_size-1, cy-half+damaged_size-1), fill=color)
        else:
            left, top = cx - width//2, cy - width//2
            right, bottom = left + width - 1, top + width - 1
            d.rectangle((left, top, right, bottom), fill=color)
            for dr, dc in SHAPES[trace]:
                d.rectangle((x if dc < 0 else left, y if dr < 0 else top,
                             x1 if dc > 0 else right, y1 if dr > 0 else bottom), fill=color)

    def highlight(d, pos, color):
        if HIGHLIGHT_STYLE == "outline":
            d.rectangle(rect(pos), outline=color, width=highlight_width)

    base = Image.new("RGB", (W, H), colors["black"])
    draw = ImageDraw.Draw(base)
    for r, row in enumerate(rows):
        for c, trace in enumerate(row):
            pos = (r, c)
            if trace != "#":
                root = uf.find(pos)
                color = root_colors[root] if pos in visible else root_dim_colors[root]
            else:
                color = colors["dark_blue"]
            draw_cell(draw, pos, trace, color)

    frames, durations = [], []
    soundtrack = SoundTrack()
    current_time_ms = 0
    phase = 1
    repaired = 0
    phase_repaired = 0  # Repairs within current phase
    phase_total = 0     # Total repairs expected in current phase (calculated at phase start)
    recent = []
    dirty = set()

    def merge_components(winner, loser):
        absorbed = members.pop(loser)
        members[winner].update(absorbed)
        root_colors.pop(loser)
        root_dim_colors.pop(loser)
        dirty.update(absorbed)

    def repair(pos, trace):
        visible[pos] = trace
        for merged in connect(pos, trace):
            if merged is not None:
                merge_components(*merged)
        dirty.add(pos)

    def flush_repairs():
        for pos in dirty:
            trace = visible.get(pos) or grid.get(pos)
            if trace and trace != "#":
                root = uf.find(pos)
                color = root_colors[root] if pos in visible else root_dim_colors[root]
                draw_cell(draw, pos, trace, color)
        dirty.clear()

    def add_frame(label, duration, highlights=(), hide_label=False, sound=None):
        nonlocal current_time_ms
        flush_repairs()
        img = base.copy()
        d = ImageDraw.Draw(img)

        tw = font.getlength(TITLE_LABEL)
        d.text(((W - tw) // 2, TEXT_TOP), TITLE_LABEL, font=font, fill=colors["white"])

        if not hide_label:
            lw = font.getlength(label)
            d.text(((W - lw) // 2, TEXT_TOP + line_height), label, font=font, fill=colors["light_gray"])

        damaged_left = total - repaired
        st = f"Components: {uf.count:>4}  Damaged: {damaged_left:>5}"
        sw = font.getlength(st)
        d.text(((W - sw) // 2, TEXT_TOP + 2 * line_height), st, font=font, fill=colors["light_gray"])

        tt = f"Print Time: {calc_print_time():>10}"
        tw2 = font.getlength(tt)
        d.text(((W - tw2) // 2, TEXT_TOP + 3 * line_height), tt, font=font, fill=colors["light_gray"])

        for pos in highlights:
            highlight(d, pos, colors["light_gray"])

        frames.append(img)
        durations.append(duration)
        if sound:
            soundtrack.add(current_time_ms, sound)
        current_time_ms += duration

    def flush_batch(label):
        if not recent:
            return
        # Calculate progress (0.0 to 1.0) within current phase
        progress = phase_repaired / phase_total if phase_total > 0 else 0.0
        # Frame duration decreases with progress
        frame_duration = int(MAX_FRAME_MS - (MAX_FRAME_MS - MIN_FRAME_MS) * progress)
        add_frame(label, frame_duration, highlights=recent, sound=sound_repair(progress=progress))
        recent.clear()

    current_row = -1

    def on_event(event, pos, trace):
        nonlocal phase, repaired, phase_repaired, phase_total, current_row
        label = PART1_LABEL if phase == 1 else PART2_LABEL
        if event == "start":
            # Set phase 1 total (remaining damaged at start)
            phase_total = total - repaired
            add_frame(label, START_MS)
        elif event == "phase2":
            flush_batch(label)
            add_frame(PART1_LABEL, PART1_COMPLETE_MS)
            for _ in range(FLASH_COUNT):
                add_frame(PART2_LABEL, FLASH_OFF_MS, hide_label=True, sound=sound_flash())
                add_frame(PART2_LABEL, FLASH_ON_MS)
            phase = 2
            current_row = -1
            # Reset phase progress for part 2
            phase_repaired = 0
            phase_total = total - repaired  # Remaining damaged cells
            add_frame(PART2_LABEL, PART2_START_MS, sound=sound_phase())
        elif event == "repair":
            repaired += 1
            phase_repaired += 1
            repair(pos, trace)
            recent.append(pos)
            if BATCH_BY_ROW:
                row = pos[0]
                if current_row != -1 and row != current_row:
                    flush_batch(label)
                current_row = row
            elif len(recent) >= every:
                flush_batch(label)
        elif event in ("done", "incomplete"):
            flush_batch(label)
            if WHITE_ON_DONE:
                for pos, trace in visible.items():
                    draw_cell(draw, pos, trace, colors["white"])
            add_frame(label, END_MS, sound=sound_success())

    answer = solve(data, on_event)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Use fixed 30fps and duplicate frames for duration
    FPS = 30
    ms_per_frame = 1000 / FPS

    print(f"  Frames: {len(frames)}, Duration: {current_time_ms}ms")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Rebuild soundtrack with corrected timing based on frame duplication
        corrected_soundtrack = SoundTrack()
        video_time_ms = 0
        original_time_ms = 0

        # Build a map of original time -> sound
        sound_map = {}
        for time_ms, sound_bytes in soundtrack.events:
            sound_map[time_ms] = sound_bytes

        # Write frames at fixed fps and track actual video time
        frame_idx = 0
        for i, (img, duration) in enumerate(zip(frames, durations)):
            if original_time_ms in sound_map:
                corrected_soundtrack.add(video_time_ms, sound_map[original_time_ms])

            num_copies = max(1, round(duration / ms_per_frame))
            for _ in range(num_copies):
                img.save(Path(tmpdir) / f"frame_{frame_idx:05d}.png")
                frame_idx += 1

            video_time_ms += num_copies * ms_per_frame
            original_time_ms += duration

        audio_path = Path(tmpdir) / "audio.wav"
        corrected_soundtrack.save_wav(audio_path, video_time_ms)
        print(f"  Audio saved: {audio_path.stat().st_size} bytes")

        result = subprocess.run([
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", str(Path(tmpdir) / "frame_%05d.png"),
            "-i", str(audio_path),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", str(out_path)
        ], capture_output=True, text=True)
        if result.returncode != 0:
            print(f"ffmpeg stderr: {result.stderr}")
            raise RuntimeError(f"ffmpeg failed with code {result.returncode}")

    return answer


if __name__ == "__main__":
    if not INPUT_PATH.exists():
        print(f"Input not found: {INPUT_PATH}")
    else:
        print(f"Generating {OUTPUT_PATH.name}...")
        data = INPUT_PATH.read_text().strip()
        result = visualize_mp4(data, OUTPUT_PATH)
        print(f"  Result: {result}")
