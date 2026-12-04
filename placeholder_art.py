# -*- coding: utf-8 -*-
"""Гарні тимчасові арти для карт без картинки (29.11).
Тло — розмита й тонована «атмосфера» з артів того самого бога; поверх — силует істоти
або сяйний знак закляття/реліквії (малює design2.put_art)."""
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import os, random, hashlib
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
ART = 'art'
CACHE = '_tmp/ph_cache'; os.makedirs(CACHE, exist_ok=True)
PFX = {'Аурелія': 'А', 'Мортесса': 'М', 'Ферон': 'Ф', 'Селестор': 'С'}
TINT = {'Аурелія': (255, 196, 110), 'Мортесса': (120, 165, 230), 'Ферон': (150, 200, 110), 'Селестор': (170, 130, 255)}


def _sources(god):
    p = PFX.get(god)
    if not p: return []
    return sorted(f for f in os.listdir(ART) if f.startswith(p) and f[1] in '123' and f.endswith('.png'))


def backdrop(god, seed):
    key = hashlib.md5(f'{god}|{seed}'.encode()).hexdigest()[:12]
    out = os.path.join(CACHE, key + '.jpg')
    if os.path.exists(out): return out
    src = _sources(god)
    if not src: return None
    rng = random.Random(key)
    im = Image.open(os.path.join(ART, rng.choice(src))).convert('RGB')
    W, Hh = im.size
    z = rng.uniform(1.5, 2.1); cw, ch = int(W / z), int(Hh / z)
    x0 = rng.randint(0, W - cw); y0 = rng.randint(0, max(0, int(Hh * .45) - 0)) if Hh - ch > 0 else 0
    y0 = min(y0, Hh - ch)
    im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((900, 600), Image.LANCZOS)
    if rng.random() < .5: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    im = im.filter(ImageFilter.GaussianBlur(2.5))
    im = ImageEnhance.Color(im).enhance(.75)
    tint = Image.new('RGB', im.size, TINT[god])
    im = Image.blend(im, tint, .18)
    im = ImageEnhance.Brightness(im).enhance(.62)
    # світло в центрі, віньєтка по краях
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    for i in range(40):
        r = 1 - i / 40
        d.ellipse([450 - 520 * r, 330 - 380 * r, 450 + 520 * r, 330 + 380 * r], fill=int(255 * (i / 40) ** 1.6))
    m = m.filter(ImageFilter.GaussianBlur(40))
    glow = ImageEnhance.Brightness(im).enhance(1.9)
    im = Image.composite(glow, im, m.point(lambda v: int(v * .55)))
    im.save(out, 'JPEG', quality=88)
    return out
