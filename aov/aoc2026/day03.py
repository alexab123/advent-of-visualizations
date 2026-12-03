from PIL import Image, ImageDraw, ImageColor
from pathlib import Path
from aov.utils.themes import CHRISTMAS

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
            # Only search diagonals going down and to the right,
            # inclusive of directly down, exclusive of directly right.
            if b.real <= a.real or b.imag < a.imag:
                continue
            center = (a + b) / 2
            diag = (a - b) / 2
            rotated = diag * 1j
            c = center - rotated
            d = center + rotated
            if c in trees and d in trees:
                aligned = diag.real == diag.imag
                squares.append((a, c, b, d, a, aligned))

    return lines, trees, squares


def position(p, scale):
    return (
        int(p.imag * scale + scale / 2),
        int(p.real * scale + scale / 2)
    )


def render_gif(lines, trees, squares):
    scale = 4
    fade_frames = 50
    frames = []

    image = Image.new(
        "RGB",
        (len(lines[0]) * scale, len(lines) * scale),
        CHRISTMAS["dark_green"]
    )

    draw = ImageDraw.Draw(image)

    for tree in trees:
        x, y = position(tree, scale)
        draw.ellipse(
            (x - 2, y - 2, x + 2, y + 2),
            fill=CHRISTMAS["cream"]
        )

    frames.append(image.copy())

    green = ImageColor.getrgb(CHRISTMAS["green"])
    red = ImageColor.getrgb(CHRISTMAS["red"])

    for i in range(len(squares) + fade_frames):
        frame = image.copy()
        draw = ImageDraw.Draw(frame, "RGBA")

        for j in range(max(0, i - fade_frames + 1), min(i + 1, len(squares))):
            *square, aligned = squares[j]

            age = i - j
            alpha = 255 * (fade_frames - age) // fade_frames
            color = green if aligned else red

            draw.line(
                [position(p, scale) for p in square],
                fill=(*color, alpha),
                width=2
            )

            for tree in square:
                x, y = position(tree, scale)
                draw.ellipse(
                    (x - 2, y - 2, x + 2, y + 2),
                    fill=(*ImageColor.getrgb(CHRISTMAS["gold"]), alpha)
                )

        frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE))

    frames[0].save(
        Path("docs") / "visualizations" / "2026" / "day03.gif",
        save_all=True,
        append_images=frames[1:],
        duration=20,
        loop=0
    )


data = (Path(__file__).parent / "inputs" / "day03.txt").read_text().strip()
render_gif(*get_squares(data))
print("Done!")
