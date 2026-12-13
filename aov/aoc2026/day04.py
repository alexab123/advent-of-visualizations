from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = Path(__file__).parent.parent / "fonts" / "PressStart2P-Regular.ttf"
FONT_SIZE = 16
TITLE_LABEL = "Day 4: Perilous Pier"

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

TEST_BARCODE = """
r?bvrbrgr?
ro?v?brgry
robvr?r?ry
"""

COLORS = {
    "r": PICO8["red"],
    "o": PICO8["orange"],
    "y": PICO8["yellow"],
    "g": PICO8["green"],
    "b": PICO8["blue"],
    "v": PICO8["pink"],
    "?": PICO8["dark_gray"],
}

SCAN_MS = 80
NEW_SIZE_MS = 350
CONFLICT_MS = 650
SUCCESS_MS = 2200


def visualize(barcode, out_path):
    barcode = "".join(barcode.split())

    if not barcode:
        raise ValueError("Empty barcode")

    W, H = 640, 480
    frames = []
    durations = []

    # Load pixel font
    font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    TEXT_Y = 12
    LINE_SPACING = 6
    HEADER_HEIGHT = 2 * FONT_SIZE + LINE_SPACING + TEXT_Y + 10  # Space for two lines

    def add_frame(img, duration, width):
        frame = img.copy()
        d = ImageDraw.Draw(frame)
        # Title centered on first line
        title_width = font.getlength(TITLE_LABEL)
        title_x = (W - title_width) // 2
        d.text((title_x, TEXT_Y), TITLE_LABEL, font=font, fill=PICO8["white"])
        # Width centered on second line
        width_text = f"Width: {width}"
        width_w = font.getlength(width_text)
        width_x = (W - width_w) // 2
        d.text((width_x, TEXT_Y + FONT_SIZE + LINE_SPACING), width_text, font=font, fill=PICO8["light_gray"])
        frames.append(frame)
        durations.append(duration)

    for size in range(1, len(barcode) + 1):
        rows = (len(barcode) + size - 1) // size

        # Fit to screen - reserve space at top for text
        grid_area_height = H - HEADER_HEIGHT - 10
        cell = min((W - 20) // size, grid_area_height // rows)
        cell = max(cell, 4)  # Minimum cell size

        if cell < 2:
            raise ValueError("Barcode too large for canvas")

        # Layout: each cell is a colored square with padding around it
        # |<------ cell ------>|
        # | pad | content | pad |
        pad = max(2, cell // 10)
        outline_width = max(2, cell // 6)

        x0 = (W - size * cell) // 2
        y0 = HEADER_HEIGHT + (grid_area_height - rows * cell) // 2

        base = Image.new("RGB", (W, H), PICO8["black"])
        draw = ImageDraw.Draw(base)

        def cell_rect(row, col):
            # Returns (left, top, right, bottom) for the colored content
            left = x0 + col * cell + pad
            top = y0 + row * cell + pad
            right = x0 + (col + 1) * cell - pad
            bottom = y0 + (row + 1) * cell - pad
            return (left, top, right, bottom)

        def highlight_rect(row, col):
            # Returns (left, top, right, bottom) for the highlight
            # Should touch neighbors, so goes from cell boundary to cell boundary
            left = x0 + col * cell
            top = y0 + row * cell
            right = x0 + (col + 1) * cell
            bottom = y0 + (row + 1) * cell
            return (left, top, right, bottom)

        # Draw the barcode as stacked chunks.
        for i, ch in enumerate(barcode):
            row, col = divmod(i, size)

            draw.rectangle(
                cell_rect(row, col),
                fill=COLORS[ch],
            )

        add_frame(base, NEW_SIZE_MS, size)

        valid = True

        # Check one column at a time.
        for col in range(size):
            seen = None
            seen_row = None

            for row, ch in enumerate(barcode[col::size]):
                frame = base.copy()
                d = ImageDraw.Draw(frame)

                d.rectangle(
                    highlight_rect(row, col),
                    outline=PICO8["white"],
                    width=outline_width,
                )

                add_frame(frame, SCAN_MS, size)

                if ch == "?":
                    continue

                if seen is None:
                    seen = ch
                    seen_row = row

                elif ch != seen:
                    valid = False

                    # Flash white outline on the two mismatching cells.
                    for _ in range(3):  # 3 flashes
                        # Flash on
                        flash_frame = base.copy()
                        fd = ImageDraw.Draw(flash_frame)
                        for r in (seen_row, row):
                            fd.rectangle(
                                highlight_rect(r, col),
                                outline=PICO8["white"],
                                width=outline_width,
                            )
                        add_frame(flash_frame, 150, size)

                        # Flash off
                        add_frame(base, 150, size)

                    add_frame(base, 100, size)
                    break

            if not valid:
                break

        # Correct solution found.
        if valid:
            # Flash the whole grid to indicate success
            for _ in range(3):
                # Flash on - white outline around entire grid
                flash_frame = base.copy()
                fd = ImageDraw.Draw(flash_frame)
                grid_box = (
                    x0 - 2,
                    y0 - 2,
                    x0 + size * cell + 1,
                    y0 + rows * cell + 1,
                )
                fd.rectangle(grid_box, outline=PICO8["white"], width=outline_width + 1)
                add_frame(flash_frame, 150, size)

                # Flash off
                add_frame(base, 150, size)

            add_frame(base, SUCCESS_MS, size)
            break

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        disposal=2,
        optimize=False,
    )




visualize(TEST_BARCODE, Path("docs") / "visualizations" / "2026" / "day04.gif")
print("done")
