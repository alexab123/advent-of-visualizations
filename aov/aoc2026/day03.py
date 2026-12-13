from PIL import Image, ImageDraw, ImageFont, ImageColor, GifImagePlugin
from pathlib import Path

# =====================================================================
# VISUALIZATION SETTINGS
# =====================================================================

INPUT_PATH = Path(__file__).parent / "inputs" / "day03.txt"
OUTPUT_PATH = Path("docs") / "visualizations" / "2026" / "day03.gif"

# Animation timing (milliseconds)
TIME_SCALE = 1.0
FRAME_MS = 25
START_MS = 700
END_MS = 2200
FADE_FRAMES = 24
LOOP = 0

# Batching - how many new squares to add per frame
SQUARES_PER_FRAME = 1

# Grid appearance
CELL = 4
SCALE = 1
DOT_SIZE = 2
LINE_WIDTH = 2

# Header layout
FONT_PATH = Path(__file__).parent.parent / "fonts" / "PressStart2P-Regular.ttf"
FONT_SIZE = 16
LINE_SPACING = 6
PADDING = 12
TEXT_TOP = 9
HEADER_EXTRA = 20

# Status messages
TITLE_LABEL = "DAY 3: FOGGY FOREST"

# PICO-8 palette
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

BACKGROUND_COLOR = "black"
TREE_COLOR_UNUSED = "lavender"
TREE_COLOR_USED = "white"
ALIGNED_COLOR = "green"
TILTED_COLOR = "red"
HEADER_COLOR = "white"
STATS_COLOR = "light_gray"

# =====================================================================
# SOLVER
# =====================================================================


def get_squares(data):
    lines = data.split("\n")
    trees = []
    squares = []

    for r in range(len(lines)):
        for c in range(len(lines[0])):
            if lines[r][c] == "#":
                trees.append(r + c * 1j)

    for i in range(len(trees)):
        for j in range(i + 1, len(trees)):
            a, b = trees[i], trees[j]
            if b.real <= a.real or b.imag < a.imag:
                continue
            center = (a + b) / 2
            diag = (a - b) / 2
            rotated = diag * 1j
            c = center - rotated
            d = center + rotated
            if c in trees and d in trees:
                aligned = diag.real == diag.imag
                squares.append((a, c, b, d, a, aligned, center))

    squares.sort(key=lambda s: (s[6].real, s[6].imag))
    return lines, trees, [(a, c, b, d, e, aligned) for a, c, b, d, e, aligned, _ in squares]


# =====================================================================
# RENDERER
# =====================================================================


def position(p, cell, x0, y0):
    return (
        x0 + int(p.imag * cell + cell / 2),
        y0 + int(p.real * cell + cell / 2)
    )


def visualize(data, out_path, cell=CELL, frame_ms=FRAME_MS, time_scale=TIME_SCALE,
              scale=SCALE, squares_per_frame=SQUARES_PER_FRAME, fade_frames=FADE_FRAMES):
    frame_ms = int(frame_ms * time_scale)
    start_ms = int(START_MS * time_scale)
    end_ms = int(END_MS * time_scale)

    lines, trees, squares = get_squares(data)
    trees_set = set(trees)
    R, C = len(lines), len(lines[0])

    # Load font
    try:
        font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    except OSError:
        font = ImageFont.load_default(size=FONT_SIZE)

    line_height = FONT_SIZE + LINE_SPACING
    header_height = 2 * line_height + HEADER_EXTRA

    grid_width = C * cell
    grid_height = R * cell

    W = max(grid_width + 2 * PADDING, 300)
    H = grid_height + header_height + PADDING

    x0 = (W - grid_width) // 2
    y0 = header_height

    # Build palette
    base_colors = list(PICO8.keys())
    color_to_idx = {name: i for i, name in enumerate(base_colors)}
    palette_rgb = [v for color in PICO8.values() for v in ImageColor.getrgb(color)]

    # Add alpha-blended colors for fading squares
    fade_indices = {}
    next_idx = len(base_colors)

    for color_name in [ALIGNED_COLOR, TILTED_COLOR]:
        base_rgb = ImageColor.getrgb(PICO8[color_name])
        bg_rgb = ImageColor.getrgb(PICO8[BACKGROUND_COLOR])
        for alpha_level in range(fade_frames):
            alpha = (fade_frames - alpha_level) / fade_frames
            blended = tuple(int(base_rgb[i] * alpha + bg_rgb[i] * (1 - alpha)) for i in range(3))
            fade_indices[(color_name, alpha_level)] = next_idx
            palette_rgb.extend(blended)
            next_idx += 1

    # Add fading colors for trees (white -> lavender)
    tree_fade_indices = {}
    used_rgb = ImageColor.getrgb(PICO8[TREE_COLOR_USED])
    unused_rgb = ImageColor.getrgb(PICO8[TREE_COLOR_UNUSED])
    for alpha_level in range(fade_frames):
        alpha = (fade_frames - alpha_level) / fade_frames
        blended = tuple(int(used_rgb[i] * alpha + unused_rgb[i] * (1 - alpha)) for i in range(3))
        tree_fade_indices[alpha_level] = next_idx
        palette_rgb.extend(blended)
        next_idx += 1

    palette_rgb += [0] * (768 - len(palette_rgb))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Create base image (no trees - we'll draw them on top each frame)
    base = Image.new("P", (W, H), color_to_idx[BACKGROUND_COLOR])
    base.putpalette(palette_rgb)

    frame_count = 0
    total_squares = len(squares)
    aligned_count = sum(1 for s in squares if s[5])
    tilted_count = total_squares - aligned_count

    def draw_trees(d, tree_last_used, current_frame):
        """Draw all trees - recently used ones glow white, fade to lavender."""
        for tree in trees:
            x, y = position(tree, cell, x0, y0)
            half = DOT_SIZE // 2
            if tree in tree_last_used:
                age = current_frame - tree_last_used[tree]
                if age < fade_frames:
                    color_idx = tree_fade_indices[age]
                else:
                    color_idx = color_to_idx[TREE_COLOR_UNUSED]
            else:
                color_idx = color_to_idx[TREE_COLOR_UNUSED]
            d.rectangle((x - half, y - half, x - half + DOT_SIZE - 1, y - half + DOT_SIZE - 1),
                        fill=color_idx)

    def frame(img, label, stats, duration):
        nonlocal frame_count
        d = ImageDraw.Draw(img)

        label_width = int(font.getlength(label))
        stats_width = int(font.getlength(stats))
        d.text(((W - label_width) // 2, TEXT_TOP), label, font=font, fill=color_to_idx[HEADER_COLOR])
        d.text(((W - stats_width) // 2, TEXT_TOP + line_height), stats, font=font, fill=color_to_idx[STATS_COLOR])

        if scale > 1:
            scaled = img.resize((W * scale, H * scale), Image.NEAREST)
        else:
            scaled = img

        if frame_count == 0:
            for block in GifImagePlugin.getheader(scaled, info={"loop": LOOP, "optimize": False})[0]:
                output.write(block)
        for block in GifImagePlugin.getdata(scaled, duration=duration, disposal=1, optimize=False):
            output.write(block)
        frame_count += 1

    # Calculate padding widths for consistent number alignment
    aligned_width = len(str(aligned_count))
    tilted_width = len(str(tilted_count))

    def make_stats(curr_aligned, curr_tilted):
        return f"Aligned: {curr_aligned:>{aligned_width}}  Tilted: {curr_tilted:>{tilted_width}}"

    # Calculate total frames needed with batching
    num_square_frames = (len(squares) + squares_per_frame - 1) // squares_per_frame
    total_frames = num_square_frames + fade_frames

    # Track when each tree was last used (frame index)
    tree_last_used = {}

    with out_path.open("wb") as output:
        # Initial frame
        img = base.copy()
        draw_trees(ImageDraw.Draw(img), tree_last_used, -1)
        frame(img, TITLE_LABEL, make_stats(0, 0), start_ms)

        current_aligned = 0
        current_tilted = 0

        # Animate squares
        for frame_idx in range(total_frames):
            img = base.copy()
            d = ImageDraw.Draw(img)

            # Calculate which squares are visible this frame
            current_max_square = min((frame_idx + 1) * squares_per_frame, len(squares))
            fade_start_square = max(0, current_max_square - fade_frames * squares_per_frame)

            # Update tree last-used times for newly shown squares
            prev_max_square = max(0, frame_idx * squares_per_frame)
            for j in range(prev_max_square, current_max_square):
                *square, aligned = squares[j]
                for p in square[:-1]:  # Last point is duplicate of first
                    tree_last_used[p] = frame_idx

            for j in range(fade_start_square, current_max_square):
                *square, aligned = squares[j]
                # Age based on how many frames ago this square was added
                square_frame = j // squares_per_frame
                age = frame_idx - square_frame
                if age >= fade_frames:
                    continue

                color_name = ALIGNED_COLOR if aligned else TILTED_COLOR
                color_idx = fade_indices[(color_name, age)]

                # Draw lines
                points = [position(p, cell, x0, y0) for p in square]
                for k in range(len(points) - 1):
                    x1, y1 = points[k]
                    x2, y2 = points[k + 1]
                    if x1 == x2:
                        half = LINE_WIDTH // 2
                        d.rectangle((x1 - half, min(y1, y2), x1 - half + LINE_WIDTH - 1, max(y1, y2)),
                                    fill=color_idx)
                    elif y1 == y2:
                        half = LINE_WIDTH // 2
                        d.rectangle((min(x1, x2), y1 - half, max(x1, x2), y1 - half + LINE_WIDTH - 1),
                                    fill=color_idx)
                    else:
                        d.line((x1, y1, x2, y2), fill=color_idx, width=LINE_WIDTH)

            # Draw all trees on top of lines
            draw_trees(d, tree_last_used, frame_idx)

            # Update counts based on how many squares have been shown
            squares_shown = min((frame_idx + 1) * squares_per_frame, len(squares))
            current_aligned = sum(1 for s in squares[:squares_shown] if s[5])
            current_tilted = squares_shown - current_aligned

            frame(img, TITLE_LABEL, make_stats(current_aligned, current_tilted), frame_ms)

        # Final frame - all trees faded back to lavender
        img = base.copy()
        draw_trees(ImageDraw.Draw(img), tree_last_used, total_frames + fade_frames)
        frame(img, TITLE_LABEL, make_stats(aligned_count, tilted_count), end_ms)

        output.write(b";")

    return aligned_count, tilted_count


if __name__ == "__main__":
    if not INPUT_PATH.exists():
        print(f"Input not found: {INPUT_PATH}")
    else:
        print(f"Generating {OUTPUT_PATH.name}...")
        data = INPUT_PATH.read_text().strip()
        result = visualize(data, OUTPUT_PATH)
        print(f"  Result: {result}")
