# -*- coding: utf-8 -*-
"""Рамки рідкостей із генерацій (ui_dzherela/rarity/*_raw.png) -> frames/{бог}_r{c,u,r,l}.png + json.
Вікно ілюстрації стає прозорим (сяйво лишається напівпрозорим), кути карти — прозорі, зірку звичайної прибрано."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

SRC = 'ui_dzherela/rarity'
# заміри на 1728×2420 (однакові для 4 рідкостей бога): самоцвіт, стрічка вгорі, планка під вікном, текст, атака, здоров'я, зірка
LAYOUT = {
    'vovkun':   dict(gem=[250, 250], banner=[470, 1480, 210], typebar=[300, 1400, 1436], text=[260, 1640, 1480, 2120], atk=[210, 2220], shield=[1520, 2210], star=[866, 374]),
    'yasna':    dict(gem=[210, 210], banner=[440, 1520, 200], typebar=[300, 1440, 1460], text=[240, 1650, 1520, 2150], atk=[190, 2240], shield=[1540, 2230], star=[864, 344]),
    'morana':   dict(gem=[210, 210], banner=[470, 1560, 190], typebar=[300, 1450, 1440], text=[240, 1630, 1500, 2130], atk=[170, 2240], shield=[1520, 2240], star=[860, 360]),
    'zoryan':   dict(gem=[240, 260], banner=[440, 1500, 262], typebar=[400, 1360, 1450], text=[260, 1620, 1480, 2120], atk=[230, 2220], shield=[1500, 2210], star=[860, 420]),
    'kaliksar': dict(gem=[256, 270], banner=[490, 1500, 270], typebar=[380, 1400, 1480], text=[250, 1640, 1480, 2160], atk=[220, 2230], shield=[1510, 2220], star=[860, 440]),
}


PRIOR = {'vovkun': [179, 298, 1527, 1319], 'yasna': [218, 373, 1505, 1307], 'morana': [167, 359, 1561, 1337],
         'zoryan': [184, 399, 1543, 1341], 'kaliksar': [193, 439, 1531, 1361]}

# звичайні рамки v2 (13.12, без таблички над вікном): своя розмітка й межі вікна
LAYOUT_C = {
    'vovkun': {"gem": [244, 268], "banner": [493, 1473, 228], "typebar": [215, 1394, 1446], "text": [290, 1639, 1437, 2116], "atk": [214, 2201], "shield": [1510, 2194]},
    'yasna': {"gem": [209, 246], "banner": [397, 1570, 233], "typebar": [301, 1420, 1431], "text": [228, 1614, 1504, 2114], "atk": [192, 2217], "shield": [1545, 2173]},
    'morana': {"gem": [200, 219], "banner": [419, 1517, 196], "typebar": [286, 1439, 1433], "text": [248, 1613, 1491, 2134], "atk": [153, 2272], "shield": [1551, 2197]},
    'zoryan': {"gem": [247, 271], "banner": [458, 1512, 253], "typebar": [302, 1429, 1448], "text": [265, 1621, 1482, 2123], "atk": [225, 2216], "shield": [1500, 2200]},
    'kaliksar': {"gem": [263, 274], "banner": [467, 1492, 258], "typebar": [326, 1416, 1429], "text": [286, 1602, 1472, 2145], "atk": [232, 2200], "shield": [1526, 2162]},
}
PRIOR_C = {"vovkun": [200, 400, 1510, 1325], "yasna": [181, 366, 1540, 1314], "morana": [166, 352, 1559, 1318], "zoryan": [182, 399, 1549, 1340], "kaliksar": [206, 435, 1536, 1321]}


def erase_star(a, cx, cy, r=46):
    """Прибрати зірку з таблички: рядки в межах зірки — лінійна інтерполяція між лівим і правим краєм."""
    for yy in range(cy - r, cy + r):
        L, R = a[yy, cx - r - 6].astype(float), a[yy, cx + r + 6].astype(float)
        for xx in range(cx - r, cx + r):
            t = (xx - (cx - r - 6)) / (2 * r + 12)
            a[yy, xx] = (L * (1 - t) + R * t).astype(a.dtype)


def build(n, suf):
    im = Image.open(f'{SRC}/{n}_{suf}_raw.png').convert('RGB')
    a = np.array(im)
    lay, pri = (LAYOUT_C[n], PRIOR_C[n]) if suf == 'c' else (LAYOUT[n], PRIOR[n])
    g = a.max(2).astype(float)
    W, H = 1728, 2420
    dark = g < 38
    # вікно не виходить за межі вікна рідкісної рамки (+25 px): темні частини рамки не «протікають»
    px0, py0, px1, py1 = pri; clip = np.zeros_like(dark); mg = 4 if suf == 'c' else 25; clip[py0 - mg:py1 + mg, px0 - mg:px1 + mg] = True
    dark &= clip
    lab, _ = ndi.label(dark)
    win = lab == lab[int(H * .33), W // 2]
    win = ndi.binary_fill_holes(win)
    win = ndi.binary_opening(win, iterations=12)
    lab2, _ = ndi.label(win); win = lab2 == lab2[int(H * .33), W // 2]
    ys, xs = np.where(win)
    art = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    zone = ndi.binary_dilation(win, iterations=10)
    al = np.full((H, W), 255.0)
    soft = np.clip((g - 30) / 110, 0, 1) * 255
    al[zone] = soft[zone]
    al[win] = np.minimum(al[win], soft[win])
    # заокруглені кути карти
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((2, 2, W - 3, H - 3), 52, fill=255)
    al = np.minimum(al, np.array(m, float))
    out = Image.fromarray(np.dstack([a, al.astype(np.uint8)]), 'RGBA')
    out.save(f'frames/{n}_r{suf}.png', optimize=True)
    L = lay
    z = {'W': W, 'H': H, 'art': art, 'gem': L['gem'], 'banner': L['banner'], 'typebar': L['typebar'], 'text': L['text'], 'atk': L['atk'], 'shield': L['shield'], 'gen': True}
    json.dump(z, open(f'frames/{n}_r{suf}.json', 'w'))
    return art


if __name__ == '__main__':
    import sys
    for n in (sys.argv[1:] or LAYOUT):
        for s in 'curl':
            if os.path.exists(f'{SRC}/{n}_{s}_raw.png'):
                print(n, s, build(n, s))
