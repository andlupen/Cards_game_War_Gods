# -*- coding: utf-8 -*-
"""icon_cut.py NAME [hue] — art_bing/NAME.jpg (на чорному тлі) -> online/static/ui/NAME.webp з прозорістю, 160px по ширині."""
import os, sys, colorsys
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1]; hue = float(sys.argv[2]) if len(sys.argv) > 2 else None
im = Image.open(os.path.join(D, name + '.jpg')).convert('RGB')
W, H = im.size; px = im.load()
out = Image.new('RGBA', im.size); po = out.load()
for y in range(H):
    for x in range(W):
        r, g, b = px[x, y]
        m = max(r, g, b)
        a = 0 if m < 14 else min(255, int((m - 14) * 255 / 120))
        if a:
            k = 255 / max(m, 1)
            r2, g2, b2 = min(255, int(r * k * m / 255 * 255 / max(a, 1))), 0, 0
            # розмноження кольору назад (un-premultiply): колір / альфа
            f = 255 / a
            r2, g2, b2 = (min(255, int(c * f)) for c in (r, g, b))
            if hue is not None:
                h, l, s = colorsys.rgb_to_hls(r2 / 255, g2 / 255, b2 / 255)
                r2, g2, b2 = (int(c * 255) for c in colorsys.hls_to_rgb(hue, l, s))
            po[x, y] = (r2, g2, b2, a)
bb = out.getbbox(); out = out.crop(bb)
s = max(out.size) + 16
sq = Image.new('RGBA', (s, s)); sq.alpha_composite(out, ((s - out.width) // 2, (s - out.height) // 2))
sq = sq.resize((160, 160), Image.LANCZOS)
sq.save(os.path.join(D, '..', 'online', 'static', 'ui', name + '.webp'), 'WEBP', quality=90)
bg = Image.new('RGBA', (160, 160), (11, 14, 28, 255)); bg.alpha_composite(sq)
bg.save(os.path.join(D, '_tmp', name + '_prev.png')); print('ok', bb)
