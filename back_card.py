# -*- coding: utf-8 -*-
"""Сорочка карти (13.12): п'ять богів у секторах навколо золотого медальйона."""
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import os, math
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageChops
from reportlab.lib.units import mm
from reportlab.lib.colors import Color
from reportlab.lib.utils import ImageReader
import i18n
from design import H, THEME, emblem, outlined_text, corner_orn, rad_grad, rrect, CW, CH

import cards as _cards
# Боги беруться з cards.GODS: новий бог сам з'явиться на сорочці (свій сектор і емблема).
_ORDER = ['Аурелія', 'Ферон', 'Мортесса', 'Каліксар', 'Селестор']   # бажаний порядок по колу
GODS = [g for g in _ORDER if g in _cards.GODS] + [g for g in _cards.GODS if g not in _ORDER]
STEP = 360 / len(GODS)
ANG = {g: 90 - STEP * i for i, g in enumerate(GODS)}   # напрям сектора, градуси (вгору = 90)
BG = f'_tmp/back_bg_v3_{len(GODS)}.jpg'
_TINT = {'Каліксар': (230, 150, 60), 'Аурелія': (255, 190, 90), 'Мортесса': (110, 160, 235), 'Ферон': (120, 190, 90), 'Селестор': (165, 115, 255)}
_FOC = {'Каліксар': .5, 'Аурелія': .40, 'Мортесса': .5, 'Ферон': .42, 'Селестор': .47}
_rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
TINT = {g: _TINT.get(g) or _rgb(THEME[g]['acc']) for g in GODS}
FOC = {g: _FOC.get(g, .5) for g in GODS}


def _bg():
    if os.path.exists(BG): return BG
    W, Hh = 1500, 2100
    base = Image.new('RGB', (W, Hh), (8, 11, 28))
    cxp, cyp = W / 2, Hh / 2
    for g in GODS:
        im = Image.open(f'art/БОГ-{g}.png').convert('RGB')
        iw, ih = im.size
        cw = int(ih * .62 * 1.05); ch = int(ih * .62)
        cx = int(iw * FOC[g]); x0 = max(0, min(iw - cw, cx - cw // 2)); y0 = int(ih * .04)
        pw, ph = int(W * .78), int(W * .78 / 1.05)
        im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((pw, ph), Image.LANCZOS)
        im = im.filter(ImageFilter.GaussianBlur(3))
        im = ImageEnhance.Color(im).enhance(.8)
        im = Image.blend(im, Image.new('RGB', im.size, TINT[g]), .16)
        im = ImageEnhance.Brightness(im).enhance(.72)
        a = math.radians(ANG[g]); dx, dy = math.cos(a), -math.sin(a)
        px, py = int(cxp + dx * Hh * .30 - pw / 2), int(cyp + dy * Hh * .30 - ph / 2)
        layer = Image.new('RGB', (W, Hh)); layer.paste(im, (px, py))
        m = Image.new('L', (W, Hh), 0); d = ImageDraw.Draw(m)
        far = 3 * Hh
        pts = [(cxp, cyp)] + [(cxp + math.cos(math.radians(ANG[g] + k)) * far, cyp - math.sin(math.radians(ANG[g] + k)) * far) for k in (-STEP / 2, -STEP / 4, 0, STEP / 4, STEP / 2)]
        d.polygon(pts, fill=255)
        pm = Image.new('L', (W, Hh), 0); ImageDraw.Draw(pm).rectangle([px + 40, py + 40, px + pw - 40, py + ph - 40], fill=255)
        m = ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(28)), pm.filter(ImageFilter.GaussianBlur(50)))
        base.paste(layer, (0, 0), m)
    # віньєтка + синє тонування
    v = Image.new('L', (W, Hh), 0); d = ImageDraw.Draw(v)
    for i in range(60):
        r = 1 - i / 60
        d.ellipse([W / 2 - W * .78 * r, Hh / 2 - Hh * .72 * r, W / 2 + W * .78 * r, Hh / 2 + Hh * .72 * r], fill=int(255 * (i / 60)))
    v = v.filter(ImageFilter.GaussianBlur(60))
    dark = Image.new('RGB', (W, Hh), (5, 7, 20))
    base = Image.composite(base, dark, v.point(lambda a: int(70 + a * .72)))
    base = base.filter(ImageFilter.GaussianBlur(1.2))
    base.save(BG, 'JPEG', quality=90)
    return BG


def _ray_star(c, cx, cy, r_long, r_short, n, gold, gold2):
    for k in range(n * 2):
        a = k * math.pi / n
        r1 = r_long if k % 2 == 0 else r_short
        p = c.beginPath(); p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a - .08) * 3 * mm, cy + math.sin(a - .08) * 3 * mm)
        p.lineTo(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        p.lineTo(cx + math.cos(a + .08) * 3 * mm, cy + math.sin(a + .08) * 3 * mm); p.close()
        c.setFillColor(gold if k % 2 == 0 else gold2); c.drawPath(p, stroke=0, fill=1)


# Готовий мальований арт сорочки (art/BACK.png) — лише поки на ньому ті самі боги, що й у грі.
# Додали нового бога — генеруй новий арт і онови BACK_ART_GODS; до того сорочка малюється кодом.
BACK_ART = 'art/BACK.png'
BACK_ART_GODS = {'Аурелія', 'Ферон', 'Мортесса', 'Каліксар', 'Селестор'}


def draw_back(c, x, y):
    if os.path.exists(BACK_ART) and set(GODS) == BACK_ART_GODS:
        c.saveState()
        p = c.beginPath(); p.roundRect(x, y, CW, CH, 3 * mm); c.clipPath(p, stroke=0, fill=0)
        im = Image.open(BACK_ART).convert('RGB')
        iw, ih = im.size; k = min(CW / iw, CH / ih)      # вписати цілком (рамка арту не обрізається)
        c.setFillColor(Color(*[v / 255 for v in im.getpixel((2, ih // 2))])); c.rect(x, y, CW, CH, stroke=0, fill=1)
        c.drawImage(ImageReader(im), x + (CW - iw * k) / 2, y + (CH - ih * k) / 2, iw * k, ih * k)
        c.restoreState()
        return
    gold, gold2, deep = H('#e8c868'), H('#9c7a26'), H('#2a1d05')
    c.saveState()
    p = c.beginPath(); p.roundRect(x, y, CW, CH, 3 * mm); c.clipPath(p, stroke=0, fill=0)
    c.drawImage(ImageReader(_bg()), x, y, CW, CH)
    c.restoreState()
    # п'ять тонких золотих променів між секторами
    cx, cy = x + CW / 2, y + CH / 2
    c.saveState()
    p = c.beginPath(); p.roundRect(x + 6 * mm, y + 6 * mm, CW - 12 * mm, CH - 12 * mm, 2 * mm); c.clipPath(p, stroke=0, fill=0)
    c.setStrokeColor(Color(gold.red, gold.green, gold.blue, alpha=.5)); c.setLineWidth(.45)
    for g in GODS:
        a = math.radians(ANG[g] + STEP / 2)
        c.line(cx + math.cos(a) * 19 * mm, cy + math.sin(a) * 19 * mm, cx + math.cos(a) * 80 * mm, cy + math.sin(a) * 80 * mm)
    c.restoreState()
    # рамки
    c.setStrokeColor(gold); c.setLineWidth(1.2)
    c.roundRect(x + 2.8 * mm, y + 2.8 * mm, CW - 5.6 * mm, CH - 5.6 * mm, 2.4 * mm, stroke=1, fill=0)
    c.setStrokeColor(gold2); c.setLineWidth(.4)
    c.roundRect(x + 4.1 * mm, y + 4.1 * mm, CW - 8.2 * mm, CH - 8.2 * mm, 1.8 * mm, stroke=1, fill=0)
    for (ox, oy, sx, sy) in [(x + 5.4 * mm, y + 5.4 * mm, 1, 1), (x + CW - 5.4 * mm, y + 5.4 * mm, -1, 1),
                             (x + 5.4 * mm, y + CH - 5.4 * mm, 1, -1), (x + CW - 5.4 * mm, y + CH - 5.4 * mm, -1, -1)]:
        corner_orn(c, ox, oy, sx, sy, gold, 3.6 * mm)
    # медальйон
    R = 17 * mm
    for i in range(18, 0, -1):
        c.setFillColor(Color(1, .82, .4, alpha=.022)); c.circle(cx, cy, R * (.9 + i * .06), stroke=0, fill=1)
    c.setFillColor(Color(.03, .04, .12, alpha=.7)); c.circle(cx, cy, R, stroke=0, fill=1)
    c.setStrokeColor(gold); c.setLineWidth(1.1); c.circle(cx, cy, R, stroke=1, fill=0)
    c.setStrokeColor(gold2); c.setLineWidth(.4); c.circle(cx, cy, R - 1.2 * mm, stroke=1, fill=0)
    c.circle(cx, cy, R + 1.3 * mm, stroke=1, fill=0)
    # засічки на кільці
    for k in range(48):
        a = k * math.pi / 24; l = 1.0 * mm if k % 4 == 0 else .5 * mm
        c.setLineWidth(.35 if k % 4 else .6)
        c.line(cx + math.cos(a) * (R - 1.2 * mm), cy + math.sin(a) * (R - 1.2 * mm),
               cx + math.cos(a) * (R - 1.2 * mm - l), cy + math.sin(a) * (R - 1.2 * mm - l))
    _ray_star(c, cx, cy, 11.5 * mm, 6.5 * mm, 8, gold, gold2)
    c.setFillColor(H('#0b1022')); c.circle(cx, cy, 3.4 * mm, stroke=0, fill=1)
    c.setStrokeColor(gold); c.setLineWidth(.8); c.circle(cx, cy, 3.4 * mm, stroke=1, fill=0)
    rad_grad(c, rrect(c, cx - 1.6 * mm, cy - 1.6 * mm, 3.2 * mm, 3.2 * mm, 1.6 * mm), cx - .4 * mm, cy + .4 * mm, 1.8 * mm,
             ['#fff4c8', '#e8c868', '#8a6a1c'], [0, .5, 1])
    # емблеми богів у своїх чвертях
    for g in GODS:
        a = math.radians(ANG[g]); ex, ey = cx + math.cos(a) * (R + 5.6 * mm), cy + math.sin(a) * (R + 5.6 * mm) * 1.12
        T = THEME[g]; acc = H(T['acc'])
        for i in range(8, 0, -1):
            c.setFillColor(Color(acc.red, acc.green, acc.blue, alpha=.05)); c.circle(ex, ey, 3.4 * mm + i * .45 * mm, stroke=0, fill=1)
        c.setFillColor(H('#0b1022')); c.circle(ex, ey, 3.6 * mm, stroke=0, fill=1)
        c.setStrokeColor(gold); c.setLineWidth(.6); c.circle(ex, ey, 3.6 * mm, stroke=1, fill=0)
        emblem(c, g, ex, ey, 2.4 * mm, acc)
    # назва вгорі і перевернута внизу (симетрія 180°)
    for flip in (False, True):
        c.saveState()
        if flip:
            c.translate(x + CW, y + CH); c.rotate(180); c.translate(-x, -y)
        ty = y + CH - 13.2 * mm
        c.setFillColor(Color(.02, .03, .1, alpha=.6))
        c.roundRect(x + 13 * mm, ty - 2.6 * mm, CW - 26 * mm, 8.2 * mm, 2 * mm, stroke=0, fill=1)
        c.setStrokeColor(gold2); c.setLineWidth(.4)
        c.roundRect(x + 13 * mm, ty - 2.6 * mm, CW - 26 * mm, 8.2 * mm, 2 * mm, stroke=1, fill=0)
        outlined_text(c, x + CW / 2, ty, (i18n.ui(i18n.cur(), 'game_caps') or 'ЗНАМЕНА БОГІВ'), 'Ruslan', 13.5, gold, deep, 1.4)
        c.restoreState()
