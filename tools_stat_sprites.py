# -*- coding: utf-8 -*-
"""Однакова пара «монета атаки + камінь здоров'я» для всіх рамок рідкостей (13.12).
У генераціях вони на різній висоті й різного вигляду; кладемо поверх вирізані з рамки Ферона
(frames/stat_atk.png, frames/stat_shield.png) — трохи більшими, на одну висоту, оригінали ховаються під ними."""
import json, sys
from PIL import Image

SCALE = {'atk': 1.12, 'shield': 1.12}
FIX = {f'morana_r{s}': {'erase': 255, 'dy': -14} for s in 'curl'}   # (бог, рідкість): {'scale': .., 'dy': ..} — ручні поправки


def period(a, y, x0=500, x1=1300):
    """Крок візерунка вишивки в рядку y (автокореляція)."""
    import numpy as np
    row = a[y, x0:x1, :3].astype(float).mean(1); row -= row.mean()
    ac = np.correlate(row, row, 'full')[len(row) - 1:]
    lo = 40
    return lo + int(np.argmax(ac[lo:300]))


def erase_coin(im, cx, cy, R, top, border=150):
    """Стерти намальовану монету: ліва облямівка — з того ж стовпця вище, нижня смуга (нижче top) —
    з того ж рядка праворуч, зсув кратний кроку вишивки. Текстове поле не чіпаємо."""
    import numpy as np
    a = np.array(im); H, W = a.shape[:2]
    yy, xx = np.mgrid[:H, :W]
    m = ((xx - cx) ** 2 + (yy - cy) ** 2 < R ** 2) & ((xx < border) | (yy >= top))
    ys, xs = np.where(m)
    left = xs < border
    up = np.clip(ys - 2 * R - 20, 0, H - 1)
    # зсув, за якого смуга праворуч найкраще збігається сама з собою (шов непомітний)
    y0, x0 = top, int(cx + R + 10); band = a[y0:H - 20, x0:x0 + 160, :3].astype(int)
    best = min(range(int(2 * R + 20), int(2 * R + 420)),
               key=lambda d: np.abs(a[y0:H - 20, x0 + d:x0 + d + 160, :3].astype(int) - band).mean() if x0 + d + 160 < W else 1e9)
    sh = best
    right = np.clip(xs + sh, 0, W - 1)
    a[ys[left], xs[left]] = a[up[left], xs[left]]
    a[ys[~left], xs[~left]] = a[ys[~left], right[~left]]
    return Image.fromarray(a)


def apply(path, src=None):
    src = src or path
    im = Image.open(src + '.png').convert('RGBA'); z = json.load(open(src + '.json'))
    n = path.split('/')[-1]
    ty = (z['atk'][1] + z['shield'][1]) // 2 + FIX.get(n, {}).get('dy', 0)
    out = im.copy()
    if FIX.get(n, {}).get('erase'):
        out = erase_coin(out, *z['atk'], FIX[n]['erase'], top=z['text'][3] + 45)
    for key in ('atk', 'shield'):
        sp = Image.open(f'frames/stat_{key}.png'); c = json.load(open(f'frames/stat_{key}.json'))
        k = FIX.get(n, {}).get('scale', SCALE[key])
        sp = sp.resize((int(sp.width * k), int(sp.height * k)), Image.LANCZOS)
        x = z[key][0]
        if key == 'atk': x = max(x, c['cx'] * k + 14)          # руків'я меча не за лівим краєм
        out.alpha_composite(sp, (int(x - c['cx'] * k), int(ty - c['cy'] * k)))
        z[key] = [int(x), int(ty)]
        if key == 'shield':   # діаметр каменя — під кристали заклинань/реліквій/пасток (design2.type_gem)
            import numpy as np; al = np.array(sp.split()[3]); xs = np.where(al.max(0) > 128)[0]; z['shield_d'] = int(xs.max() - xs.min())
    # кути карти лишаються прозорими, як були
    out.putalpha(Image.fromarray(__import__('numpy').minimum(__import__('numpy').array(out.split()[3]), __import__('numpy').array(im.split()[3]))))
    out.save(path + '.png'); json.dump(z, open(path + '.json', 'w'))
    return ty


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(p, apply(p))
