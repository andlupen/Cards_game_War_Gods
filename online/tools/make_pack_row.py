"""Цілі (без 9-slice) пластини рядка знамена й лічильника з концепту A → static/ui/plates/. Аргумент: шлях до banners_picker_draft_a.png"""
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
A = np.array(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32); D = 'online/static/ui/plates/'
def poly_alpha(w, h, pts, k=8):
    m = Image.new('L', (w * k, h * k), 0); ImageDraw.Draw(m).polygon([(x * k, y * k) for x, y in pts], fill=255)
    return np.array(m.resize((w, h), Image.LANCZOS))
# --- рядок: права частина x 560..839, печатку затираємо пергаментом поруч; решта — дзеркальне продовження, нічого не розтягуємо
y0, y1 = 521, 687; R = A[y0:y1, 560:839].copy(); h, rw = R.shape[:2]
src = A[y0:y1, 600:722]; patch = np.concatenate([src, src[:, ::-1]], 1)[:, :rw - 160 + 12]
mask = np.zeros((h, rw), np.float32); cv2.ellipse(mask, (776 - 560, 604 - y0), (50, 50), 0, 0, 360, 1, -1); mask = cv2.GaussianBlur(mask, (0, 0), 4)[..., None]
P = R.copy(); P[:, 160:160 + patch.shape[1]] = patch[:, :rw - 160]
R = R * (1 - mask) + P * mask
half = 408; ext = half - rw; right = np.concatenate([R[:, 1:ext + 1][:, ::-1], R], 1); row = np.concatenate([right[:, ::-1], right], 1)
h, w = row.shape[:2]; c, m = 17.5, 9.6
q = [(c, .6), (w - c, .6), (w - m, m + 2), (w - .6, 18.5), (w - .6, h - 18.5), (w - m, h - m - 2), (w - c, h - .6), (c, h - .6), (m, h - m - 2), (.6, h - 18.5), (.6, 18.5), (m, m + 2)]
al = poly_alpha(w, h, q)
def save(rgb, a, n):
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), 'RGBA').save(f'{D}{n}.webp', quality=93); print(n, rgb.shape[1], rgb.shape[0])
save(row, al, 'pk_row')
# --- вибраний: той самий рядок у теплому золотому світлі концепту
gain = A[345:490, 660:722].reshape(-1, 3).mean(0) / A[530:680, 600:722].reshape(-1, 3).mean(0)
dist = cv2.distanceTransform((al > 128).astype(np.uint8), cv2.DIST_L2, 5)[..., None]
glow = np.exp(-dist / 16) * .55 * np.clip(dist / 4, 0, 1)
sel = row * gain; sel = sel * (1 - glow) + np.array([255, 232, 160], np.float32) * glow
save(sel, al, 'pk_row_sel')
# --- лічильник «1 / 3» без цифр
r = A[249:312, 468:529]; n = (200 - 2 * r.shape[1]) // 2 + 1; mid = np.concatenate([r[:, 1:20][:, ::-1], r[:, 1:20]] * 3, 1)[:, :n]
rt = np.concatenate([mid, r], 1); pill = np.concatenate([rt[:, ::-1], rt], 1); h, w = pill.shape[:2]
e = [(3.5, 31), (6.5, 22), (12, 15.5), (17, 10), (26, 2.6)]
q = e + [(w - x, y) for x, y in e[::-1]] + [(w - x, 62 - y) for x, y in e[1:]] + [(x, 62 - y) for x, y in e[:0:-1]]
save(pill, poly_alpha(w, h, q), 'pill')
# --- великий безшовний пергамент: випадкові клапті фактури зі збереженням контрасту, без дзеркал і смуг
rng = np.random.default_rng(7); t = np.array(Image.open('online/static/ui/lobby/parchment.webp').convert('RGB')).astype(np.float32)
srcs = [t[:126, :164], t[:126, 164:], A[530:680, 600:722], A[712:760, 560:720] if A.shape[0] > 760 else A[530:680, 600:722]]
srcs = [z - cv2.GaussianBlur(z, (0, 0), 30) for z in srcs if min(z.shape[:2]) > 100]
W = H = 700; acc = np.zeros((H, W, 3), np.float32); ww = np.zeros((H, W, 1), np.float32); S = 100
yy, xx = np.mgrid[:S, :S]; win = np.clip(1.15 - np.hypot(yy - S / 2, xx - S / 2) / (S / 2), 0, 1)[..., None] ** 1.2
for gy in range(0, H, 38):
    for gx in range(0, W, 38):
        z = srcs[rng.integers(len(srcs))]; a, b = rng.integers(z.shape[0] - S + 1), rng.integers(z.shape[1] - S + 1); q = np.rot90(z[a:a + S, b:b + S], rng.integers(4))
        if rng.random() < .5: q = q[:, ::-1]
        iy = (np.arange(S) + gy + rng.integers(-12, 13)) % H; ix = (np.arange(S) + gx + rng.integers(-12, 13)) % W; k = win * (.4 + rng.random())
        acc[np.ix_(iy, ix)] += q * k; ww[np.ix_(iy, ix)] += k * k
flat = acc / np.sqrt(np.maximum(ww, 1e-3)) + t.reshape(-1, 3).mean(0)
Image.fromarray(np.clip(flat, 0, 255).astype(np.uint8)).save(D + 'parchment.webp', quality=86)
