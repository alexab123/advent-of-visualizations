from pathlib import Path
from math import ceil
from PIL import Image, ImageDraw, ImageFont, ImageColor, GifImagePlugin

# =====================================================================
# VISUALIZATION SETTINGS — edit this section to customize the GIF.
# All timing values are milliseconds. All sizes are pixels.
# =====================================================================

# Input / output.
INPUT_PATH = Path(__file__).parent / "inputs" / "day09.txt"
OUTPUT_PATH = Path("docs") / "visualizations" / "2026" / "day09.gif"

# Animation speed and batching.
EVERY = 50                  # Minimum number of repairs shown per frame (if BATCH_BY_ROW=False).
BATCH_BY_ROW = False        # True = one frame per row; False = batch by EVERY count.
MAX_FRAMES = None           # Optional frame budget; None uses EVERY exactly.
TIME_SCALE = 1.0            # Multiplier for all timing values (e.g., 2.0 = 2x slower).
FRAME_MS = 60               # Duration of each repair frame.
START_MS = 700              # Opening pause.
PART1_COMPLETE_MS = 1200    # Pause after local deduction.
PART2_START_MS = 1000       # Pause before cycle detection.
FLASH_ON_MS = 150           # Flash on duration.
FLASH_OFF_MS = 150          # Flash off duration.
FLASH_COUNT = 3             # Number of flashes when changing parts.
END_MS = 2200               # Hold the final circuit before looping.
LOOP = 0                    # 0 = loop forever; positive = number of repeats.
ROW_MAJOR = True            # True = process cells row by row; False = arbitrary order.

# Grid appearance.
GRID_SCALE = 1              # Multiplier for grid sizes only (cell, trace, damaged).
CELL = 6                    # Base cell size (multiplied by grid_scale).
TRACE_WIDTH = 2             # Base trace width (multiplied by grid_scale); None = automatic.
OBSTRUCTION_INSET = 1       # Gap around an obstruction tile.
DAMAGED_SIZE = 2            # Base size in pixels (multiplied by grid_scale).

# Placement and highlight effects.
SHOW_HIGHLIGHTS = True
HIGHLIGHT_STYLE = "outline" # "box" = filled square; "outline" = border only; "none" = disabled.
HIGHLIGHT_WIDTH = None      # Outline thickness; None = automatic (cell // 5).

# Header and canvas layout.
FONT_PATH = Path(__file__).parent.parent / "fonts" / "PressStart2P-Regular.ttf"
FONT_SIZE = 16              # Use multiples of 8 (8, 16, 24, 32) for pixel-perfect rendering.
LINE_SPACING = 6            # Extra space between the two lines of text.
PADDING = 12                # Outer horizontal/bottom margin.
TEXT_TOP = 9                # Text's distance from the top edge.
HEADER_EXTRA = 20           # Extra header height beyond the two text lines.

# Final frame options.
WHITE_ON_DONE = True        # True = paint circuit white at the end; False = keep colors.

# Status messages.
TITLE_LABEL = "Day 9: Peaceful Parlor"
PART1_LABEL = "Part 1: Trace Deduction"
PART2_LABEL = "Part 2: Cycle Prevention"

# Exact PICO-8 palette. Color settings below refer to these names.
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
    # Dimmed versions for damaged cells (approx 40% brightness).
    "dim_red":     "#660020",
    "dim_orange":  "#664100",
    "dim_yellow":  "#665E10",
    "dim_green":   "#00361B",
    "dim_blue":    "#104566",
    "dim_pink":    "#662F43",
}

# Components cycle through colors. Largest component gets first color (green).
# When components merge, the smaller adopts the larger one's color.
COMPONENT_COLORS = ("green", "red", "orange", "yellow", "blue", "pink")
# Dimmed versions used for damaged (unrepaired) cells.
DIM_COLORS = {"red": "dim_red", "orange": "dim_orange", "yellow": "dim_yellow",
              "green": "dim_green", "blue": "dim_blue", "pink": "dim_pink"}
BACKGROUND_COLOR = "black"
OBSTRUCTION_COLOR = "dark_blue"
HIGHLIGHT_COLOR = "light_gray"  # Use "white" for brighter, "dark_gray" for dimmer.
HEADER_COLOR = "white"
STATS_COLOR = "light_gray"

# =====================================================================
# EMBEDDED 4x6 PIXEL FONT (covers ASCII 32-127)
# Each character is 4 pixels wide, 6 pixels tall, stored as hex per row.
# =====================================================================

FONT_4X6 = {
    ' ': [0x0, 0x0, 0x0, 0x0, 0x0, 0x0],
    '!': [0x4, 0x4, 0x4, 0x0, 0x4, 0x0],
    '"': [0xA, 0xA, 0x0, 0x0, 0x0, 0x0],
    '#': [0xA, 0xF, 0xA, 0xF, 0xA, 0x0],
    '$': [0x4, 0xE, 0xC, 0x2, 0xE, 0x4],
    '%': [0x9, 0x2, 0x4, 0x8, 0x9, 0x0],
    '&': [0x4, 0xA, 0x4, 0xA, 0x5, 0x0],
    "'": [0x4, 0x4, 0x0, 0x0, 0x0, 0x0],
    '(': [0x2, 0x4, 0x4, 0x4, 0x2, 0x0],
    ')': [0x4, 0x2, 0x2, 0x2, 0x4, 0x0],
    '*': [0x0, 0xA, 0x4, 0xA, 0x0, 0x0],
    '+': [0x0, 0x4, 0xE, 0x4, 0x0, 0x0],
    ',': [0x0, 0x0, 0x0, 0x4, 0x8, 0x0],
    '-': [0x0, 0x0, 0xE, 0x0, 0x0, 0x0],
    '.': [0x0, 0x0, 0x0, 0x0, 0x4, 0x0],
    '/': [0x1, 0x2, 0x4, 0x8, 0x0, 0x0],
    '0': [0x6, 0x9, 0x9, 0x9, 0x6, 0x0],
    '1': [0x4, 0xC, 0x4, 0x4, 0xE, 0x0],
    '2': [0xE, 0x1, 0x6, 0x8, 0xF, 0x0],
    '3': [0xE, 0x1, 0x6, 0x1, 0xE, 0x0],
    '4': [0x9, 0x9, 0xF, 0x1, 0x1, 0x0],
    '5': [0xF, 0x8, 0xE, 0x1, 0xE, 0x0],
    '6': [0x6, 0x8, 0xE, 0x9, 0x6, 0x0],
    '7': [0xF, 0x1, 0x2, 0x4, 0x4, 0x0],
    '8': [0x6, 0x9, 0x6, 0x9, 0x6, 0x0],
    '9': [0x6, 0x9, 0x7, 0x1, 0x6, 0x0],
    ':': [0x0, 0x4, 0x0, 0x4, 0x0, 0x0],
    ';': [0x0, 0x4, 0x0, 0x4, 0x8, 0x0],
    '<': [0x2, 0x4, 0x8, 0x4, 0x2, 0x0],
    '=': [0x0, 0xE, 0x0, 0xE, 0x0, 0x0],
    '>': [0x8, 0x4, 0x2, 0x4, 0x8, 0x0],
    '?': [0xE, 0x1, 0x6, 0x0, 0x4, 0x0],
    '@': [0x6, 0x9, 0xB, 0x8, 0x6, 0x0],
    'A': [0x6, 0x9, 0xF, 0x9, 0x9, 0x0],
    'B': [0xE, 0x9, 0xE, 0x9, 0xE, 0x0],
    'C': [0x6, 0x9, 0x8, 0x9, 0x6, 0x0],
    'D': [0xE, 0x9, 0x9, 0x9, 0xE, 0x0],
    'E': [0xF, 0x8, 0xE, 0x8, 0xF, 0x0],
    'F': [0xF, 0x8, 0xE, 0x8, 0x8, 0x0],
    'G': [0x6, 0x8, 0xB, 0x9, 0x6, 0x0],
    'H': [0x9, 0x9, 0xF, 0x9, 0x9, 0x0],
    'I': [0xE, 0x4, 0x4, 0x4, 0xE, 0x0],
    'J': [0x1, 0x1, 0x1, 0x9, 0x6, 0x0],
    'K': [0x9, 0xA, 0xC, 0xA, 0x9, 0x0],
    'L': [0x8, 0x8, 0x8, 0x8, 0xF, 0x0],
    'M': [0x9, 0xF, 0x9, 0x9, 0x9, 0x0],
    'N': [0x9, 0xD, 0xB, 0x9, 0x9, 0x0],
    'O': [0x6, 0x9, 0x9, 0x9, 0x6, 0x0],
    'P': [0xE, 0x9, 0xE, 0x8, 0x8, 0x0],
    'Q': [0x6, 0x9, 0x9, 0xA, 0x5, 0x0],
    'R': [0xE, 0x9, 0xE, 0xA, 0x9, 0x0],
    'S': [0x6, 0x8, 0x6, 0x1, 0x6, 0x0],
    'T': [0xE, 0x4, 0x4, 0x4, 0x4, 0x0],
    'U': [0x9, 0x9, 0x9, 0x9, 0x6, 0x0],
    'V': [0x9, 0x9, 0x9, 0x6, 0x6, 0x0],
    'W': [0x9, 0x9, 0x9, 0xF, 0x9, 0x0],
    'X': [0x9, 0x6, 0x6, 0x6, 0x9, 0x0],
    'Y': [0x9, 0x9, 0x6, 0x6, 0x6, 0x0],
    'Z': [0xF, 0x2, 0x4, 0x8, 0xF, 0x0],
    '[': [0x6, 0x4, 0x4, 0x4, 0x6, 0x0],
    '\\': [0x8, 0x4, 0x2, 0x1, 0x0, 0x0],
    ']': [0x6, 0x2, 0x2, 0x2, 0x6, 0x0],
    '^': [0x4, 0xA, 0x0, 0x0, 0x0, 0x0],
    '_': [0x0, 0x0, 0x0, 0x0, 0xF, 0x0],
    '`': [0x4, 0x2, 0x0, 0x0, 0x0, 0x0],
    'a': [0x0, 0x6, 0x9, 0x9, 0x7, 0x0],
    'b': [0x8, 0xE, 0x9, 0x9, 0xE, 0x0],
    'c': [0x0, 0x6, 0x8, 0x8, 0x6, 0x0],
    'd': [0x1, 0x7, 0x9, 0x9, 0x7, 0x0],
    'e': [0x0, 0x6, 0xF, 0x8, 0x6, 0x0],
    'f': [0x2, 0x4, 0xE, 0x4, 0x4, 0x0],
    'g': [0x0, 0x7, 0x9, 0x7, 0x1, 0x6],
    'h': [0x8, 0xE, 0x9, 0x9, 0x9, 0x0],
    'i': [0x4, 0x0, 0x4, 0x4, 0x4, 0x0],
    'j': [0x2, 0x0, 0x2, 0x2, 0xA, 0x4],
    'k': [0x8, 0x9, 0xE, 0x9, 0x9, 0x0],
    'l': [0xC, 0x4, 0x4, 0x4, 0xE, 0x0],
    'm': [0x0, 0x9, 0xF, 0x9, 0x9, 0x0],
    'n': [0x0, 0xE, 0x9, 0x9, 0x9, 0x0],
    'o': [0x0, 0x6, 0x9, 0x9, 0x6, 0x0],
    'p': [0x0, 0xE, 0x9, 0xE, 0x8, 0x8],
    'q': [0x0, 0x7, 0x9, 0x7, 0x1, 0x1],
    'r': [0x0, 0x6, 0x8, 0x8, 0x8, 0x0],
    's': [0x0, 0x6, 0xC, 0x2, 0xE, 0x0],
    't': [0x4, 0xE, 0x4, 0x4, 0x2, 0x0],
    'u': [0x0, 0x9, 0x9, 0x9, 0x6, 0x0],
    'v': [0x0, 0x9, 0x9, 0x6, 0x6, 0x0],
    'w': [0x0, 0x9, 0x9, 0xF, 0x9, 0x0],
    'x': [0x0, 0x9, 0x6, 0x6, 0x9, 0x0],
    'y': [0x0, 0x9, 0x9, 0x7, 0x1, 0x6],
    'z': [0x0, 0xF, 0x2, 0x4, 0xF, 0x0],
    '{': [0x2, 0x4, 0x8, 0x4, 0x2, 0x0],
    '|': [0x4, 0x4, 0x4, 0x4, 0x4, 0x0],
    '}': [0x8, 0x4, 0x2, 0x4, 0x8, 0x0],
    '~': [0x0, 0x5, 0xA, 0x0, 0x0, 0x0],
}


def draw_pixel_char(draw, x, y, char, color_idx, scale):
    """Draw a single character using the 4x6 pixel font."""
    glyph = FONT_4X6.get(char, FONT_4X6.get('?', [0] * 6))
    for row_idx, row_bits in enumerate(glyph):
        for col_idx in range(4):
            if row_bits & (0x8 >> col_idx):
                px = x + col_idx * scale
                py = y + row_idx * scale
                draw.rectangle((px, py, px + scale - 1, py + scale - 1), fill=color_idx)


def draw_pixel_text(draw, x, y, text, color_idx, scale):
    """Draw text using the embedded 4x6 pixel font."""
    char_width = 4 * scale
    spacing = 1 * scale
    cursor_x = x
    for char in text:
        draw_pixel_char(draw, cursor_x, y, char, color_idx, scale)
        cursor_x += char_width + spacing


def pixel_text_width(text, scale):
    """Calculate the width of text rendered with the pixel font."""
    char_width = 4 * scale
    spacing = 1 * scale
    return len(text) * char_width + max(0, len(text) - 1) * spacing


# =====================================================================
# SOLVER / RENDERER — normally no changes needed below this point.
# =====================================================================

UP, DOWN, LEFT, RIGHT = (-1, 0), (1, 0), (0, -1), (0, 1)
DIRS = (UP, DOWN, LEFT, RIGHT)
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
        if on_event is not None:
            on_event(event, pos, trace)

    damaged_traces = set()
    traces = {}
    for r, row in enumerate(data.splitlines()):
        for c, e in enumerate(row):
            if e == ".":
                damaged_traces.add((r, c))
            elif e != "#":
                traces[r, c] = e

    microseconds = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}

    def print_time():
        return sum(microseconds[t] * (1 + r + 1000*c)
                   for (r, c), t in traces.items())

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
        for dr, dc in DIRS:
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
                emit("reject", pos, trace)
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


def visualize(data, out_path, every=EVERY,
              cell=CELL, max_frames=MAX_FRAMES, frame_ms=FRAME_MS,
              trace_width=TRACE_WIDTH, show_highlights=SHOW_HIGHLIGHTS,
              highlight_style=HIGHLIGHT_STYLE, font_size=FONT_SIZE,
              time_scale=TIME_SCALE, grid_scale=None):
    """Stream a bounded-size GIF; never keep the animation in memory.

    every is the minimum number of repairs per frame. It is increased
    automatically when necessary to stay within max_frames.
    Set max_frames=None to use every exactly (apart from partial batches
    at the end of each phase).
    time_scale multiplies all timing values (e.g., 2.0 = 2x slower).
    grid_scale overrides GRID_SCALE if provided.
    """
    # Apply time scaling to all durations.
    frame_ms = int(frame_ms * time_scale)
    start_ms = int(START_MS * time_scale)
    part1_complete_ms = int(PART1_COMPLETE_MS * time_scale)
    part2_start_ms = int(PART2_START_MS * time_scale)
    flash_on_ms = int(FLASH_ON_MS * time_scale)
    flash_off_ms = int(FLASH_OFF_MS * time_scale)
    end_ms = int(END_MS * time_scale)

    # Apply grid scaling (does not affect font size).
    scale = grid_scale if grid_scale is not None else GRID_SCALE
    cell = cell * scale
    trace_width = trace_width * scale if trace_width is not None else None
    damaged_size = DAMAGED_SIZE * scale

    if cell < 4 or frame_ms < 10:
        raise ValueError("Require cell >= 4, frame_ms >= 10")
    if max_frames is not None and max_frames < 6:
        raise ValueError("max_frames too small for phase boundaries")
    if highlight_style not in ("box", "outline", "none"):
        raise ValueError("highlight_style must be box, outline, or none")
    if every is not None and every < 1:
        raise ValueError("every must be positive")
    rows = data.splitlines()
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Expected a nonempty rectangular grid")
    R, C = len(rows), len(rows[0])
    # Load Press Start 2P pixel font. Use multiples of 8 for crisp rendering.
    font = ImageFont.truetype(str(FONT_PATH), font_size)
    line_height = font_size + LINE_SPACING
    header_height = 4 * font_size + 3 * LINE_SPACING + TEXT_TOP + HEADER_EXTRA
    # Width needs to fit the widest centered text (including stats lines).
    # Sample stats lines for width calculation (matches fixed-width format).
    sample_stats = "Components:9999  Damaged:99999"
    sample_time = "Print Time:9999999999"
    text_width = ceil(max(
        font.getlength(TITLE_LABEL),
        font.getlength(PART1_LABEL),
        font.getlength(PART2_LABEL),
        font.getlength(sample_stats),
        font.getlength(sample_time)
    ))
    W, H = max(text_width + 2*PADDING, C*cell + 2*PADDING), R*cell + header_height + PADDING
    if max(W, H) > 65535:
        raise ValueError("Canvas exceeds GIF dimension limit")
    x0, y0 = (W - C*cell)//2, header_height
    width = max(1, cell//3) if trace_width is None else trace_width
    if not 1 <= width <= cell-2:
        raise ValueError("trace_width must be between 1 and cell-2")
    if not 0 <= OBSTRUCTION_INSET <= (cell-1)//2:
        raise ValueError("OBSTRUCTION_INSET is too large for the cell")
    if not 1 <= damaged_size <= cell:
        raise ValueError("DAMAGED_SIZE (after scaling) must be between 1 and cell")
    highlight_width = max(1, cell//5) if HIGHLIGHT_WIDTH is None else HIGHLIGHT_WIDTH
    if not 1 <= highlight_width <= cell:
        raise ValueError("HIGHLIGHT_WIDTH must be between 1 and cell")
    total = sum(row.count(".") for row in rows)
    # Reserve four frames for phase boundaries and the ending.
    every = every or 1
    if max_frames is not None:
        batch_budget = max_frames - 4
        # Reserve an extra partial batch because phases are flushed separately.
        every = max(every, ceil(total / (batch_budget - 1)))
    phase, repaired, frame_count = 1, 0, 0
    recent = []

    # For calculating print time (same formula as solver).
    microseconds = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
    def calc_print_time():
        return sum(microseconds[t] * (1 + r + 1000*c)
                   for (r, c), t in visible.items())

    # Draw directly into a shared indexed palette, rather than quantizing
    # a full RGB canvas separately for every frame.
    colors = {name: i for i, name in enumerate(PICO8)}
    palette = [v for color in PICO8.values() for v in ImageColor.getrgb(color)]
    palette += [0] * (768 - len(palette))
    base = Image.new("P", (W, H), colors[BACKGROUND_COLOR])
    base.putpalette(palette)
    draw = ImageDraw.Draw(base)

    def rect(pos):
        r, c = pos
        x, y = x0 + c*cell, y0 + r*cell
        return x, y, x+cell-1, y+cell-1

    def draw_cell(d, pos, trace, color):
        x, y, x1, y1 = rect(pos)
        cx, cy = x + cell//2, y + cell//2
        d.rectangle((x, y, x1, y1), fill=colors[BACKGROUND_COLOR])
        if trace == "#":
            inset = OBSTRUCTION_INSET
            d.rectangle((x+inset, y+inset, x1-inset, y1-inset),
                        fill=colors[OBSTRUCTION_COLOR])
        elif trace == ".":
            # Damaged cells use their component's color (dimmed).
            if damaged_size <= 1:
                d.point((cx, cy), fill=color)
            else:
                half = damaged_size // 2
                d.rectangle((cx-half, cy-half, cx-half+damaged_size-1, cy-half+damaged_size-1),
                            fill=color)
        else:
            # Use the same pixel-aligned band on every edge, regardless
            # of the direction in which a segment is drawn.
            left, top = cx - width//2, cy - width//2
            right, bottom = left + width - 1, top + width - 1
            d.rectangle((left, top, right, bottom), fill=color)
            for dr, dc in SHAPES[trace]:
                d.rectangle((x if dc < 0 else left,
                             y if dr < 0 else top,
                             x1 if dc > 0 else right,
                             y1 if dr > 0 else bottom), fill=color)

    def highlight(d, pos, color):
        if highlight_style == "box":
            d.rectangle(rect(pos), fill=color)
        elif highlight_style == "outline":
            d.rectangle(rect(pos), outline=color, width=highlight_width)
        # "none" does nothing

    # Track the same confirmed edges as the solver, but from the very
    # beginning. This visual UnionFind never participates in deduction.
    # grid stores every cell's character (for drawing damaged cells by component).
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

    # A root owns its color and the set of its member cells. When roots
    # merge we repaint only the smaller component, not the whole board.
    members = {}
    for pos in sorted(uf.parent):
        members.setdefault(uf.find(pos), set()).add(pos)
    # Assign colors: largest components first so the biggest gets green.
    roots = sorted(members, key=lambda root: -len(members[root]))
    root_colors = {}
    root_dim_colors = {}
    for i, root in enumerate(roots):
        color_name = COMPONENT_COLORS[i % len(COMPONENT_COLORS)]
        root_colors[root] = colors[color_name]
        root_dim_colors[root] = colors[DIM_COLORS[color_name]]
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
        # Repaint each changed cell at most once per frame, using its
        # final root color after all merges in this batch.
        for pos in dirty:
            trace = visible.get(pos) or grid.get(pos)
            if trace and trace != "#":
                root = uf.find(pos)
                # Use dim color for damaged cells, full color for repaired.
                color = root_colors[root] if pos in visible else root_dim_colors[root]
                draw_cell(draw, pos, trace, color)
        dirty.clear()

    for r, row in enumerate(rows):
        for c, trace in enumerate(row):
            pos = (r, c)
            # All non-obstruction cells use component color (dim for damaged).
            if trace != "#":
                root = uf.find(pos)
                color = root_colors[root] if pos in visible else root_dim_colors[root]
            else:
                color = colors[OBSTRUCTION_COLOR]
            draw_cell(draw, pos, trace, color)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def frame(label, duration, highlights=(), hide_label=False):
        nonlocal frame_count
        flush_repairs()
        img = base.copy()
        d = ImageDraw.Draw(img)
        # Title centered on first line
        title_w = font.getlength(TITLE_LABEL)
        title_x = (W - title_w) // 2
        d.text((title_x, TEXT_TOP), TITLE_LABEL, font=font, fill=colors[HEADER_COLOR])
        # Part label centered on second line (can be hidden for flash effect)
        if not hide_label:
            label_w = font.getlength(label)
            label_x = (W - label_w) // 2
            d.text((label_x, TEXT_TOP + line_height), label, font=font, fill=colors[STATS_COLOR])
        # Stats centered on third line - right-align numbers for fixed width
        damaged_left = total - repaired
        stats_text = f"Components: {uf.count:>4}  Damaged: {damaged_left:>5}"
        stats_w = font.getlength(stats_text)
        stats_x = (W - stats_w) // 2
        d.text((stats_x, TEXT_TOP + 2 * line_height), stats_text, font=font, fill=colors[STATS_COLOR])
        # Print time on fourth line
        time_text = f"Print Time: {calc_print_time():>10}"
        time_w = font.getlength(time_text)
        time_x = (W - time_w) // 2
        d.text((time_x, TEXT_TOP + 3 * line_height), time_text, font=font, fill=colors[STATS_COLOR])
        if show_highlights:
            for pos in highlights:
                highlight(d, pos, colors[HIGHLIGHT_COLOR])
        if frame_count == 0:
            for block in GifImagePlugin.getheader(img, info={"loop": LOOP, "optimize": False})[0]:
                output.write(block)
        for block in GifImagePlugin.getdata(img, duration=duration, disposal=1, optimize=False):
            output.write(block)
        frame_count += 1

    def flush_batch(label):
        if not recent:
            return
        frame(label, frame_ms, highlights=recent)
        recent.clear()

    current_row = -1

    def on_event(event, pos, trace):
        nonlocal phase, repaired, current_row
        label = PART1_LABEL if phase == 1 else PART2_LABEL
        if event == "start":
            frame(label, start_ms)
        elif event == "phase2":
            flush_batch(label)
            # Pause on Part 1 complete
            frame(PART1_LABEL, part1_complete_ms)
            # Flash the part label
            for _ in range(FLASH_COUNT):
                frame(PART2_LABEL, flash_off_ms, hide_label=True)
                frame(PART2_LABEL, flash_on_ms)
            phase = 2
            current_row = -1
            frame(PART2_LABEL, part2_start_ms)
        elif event == "repair":
            repaired += 1
            repair(pos, trace)
            recent.append(pos)
            if BATCH_BY_ROW:
                # Flush when we move to a new row.
                row = pos[0]
                if current_row != -1 and row != current_row:
                    flush_batch(label)
                current_row = row
            elif len(recent) >= every:
                flush_batch(label)
        elif event in ("done", "incomplete"):
            flush_batch(label)
            if WHITE_ON_DONE:
                # Paint everything white for the final frame.
                for pos, trace in visible.items():
                    draw_cell(draw, pos, trace, colors["white"])
            frame(label, end_ms)

    with out_path.open("wb") as output:
        answer = solve(data, on_event)
        output.write(b";")  # GIF trailer
    return answer


if __name__ == "__main__":
    if not INPUT_PATH.exists():
        print(f"Input not found: {INPUT_PATH}")
    else:
        print(f"Generating {OUTPUT_PATH.name}...")
        data = INPUT_PATH.read_text().strip()
        result = visualize(data, OUTPUT_PATH)
        print(f"  Result: {result}")
