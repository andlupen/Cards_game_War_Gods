# -*- coding: utf-8 -*-
"""Екран підключення: деталі з концепту ui_connecting_draft_a.png → static/ui/menu/ld_*.webp
ld_dim — медальйон із погаслими знаками богів, ld_lit — той самий, усі знаки світяться (сектори вмикає CSS);
ld_bar — порожня смуга, ld_fill — золото, ld_dia — ромб-бігунок.     python online/tools/make_connect.py ../assets/images/ui_connecting_draft_a.png"""
import sys, os, cv2, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'ui', 'menu'); I = cv2.imread(sys.argv[1])
def save(n, a, m): cv2.imencode('.webp', np.dstack([np.clip(a, 0, 255), np.clip(m, 0, 1) * 255]).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])[1].tofile(os.path.join(D, n + '.webp')); print(n, a.shape[1], a.shape[0])
def poly(w, h, p, k=8):
    m = np.zeros((h * k, w * k), np.uint8); cv2.fillPoly(m, [np.int32(np.array(p, float) * k)], 255); return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA) / 255.
bl = lambda m, s: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
# ---- медальйон
x0, y0, w, h = 241, 1107, 384, 380; a = I[y0:y0 + h, x0:x0 + w].astype(np.float32); cx, cy = 433.5 - x0, 1296.5 - y0
Y, X = np.mgrid[:h, :w]; disk = np.clip(1 - (np.hypot((X + .5 - cx) / 190.5, (Y + .5 - cy) / 187.5) - 1) * 188 + .0, 0, 1)
P = lambda x, y: ((x / 2 + 230) - x0, (y / 2 + 1095) - y0)                                  # координати збільшеного вдвічі фрагмента
ray = [P(190, 120), P(627, 120), P(755, 515), P(406, 772), P(62, 515)]                    # перегородки за годинником; сектор i — між ray[i] і ray[i+1] (0 — сонце)
def seg(i):
    p, q = ray[i], ray[(i + 1) % 5]; f = lambda r, s: (cx + (r[0] - cx) * s, cy + (r[1] - cy) * s); mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.int32([(cx, cy), f(p, 1.5), f(mid, 2.5), f(q, 1.5)])], 1)
    r = np.hypot((X - cx) / 190.5, (Y - cy) / 187.5); return (m > 0) & (r > .53) & (r < .945)
v = a.max(2); rb = a[..., 2] - a[..., 0]; dim, lit = a.copy(), a.copy(); BRZ = np.array([66, 108, 146], np.float32)
for i, (x1, y1, x2, y2) in enumerate([(318, 46, 498, 210), (588, 244, 748, 420), (488, 528, 662, 684), (144, 512, 324, 706), (64, 238, 220, 410)]):
    (x1, y1), (x2, y2) = P(x1, y1), P(x2, y2); box = (X > x1) & (X < x2) & (Y > y1) & (Y < y2); W = seg(i); soft = bl(W, 2)[..., None]
    if i in (0, 3):                                                                         # знак уже світиться: робимо погаслий
        s = bl((box & (a.mean(2) > (136 if i == 0 else 158))), .7); s = np.clip(s * 1.5 - .2, 0, 1); near = cv2.dilate((s > .1).astype(np.uint8), np.ones((15, 15), np.uint8))
        st = cv2.inpaint(a.astype(np.uint8), near, 7, cv2.INPAINT_TELEA).astype(np.float32); lum = st.mean(2, keepdims=True); g = bl(lum[..., 0], 26)[..., None]
        st = (lum / np.maximum(g, 1) * 44) * np.array([.70, .98, 1.04], np.float32) * .92; st += bl(np.random.default_rng(3).normal(0, 1, (h, w)), 1)[..., None] * 6
        sh = np.clip((a.mean(2) - 60) / 165, .45, 1.12)[..., None]; edge = np.clip(bl(s, 1.6) * 1.1, 0, 1)[..., None]
        new = st * (1 - edge * .35); new = new * (1 - s[..., None]) + BRZ * sh * s[..., None]; dim = dim * (1 - soft) + new * soft
    else:                                                                                   # погаслий: робимо, щоб світився
        s = np.clip((rb - 26) / 22, 0, 1) * np.clip((v - 66) / 24, 0, 1) * box; s = bl(s, .5)
        n, lb, stt, _ = cv2.connectedComponentsWithStats((s > .25).astype(np.uint8)); bad = np.isin(lb, [k for k in range(1, n) if stt[k, 4] < 7]); s[bad] = 0
        ramp = np.array([120, 214, 255], np.float32) * np.clip(.72 + (v - 80) / 190, .7, 1.15)[..., None]
        halo = (bl(s, 3) * .9 + bl(s, 9) * 1.1)[..., None] * np.array([20, 120, 215], np.float32)
        new = a * np.array([1.25, 1.62, 1.72], np.float32) + halo; new = new * (1 - s[..., None]) + ramp * s[..., None]; lit = lit * (1 - soft) + new * soft
for im in (dim, lit):                                                                       # випадкова блискітка праворуч від герба
    k = np.zeros((h, w), np.uint8); (p, q), (r, t) = P(536, 362), P(570, 408); k[int(q):int(t), int(p):int(r)] = 1; im[:] = cv2.inpaint(np.clip(im, 0, 255).astype(np.uint8), k, 4, cv2.INPAINT_TELEA)
save('ld_dim', dim, disk); save('ld_lit', lit, disk)
print('clip:', [tuple(round(100 * float(c), 1) for c in (r[0] / w, r[1] / h)) for r in ray], 'центр', round(100 * cx / w, 1), round(100 * cy / h, 1))
# ---- смуга
t = I[1597:1650, 433:779].astype(np.float32); H_ = t.shape[0]; b = np.hstack([t[:, ::-1], t]); W_ = b.shape[1]; e = 762 - 433 + 346; T = 777 - 433 + 346
save('ld_bar', b, poly(W_, H_, [(W_ - e, 2.5), (e, 2.5), (T, 25.5), (e, 50), (W_ - e, 50), (W_ - T, 25.5)]))
f = I[1607:1640, 118:348]; save('ld_fill', np.hstack([f, f[:, ::-1]]), np.ones((f.shape[0], 2 * f.shape[1])))
q = I[1591:1656, 352:406]; save('ld_dia', q, poly(54, 65, [(26.6, 1), (50, 32), (26.6, 63), (3.4, 32)]))
