from PIL import Image, ImageDraw
from pathlib import Path

def get_squares(data):
    lines = data.split("\n")
    trees = list()
    aligned_squares = []
    rotated_squares = []
    for r in range(len(lines)):
        for c in range(len(lines[0])):
            if lines[r][c] == "#":
                trees.append(r+c*1j)
    for i in range(len(trees)):
        for j in range(i+1, len(trees)):
            a, b = trees[i], trees[j]
            if b.real <= a.real or b.imag < a.imag: # Skip if b is in the same row or above a, or if b is to the left of a (exactly one has to be <= and exactly one has to be <)
                # i.e., only search for diagonals that go down and to the right (inclusive of directly down, exclusive of directly right)
                continue
            center = (a + b) / 2
            diag = (a - b) / 2
            rotated = diag * 1j
            c = center - rotated
            d = center + rotated
            if c in trees and d in trees:
                if diag.real == diag.imag: # The square is axis aligned if the diagonal has equal row and column displacement
                    aligned_squares.append((a,c,b,d,a))
                else:
                    rotated_squares.append((a,c,b,d,a))
    return lines, trees, aligned_squares, rotated_squares

def position(p, scale):
    return (int(p.imag * scale + scale / 2), int(p.real * scale + scale / 2))

def render_gif(lines, trees, aligned, rotated):

    scale = 10
    frames = []
    image = Image.new(
            "RGB",
            (len(lines[0]) * scale, len(lines) * scale),
            "#111111"
        )
    draw = ImageDraw.Draw(image)
    for tree in trees:
        x, y = position(tree, scale)
        draw.ellipse(
            (x - 2, y - 2, x + 2, y + 2),
            fill="white"
        )
    frames.append(image.copy())
    print('d')
    for square in aligned:
        draw.line([position(p, scale) for p in square],fill="#44ff88",width=2)
        frames.append(image.copy())
    print("sq")

    frames[0].save(
        Path("docs") / "visualizations" / "2026" / "day03.gif",
        save_all=True,
        append_images=frames[1:],
        duration=50,
        loop=0
    )
data = (Path(__file__).parent/"inputs"/"day03.txt").read_text().strip()
render_gif(*get_squares(data))
print("done")
