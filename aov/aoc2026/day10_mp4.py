from pathlib import Path
from heapq import heappush, heappop
from collections import deque
from PIL import Image, ImageDraw, ImageFont, ImageColor
import numpy as np
import random
import subprocess
import tempfile
import wave

# =====================================================================
# VISUALIZATION SETTINGS — edit this section to customize the MP4.
# All timing values are milliseconds. All sizes are pixels.
# =====================================================================

# Input / output.
INPUT_PATH = Path(__file__).parent / "inputs" / "day10.txt"
OUTPUT_PATH = Path("docs") / "visualizations" / "2026" / "day10.mp4"

# Animation speed and batching.
TIME_SCALE = 1.0            # Multiplier for all timing values.
FRAME_MS = 120              # Duration of each movement frame.
START_MS = 800              # Opening pause.
REGION_PAUSE_MS = 600       # Pause before starting a new region.
REGION_COMPLETE_MS = 1000   # Pause after completing a region.
END_MS = 2200               # Hold the final state before looping.
FPS = 30                    # Frames per second for MP4.
FLASH_COUNT = 3             # Number of flashes when region completes.
FLASH_MS = 80               # Duration of each flash frame.

# Grid appearance.
CELL = 36                   # Cell size in pixels.
SCALE = 2                   # Final image scale multiplier (1 = no scaling).
WALL_INSET = 3              # Gap around wall tiles.

# Header and canvas layout.
FONT_PATH = Path(__file__).parent.parent / "fonts" / "PressStart2P-Regular.ttf"
FONT_SIZE = 16              # Use multiples of 8 for pixel-perfect rendering.
LINE_SPACING = 6
PADDING = 12
TEXT_TOP = 9
HEADER_EXTRA = 20
MOVES_MAX_WIDTH = 40        # Max characters of moves per line.

# Status messages.
TITLE_LABEL = "DAY 10: ICY EXPANSE"
SOLVING_LABEL = "PART 2: BROADCAST"
REGION_LABEL = "REGION {n}"
DONE_LABEL = "ALL ROBOTS SAFE"

# Direction symbols for move string.
DIR_SYMBOLS = {
    (1, 0): "D",    # down (positive row)
    (-1, 0): "U",   # up (negative row)
    (0, 1): "R",    # right (positive col)
    (0, -1): "L",   # left (negative col)
}

# Colors for each direction in the moves list
DIR_COLORS = {
    "R": "red",
    "U": "yellow",
    "D": "green",
    "L": "blue",
}

# Sound settings
SAMPLE_RATE = 44100
SOUND_DURATION = 0.05       # Duration of each move sound in seconds.
SOUND_VOLUME = 0.15         # Volume (0.0 to 1.0).

# Base frequencies for each direction (higher pitched, softer)
DIR_FREQUENCIES = {
    "U": 1319,   # E6 - up
    "D": 988,    # B5 - down
    "L": 1175,   # D6 - left
    "R": 1568,   # G6 - right
}

# Exact PICO-8 palette.
PICO8 = {
    "black":       "#000000",
    "dark_blue":   "#1D2B53",
    "dark_purple": "#7E2553",
    "dark_green":  "#008751",
    "brown":       "#AB5236",
    "dark_gray":   "#5F574F",
    "light_gray":  "#C2C3C7",
    "white":       "#FFF1E8",
    "red":         "#FF004D",
    "orange":      "#FFA300",
    "yellow":      "#FFEC27",
    "green":       "#00E436",
    "blue":        "#29ADFF",
    "lavender":    "#83769C",
    "pink":        "#FF77A8",
    "peach":       "#FFCCAA",
}

# Robot colors match day9 component colors - consistent per robot index.
ROBOT_COLORS = ("red", "orange", "yellow", "green", "blue", "pink")

# Trail fade levels (from newest to oldest) - progressively dimmer.
TRAIL_FADE_COLORS = {
    "red":    ["#CC003E", "#990030", "#660020", "#330010", "#1A0008"],
    "orange": ["#CC8200", "#996200", "#664100", "#332100", "#1A1000"],
    "yellow": ["#CCBC1F", "#998D17", "#665E10", "#332F08", "#1A1704"],
    "green":  ["#00B82B", "#008A20", "#005C16", "#002E0B", "#001705"],
    "blue":   ["#218ACC", "#196899", "#104566", "#082333", "#04111A"],
    "pink":   ["#CC5F86", "#994764", "#662F43", "#331821", "#1A0C11"],
}

BACKGROUND_COLOR = "black"
WALL_COLOR = "dark_blue"
PATH_COLOR = "dark_gray"
SHELTER_COLOR = "white"
HEADER_COLOR = "white"
STATS_COLOR = "light_gray"


# =====================================================================
# 8-BIT SOUND GENERATION
# =====================================================================

def generate_8bit_sound(frequency, duration, volume=0.15, variation=0.2):
    """Generate a soft, high-pitched blip sound with randomness."""
    # Add random variation to frequency for less repetitive feel
    freq_variation = frequency * variation * (random.random() - 0.5)
    freq = frequency + freq_variation

    # Slight random duration variation too
    duration = duration * (0.8 + random.random() * 0.4)

    num_samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, num_samples, False)

    # Use sine wave for softer sound (less harsh than square)
    wave = np.sin(2 * np.pi * freq * t)

    # Add a subtle harmonic for character
    wave += 0.3 * np.sin(2 * np.pi * freq * 2 * t)

    # Smooth envelope with quick attack and gentle decay
    attack = int(num_samples * 0.05)
    decay = int(num_samples * 0.7)
    envelope = np.ones(num_samples)
    envelope[:attack] = np.linspace(0, 1, attack)
    envelope[-decay:] = np.linspace(1, 0, decay) ** 1.5  # Exponential decay

    # Slight downward pitch bend for pleasing effect
    pitch_bend = np.linspace(1.0, 0.97, num_samples)
    t_bent = t * pitch_bend
    wave = np.sin(2 * np.pi * freq * t_bent) + 0.2 * np.sin(2 * np.pi * freq * 2 * t_bent)
    wave = wave * envelope * volume

    return (wave * 32767).astype(np.int16)


def generate_completion_sound(duration=0.35, volume=0.2):
    """Generate a soft, pleasant completion chime."""
    num_samples = int(SAMPLE_RATE * duration)

    # Higher pitched arpeggio: C6-E6-G6-C7
    freqs = [1047, 1319, 1568, 2093]
    note_len = num_samples // len(freqs)

    result = np.zeros(num_samples)
    for i, freq in enumerate(freqs):
        start = i * note_len
        end = start + note_len
        t = np.linspace(0, note_len / SAMPLE_RATE, note_len, False)
        # Soft sine wave with harmonic
        note = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)

        # Smooth envelope per note
        env = np.ones(note_len)
        attack = note_len // 15
        decay = int(note_len * 0.6)
        env[:attack] = np.linspace(0, 1, attack)
        env[-decay:] = np.linspace(1, 0, decay) ** 1.5

        result[start:end] = note * env

    return (result * volume * 32767).astype(np.int16)


def generate_flash_sound(duration=0.04, volume=0.12):
    """Generate a soft, short blip sound for flash effect."""
    num_samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, num_samples, False)

    # High frequency soft blip
    freq = 1800 + random.random() * 400
    result = np.sin(2 * np.pi * freq * t)

    # Quick smooth envelope
    envelope = np.ones(num_samples)
    attack = num_samples // 10
    decay = int(num_samples * 0.7)
    envelope[:attack] = np.linspace(0, 1, attack)
    envelope[-decay:] = np.linspace(1, 0, decay) ** 2

    return (result * envelope * volume * 32767).astype(np.int16)


# =====================================================================
# SOLVER / RENDERER
# =====================================================================


def solve(data):
    """Original solver returning (part1, part2)."""
    regions = data.split("\n\n")
    regions = [region.split("\n") for region in regions]

    def parse_region(region):
        robots = set()
        paths = set()
        shelters = set()
        for r in range(len(region)):
            for c in range(len(region[0])):
                e = region[r][c]
                if e == "@":
                    robots.add((r + 1j * c))
                    paths.add((r + 1j * c))
                elif e == ".":
                    paths.add((r + 1j * c))
                elif e == "S":
                    shelters.add((r + 1j * c))
                    paths.add((r + 1j * c))
        return robots, paths, shelters

    def get_dist_to_shelter(pos, paths, shelters):
        q = deque([(pos, 0)])
        seen = {pos}
        while q:
            curr, depth = q.popleft()
            if curr in shelters:
                return depth
            for d in 1, -1, 1j, -1j:
                adj = curr + d
                if adj in seen:
                    continue
                if adj in paths or adj in shelters:
                    q.append((adj, depth + 1))
                    seen.add(adj)
        return -1

    def get_adjs_broadcast(robots, paths):
        all_adjs = []
        for d in 1, -1, 1j, -1j:
            adjs = []
            for robot in robots:
                adj = robot + d
                if adj not in paths:
                    adjs.append(robot)
                else:
                    adjs.append(adj)
            all_adjs.append((tuple(adjs)))
        return tuple(all_adjs)

    def h(robots, dists):
        if not robots:
            return 0
        return max(dists.get(robot, 0) for robot in robots)

    def total_distance_broadcast(robots, paths, shelters):
        if not robots:
            return 0
        dists = {}
        for path in paths:
            dists[path] = get_dist_to_shelter(path, paths, shelters)
        start = tuple(robots)
        seen = {start}
        g_score = {start: 0}
        f_score = {start: h(robots, dists)}
        q = [(f_score[start], -g_score[start], 0, start)]
        i = 1
        while q:
            _, _, _, robots = heappop(q)
            seen.add(robots)
            if all(robot in shelters for robot in robots):
                return g_score[robots]
            for adj in get_adjs_broadcast(robots, paths):
                tentative_g_score = g_score[robots] + 1
                if tentative_g_score < g_score.get(adj, float('inf')):
                    g_score[adj] = tentative_g_score
                    f_score[adj] = tentative_g_score + h(robots, dists)
                    heappush(q, (f_score[adj], -g_score[adj], i, adj))
                    i += 1
        return 0

    part1 = part2 = 1
    for region in regions:
        robots, paths, shelters = parse_region(region)
        p1_sum = sum(get_dist_to_shelter(robot, paths, shelters) for robot in robots)
        p2_dist = total_distance_broadcast(robots, paths, shelters)
        part1 *= p1_sum if p1_sum else 1
        part2 *= p2_dist if p2_dist else 1
    return part1, part2


def solve_with_path(region_lines):
    """Solve a single region for part 2 and return the path of robot states and moves."""
    robots = set()
    paths = set()
    shelters = set()
    for r in range(len(region_lines)):
        for c in range(len(region_lines[0])):
            e = region_lines[r][c]
            if e == "@":
                robots.add((r + 1j * c))
                paths.add((r + 1j * c))
            elif e == ".":
                paths.add((r + 1j * c))
            elif e == "S":
                shelters.add((r + 1j * c))
                paths.add((r + 1j * c))

    if not robots:
        return [], shelters, paths, []

    def get_dist_to_shelter(pos):
        q = deque([(pos, 0)])
        seen = {pos}
        while q:
            curr, depth = q.popleft()
            if curr in shelters:
                return depth
            for d in 1, -1, 1j, -1j:
                adj = curr + d
                if adj in seen:
                    continue
                if adj in paths or adj in shelters:
                    q.append((adj, depth + 1))
                    seen.add(adj)
        return float('inf')

    def get_adjs_broadcast_with_dir(robot_state):
        """Returns list of (new_state, direction) tuples."""
        all_adjs = []
        for d in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            dr, dc = d
            d_complex = dr + 1j * dc
            adjs = []
            for robot in robot_state:
                adj = robot + d_complex
                if adj not in paths:
                    adjs.append(robot)
                else:
                    adjs.append(adj)
            all_adjs.append((tuple(adjs), d))
        return all_adjs

    def h(robot_state):
        if not robot_state:
            return 0
        return max(dists.get(robot, 0) for robot in robot_state)

    dists = {path: get_dist_to_shelter(path) for path in paths}
    # Sort robots by (row, col) for consistent ordering across frames
    start = tuple(sorted(robots, key=lambda z: (z.real, z.imag)))
    came_from = {start: (None, None)}
    g_score = {start: 0}
    f_score = {start: h(start)}
    q = [(f_score[start], -g_score[start], 0, start)]
    i = 1
    goal = None

    while q:
        _, _, _, state = heappop(q)
        if all(robot in shelters for robot in state):
            goal = state
            break
        for adj, direction in get_adjs_broadcast_with_dir(state):
            tentative_g = g_score[state] + 1
            if tentative_g < g_score.get(adj, float('inf')):
                came_from[adj] = (state, direction)
                g_score[adj] = tentative_g
                f_score[adj] = tentative_g + h(adj)
                heappush(q, (f_score[adj], -g_score[adj], i, adj))
                i += 1

    # Reconstruct path and moves
    path = []
    moves = []
    current = goal
    while current is not None:
        path.append(current)
        prev, direction = came_from.get(current, (None, None))
        if direction is not None:
            moves.append(direction)
        current = prev
    path.reverse()
    moves.reverse()
    return path, shelters, paths, moves


def visualize(data, out_path, cell=CELL, frame_ms=FRAME_MS,
              time_scale=TIME_SCALE, scale=SCALE):
    """Generate an MP4 showing part 2 broadcast pathfinding with 8-bit sounds."""
    frame_ms = int(frame_ms * time_scale)
    start_ms = int(START_MS * time_scale)
    region_pause_ms = int(REGION_PAUSE_MS * time_scale)
    region_complete_ms = int(REGION_COMPLETE_MS * time_scale)
    end_ms = int(END_MS * time_scale)

    regions_text = data.split("\n\n")
    regions = [region.split("\n") for region in regions_text]

    # Load font
    try:
        font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    except OSError:
        font = ImageFont.load_default(size=FONT_SIZE)

    # Calculate canvas size to fit largest region
    max_rows = max(len(r) for r in regions)
    max_cols = max(len(r[0]) for r in regions if r)

    # Font dimensions
    line_height = FONT_SIZE + LINE_SPACING
    header_height = 3 * line_height + HEADER_EXTRA  # Title + stats + moves

    # Calculate dimensions
    grid_width = max_cols * cell
    grid_height = max_rows * cell

    # Width for move string display
    moves_char_width = int(font.getlength("M" * MOVES_MAX_WIDTH))

    W = max(grid_width, moves_char_width) + 2 * PADDING
    H = grid_height + header_height + PADDING * 2

    # Build color lookup (RGB tuples)
    color_rgb = {name: ImageColor.getrgb(hex_val) for name, hex_val in PICO8.items()}

    # Add fade colors
    fade_color_rgb = {}
    for robot_color, fade_list in TRAIL_FADE_COLORS.items():
        for level, hex_color in enumerate(fade_list):
            fade_color_rgb[(robot_color, level)] = ImageColor.getrgb(hex_color)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Collect all frames and their sounds
    frames = []  # List of (PIL Image, duration_ms, sound_or_none)

    def make_base(region_lines, R, C, x0, y0):
        """Create base image for a region."""
        base = Image.new("RGB", (W, H), color_rgb[BACKGROUND_COLOR])
        draw = ImageDraw.Draw(base)

        for r, row in enumerate(region_lines):
            for c, ch in enumerate(row):
                x, y = x0 + c * cell, y0 + r * cell
                x1, y1 = x + cell - 1, y + cell - 1
                if ch == "#":
                    inset = WALL_INSET
                    draw.rectangle((x + inset, y + inset, x1 - inset, y1 - inset),
                                   fill=color_rgb[WALL_COLOR])
                elif ch == "S":
                    shelter_width = max(4, cell // 16)
                    draw.rectangle((x, y, x1, y1), outline=color_rgb[SHELTER_COLOR], width=shelter_width)
        return base

    def draw_trails(draw, robot_trails, x0, y0, robot_color_map):
        """Draw fading trails for each robot with progressive dimming."""
        num_fade_levels = len(TRAIL_FADE_COLORS["red"])

        for robot_idx, positions in robot_trails.items():
            color_name = robot_color_map.get(robot_idx, ROBOT_COLORS[robot_idx % len(ROBOT_COLORS)])
            num_positions = len(positions)

            for pos_idx, pos in enumerate(positions):
                age = num_positions - 1 - pos_idx
                fade_level = min(age, num_fade_levels - 1)

                r, c = int(pos.real), int(pos.imag)
                x, y = x0 + c * cell, y0 + r * cell
                inset = max(1, cell // 4)
                fade_rgb = fade_color_rgb.get((color_name, fade_level), color_rgb[PATH_COLOR])
                draw.rectangle((x + inset, y + inset,
                                x + cell - 1 - inset, y + cell - 1 - inset),
                               fill=fade_rgb)

    def draw_robots(draw, robot_state, x0, y0, robot_color_map):
        """Draw robots on the image."""
        for i, robot in enumerate(robot_state):
            r, c = int(robot.real), int(robot.imag)
            x, y = x0 + c * cell, y0 + r * cell
            color_name = robot_color_map.get(i, ROBOT_COLORS[i % len(ROBOT_COLORS)])
            inset = max(1, cell // 5)
            draw.rectangle((x + inset, y + inset,
                            x + cell - 1 - inset, y + cell - 1 - inset),
                           fill=color_rgb[color_name])

    def create_frame(img, label, stats, moves_str, duration_ms, final_moves_str=None, sound=None):
        draw = ImageDraw.Draw(img)

        # Draw header centered - title, stats, then moves
        title_width = int(font.getlength(TITLE_LABEL))
        stats_width = int(font.getlength(stats))
        draw.text(((W - title_width) // 2, TEXT_TOP), TITLE_LABEL, font=font, fill=color_rgb[HEADER_COLOR])
        draw.text(((W - stats_width) // 2, TEXT_TOP + line_height), stats, font=font, fill=color_rgb[STATS_COLOR])

        # Draw moves string in header (below stats) with colored directions
        moves_y = TEXT_TOP + 2 * line_height
        if moves_str:
            char_width = int(font.getlength("M"))
            max_chars = (W - 2 * PADDING) // char_width
            display_moves = moves_str[-max_chars:] if len(moves_str) > max_chars else moves_str

            if final_moves_str:
                final_display = final_moves_str[-max_chars:] if len(final_moves_str) > max_chars else final_moves_str
                final_width = int(font.getlength(final_display))
                moves_x = (W - final_width) // 2
            else:
                moves_width = int(font.getlength(display_moves))
                moves_x = (W - moves_width) // 2

            cursor_x = moves_x
            for char in display_moves:
                char_color = DIR_COLORS.get(char, "light_gray")
                draw.text((cursor_x, moves_y), char, font=font, fill=color_rgb[char_color])
                cursor_x += char_width

        # Scale up the image
        if scale > 1:
            img = img.resize((W * scale, H * scale), Image.NEAREST)

        frames.append((img, duration_ms, sound))

    # Process all regions
    total_regions = len(regions)

    for region_idx, region_lines in enumerate(regions):
        R, C = len(region_lines), len(region_lines[0]) if region_lines else 0
        grid_w = C * cell
        grid_h = R * cell
        x0 = (W - grid_w) // 2
        grid_area_height = max_rows * cell
        y0 = header_height + (grid_area_height - grid_h) // 2

        path, shelters, paths_set, moves = solve_with_path(region_lines)
        num_robots = len(path[0]) if path else 0

        base = make_base(region_lines, R, C, x0, y0)

        robot_trails = {i: [] for i in range(num_robots)}
        moves_str = ""

        final_moves_str = "".join(DIR_SYMBOLS.get(m, "?") for m in moves)

        shuffled_colors = list(ROBOT_COLORS)
        random.shuffle(shuffled_colors)
        robot_color_map = {i: shuffled_colors[i % len(shuffled_colors)] for i in range(num_robots)}

        # Initial frame
        img = base.copy()
        draw = ImageDraw.Draw(img)
        if path:
            draw_robots(draw, path[0], x0, y0, robot_color_map)
        region_label = f"REGION {region_idx + 1}"
        max_steps = len(path) - 1 if path else 0
        step_width = len(str(max_steps)) if max_steps > 0 else 1
        region_width = len(str(total_regions))
        robot_width = len(str(num_robots)) if num_robots > 0 else 1
        stats = f"Region: {region_idx + 1:>{region_width}}/{total_regions}  Steps: {0:>{step_width}}  Robots: {num_robots:>{robot_width}}"
        create_frame(img, region_label, stats, moves_str,
                    start_ms if region_idx == 0 else region_pause_ms, final_moves_str)

        # Animate each step
        for step_idx, state in enumerate(path[1:], 1):
            prev_state = path[step_idx - 1]
            for robot_idx, prev_pos in enumerate(prev_state):
                robot_trails[robot_idx].append(prev_pos)

            move_dir = None
            if step_idx - 1 < len(moves):
                move_dir = moves[step_idx - 1]
                moves_str += DIR_SYMBOLS.get(move_dir, "?")

            img = base.copy()
            draw = ImageDraw.Draw(img)
            draw_trails(draw, robot_trails, x0, y0, robot_color_map)
            draw_robots(draw, state, x0, y0, robot_color_map)
            stats = f"Region: {region_idx + 1:>{region_width}}/{total_regions}  Steps: {step_idx:>{step_width}}  Robots: {num_robots:>{robot_width}}"

            # Generate sound for this move
            sound = None
            if move_dir:
                dir_symbol = DIR_SYMBOLS.get(move_dir, "R")
                freq = DIR_FREQUENCIES.get(dir_symbol, 440)
                sound = generate_8bit_sound(freq, SOUND_DURATION, SOUND_VOLUME, variation=0.15)

            create_frame(img, region_label, stats, moves_str, frame_ms, final_moves_str, sound)

        # Region complete with flashing robots
        if path:
            final_step = len(path) - 1
            stats = f"Region: {region_idx + 1:>{region_width}}/{total_regions}  Steps: {final_step:>{step_width}}  Robots: {num_robots:>{robot_width}}"
            complete_label = f"REGION {region_idx + 1}"

            # Flash frames - alternate robots between white and normal color
            for flash_i in range(FLASH_COUNT * 2):
                is_bright = (flash_i % 2 == 0)
                img = base.copy()
                draw = ImageDraw.Draw(img)
                draw_trails(draw, robot_trails, x0, y0, robot_color_map)

                if is_bright:
                    # Draw robots in white
                    for i, robot in enumerate(path[-1]):
                        r, c = int(robot.real), int(robot.imag)
                        x, y = x0 + c * cell, y0 + r * cell
                        inset = max(1, cell // 5)
                        draw.rectangle((x + inset, y + inset,
                                        x + cell - 1 - inset, y + cell - 1 - inset),
                                       fill=color_rgb["white"])
                    flash_sound = generate_flash_sound() if flash_i == 0 else None
                    create_frame(img, complete_label, stats, moves_str, FLASH_MS, sound=flash_sound)
                else:
                    draw_robots(draw, path[-1], x0, y0, robot_color_map)
                    create_frame(img, complete_label, stats, moves_str, FLASH_MS)

            # Final completion frame with sound
            img = base.copy()
            draw = ImageDraw.Draw(img)
            draw_trails(draw, robot_trails, x0, y0, robot_color_map)
            draw_robots(draw, path[-1], x0, y0, robot_color_map)
            completion_sound = generate_completion_sound(0.4, SOUND_VOLUME)
            create_frame(img, complete_label, stats, moves_str, region_complete_ms, sound=completion_sound)

    # Final frame
    img = base.copy()
    draw = ImageDraw.Draw(img)
    if path:
        draw_trails(draw, robot_trails, x0, y0, robot_color_map)
        draw_robots(draw, path[-1], x0, y0, robot_color_map)
    final_steps = len(path) - 1 if path else 0
    stats = f"Region: {total_regions:>{region_width}}/{total_regions}  Steps: {final_steps:>{step_width}}  Robots: {num_robots:>{robot_width}}"
    final_sound = generate_completion_sound(0.5, SOUND_VOLUME * 1.2)
    create_frame(img, DONE_LABEL, stats, moves_str, end_ms, sound=final_sound)

    # Now create the video with audio
    print(f"  Generating {len(frames)} frames...")

    # Calculate total duration and create audio track
    total_samples = 0
    for _, duration_ms, _ in frames:
        total_samples += int(SAMPLE_RATE * duration_ms / 1000)

    audio_data = np.zeros(total_samples, dtype=np.int16)
    sample_pos = 0

    for _, duration_ms, sound in frames:
        frame_samples = int(SAMPLE_RATE * duration_ms / 1000)
        if sound is not None:
            # Place sound at the start of this frame
            end_pos = min(sample_pos + len(sound), total_samples)
            audio_data[sample_pos:end_pos] = sound[:end_pos - sample_pos]
        sample_pos += frame_samples

    # Write audio to WAV
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as audio_file:
        audio_path = audio_file.name
        with wave.open(audio_file, 'w') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(audio_data.tobytes())

    # Write frames to temporary directory and use ffmpeg
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Create a file listing frame durations for ffmpeg concat
        frame_list_path = tmpdir / "frames.txt"

        frame_entries = []
        for i, (img, duration_ms, _) in enumerate(frames):
            frame_path = tmpdir / f"frame_{i:05d}.png"
            img.save(frame_path)
            # Duration in seconds
            duration_sec = duration_ms / 1000.0
            frame_entries.append(f"file '{frame_path}'\nduration {duration_sec}")

        # Add last frame again (ffmpeg concat demuxer quirk)
        frame_entries.append(f"file '{tmpdir / f'frame_{len(frames)-1:05d}.png'}'")

        with open(frame_list_path, 'w') as f:
            f.write('\n'.join(frame_entries))

        # Use ffmpeg to create video with audio
        cmd = [
            'ffmpeg', '-y',
            '-f', 'concat', '-safe', '0', '-i', str(frame_list_path),
            '-i', audio_path,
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

    # Clean up audio file
    Path(audio_path).unlink()

    return solve(data)


if __name__ == "__main__":
    if not INPUT_PATH.exists():
        print(f"Input not found: {INPUT_PATH}")
    else:
        print(f"Generating {OUTPUT_PATH.name}...")
        data = INPUT_PATH.read_text().strip()
        result = visualize(data, OUTPUT_PATH)
        print(f"  Result: {result}")
