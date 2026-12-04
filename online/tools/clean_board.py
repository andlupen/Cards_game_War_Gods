"""Чистий фон поля: з ui/board.webp прибирає бокові/верхні руни, центральний диск і рамки слотів.
Результат: static/ui/board_clean.webp  (+ static/ui/runes.webp — кільце рун для приглушеної платформи під полем гравця)."""
import sys, os
from PIL import Image, ImageFilter
import numpy as np
SRC = os.path.join(os.path.dirname(__file__), '..', 'static', 'ui')
im = np.asarray(Image.open(os.path.join(SRC, 'board.webp')).convert('RGB')).astype(np.float32)
H, W, _ = im.shape
yy, xx = np.mgrid[0:H, 0:W]

# --- 1) кільце рун окремо (до чистки)
cx, cy, R = 450, 800, 292
ring = im[cy-R:cy+R, cx-R:cx+R].copy()
ry, rx = np.mgrid[-R:R, -R:R]; rr = np.hypot(rx, ry)
alpha = np.clip((R - rr) / 18, 0, 1) * np.clip((rr - 100) / 12, 0, 1)   # без золотого центру
Image.fromarray(np.dstack([ring, alpha * 255]).astype(np.uint8), 'RGBA').save(os.path.join(SRC, 'runes.webp'), quality=88)

# --- 3) тонкі рамки слотів: дифузійне зафарбовування за маскою
mask = np.zeros((H, W), bool)
def rect(x1, y1, x2, y2, t=16):
    mask[y1-t//2:y1+t//2, x1-t//2:x2+t//2] = True; mask[y2-t//2:y2+t//2, x1-t//2:x2+t//2] = True
    mask[y1-t//2:y2+t//2, x1-t//2:x1+t//2] = True; mask[y1-t//2:y2+t//2, x2-t//2:x2+t//2] = True
def frame(x1, y1, x2, y2, c=58):
    rect(x1, y1, x2, y2, 22)
    for (x, y, sx, sy) in ((x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)):
        xa, xb = sorted((x, x + sx * c)); ya, yb = sorted((y, y + sy * c)); mask[ya:yb, xa:xb] = True
frame(90, 285, 810, 465); frame(90, 1137, 810, 1320)
frame(90, 91, 206, 256, 48); frame(694, 1344, 810, 1514, 48)
for yc in (268, 478, 1124, 1334):                 # орнаменти-роздільники над/під рамками
    mask[yc-14:yc+14, 290:610] = True
known = ~mask
out = im.copy(); out[mask] = 0
k = known.astype(np.float32)
for _ in range(60):
    s = out * k[..., None]
    acc = sum(np.roll(np.roll(s, dy, 0), dx, 1) for dy in (-2, 0, 2) for dx in (-2, 0, 2))
    cnt = sum(np.roll(np.roll(k, dy, 0), dx, 1) for dy in (-2, 0, 2) for dx in (-2, 0, 2))
    newk = (cnt > 0) & ~known
    upd = newk & (k == 0)
    out[upd] = (acc[upd] / cnt[upd][:, None])
    k = np.where(upd, 1.0, k)
# легкий шум, щоб зафарбоване не виглядало гладким
noise = np.random.default_rng(1).normal(0, 4, out.shape)
out[mask] += noise[mask]
im = out

# --- 4) диск прибираємо зовсім: склеюємо верх (до диска) і низ (після диска) з м'яким швом
top, bot, ov = im[72:520], im[1080:1530], 80
w = np.linspace(0, 1, ov)[:, None, None]
im = np.vstack([top[:-ov], top[-ov:] * (1 - w) + bot[:ov] * w, bot[ov:]])
# обрізати кам'яну рамку з рунами
im = im[:, 76:824]
Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(os.path.join(SRC, 'board_clean.webp'), quality=86)
print('ok', im.shape)
