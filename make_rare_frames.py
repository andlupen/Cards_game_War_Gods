"""Рамки рідкостей: Р — срібло, Л — золото з легкою фольгою. Перефарбовує лише метал і дерево орнаменту;
пергамент тексту, плашку типу, сувій назви, вишиванку, самоцвіт мани, атаку й щит лишає рідними.
Для 4 богів і нейтральних (bronze). Координати зон — у системі рамки 1728×2420 (frames/*.json)."""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
NAMES = ['yasna', 'morana', 'vovkun', 'zoryan', 'bronze', 'kaliksar']


def mask_for(z, size):
    W, H = size; sx = W / z['W']; sy = H / z['H']
    m = Image.new('L', size, 255); d = ImageDraw.Draw(m)
    R = lambda x0, y0, x1, y1: d.rectangle([x0 * sx, y0 * sy, x1 * sx, y1 * sy], 0)
    a = z['art']; R(a[0] - 25, a[1] - 25, a[2] + 25, a[3] + 25)                 # вікно ілюстрації
    t = z['text']; R(t[0] - 125, t[1] - 100, t[2] + 125, t[3] + 105)              # пергамент тексту
    ty = z['typebar'][2]; R(t[0] - 150, ty - 95, t[2] + 150, ty + 95)              # плашка типу/назви
    b = z['banner']; R(b[0] - 20, b[2] - 120, b[1] + 230, b[2] + 120)              # сувій угорі
    R(330, 2160, 1400, 2310)                                                       # вишиванка внизу
    for k, r in (('gem', 175), ('atk', 165), ('shield', 165)):
        cx, cy = z[k]; d.ellipse([(cx - r) * sx, (cy - r) * sy, (cx + r) * sx, (cy + r) * sy], 0)
    return m.filter(ImageFilter.GaussianBlur(4))


def ramp(lum, stops):
    xs = np.array([s[0] for s in stops]); out = np.zeros(lum.shape + (3,))
    for i in range(3): out[..., i] = np.interp(lum, xs, [s[1][i] for s in stops])
    return out


SILVER = [(0, (12, 15, 24)), (.3, (52, 62, 82)), (.6, (150, 164, 190)), (.85, (222, 232, 248)), (1, (255, 255, 255))]
GOLD = [(0, (20, 10, 2)), (.3, (92, 50, 8)), (.58, (200, 140, 34)), (.82, (250, 214, 110)), (1, (255, 248, 214))]

if __name__ == '__main__':
    import sys
    for g in (sys.argv[1:] or NAMES):
        z = json.load(open(f'frames/{g}.json')); im = Image.open(f'frames/{g}.png').convert('RGBA')
        a = np.asarray(im).astype(float); rgb = a[..., :3] / 255
        lum = np.clip((rgb @ [.299, .587, .114] - .06) / .86, 0, 1) ** .95
        m = np.asarray(mask_for(z, im.size)).astype(float)[..., None] / 255
        H, W = lum.shape; yy, xx = np.mgrid[0:H, 0:W]
        for tag, stops, keep in (('r', SILVER, .14), ('l', GOLD, .12)):
            # Мортесса й так сріблясто-синя: її срібло світліше (місячне), щоб Р відрізнялась від звичайної
            col = ramp(lum ** (.62 if (g, tag) == ('morana', 'r') else 1), stops)
            if tag == 'l':      # тонка фольга лише на світлих гранях орнаменту
                ph = (xx + yy) / (W + H) * 5 * np.pi
                foil = np.stack([np.sin(ph), np.sin(ph + 2.1), np.sin(ph + 4.2)], -1) * 12
                col = col + foil * (lum[..., None] ** 2.2)
            new = np.clip(col * (1 - keep) + a[..., :3] * keep, 0, 255)
            out = a.copy(); out[..., :3] = a[..., :3] * (1 - m) + new * m
            Image.fromarray(out.astype('uint8'), 'RGBA').save(f'frames/{g}_{tag}.png', optimize=True)
            json.dump(z, open(f'frames/{g}_{tag}.json', 'w'))
    print('ok')
