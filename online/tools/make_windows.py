"""Деталі вікон і бою з концептів ui_tutorial/ui_rules/ui_battle_draft_a -> static/ui/plates/ (без тексту, прозоре тло).
    python online/tools/make_windows.py ../assets/images
ww_t/_m/_b   рамка вікна з медальйоном угорі;  med_0 порожній медальйон;  win_x хрестик
wr_*, wg_*   кнопки темно-червона й зелена (краї з орнаментом);  wrw_* червона з гілками лавра
gt_*         значки вкладок правил;  gm_target;  dia_on/dia_off/dia_li ромби
hud_l/_m/_r  панель гравця;  por_ring обідок портрета;  bt_* круглі кнопки;  ban_* «Ваш хід»;  end_turn «Кінець ходу»;  hex_cost"""
import os, sys
import cv2
import numpy as np
SRC = sys.argv[1]; U = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'ui'); D = os.path.join(U, 'plates')
rd = lambda p: cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
R, T, B = (rd(os.path.join(SRC, f'ui_{n}_draft_a.png'))[..., :3] for n in ('rules', 'tutorial', 'battle'))
RNG = np.random.default_rng(5)
def save(n, a, d=D):
    ok, b = cv2.imencode('.webp', np.clip(a, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95]); b.tofile(os.path.join(d, n + '.webp')); print(n, a.shape[1], a.shape[0])
rgba = lambda a, m: np.dstack([a[..., :3].astype(np.float32), m * 255])
def poly(h, w, pts, k=4):
    m = np.zeros((h * k, w * k), np.uint8); cv2.fillPoly(m, [np.int32(np.array(pts, float) * k)], 255)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def disc(h, w, cx, cy, r):
    Y, X = np.mgrid[:h, :w]; return np.clip(r + .5 - np.hypot(X + .5 - cx, Y + .5 - cy), 0, 1).astype(np.float32)
mirror = lambda a: a[:, ::-1].copy()
def fill(a, m, noise=3.):
    """прибрати напис або символ: м'яке заповнення + зерно, як у сусідньої поверхні"""
    k = (m > 0).astype(np.uint8) * 255; b = cv2.inpaint(a, k, 9, cv2.INPAINT_TELEA).astype(np.float32); s = cv2.GaussianBlur(b, (0, 0), 7); z = cv2.GaussianBlur(k, (0, 0), 3)[..., None] / 255.
    g = cv2.GaussianBlur(RNG.normal(0, 1, a.shape[:2]), (0, 0), 1.1); g = g / g.std() * noise
    out = b * (1 - z) + s * z + (g * (k > 0))[..., None]; return np.where(k[..., None] > 0, out, a).clip(0, 255).astype(np.uint8)
def bright(a, t, grow=5):
    """маска світлого напису на темному"""
    return cv2.dilate((a.max(2) > t).astype(np.uint8), np.ones((grow, grow), np.uint8))
def three(n, l, m, r, F=14):
    """лівий край, середина, правий край; перекриття F пікселів з плавним переходом"""
    for s, a in (('l', l), ('r', r)):
        k = np.ones(a.shape[1], np.float32); k[-F:] = np.linspace(1, 0, F); a = a.astype(np.float32); a[..., 3] *= (k if s == 'l' else k[::-1])[None]; save(f'{n}_{s}', a)
    save(n + '_m', m); print('   край/висота = %.3f' % (l.shape[1] / l.shape[0]))

# ---------- рамка вікна
x0, x1 = 24, 840; W = x1 - x0; MC = (434.5 - x0, 460.5)
def frame(y0, y1, top=None, bot=None):
    a = T[y0:y1, x0:x1].copy(); c = W // 2; a[:, W - c:] = mirror(a[:, :c]); h = y1 - y0; f = a.astype(np.float32); v = f.max(2); X, Y = np.meshgrid(np.arange(W), np.arange(h))
    dx = np.minimum(X, W - 1 - X)                                   # відстань від зовнішнього краю
    keep = dx < 25                                                  # бічна рейка
    if top is not None: keep |= (Y < top - y0 + 14) | ((dx < 74) & (Y < top - y0 + 88))
    if bot is not None: keep |= (Y > bot - y0 - 16) | ((dx < 74) & (Y > bot - y0 - 72))
    k = keep.astype(np.float32)
    k = cv2.blur(cv2.blur(k, (9, 9), borderType=cv2.BORDER_REPLICATE), (9, 9), borderType=cv2.BORDER_REPLICATE)
    par = np.clip((v - 168) / 30, 0, 1) * np.clip((.56 - (v - f.min(2)) / np.maximum(v, 1)) / .1, 0, 1)      # пергамент концепту
    ref = rd(os.path.join(D, 'parchment.webp'))[..., :3].reshape(-1, 3).mean(0); cur = f[par > .95].mean(0); f = f * (1 + (ref / cur - 1) * par[..., None])
    sat = v - a.min(2); met = np.maximum(np.clip((v - 46) / 26, 0, 1), np.clip((sat - 20) / 16, 0, 1) * np.clip((v - 34) / 14, 0, 1))                # метал проти темного тла
    ins = (dx > 16) if top is None and bot is None else (dx > 16) & ((Y > top - y0 + 4) if top is not None else (Y < bot - y0 - 4))
    al = np.where(ins, 1, cv2.GaussianBlur(met.astype(np.float32), (3, 3), 0)); return f, al * k
f, m = frame(366, 566, top=468)
Y, X = np.mgrid[:f.shape[0], :W]; e = np.hypot(X - MC[0], Y + 366 - MC[1])                                  # гілки й медальйон посередині
near = (np.abs(X - MC[0]) < 152) & (Y + 366 < 536); a = T[366:566, x0:x1].astype(np.float32); v = a.max(2); s = (v - a.min(2)) / np.maximum(v, 1)
leaf = np.clip((v - 46) / 26, 0, 1); in_par = Y + 366 > 474; gold = np.clip((s - .44) / .12, 0, 1) + np.clip((150 - v) / 30, 0, 1)
leaf = np.where(in_par, np.clip(gold, 0, 1), leaf); leaf = cv2.GaussianBlur(leaf.astype(np.float32), (3, 3), 0) * near
m = np.where(near & ~in_par, np.maximum(m, leaf), np.where(near, np.maximum(m, leaf), m)); f = np.where(near[..., None], a, f)
depar = lambda f, m, ys: m * (1 - cv2.GaussianBlur((ys & (f.min(2) > 138) & ((f.max(2) - f.min(2)) < 92)).astype(np.float32), (5, 5), 0))      # рештки пергаменту в кутах: своє тло вікна видно крізь рамку
m = depar(f, m, (Y > 106) & (np.minimum(X, W - 1 - X) > 22) & ~near)
hole = np.clip(e - 89, 0, 1); m = m * hole; m[-14:] *= np.linspace(1, 0, 14)[:, None]; save('ww_t', rgba(f, m))        # медальйон — окремою картинкою поверх
f, m = frame(1290, 1384, bot=1366); Yb, Xb = np.mgrid[:f.shape[0], :W]; m = depar(f, m, (Yb < 66) & (np.minimum(Xb, W - 1 - Xb) > 22)); m[:14] *= np.linspace(0, 1, 14)[:, None]; save('ww_b', rgba(f, m))
f, m = frame(700, 1000); save('ww_m', rgba(f, m))
# порожній медальйон
r = 92; cx, cy = 434, 460; a = T[cy - r:cy + r, cx - r:cx + r].copy(); d = disc(2 * r, 2 * r, r + .5, r + .5, 74)
g = a.astype(np.int32); k = ((g[..., 2] > 62) & (d > .5)).astype(np.uint8); k = cv2.dilate(cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)), np.ones((9, 9), np.uint8)) * (d > .5)
a = fill(a, k, 2.2); save('med_0', rgba(a, disc(2 * r, 2 * r, r + .5, r + .5, 88.5)))
# хрестик
def circ(src, cx, cy, r, rr, n): a = src[cy - r:cy + r, cx - r:cx + r]; save(n, rgba(a, disc(2 * r, 2 * r, r + .5, r + .5, rr)))
def ring(src, cx, cy, r0, r1):
    q = cv2.medianBlur(cv2.cvtColor(src[cy - 60:cy + 60, cx - 60:cx + 60], cv2.COLOR_BGR2GRAY), 3); z = cv2.HoughCircles(q, cv2.HOUGH_GRADIENT, 1.2, 200, param1=110, param2=20, minRadius=r0, maxRadius=r1)[0][0]
    print('   коло', cx - 60 + z[0], cy - 60 + z[1], z[2]); return int(round(cx - 60 + z[0])), int(round(cy - 60 + z[1])), float(z[2])
for s, n, x, y, lo, hi in ((R, 'win_x', 791, 85, 38, 46), (R, 'gm_target', 90, 437, 38, 46), (B, 'bt_log', 617, 615, 35, 44), (B, 'bt_emo', 711, 615, 35, 44), (B, 'bt_menu', 803, 615, 35, 44)):
    x, y, q = ring(s, x, y, lo, hi); q = max(q, 40.6); circ(s, x, y, 48, q + .5, n)

# ---------- кнопки
OCT = lambda w, h, c, o=0.: [(c, o), (w - c, o), (w - o, c), (w - o, h - c), (w - c, h - o), (c, h - o), (o, h - c), (o, c)]
def plate(src, x0, y0, x1, y1, cut, cap, clean, n, sym=True):
    a = src[y0:y1, x0:x1].copy(); h, w = a.shape[:2]; al = poly(h, w, OCT(w, h, cut, .6)); p = rgba(a, al); F = 14; l = p[:, :cap]; r_ = p[:, ::-1][:, :cap][:, ::-1] if not sym else l[:, ::-1]
    c0, c1 = clean; mid = p[:, c0 - x0:c1 - x0]; three(n, l, np.hstack([mid, mid[:, ::-1]]), r_)
plate(T, 95, 1126, 771, 1234, 27, 60, (245, 370), 'wr'); plate(T, 95, 1126, 771, 1234, 27, 142, (245, 370), 'wrw'); plate(R, 48, 1671, 814, 1773, 25, 62, (120, 340), 'wg')

# ті самі краї без гілочок — для довгих написів, щоб текст не лягав на орнамент
for n in ('wr', 'wg'):
    for k in 'lr':
        c = rd(os.path.join(D, f'{n}_{k}.webp')).astype(np.float32); md = rd(os.path.join(D, n + '_m.webp')); h, w = c.shape[:2]; c = c if k == 'l' else c[:, ::-1].copy()
        i = h * .165; m = poly(h, w + 40, OCT(w + 300, h, 27, i), 4)[:, :w]; m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
        c[..., :3] = c[..., :3] * (1 - m) + md[:, 20:20 + w, :3] * m; save(f'{n}p_{k}', c if k == 'l' else c[:, ::-1])

# ---------- значки вкладок
for n, x, y in (('book', 95, 238), ('swords', 360, 238), ('shield', 620, 238), ('star', 95, 328), ('temple', 360, 328), ('gear', 619, 328)):
    q = 25 if n == 'book' else 29; a = R[y - q:y + q, x - q:x + q].astype(np.float32); v = a.max(2); al = np.clip((v - 84) / 60, 0, 1); lab = cv2.connectedComponentsWithStats((al > .25).astype(np.uint8)); big = lab[2][1:, 4].max()
    for i in range(1, lab[0]):
        if lab[2][i, 4] < big * .12: al[lab[1] == i] = 0
    ys, xs = np.where(al > .2); b = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1); save('gt_' + n, rgba(np.maximum(a, np.array([70, 130, 175]) * .9)[b], al[b]))
# ---------- ромби
def dia(src, cx, cy, r, n, hollow=0):
    a = src[cy - r:cy + r, cx - r:cx + r]; h = 2 * r; al = poly(h, h, [(r + .5, 1), (h - 1, r + .5), (r + .5, h - 1), (1, r + .5)])
    if hollow: al *= 1 - poly(h, h, [(r + .5, 1 + hollow), (h - 1 - hollow, r + .5), (r + .5, h - 1 - hollow), (1 + hollow, r + .5)])
    save(n, rgba(a, al))
dia(T, 252, 1062, 23, 'dia_on'); dia(T, 312, 1062, 23, 'dia_off', 10); dia(R, 120, 723, 13, 'dia_li')

# ---------- бій: панель
y0, y1 = 16, 184; a = B[y0:y1].copy(); h = y1 - y0; px0, px1 = 13, 850; w = px1 - px0; a = a[:, px0:px1]
al = poly(h, w, [(44, 1), (w - 44, 1), (w - 1.5, 43), (w - 1.5, h - 46), (w - 42, h - 2), (44, h - 2), (1.5, h - 46), (1.5, 43)])
p = rgba(a, al); rr = p[:, w - 160:]; l = p[:, ::-1][:, :160].copy(); tex = p[:, 470:630].copy()                     # лівий край — дзеркало правого без гілки
k = np.zeros((h, 160), np.float32); k[16:h - 16, 22:] = 1; k = cv2.GaussianBlur(k, (0, 0), 4)[..., None]; l[..., :3] = l[..., :3] * (1 - k[..., :1]) + tex[..., :3] * k
m_ = p[:, 484:660]; three('hud', l, np.hstack([m_, m_[:, ::-1]]), rr)
# обідок портрета: ліва половина ціла, праву закриває камінь — віддзеркалюємо
cx, cy, q = 93, 97, 80; s = B[cy - q:cy + q, cx - q:cx + q].copy(); s[:, q:] = mirror(s[:, :q]); Y, X = np.mgrid[:2 * q, :2 * q]; e = np.hypot(X - q + .5, Y - q + .5); prof = [s[(e > i) & (e < i + 1)].max(1).mean() for i in range(50, 78)]; print('   обідок', [int(i) for i in prof])
save('por_ring', rgba(s, np.clip(e - 57.5, 0, 1) * np.clip(69.5 - e, 0, 1)))
# «Ваш хід» і «Кінець ходу»
def clean(x0, y0, x1, y1, tx, cut, t=118):
    a = B[y0:y1, x0:x1].copy(); h, w = a.shape[:2]; k = np.zeros((h, w), np.uint8); k[tx[1]:tx[3], tx[0]:tx[2]] = bright(a[tx[1]:tx[3], tx[0]:tx[2]], t, 9); return rgba(fill(a, k, 2.5), poly(h, w, OCT(w, h, cut, 1)))
p = clean(197, 728, 668, 883, (128, 36, 344, 112), 35); three('ban', p[:, :136], p[:, 142:330], p[:, -136:])
e = clean(593, 1104, 850, 1246, (66, 22, 196, 126), 35, 96); n = e.shape[1] // 2; e[:, -n:] = e[:, :n][:, ::-1]; save('end_turn', e)   # правий вінок — дзеркало лівого: свій зачепила чистка напису
# шестикутник ціни сили
q = 27; cx, cy = 559, 1132; a = B[cy - q:cy + q, cx - q:cx + q].copy(); k = np.zeros((2 * q, 2 * q), np.uint8); k[14:40, 17:38] = 1; a = fill(a, k, 2); save('hex_cost', rgba(a, poly(2 * q, 2 * q, [(q, 1), (2 * q - 4, 14), (2 * q - 4, 40), (q, 2 * q - 1), (4, 40), (4, 14)])))
# сміття під іконками
for n in ('mute', 'sound', 'save'):
    p_ = os.path.join(U, 'icons'); a = rd(os.path.join(p_, n + '.webp')); c_, l, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 20).astype(np.uint8))
    for i in range(1, c_):
        if st[i, 1] + st[i, 3] >= a.shape[0] - 1 and st[i, 4] < st[1:, 4].max() * .3: a[l == i] = 0
    ys, xs = np.where(a[..., 3] > 20); save(n, a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], p_)
