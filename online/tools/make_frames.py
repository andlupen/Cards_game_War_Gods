"""Рамки вікон, фільтри й медальйони з концептів -> static/ui/plates/ (без тексту, прозоре тло).
    python online/tools/make_frames.py ../assets/images
win_t/_m/_b  рамка вікна «Меню» (концепт lobby_more_menu_draft_a): верх із гербом, рейки, низ
fg_t/_m/_b   рамка панелі колоди (forge_decksum_draft_b)
chip, chip_on фільтри вартості;  med_*.webp медальйони;  seal_new печатка «є нове»
Також робить прозорими кути рядків богів і плашок гравців у static/ui/lobby/."""
import os, sys
import cv2
import numpy as np
SRC = sys.argv[1]; U = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'ui'); D = os.path.join(U, 'plates')
rd = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
def save(n, a, d=D):
    ok, b = cv2.imencode('.webp', np.clip(a, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95]); b.tofile(os.path.join(d, n + '.webp')); print(n, a.shape[1], a.shape[0])
def poly(h, w, pts, k=4):
    m = np.zeros((h * k, w * k), np.uint8); cv2.fillPoly(m, [np.int32(np.array(pts, float) * k)], 255)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
rgba = lambda a, m: np.dstack([a[..., :3].astype(np.float32), m])
def mirror(a): w = a.shape[1]; a = a.copy(); a[:, w - w // 2:] = a[:, :w // 2][:, ::-1]; return a
def inner(h, w, box, rail, corner):
    """1 біля рейок і в кутах, плавно 0 всередині; box = ліва, верхня, права, нижня рейка (None — немає)"""
    X, Y = np.meshgrid(np.arange(w), np.arange(h)); dx = np.minimum(X - box[0], box[2] - X); dy = np.full((h, w), 9999)
    if box[1] is not None: dy = np.minimum(dy, Y - box[1])
    if box[3] is not None: dy = np.minimum(dy, box[3] - Y)
    m = ((np.minimum(dx, dy) < rail) | ((dx < corner[0]) & (dy < corner[1]))).astype(np.float32)
    return cv2.blur(cv2.blur(m, (9, 9), borderType=cv2.BORDER_REPLICATE), (9, 9), borderType=cv2.BORDER_REPLICATE)
def outside(a, seeds, tol):
    """маска тла зовні: заливка від країв"""
    k = 3; b = cv2.bilateralFilter(cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC), 7, 18, 5); m = np.zeros((b.shape[0] + 2, b.shape[1] + 2), np.uint8)
    for x, y in seeds: cv2.floodFill(b, m, (x * k, y * k), 0, (tol,) * 3, (tol,) * 3, 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
    m = cv2.dilate(m[1:-1, 1:-1], np.ones((3, 3), np.uint8)); return cv2.resize(m, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

# --- вікно меню
M = rd(os.path.join(SRC, 'lobby_more_menu_draft_a.png'))[..., :3]; x0, x1 = 36, 828
def piece(y0, y1, seeds, top, bot):
    a = M[y0:y1, x0:x1].copy(); s = mirror(a)
    if top is not None: s[:, 330:462] = a[:, 330:462]                # герб не віддзеркалюємо
    h, w = s.shape[:2]; o = 1 - outside(s, [(x, y) for x, y in seeds] + [(w - 1 - x, y) for x, y in seeds], 3)
    i = inner(h, w, (12, top, w - 13, bot), 14, (56, 50))
    if top is not None:                                             # навколо герба лишаємо пергамент концепту з плавним краєм
        X, Y = np.meshgrid(np.arange(w), np.arange(h)); i = np.maximum(i, np.clip((1 - ((X - w / 2) / 135) ** 2 - ((Y - 70) / 92) ** 2) * 5, 0, 1))
    q = s.astype(np.int32); grey = (q.max(2) - q.min(2) < 22) & (q.max(2) > 34) & (q.max(2) < 120)      # просвіти старого тла в ажурних кутах
    grey = cv2.dilate(grey.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; grey[:, 70:-70] = False; s[grey] = np.minimum(s[grey], (20, 27, 36))
    f = s.astype(np.float32); v = f.max(2); sat = (v - f.min(2)) / np.maximum(v, 1); k = np.clip((v - 140) / 40, 0, 1) * np.clip((.55 - sat) / .12, 0, 1)
    k = cv2.GaussianBlur(k, (5, 5), 0) * (i < 2); ref = rd(os.path.join(D, 'parchment.webp'))[..., :3].reshape(-1, 3).mean(0); cur = f[k > .9].mean(0)       # пергамент концепту -> тон нашого
    s = np.clip(f * (1 + (ref / cur - 1) * k[..., None]), 0, 255)
    return s, o * i
T, B = (236, 396), (1556, 1630)
s, m = piece(*T, [(0, 0), (150, 20), (300, 30), (0, 60), (1, 150), (330, 5)], 95, None); m[-14:] *= np.linspace(1, 0, 14)[:, None]; save('win_t', rgba(s, m * 255))
s, m = piece(*B, [(0, 5), (0, 73), (200, 73), (390, 73)], None, 61); m[:14] *= np.linspace(0, 1, 14)[:, None]; save('win_b', rgba(s, m * 255))
s, m = piece(800, 1100, [(0, 5), (0, 150), (0, 295)], None, None); save('win_m', rgba(s, m * 255))

# --- панель колоди
F = rd(os.path.join(SRC, 'forge_decksum_draft_b.png'))[..., :3]; a0, a1 = 14, 850; w = a1 - a0; c = lambda p: [(x - a0, y) for x, y in p]
L = c([(38, 330.5), (35, 338), (30, 345), (24, 349), (17.5, 351), (17.5, 868), (25, 871), (31, 876), (36, 883), (39, 889.5)])
def fg(y0, y1, top, bot):
    s = mirror(F[y0:y1, a0:a1].copy()); p = L + [(w - x, y) for x, y in L[::-1]]
    return s, poly(y1 - y0, w, [(x, y - y0) for x, y in p]) * inner(y1 - y0, w, (3, top, w - 4, bot), 16, (64, 46))
s, m = fg(328, 382, 2, None); m[-10:] *= np.linspace(1, 0, 10)[:, None]; save('fg_t', rgba(s, m))
s, m = fg(843, 892, None, 46); m[:10] *= np.linspace(0, 1, 10)[:, None]; save('fg_b', rgba(s, m))
s, m = fg(420, 800, None, None); save('fg_m', rgba(s, m))

# --- фільтри вартості
def chip(n, a, box):
    k = np.zeros(a.shape[:2], np.uint8); k[box[1]:box[3], box[0]:box[2]] = 255; h, w = k.shape
    a = cv2.inpaint(a, k, 7, cv2.INPAINT_TELEA); nz = np.random.default_rng(3).normal(0, 3, (h, w)); nz = cv2.GaussianBlur(nz, (3, 3), 0) * 1.6; a = a + (nz * (k > 0))[..., None]
    save(n, rgba(a, poly(h, w, [(1, 22), (21, .5), (w - 21, .5), (w - 1, 22), (w - 1, 69), (w - 21, h - .5), (21, h - .5), (1, 69)])))
chip('chip', F[1137:1229, 300:403].copy(), (34, 26, 68, 66)); s = F[1137:1229]
chip('chip_on', np.hstack([s[:, 26:78], s[:, 115:166]]).copy(), (38, 24, 66, 68))

# --- медальйони
R = 53; ys = dict(book=553, cap=675, idea=795, scroll=916, globe=1038, gear=1158, chart=1276)
g = cv2.cvtColor(M, cv2.COLOR_BGR2GRAY)
for n, y in ys.items():
    q = cv2.medianBlur(g[y - 75:y + 75, 100:250], 3); z = cv2.HoughCircles(q, cv2.HOUGH_GRADIENT, 1.2, 200, param1=120, param2=25, minRadius=46, maxRadius=56)[0][0]
    cx, cy = int(round(100 + z[0])), int(round(y - 75 + z[1])); s = M[cy - R - 3:cy + R + 3, cx - R - 3:cx + R + 3].copy(); h = len(s)
    if n == 'scroll':                                               # печатка лежить на медальйоні: знімаємо її, праворуч — віддзеркалена ліва частина
        X, Y = np.meshgrid(np.arange(h), np.arange(h)); k = poly(h, h, cv2.ellipse2Poly((84, 85), (21, 21), 0, 0, 360, 8)) / 255; k = cv2.blur(k, (3, 3))[..., None]
        s = s * (1 - k) + s[:, ::-1] * k
    save('med_' + n, rgba(s, poly(h, h, cv2.ellipse2Poly((h * 4 // 2, h * 4 // 2), (R * 4 - 6, R * 4 - 6), 0, 0, 360, 2) / 4.)))
    if n == 'scroll': s = M[cy + 9:cy + 49, cx + 8:cx + 48]; save('seal_new', rgba(s, poly(40, 40, cv2.ellipse2Poly((80, 80), (73, 73), 0, 0, 360, 4) / 4.)))

# --- прозорі кути рядків
P = os.path.join(U, 'lobby')
for n in ('aurelia', 'mortessa', 'feron', 'selestor', 'kaliksar'):
    a = rd(os.path.join(P, f'row_{n}.webp')); h, w = a.shape[:2]
    if a.shape[2] == 4 and a[0, 0, 3] == 0: continue
    save('row_' + n, rgba(a, poly(h, w, [(1.5, 13), (14, 1), (w - 14, 1), (w - 2, 13), (w - 2, h - 13.5), (w - 14, h - 2), (14, h - 2), (1.5, h - 13.5)])), P)
a = rd(os.path.join(P, 'bar_wait.webp')); h, w = a.shape[:2]
if not (a.shape[2] == 4 and a[0, 0, 3] == 0):
    q = [(1.5, 16), (8, 13), (12, 8), (14, 2)]; q = q + [(w - x, y) for x, y in q[::-1]]; r = [(1.5, h - 17), (8, h - 14), (12, h - 10), (14, h - 3.5)]
    save('bar_wait', rgba(a, poly(h, w, q + [(w - x, y) for x, y in r] + r[::-1])), P)
a = rd(os.path.join(P, 'bar_player.webp'))
if not (a.shape[2] == 4 and a[0, 0, 3] == 0):
    h, w = a.shape[:2]; o = outside(a[..., :3].copy(), [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 1), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)], 5); save('bar_player', rgba(a, (1 - o) * 255), P)
a = rd(os.path.join(P, 'foot_orn.webp'))
if a.shape[2] == 3 or a[0, 0, 3] > 0:
    h, w = a.shape[:2]; m = np.full((h, w), 255, np.float32); m[:9] = np.linspace(0, 255, 9)[:, None]; save('foot_orn', rgba(a, m), P)
# --- сміття в іконках: лишаємо головну деталь і великі шматки поруч
for n in ('scroll', 'cap'):
    p = os.path.join(U, 'icons'); a = rd(os.path.join(p, n + '.webp')); c_, l, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 20).astype(np.uint8)); big = st[1:, 4].max()
    for i in range(1, c_):
        if st[i, 4] < big * .2: a[l == i] = 0
    ys_, xs_ = np.where(a[..., 3] > 20); a = a[ys_.min():ys_.max() + 1, xs_.min():xs_.max() + 1]; save(n, a, p)
