"""Прибирає з рамок Gemini смугу народного орнаменту: замальовує її металевою вставкою в кольорі рамки."""
import numpy as np, os, shutil
from PIL import Image, ImageDraw, ImageFilter
for g in ['yasna', 'morana', 'vovkun', 'zoryan', 'bronze']:
    src = f'frames/orig_{g}.png'
    if not os.path.exists(src): shutil.copy(f'frames/{g}.png', src)
    im = Image.open(src).convert('RGBA'); a = np.asarray(im).astype(int)
    red = (a[..., 0] > 120) & (a[..., 1] < 90) & (a[..., 2] < 90) & (a[..., 0] - a[..., 1] > 60)
    sub = red[1300:, 250:850]
    rows = np.nonzero(sub.sum(1) > 40)[0] + 1300; cols = np.nonzero(sub.sum(0) > 2)[0] + 250
    y0, y1, x0, x1 = rows.min() - 7, rows.max() + 7, cols.min() - 6, cols.max() + 12
    trim = a[y0 - 14:y0 - 6, x0 + 40:x1 - 40, :3].reshape(-1, 3)
    base = np.median(trim, 0)
    h = y1 - y0; out = a.copy()
    for i in range(h):
        t = i / (h - 1)
        k = .38 + .32 * np.sin(np.pi * t) ** .7          # опукла металева пластина
        col = np.clip(base * k, 0, 255)
        out[y0 + i, x0:x1, :3] = col; out[y0 + i, x0:x1, 3] = 255
    gold = np.clip(base * 1.25 + 20, 0, 255)
    for yy in (y0 + 3, y1 - 4):
        out[yy:yy + 2, x0:x1, :3] = gold
    # тонкий центральний ромб
    img = Image.fromarray(out.astype('uint8'), 'RGBA'); d = ImageDraw.Draw(img)
    cx, cy, r = (x0 + x1) // 2 + 40, (y0 + y1) // 2, h * .32
    d.polygon([(cx - r * 1.6, cy), (cx, cy - r), (cx + r * 1.6, cy), (cx, cy + r)], fill=tuple(int(v) for v in gold) + (255,))
    img.save(f'frames/{g}.png')
    print(g, y0, y1, x0, x1, base.astype(int))
