"""Тимчасові рамки для рідкісних (срібло) та суперрідкісних (золото + фольга) карт.
Перефарбовує лише зовнішній орнамент; плашки назви, типу, тексту і самоцвіти лишаються рідними."""
import json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
GODS = ['yasna', 'morana', 'vovkun', 'zoryan']
def mask_for(z, size):
    W, H = size; sx = W / z['W']; sy = H / z['H']
    m = Image.new('L', size, 255); d = ImageDraw.Draw(m)
    a = z['art']; d.rectangle([a[0]*sx-20, a[1]*sy-20, a[2]*sx+20, a[3]*sy+20], 0)
    t = z['text']; d.rectangle([t[0]*sx-10, (z['typebar'][2]-70)*sy, t[2]*sx+10, t[3]*sy+10], 0)
    b = z['banner']; d.rectangle([b[0]*sx-10, (b[2]-80)*sy, b[1]*sx+10, (b[2]+80)*sy], 0)
    for k, r in (('gem', 150), ('atk', 140), ('shield', 140)):
        cx, cy = z[k]; d.ellipse([cx*sx-r*sx, cy*sy-r*sy, cx*sx+r*sx, cy*sy+r*sy], 0)
    return m.filter(ImageFilter.GaussianBlur(6))
def ramp(lum, stops):
    xs = np.array([s[0] for s in stops]); out = np.zeros(lum.shape + (3,))
    for i in range(3): out[..., i] = np.interp(lum, xs, [s[1][i] for s in stops])
    return out
SILVER = [(0, (14, 18, 28)), (.35, (70, 82, 104)), (.65, (168, 182, 206)), (.9, (232, 240, 252)), (1, (255, 255, 255))]
GOLD = [(0, (26, 12, 2)), (.3, (110, 58, 8)), (.6, (214, 150, 36)), (.85, (255, 222, 120)), (1, (255, 250, 220))]
for g in GODS:
    z = json.load(open(f'frames/{g}.json')); im = Image.open(f'frames/{g}.png').convert('RGBA')
    a = np.asarray(im).astype(float); rgb = a[..., :3] / 255
    lum = (rgb @ [.299, .587, .114])
    lum = np.clip((lum - .08) / .84, 0, 1) ** .9
    m = np.asarray(mask_for(z, im.size)).astype(float)[..., None] / 255
    H, W = lum.shape; yy, xx = np.mgrid[0:H, 0:W]
    for tag, stops, keep in (('r', SILVER, .12), ('l', GOLD, .10)):
        col = ramp(lum, stops)
        if tag == 'l':  # голографічна фольга: діагональні веселкові смуги
            ph = (xx + yy) / (W + H) * 6 * np.pi
            foil = np.stack([np.sin(ph), np.sin(ph + 2.1), np.sin(ph + 4.2)], -1) * 18
            col = col + foil * (lum[..., None] ** 1.5)
        new = np.clip(col * (1 - keep) + a[..., :3] * keep, 0, 255)
        out = a.copy(); out[..., :3] = a[..., :3] * (1 - m) + new * m
        Image.fromarray(out.astype('uint8'), 'RGBA').save(f'frames/{g}_{tag}.png')
        json.dump(z, open(f'frames/{g}_{tag}.json', 'w'))
print('ok')
