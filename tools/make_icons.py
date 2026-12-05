"""Draws assets/icon-192.png and icon-512.png (piano-roll notes + a pitch line). Needs Pillow."""
import pathlib
from PIL import Image, ImageDraw
root = pathlib.Path(__file__).resolve().parent.parent
S = 1024  # drawn large, then downsampled
im = Image.new('RGB', (S, S), '#14161a')
d = ImageDraw.Draw(im)
# notes sit inside the central 60% (safe zone for maskable icons)
bars = [(250, 600, 420, 660), (430, 520, 600, 580), (610, 440, 780, 500), (250, 380, 420, 440)]
bars = [(250, 640, 410, 700), (420, 560, 580, 620), (590, 470, 750, 530), (420, 380, 580, 440)]
for x0, y0, x1, y1 in bars:
    d.rounded_rectangle((x0, y0, x1, y1), radius=26, fill='#6ea8fe')
pts = [(250, 668), (330, 650), (420, 600), (500, 585), (590, 505), (670, 495), (750, 500)]
d.line(pts, fill='#f0a050', width=22, joint='curve')
for n in (192, 512):
    im.resize((n, n), Image.LANCZOS).save(root / 'assets' / f'icon-{n}.png', optimize=True)
print('ok')
