"""Фон поля без рун на кам'яних бортах: ui/board.webp -> ui/board_norunes.webp.
Золоті знаки на бортах (x<64, x>836, y<62, y>1538) знаходимо за кольором і зафарбовуємо дифузією з сусіднього каменю."""
import os
from PIL import Image
import numpy as np
D = os.path.join(os.path.dirname(__file__), '..', 'static', 'ui')
im = np.asarray(Image.open(os.path.join(D, 'board.webp')).convert('RGB')).astype(np.float32)
H, W, _ = im.shape
r, g, b = im[..., 0], im[..., 1], im[..., 2]
yy, xx = np.mgrid[0:H, 0:W]
border = (xx < 64) | (xx > W - 64) | (yy < 62) | (yy > H - 62)
gold = (r > 62) & (r > b + 14) & (g > b)
mask = border & gold
# розширити маску на 3px (ореол знаків)
m = mask.copy()
for dy in range(-6, 7):
    for dx in range(-6, 7):
        m |= np.roll(np.roll(mask, dy, 0), dx, 1)
mask = m & border
known = ~mask
out = im.copy(); k = known.astype(np.float32)
for _ in range(80):
    s = out * k[..., None]
    acc = sum(np.roll(np.roll(s, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    cnt = sum(np.roll(np.roll(k, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    upd = (cnt > 0) & (k == 0)
    if not upd.any(): break
    out[upd] = acc[upd] / cnt[upd][:, None]
    k = np.where(upd, 1.0, k)
out[mask] += np.random.default_rng(2).normal(0, 3, out.shape)[mask]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(D, 'board_norunes.webp'), quality=88)
print('masked px', int(mask.sum()))
