from pathlib import Path
from heapq import heappush, heappop
from collections import deque
from PIL import Image, ImageDraw, ImageFont, ImageColor, GifImagePlugin
import random
import subprocess
import tempfile

# =====================================================================
# VISUALIZATION SETTINGS
# =====================================================================

# Output format: "gif" or "mp4"
OUTPUT_FORMAT = "mp4"

INPUT_PATH = Path(__file__).parent / "inputs" / "day10.txt"
OUTPUT_PATH_GIF = Path("docs") / "visualizations" / "2026" / "day10.gif"
OUTPUT_PATH_MP4 = Path("docs") / "visualizations" / "2026" / "day10.mp4"

TIME_SCALE = 1.0
FRAME_MS = 120
START_MS = 800
REGION_PAUSE_MS = 600
REGION_COMPLETE_MS = 1000
END_MS = 2200
LOOP = 0
FLASH_COUNT = 3
FLASH_MS = 80
TARGET_REGION_MS = 4000  # Target duration for each region's steps

# Speed acceleration settings
MIN_FRAME_MS = 15  # Minimum frame duration at max speed
MAX_FRAME_MS = FRAME_MS  # Starting frame duration

CELL = 36  # Base cell size (may be adjusted per region)
SCALE = 2
WALL_INSET_RATIO = 0.08  # Wall inset as ratio of cell size
MIN_CELL = 6   # Minimum cell size (allow smaller for large regions)
MAX_CELL = 48  # Maximum cell size for small regions

FONT_PATH = Path(__file__).parent.parent / "fonts" / "PressStart2P-Regular.ttf"
FONT_SIZE = 16
LINE_SPACING = 6
PADDING = 12
TEXT_TOP = 9
HEADER_EXTRA = 20
MOVES_MAX_WIDTH = 40

TITLE_LABEL = "DAY 10: ICY EXPANSE"
DONE_LABEL = "ALL ROBOTS SAFE"

DIR_SYMBOLS = {
    (1, 0): "D", (-1, 0): "U", (0, 1): "R", (0, -1): "L",
}

DIR_COLORS = {"R": "red", "U": "yellow", "D": "green", "L": "blue"}

PICO8 = {
    "black": "#000000", "dark_blue": "#1D2B53", "dark_purple": "#7E2553",
    "dark_green": "#008751", "brown": "#AB5236", "dark_gray": "#5F574F",
    "light_gray": "#C2C3C7", "white": "#FFF1E8", "red": "#FF004D",
    "orange": "#FFA300", "yellow": "#FFEC27", "green": "#00E436",
    "blue": "#29ADFF", "lavender": "#83769C", "pink": "#FF77A8", "peach": "#FFCCAA",
}

ROBOT_COLORS = ("red", "orange", "yellow", "green", "blue", "pink")

# Trail fade colors - blend toward black but keep color visible (simulated alpha)
# Each level is ~20% less bright but maintains the hue
TRAIL_FADE_COLORS = {
    "red":    ["#CC003E", "#990030", "#660020", "#4D0018", "#330010"],
    "orange": ["#CC8200", "#996200", "#664100", "#4D3100", "#332100"],
    "yellow": ["#CCBC1F", "#998D17", "#665E10", "#4D460C", "#332F08"],
    "green":  ["#00B82B", "#008A20", "#005C16", "#004510", "#002E0B"],
    "blue":   ["#218ACC", "#196899", "#104566", "#0C344D", "#082333"],
    "pink":   ["#CC5F86", "#994764", "#662F43", "#4D2332", "#331821"],
}

BACKGROUND_COLOR = "black"
WALL_COLOR = "dark_blue"
PATH_COLOR = "dark_gray"
SHELTER_COLOR = "white"
HEADER_COLOR = "white"
STATS_COLOR = "light_gray"


# =====================================================================
# SOLVER
# =====================================================================

def solve(data):
    """Original solver returning (part1, part2)."""
    regions = data.split("\n\n")
    regions = [region.split("\n") for region in regions]

    def parse_region(region):
        robots, paths, shelters = set(), set(), set()
        for r in range(len(region)):
            for c in range(len(region[0])):
                e = region[r][c]
                if e == "@":
                    robots.add(r + 1j * c)
                    paths.add(r + 1j * c)
                elif e == ".":
                    paths.add(r + 1j * c)
                elif e == "S":
                    shelters.add(r + 1j * c)
                    paths.add(r + 1j * c)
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
                if adj not in seen and (adj in paths or adj in shelters):
                    q.append((adj, depth + 1))
                    seen.add(adj)
        return -1

    def get_adjs_broadcast(robots, paths):
        all_adjs = []
        for d in 1, -1, 1j, -1j:
            adjs = [robot + d if robot + d in paths else robot for robot in robots]
            all_adjs.append(tuple(adjs))
        return tuple(all_adjs)

    def h(robots, dists):
        return max(dists.get(robot, 0) for robot in robots) if robots else 0

    def total_distance_broadcast(robots, paths, shelters):
        if not robots:
            return 0
        dists = {path: get_dist_to_shelter(path, paths, shelters) for path in paths}
        start = tuple(robots)
        g_score = {start: 0}
        f_score = {start: h(robots, dists)}
        q = [(f_score[start], -g_score[start], 0, start)]
        i = 1
        while q:
            _, _, _, robots = heappop(q)
            if all(robot in shelters for robot in robots):
                return g_score[robots]
            for adj in get_adjs_broadcast(robots, paths):
                tentative = g_score[robots] + 1
                if tentative < g_score.get(adj, float('inf')):
                    g_score[adj] = tentative
                    f_score[adj] = tentative + h(robots, dists)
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
    robots, paths, shelters = set(), set(), set()
    for r in range(len(region_lines)):
        for c in range(len(region_lines[0])):
            e = region_lines[r][c]
            if e == "@":
                robots.add(r + 1j * c)
                paths.add(r + 1j * c)
            elif e == ".":
                paths.add(r + 1j * c)
            elif e == "S":
                shelters.add(r + 1j * c)
                paths.add(r + 1j * c)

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
                if adj not in seen and (adj in paths or adj in shelters):
                    q.append((adj, depth + 1))
                    seen.add(adj)
        return float('inf')

    def get_adjs_with_dir(robot_state):
        all_adjs = []
        for d in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            dr, dc = d
            d_complex = dr + 1j * dc
            adjs = [robot + d_complex if robot + d_complex in paths else robot for robot in robot_state]
            all_adjs.append((tuple(adjs), d))
        return all_adjs

    dists = {path: get_dist_to_shelter(path) for path in paths}

    def h(robot_state):
        return max(dists.get(robot, 0) for robot in robot_state) if robot_state else 0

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
        for adj, direction in get_adjs_with_dir(state):
            tentative = g_score[state] + 1
            if tentative < g_score.get(adj, float('inf')):
                came_from[adj] = (state, direction)
                g_score[adj] = tentative
                f_score[adj] = tentative + h(adj)
                heappush(q, (f_score[adj], -g_score[adj], i, adj))
                i += 1

    path, moves = [], []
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


# =====================================================================
# VISUALIZATION (supports both GIF and MP4)
# =====================================================================

def visualize(data, out_path=None, base_cell=CELL, time_scale=TIME_SCALE, scale=SCALE, format="gif"):
    """Generate visualization as GIF or MP4.

    format: "gif" for streaming GIF, "mp4" for MP4 with sound
    """
    if out_path is None:
        out_path = OUTPUT_PATH_MP4 if format == "mp4" else OUTPUT_PATH_GIF

    start_ms = int(START_MS * time_scale)
    region_pause_ms = int(REGION_PAUSE_MS * time_scale)
    region_complete_ms = int(REGION_COMPLETE_MS * time_scale)
    end_ms = int(END_MS * time_scale)

    regions_text = data.split("\n\n")
    regions = [region.split("\n") for region in regions_text]

    try:
        font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    except OSError:
        font = ImageFont.load_default(size=FONT_SIZE)

    line_height = FONT_SIZE + LINE_SPACING
    header_height = 3 * line_height + HEADER_EXTRA
    moves_char_width = int(font.getlength("M" * MOVES_MAX_WIDTH))

    # Calculate canvas size
    max_grid_width = moves_char_width + 20
    max_grid_height = 300

    W = max_grid_width + 2 * PADDING
    H = max_grid_height + header_height + PADDING * 2
    if W % 2 == 1:
        W += 1
    if H % 2 == 1:
        H += 1

    grid_area_width = W - 2 * PADDING
    grid_area_height = H - header_height - PADDING * 2

    # Pre-compute colors
    colors = {name: i for i, name in enumerate(PICO8)}
    palette = [v for color in PICO8.values() for v in ImageColor.getrgb(color)]
    # Add fade colors to palette
    fade_color_indices = {}
    palette_idx = len(PICO8)
    for robot_color, fade_list in TRAIL_FADE_COLORS.items():
        for level, hex_color in enumerate(fade_list):
            rgb = ImageColor.getrgb(hex_color)
            palette.extend(rgb)
            fade_color_indices[(robot_color, level)] = palette_idx
            palette_idx += 1
    palette += [0] * (768 - len(palette))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    total_regions = len(regions)

    # Calculate total steps across all regions for global progress
    total_steps = 0
    region_data = []
    for region_lines in regions:
        path, shelters, paths_set, moves = solve_with_path(region_lines)
        num_steps = len(path) - 1 if path else 0
        total_steps += num_steps
        region_data.append((region_lines, path, shelters, paths_set, moves))

    # For MP4, we collect frames; for GIF, we stream
    if format == "mp4":
        from aov.utils.sounds import SoundTrack, sound_step, sound_success, sound_flash
        frames = []  # (img, duration_ms, sound_type, progress)
        soundtrack = SoundTrack()

    frame_count = 0
    global_step = 0  # Track progress across all regions

    # GIF streaming setup
    if format == "gif":
        output = out_path.open("wb")

    def emit_frame(img, duration, sound_type=None):
        nonlocal frame_count
        if format == "gif":
            if frame_count == 0:
                for block in GifImagePlugin.getheader(img, info={"loop": LOOP, "optimize": False})[0]:
                    output.write(block)
            for block in GifImagePlugin.getdata(img, duration=duration, disposal=1, optimize=False):
                output.write(block)
        else:
            # Calculate progress for sound
            progress = global_step / total_steps if total_steps > 0 else 0.0
            frames.append((img.copy(), duration, sound_type, progress))
        frame_count += 1

    for region_idx, (region_lines, path, shelters, paths_set, moves) in enumerate(region_data):
        R, C = len(region_lines), len(region_lines[0]) if region_lines else 0

        # Calculate optimal cell size for this region
        if R > 0 and C > 0:
            cell_w = grid_area_width // C
            cell_h = grid_area_height // R
            cell = min(cell_w, cell_h)
            cell = max(MIN_CELL, min(MAX_CELL, cell))
        else:
            cell = base_cell

        grid_w, grid_h = C * cell, R * cell
        x0 = (W - grid_w) // 2
        y0 = header_height + (grid_area_height - grid_h) // 2
        wall_inset = max(1, int(cell * WALL_INSET_RATIO))

        num_robots = len(path[0]) if path else 0
        num_steps = len(path) - 1 if path else 0

        # Create base image for this region
        base = Image.new("P", (W, H), colors[BACKGROUND_COLOR])
        base.putpalette(palette)
        draw = ImageDraw.Draw(base)

        for r, row in enumerate(region_lines):
            for c_idx, ch in enumerate(row):
                px, py = x0 + c_idx * cell, y0 + r * cell
                px1, py1 = px + cell - 1, py + cell - 1
                if ch == "#":
                    draw.rectangle((px + wall_inset, py + wall_inset, px1 - wall_inset, py1 - wall_inset),
                                   fill=colors[WALL_COLOR])
                elif ch == "S":
                    shelter_width = max(2, cell // 8)
                    draw.rectangle((px, py, px1, py1), outline=colors[SHELTER_COLOR], width=shelter_width)

        robot_trails = {i: [] for i in range(num_robots)}
        moves_str = ""
        final_moves_str = "".join(DIR_SYMBOLS.get(m, "?") for m in moves)

        shuffled_colors = list(ROBOT_COLORS)
        random.shuffle(shuffled_colors)
        robot_color_map = {i: shuffled_colors[i % len(shuffled_colors)] for i in range(num_robots)}

        max_steps = len(path) - 1 if path else 0
        step_width = len(str(max_steps)) if max_steps > 0 else 1
        region_width = len(str(total_regions))
        robot_width = len(str(num_robots)) if num_robots > 0 else 1

        def draw_trails(d):
            num_fade = len(TRAIL_FADE_COLORS["red"])
            for robot_idx, positions in robot_trails.items():
                color_name = robot_color_map.get(robot_idx, ROBOT_COLORS[robot_idx % len(ROBOT_COLORS)])
                for pos_idx, pos in enumerate(positions):
                    age = len(positions) - 1 - pos_idx
                    fade_level = min(age, num_fade - 1)
                    pr, pc = int(pos.real), int(pos.imag)
                    px, py = x0 + pc * cell, y0 + pr * cell
                    inset = max(1, cell // 4)
                    fade_idx = fade_color_indices.get((color_name, fade_level), colors[PATH_COLOR])
                    d.rectangle((px + inset, py + inset, px + cell - 1 - inset, py + cell - 1 - inset), fill=fade_idx)

        def draw_robots(d, robot_state, flash_white=False):
            for i, robot in enumerate(robot_state):
                pr, pc = int(robot.real), int(robot.imag)
                px, py = x0 + pc * cell, y0 + pr * cell
                color_name = "white" if flash_white else robot_color_map.get(i, ROBOT_COLORS[i % len(ROBOT_COLORS)])
                inset = max(1, cell // 5)
                d.rectangle((px + inset, py + inset, px + cell - 1 - inset, py + cell - 1 - inset), fill=colors[color_name])

        def create_frame(stats, duration, sound_type=None):
            img = base.copy()
            d = ImageDraw.Draw(img)
            draw_trails(d)
            if path:
                draw_robots(d, current_state)

            title_width = int(font.getlength(TITLE_LABEL))
            stats_width = int(font.getlength(stats))
            d.text(((W - title_width) // 2, TEXT_TOP), TITLE_LABEL, font=font, fill=colors[HEADER_COLOR])
            d.text(((W - stats_width) // 2, TEXT_TOP + line_height), stats, font=font, fill=colors[STATS_COLOR])

            moves_y = TEXT_TOP + 2 * line_height
            if moves_str:
                char_width = int(font.getlength("M"))
                max_chars = (W - 2 * PADDING) // char_width
                display_moves = moves_str[-max_chars:] if len(moves_str) > max_chars else moves_str
                final_display = final_moves_str[-max_chars:] if len(final_moves_str) > max_chars else final_moves_str
                moves_x = (W - int(font.getlength(final_display))) // 2
                cursor_x = moves_x
                for char in display_moves:
                    char_color = DIR_COLORS.get(char, "light_gray")
                    d.text((cursor_x, moves_y), char, font=font, fill=colors[char_color])
                    cursor_x += char_width

            if scale > 1:
                img = img.resize((W * scale, H * scale), Image.NEAREST)
                img = img.convert('P', palette=Image.ADAPTIVE, colors=256)

            emit_frame(img, duration, sound_type)

        def create_flash_frame(stats, duration, flash_white, sound_type=None):
            img = base.copy()
            d = ImageDraw.Draw(img)
            draw_trails(d)
            if path:
                draw_robots(d, path[-1], flash_white=flash_white)

            title_width = int(font.getlength(TITLE_LABEL))
            stats_width = int(font.getlength(stats))
            d.text(((W - title_width) // 2, TEXT_TOP), TITLE_LABEL, font=font, fill=colors[HEADER_COLOR])
            d.text(((W - stats_width) // 2, TEXT_TOP + line_height), stats, font=font, fill=colors[STATS_COLOR])

            moves_y = TEXT_TOP + 2 * line_height
            if moves_str:
                char_width = int(font.getlength("M"))
                max_chars = (W - 2 * PADDING) // char_width
                display_moves = moves_str[-max_chars:] if len(moves_str) > max_chars else moves_str
                final_display = final_moves_str[-max_chars:] if len(final_moves_str) > max_chars else final_moves_str
                moves_x = (W - int(font.getlength(final_display))) // 2
                cursor_x = moves_x
                for char in display_moves:
                    char_color = DIR_COLORS.get(char, "light_gray")
                    d.text((cursor_x, moves_y), char, font=font, fill=colors[char_color])
                    cursor_x += char_width

            if scale > 1:
                img = img.resize((W * scale, H * scale), Image.NEAREST)
                img = img.convert('P', palette=Image.ADAPTIVE, colors=256)

            emit_frame(img, duration, sound_type)

        # Initial frame
        current_state = path[0] if path else []
        stats = f"Region: {region_idx + 1:>{region_width}}/{total_regions}  Steps: {0:>{step_width}}  Robots: {num_robots:>{robot_width}}"
        create_frame(stats, start_ms if region_idx == 0 else region_pause_ms)

        # Animate each step with progressive speed increase
        for step_idx, state in enumerate(path[1:], 1):
            prev_state = path[step_idx - 1]
            for robot_idx, prev_pos in enumerate(prev_state):
                robot_trails[robot_idx].append(prev_pos)

            if step_idx - 1 < len(moves):
                moves_str += DIR_SYMBOLS.get(moves[step_idx - 1], "?")

            current_state = state
            global_step += 1

            # Calculate progress-based frame duration (exponential curve for faster acceleration)
            progress = global_step / total_steps if total_steps > 0 else 0.0
            # Use squared progress for faster acceleration
            accel_progress = progress ** 0.5  # Square root = faster early acceleration
            frame_duration = int(MAX_FRAME_MS - (MAX_FRAME_MS - MIN_FRAME_MS) * accel_progress)

            stats = f"Region: {region_idx + 1:>{region_width}}/{total_regions}  Steps: {step_idx:>{step_width}}  Robots: {num_robots:>{robot_width}}"
            create_frame(stats, frame_duration, sound_type="step")

        # Region complete - flash
        if path:
            final_step = len(path) - 1
            stats = f"Region: {region_idx + 1:>{region_width}}/{total_regions}  Steps: {final_step:>{step_width}}  Robots: {num_robots:>{robot_width}}"

            for flash_i in range(FLASH_COUNT * 2):
                is_bright = (flash_i % 2 == 0)
                create_flash_frame(stats, FLASH_MS, is_bright, sound_type="flash" if is_bright else None)

            current_state = path[-1]
            final_duration = end_ms if region_idx == total_regions - 1 else region_complete_ms
            create_frame(stats, final_duration, sound_type="success")

    if format == "gif":
        output.write(b";")  # GIF trailer
        output.close()
    else:
        # Build MP4 with ffmpeg
        print(f"  Generating {len(frames)} frames...")

        FPS = 30
        ms_per_frame = 1000 / FPS

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Write frames at fixed fps and build soundtrack with corrected timing
            frame_idx = 0
            video_time_ms = 0
            for img, duration_ms, sound_type, progress in frames:
                # Add sound at the actual video time
                if sound_type == "step":
                    soundtrack.add(video_time_ms, sound_step(progress=progress))
                elif sound_type == "flash":
                    soundtrack.add(video_time_ms, sound_flash())
                elif sound_type == "success":
                    soundtrack.add(video_time_ms, sound_success())

                num_copies = max(1, round(duration_ms / ms_per_frame))
                for _ in range(num_copies):
                    img.save(tmpdir / f"frame_{frame_idx:05d}.png")
                    frame_idx += 1
                video_time_ms += num_copies * ms_per_frame

            audio_path = tmpdir / "audio.wav"
            soundtrack.save_wav(audio_path, video_time_ms)

            cmd = [
                'ffmpeg', '-y',
                '-framerate', str(FPS),
                '-i', str(tmpdir / "frame_%05d.png"),
                '-i', str(audio_path),
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                '-c:a', 'aac', '-b:a', '128k',
                '-shortest',
                str(out_path)
            ]

            print(f"  Running ffmpeg...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"ffmpeg error: {result.stderr}")
                raise RuntimeError("ffmpeg failed")

    return solve(data)


if __name__ == "__main__":
    if not INPUT_PATH.exists():
        print(f"Input not found: {INPUT_PATH}")
    else:
        out_path = OUTPUT_PATH_MP4 if OUTPUT_FORMAT == "mp4" else OUTPUT_PATH_GIF

        print(f"Generating {out_path.name}...")
        data = INPUT_PATH.read_text().strip()
        result = visualize(data, out_path, format=OUTPUT_FORMAT)
        print(f"  Result: {result}")
