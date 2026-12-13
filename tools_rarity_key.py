# -*- coding: utf-8 -*-
"""Рамки рідкостей v2 (13.12): вікно арту залите чистим кольором (пурпур / червоний / зелений) -> прозоре.
art/Рамки нові/{бог}_{рідкість}.webp -> ui_dzherela/rarity/{n}_{s}_raw.png -> frames/{n}_r{s}.png + json (розмітка заміряна автоматично)."""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

GOD = {'аурелія': 'yasna', 'каліксар': 'kaliksar', 'мортеса': 'morana', 'мортесса': 'morana', 'селестор': 'zoryan', 'ферон': 'vovkun'}
RAR = {'незвичайна': 'u', 'рідкісна': 'r', 'легендарна': 'l'}
ATK_FIX = {('vovkun', 'r'): [214, 2213], **{('bronze', r): [222, 2226] for r in 'curl'}}   # монету не знайшло кольором — як у незвичайної
KEY = {'zoryan': 'red', 'kaliksar': 'green'}   # інші — пурпур
W, H = 1728, 2420


def fill_from_edges(a, mask):
    """Заповнити маску кольорами сусідів, шарами від краю (простий inpaint)."""
    a = a.astype(float); m = mask.copy(); kern = np.ones((3, 3))
    while m.any():
        valid = (~m).astype(float)
        cnt = ndi.convolve(valid, kern, mode='constant')
        ring = m & (cnt > 0)
        if not ring.any(): break
        for ch in range(3):
            sm = ndi.convolve(a[..., ch] * valid, kern, mode='constant')
            a[..., ch][ring] = sm[ring] / cnt[ring]
        m &= ~ring
    return a.astype(np.uint8)


def clean_coin(a, cx, cy, R=104):
    """Меч навскіс через лице монети (нейтральні) — накрити лице чистим золотим диском; обідок і кінці меча лишаються."""
    a = a.astype(float); yy, xx = np.mgrid[:H, :W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    t = np.clip(np.sqrt((xx - cx + 35) ** 2 + (yy - cy + 40) ** 2) / (R * 1.6), 0, 1)[..., None]
    col = np.array([246, 214, 132.]) * (1 - t) + np.array([176, 124, 48.]) * t
    col += np.random.default_rng(1).normal(0, 4, col.shape)
    col *= (1 - np.clip((d - (R - 14)) / 14, 0, 1) * .25)[..., None]
    w = np.clip((R - d) / 6, 0, 1)[..., None]
    return (a * (1 - w) + col * w).clip(0, 255).astype(np.uint8)


def extend_for_coin(src, box, k=34):
    """Монета атаки звисає за нижній край карти (Мортесса, Аурелія): розтягнути нижню облямівку карти вниз,
    щоб монета (з шипами) вмістилася цілою. Повертає (зображення, нова рамка карти)."""
    x0, y0, x1, y1 = box
    s = np.array(src); si = s.astype(int); r, g, b = si[..., 0], si[..., 1], si[..., 2]
    yy, xx = np.mgrid[:s.shape[0], :s.shape[1]]
    gold = (r > 150) & (g > 110) & (b < 110) & (r - b > 70) & (xx < x0 + (x1 - x0) * .32) & (yy > y0 + (y1 - y0) * .8)
    lab, n = ndi.label(gold)
    if not n: return src, box
    i = np.argmax(ndi.sum(gold, lab, range(1, n + 1))) + 1
    ys, xs = np.where(lab == i)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    R = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 * 1.72        # лице -> обідок із шипами
    e = int(cy + R + 10 - y1)
    if e <= 0 or y1 + e > s.shape[0]: return src, box
    out = s.copy()
    # смуга облямівки [y1-k, y1) розтягується на [y1-k, y1+e); пікселі монети — з оригіналу
    strip = Image.fromarray(s[y1 - k:y1]).resize((s.shape[1], k + e), Image.LANCZOS)
    st = np.array(strip)
    coin = (((xx - cx) ** 2 + (yy - cy) ** 2 < R ** 2) & (si.max(2) > 75))[y1 - k:y1 + e]   # без темної тіні з тла
    coin = ndi.binary_opening(coin, iterations=2)
    seg = out[y1 - k:y1 + e]
    seg[~coin] = st[~coin]
    out[y1 - k:y1 + e] = seg
    return Image.fromarray(out), (x0, y0, x1, y1 + e)


def card_box(a):
    s = a.sum(2).astype(float)
    r = s[:, 400:1260].mean(1); c = s[800:1700, :].mean(0)
    def edge(p, rev=False):
        p = p[::-1] if rev else p
        base = np.median(p[:10])
        for i, v in enumerate(p):
            if abs(v - base) > 60: return i
        return 0
    return edge(c), edge(r), len(c) - edge(c, True), len(r) - edge(r, True)


def keyness(a, key):
    r, g, b = [a[..., i].astype(float) for i in range(3)]
    if key == 'red':   k = r - np.maximum(g, b)
    elif key == 'green': k = g - np.maximum(r, b)
    else:              k = np.minimum(r, b) - g
    return k


def measure(a, win):
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    yy, xx = np.mgrid[:H, :W]
    def big(m):
        lab, k = ndi.label(m)
        if not k: return None
        i = np.argmax(ndi.sum(m, lab, range(1, k + 1))) + 1
        ys, xs = np.where(lab == i)
        return [int(xs.mean()), int(ys.mean())], [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    parch = (r > 180) & (g > 160) & (b > 110) & (r - b > 25) & (r - b < 100)
    gem = big((b > r + 60) & (b > g + 25) & (xx < 600) & (yy < 600))[0]
    sh = big((g > r + 50) & (g > b + 40) & (g > 120) & (xx > 1150) & (yy > 1850))[0]
    at = big((r > 170) & (g > 130) & (b < 110) & (r - b > 90) & (xx < 450) & (yy > 2050))
    if at is None or at[1][2] - at[1][0] < 120:          # бронзовий жетон Каліксара — світлий пергамент усередині
        at = big(parch & (xx < 400) & (yy > 2090))
    ys, xs = np.where(win); art = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    bx = big(parch & (yy < art[1]) & (xx > 300))[1]
    tb = big(parch & (yy > art[3] + 120) & (yy < 2250))[1]
    return dict(art=art, gem=gem, banner=[bx[0], bx[2], (bx[1] + bx[3]) // 2],
                typebar=[art[0] + 120, art[2] - 120, (art[3] + tb[1]) // 2 - 10],
                text=[tb[0] + 70, tb[1] + 45, tb[2] - 60, tb[3] - 40], atk=at[0], shield=sh)


def build(f, n, s, box=None):
    im = Image.open(f).convert('RGB'); x0, y0, x1, y1 = box or card_box(np.array(im))
    im, (x0, y0, x1, y1) = extend_for_coin(im, (x0, y0, x1, y1))
    raw = im.crop((x0 + 2, y0 + 2, x1 - 2, y1 - 2)).resize((W, H), Image.LANCZOS)
    raw.save(f'ui_dzherela/rarity/{n}_{s}_raw.png')
    a = np.array(raw)
    k = keyness(a, KEY.get(n, 'magenta'))
    m = k > 90
    lab, _ = ndi.label(m); win = lab == lab[int(H * .33), W // 2]
    win = ndi.binary_fill_holes(win)
    soft = np.clip((90 - k) / 70, 0, 1)                  # краї: напівпрозоре за «кольоровістю»
    al = np.full((H, W), 1.0)
    band = ndi.binary_dilation(win, iterations=6)
    al[band] = soft[band]
    al[ndi.binary_dilation(win, iterations=2)] = 0         # пару пікселів під рамкою — без кольорової облямівки
    # залишки заливки в кишенях орнаменту біля вікна — зафарбувати кольором рамки довкола
    near = ndi.binary_dilation(win, iterations=160) & ~band
    stray = ndi.binary_dilation((k > 110) & near, iterations=3)
    if stray.any():
        try:
            import cv2
            a = cv2.inpaint(np.ascontiguousarray(a), stray.astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA)
        except ImportError:
            a = fill_from_edges(a, stray)
    if n == 'bronze': a = clean_coin(a, *ATK_FIX[(n, s)])
    # прибрати кольоровий відсвіт на краю
    rgb = a.astype(float); edge = band & (al > 0)
    if KEY.get(n) == 'red':     rgb[..., 0][edge] = np.minimum(rgb[..., 0], np.maximum(rgb[..., 1], rgb[..., 2]) + 30)[edge]
    elif KEY.get(n) == 'green': rgb[..., 1][edge] = np.minimum(rgb[..., 1], np.maximum(rgb[..., 0], rgb[..., 2]) + 30)[edge]
    else:
        lim = rgb[..., 1] + 30
        for ch in (0, 2): rgb[..., ch][edge] = np.minimum(rgb[..., ch], lim)[edge]
    cm = Image.new('L', (W, H), 0); ImageDraw.Draw(cm).rounded_rectangle((2, 2, W - 3, H - 3), 52, fill=255)
    al = np.minimum(al * 255, np.array(cm, float))
    Image.fromarray(np.dstack([rgb.clip(0, 255).astype(np.uint8), al.astype(np.uint8)]), 'RGBA').save(f'frames/{n}_r{s}.png', optimize=True)
    z = measure(a, win); z.update(W=W, H=H, gen=True)
    if (n, s) in ATK_FIX: z['atk'] = ATK_FIX[(n, s)]
    if (n, s) == ('bronze', 'l'): z['text'] = [z['text'][0] + 45, z['text'][1], z['text'][2] - 45, z['text'][3]]   # золоті кути заходять на пергамент
    json.dump(z, open(f'frames/{n}_r{s}.json', 'w'))
    return (x0, y0, x1, y1), z


if __name__ == '__main__':
    only = sys.argv[1:]
    for f in sorted(glob.glob('art/Рамки нові/*.webp')):
        base = os.path.splitext(os.path.basename(f))[0].lower()
        if '_' not in base: continue
        g, r = base.split('_', 1)
        if g in GOD and r in RAR and (not only or GOD[g] in only):
            print(GOD[g], RAR[r], *build(f, GOD[g], RAR[r]))
