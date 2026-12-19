"""生成 Claim 应用图标：Assets/Claim.png（512px）和 Assets/Claim.ico（16–256 多尺寸）。

用法（需要 Pillow）：
    python Tools/make_icon.py                    # 输出到项目的 Assets 目录
    python Tools/make_icon.py <输出目录>
    python Tools/make_icon.py --preview <png>    # 额外输出各尺寸对比预览图
"""
import argparse, math, os

from PIL import Image, ImageDraw, ImageFilter, ImageChops

ap = argparse.ArgumentParser(description="Render the Claim app icon.")
ap.add_argument("out", nargs="?",
                default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets"))
ap.add_argument("--preview", help="optional path for a size-comparison preview PNG")
args = ap.parse_args()
out = os.path.normpath(args.out)
S = 1024          # canvas
U = S / 256       # design unit -> px

def p(*xy):
    return [v * U for v in xy]

def rgba(h, a=255):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (a,)

def vgrad(w, h, c0, c1):
    g = Image.new('RGBA', (1, h))
    for y in range(h):
        t = y / (h - 1)
        g.putpixel((0, y), tuple(round(c0[i] + (c1[i] - c0[i]) * t) for i in range(4)))
    return g.resize((w, h))

img = Image.new('RGBA', (S, S), (0, 0, 0, 0))

# --- tile: rounded square, dark gradient
tile_mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(tile_mask).rounded_rectangle(p(8, 8, 248, 248), radius=52 * U, fill=255)
img.paste(vgrad(S, S, rgba('#141D28'), rgba('#06080C')), (0, 0), tile_mask)

# --- field
F0, F1 = 36, 220
field_mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(field_mask).rectangle(p(F0, F0, F1, F1), fill=255)
img.paste(vgrad(S, S, rgba('#1C2836'), rgba('#0F1721')), (0, 0), field_mask)

# --- painted (claimed) territory: left column + bottom-left block
painted = [(F0, F0), (96, F0), (96, 156), (150, 156), (150, F1), (F0, F1)]
paint_mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(paint_mask).polygon([tuple(p(*pt)) for pt in painted], fill=255)
img.paste(Image.new('RGBA', (S, S), rgba('#1E6C7E')), (0, 0), paint_mask)

def glow_line(pts, color, width, glow_color, glow_w, blur, clip=None):
    global img
    layer = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.line(pts, fill=glow_color, width=int(glow_w * U), joint='curve')
    layer = layer.filter(ImageFilter.GaussianBlur(blur * U))
    d = ImageDraw.Draw(layer)
    d.line(pts, fill=color, width=int(width * U), joint='curve')
    if clip is not None:
        a = ImageChops.multiply(layer.getchannel('A'), clip)
        layer.putalpha(a)
    img = Image.alpha_composite(img, layer)

# painted edge highlight (the inner boundary of the claimed area)
glow_line([tuple(p(96, F0)), tuple(p(96, 156)), tuple(p(150, 156)), tuple(p(150, F1))],
          rgba('#7FE3FF', 200), 3, rgba('#7FE3FF', 90), 8, 3)

# --- scan lines: fan through a hub, clipped to empty field
empty = ImageChops.subtract(field_mask, paint_mask)
hub = (190, 178)
for ang in (-62, -84, -106):
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    L = 400
    pts = [tuple(p(hub[0] - dx * L, hub[1] - dy * L)), tuple(p(hub[0] + dx * L, hub[1] + dy * L))]
    glow_line(pts, rgba('#FF6B4A'), 5, rgba('#FF4A2E', 150), 16, 5, clip=empty)

# hub
hx, hy = p(*hub)
hl = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(hl).ellipse([hx - 9 * U, hy - 9 * U, hx + 9 * U, hy + 9 * U], fill=rgba('#FF4A2E', 200))
img = Image.alpha_composite(img, hl.filter(ImageFilter.GaussianBlur(4 * U)))
ImageDraw.Draw(img).ellipse([hx - 5 * U, hy - 5 * U, hx + 5 * U, hy + 5 * U], fill=rgba('#FFB09A'))

# --- field border
glow_line([tuple(p(F0, F0)), tuple(p(F1, F0)), tuple(p(F1, F1)), tuple(p(F0, F1)), tuple(p(F0, F0)), tuple(p(F1, F0))],
          rgba('#A9BED2'), 7, rgba('#93AAC0', 60), 10, 2)

# --- trail: axis-aligned path out of the claimed edge
trail = [tuple(p(96, 72)), tuple(p(146, 72)), tuple(p(146, 116))]
glow_line(trail, rgba('#8AECFF'), 8, rgba('#6EDBFF', 170), 22, 6)

# --- dot at trail head
cx, cy = p(146, 116)
glow = Image.new('RGBA', (S, S), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse([cx - 34 * U, cy - 34 * U, cx + 34 * U, cy + 34 * U], fill=rgba('#6EDBFF', 150))
img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(10 * U)))
d = ImageDraw.Draw(img)
d.ellipse([cx - 17 * U, cy - 17 * U, cx + 17 * U, cy + 17 * U], fill=rgba('#76E6FF'))
d.ellipse([cx - 12 * U, cy - 12 * U, cx + 12 * U, cy + 12 * U], fill=rgba('#ECF9FF'))

# keep everything inside the tile
img.putalpha(ImageChops.multiply(img.getchannel('A'), tile_mask))

os.makedirs(out, exist_ok=True)
img.resize((512, 512), Image.LANCZOS).save(os.path.join(out, 'Claim.png'))
sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
img.resize((256, 256), Image.LANCZOS).save(os.path.join(out, 'Claim.ico'), sizes=[(s, s) for s in sizes])
if args.preview:
    prev = Image.new('RGBA', (sum(sizes) + 10 * len(sizes) + 256, 280), (40, 40, 40, 255))
    x = 10
    for s in [256] + sizes[:-1]:
        prev.alpha_composite(img.resize((s, s), Image.LANCZOS), (x, 10))
        x += s + 10
    prev.save(args.preview)
print('icon written to', out)
