# -*- coding: utf-8 -*-
"""Карта бога: портрет на всю карту, божественна рамка, великі HP і сила (23.11)."""
import os
from reportlab.lib.units import mm
from reportlab.lib.colors import Color, white
from reportlab.lib.utils import ImageReader
import design as D
from design import H, THEME, rich, fit, outlined_text, emblem, text_box, lin_grad, rad_grad, rrect, path_poly, CW, CH
from cards import GODS
import i18n

FOCUS = {'Аурелія': .40, 'Мортесса': .5, 'Ферон': .42, 'Селестор': .47}   # горизонтальний центр обличчя на портреті
LIGHT = '#f6ead0'


def _rgba(hexs, a):
    c = H(hexs); return Color(c.red, c.green, c.blue, alpha=a)


def _fade(c, x, y, w, y0, y1, col, a0, a1, n=48):
    """Плавне затемнення смугами від y0 (прозорість a0) до y1 (a1)."""
    step = (y1 - y0) / n
    for i in range(n):
        a = a0 + (a1 - a0) * (i + .5) / n
        c.setFillColor(_rgba(col, a)); c.rect(x, y0 + i * step, w, step, stroke=0, fill=1)


def _portrait(c, x, y, god):
    f = None
    for e in ('png', 'jpg', 'jpeg', 'webp'):
        p = os.path.join(D.ART_DIR, f'БОГ-{god}.{e}')
        if os.path.exists(p): f = p; break
    if not f: return
    import design2
    ir = ImageReader(design2._cached(f)); iw, ih = ir.getSize()
    sc = max(CW / iw, CH / ih); w, h = iw * sc, ih * sc
    fx = FOCUS.get(god, .5) * w
    ox = min(0, max(CW - w, CW / 2 - fx))
    c.drawImage(ir, x + ox, y + (CH - h) / 2, w, h)


def _gem(c, cx, cy, r, val):
    pts = [(cx, cy + r * 1.15), (cx + r, cy), (cx, cy - r * 1.15), (cx - r, cy)]
    p = path_poly(c, pts)
    c.setFillColor(H('#0b1a3a')); c.setStrokeColor(H('#e8d08a')); c.setLineWidth(1.4)
    c.drawPath(path_poly(c, [(cx, cy + r * 1.32), (cx + r * 1.15, cy), (cx, cy - r * 1.32), (cx - r * 1.15, cy)]), stroke=1, fill=1)
    rad_grad(c, p, cx - r * .25, cy + r * .4, r * 1.4, ['#9cc8ff', '#2d6ee0', '#123a8c', '#071a44'], [0, .35, .75, 1])
    c.setStrokeColor(H('#cfe2ff')); c.setLineWidth(.4)
    c.line(cx - r, cy, cx + r, cy); c.line(cx, cy + r * 1.15, cx, cy - r * 1.15)
    fs = 19
    outlined_text(c, cx, cy - fs * .35, str(val), 'Yeseva', fs, white, H('#06142e'), 2.4)


def _hp(c, cx, cy, r, val, T):
    """Здоров'я — медальйон у тій самій оправі, що й емблема, з серцем усередині."""
    import math
    from design2 import heart_path
    c.saveState()
    c.setStrokeColor(_rgba(T['acc'], .85)); c.setLineWidth(.7)
    for i in range(32):
        a = 2 * math.pi * i / 32
        l = r + (2.6 if i % 2 == 0 else 1.5) * mm
        c.line(cx + math.cos(a) * (r + .6 * mm), cy + math.sin(a) * (r + .6 * mm), cx + math.cos(a) * l, cy + math.sin(a) * l)
    c.setFillColor(H(T['rim'])); c.circle(cx, cy, r + 1.0 * mm, stroke=0, fill=1)
    ring = c.beginPath(); ring.circle(cx, cy, r + .7 * mm)
    lin_grad(c, ring, cx, cy + r, cx, cy - r, list(T['m']))
    inner = c.beginPath(); inner.circle(cx, cy, r - .4 * mm)
    rad_grad(c, inner, cx, cy + r * .2, r * 1.2, [T['mid'], T['near'], T['rim']], [0, .6, 1])
    hp = heart_path(c, cx, cy + .2 * mm, r * 1.55, r * 1.45)
    rad_grad(c, hp, cx - r * .3, cy + r * .35, r * 1.3, ['#ff9a8a', '#d0342a', '#7a0f0a', '#3d0503'], [0, .35, .75, 1])
    c.setStrokeColor(H(T['m'][0])); c.setLineWidth(.5); c.drawPath(heart_path(c, cx, cy + .2 * mm, r * 1.55, r * 1.45), stroke=1, fill=0)
    c.restoreState()
    fs = 15
    outlined_text(c, cx, cy - fs * .36, str(val), 'Yeseva', fs, white, H('#3d0503'), 2.2)

def _frame(c, x, y, god, T):
    m0, m1, m2 = T['m']
    R = 3.2 * mm; t = 2.4 * mm
    c.setLineWidth(.6); c.setStrokeColor(H(m2))
    c.roundRect(x + .3, y + .3, CW - .6, CH - .6, R, stroke=1, fill=0)
    c.setStrokeColor(H(T['acc'])); c.setLineWidth(.5)
    c.roundRect(x + t + .6, y + t + .6, CW - 2 * t - 1.2, CH - 2 * t - 1.2, R * .5, stroke=1, fill=0)
    c.setStrokeColor(H(m2)); c.setLineWidth(.8)
    c.roundRect(x + t, y + t, CW - 2 * t, CH - 2 * t, R * .6, stroke=1, fill=0)
    # кутові камені
    for cx, cy in ((x + t, y + t), (x + CW - t, y + t), (x + t, y + CH - t), (x + CW - t, y + CH - t)):
        r = 1.9 * mm
        q = path_poly(c, [(cx, cy + r), (cx + r, cy), (cx, cy - r), (cx - r, cy)])
        rad_grad(c, q, cx - r * .3, cy + r * .3, r * 1.4, [m0, T['gem'], m2], [0, .5, 1])
        c.setStrokeColor(H(m2)); c.setLineWidth(.5); c.drawPath(q, stroke=1, fill=0)


def _inner(c, x, y, T):
    """Мала внутрішня орнаментна рамка."""
    import math
    m0, m1, m2 = T['m']; acc = T['acc']
    i = 3.7 * mm
    x0, y0, x1, y1 = x + i, y + i, x + CW - i, y + CH - i
    c.saveState()
    c.setStrokeColor(_rgba(T['rim'], .7)); c.setLineWidth(1.6)
    c.roundRect(x0, y0, x1 - x0, y1 - y0, 1.4 * mm, stroke=1, fill=0)
    c.setStrokeColor(H(m1)); c.setLineWidth(.75)
    c.roundRect(x0, y0, x1 - x0, y1 - y0, 1.4 * mm, stroke=1, fill=0)
    c.setStrokeColor(_rgba(acc, .55)); c.setLineWidth(.3)
    c.roundRect(x0 + .9 * mm, y0 + .9 * mm, x1 - x0 - 1.8 * mm, y1 - y0 - 1.8 * mm, 1.0 * mm, stroke=1, fill=0)
    # кутові орнаменти
    L = 6.5 * mm
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        c.setStrokeColor(_rgba(T['rim'], .8)); c.setLineWidth(2.2)
        c.line(cx + sx * .9 * mm, cy + sy * .9 * mm, cx + sx * L, cy + sy * .9 * mm)
        c.line(cx + sx * .9 * mm, cy + sy * .9 * mm, cx + sx * .9 * mm, cy + sy * L)
        c.setStrokeColor(H(m0)); c.setLineWidth(1.1)
        c.line(cx + sx * .9 * mm, cy + sy * .9 * mm, cx + sx * L, cy + sy * .9 * mm)
        c.line(cx + sx * .9 * mm, cy + sy * .9 * mm, cx + sx * .9 * mm, cy + sy * L)
        # завиток
        c.setStrokeColor(H(m1)); c.setLineWidth(.55)
        p = c.beginPath(); p.moveTo(cx + sx * L, cy + sy * .9 * mm)
        p.curveTo(cx + sx * (L + 1.6 * mm), cy + sy * .9 * mm, cx + sx * (L + 1.6 * mm), cy + sy * 2.6 * mm, cx + sx * (L + .4 * mm), cy + sy * 2.4 * mm)
        p.moveTo(cx + sx * .9 * mm, cy + sy * L)
        p.curveTo(cx + sx * .9 * mm, cy + sy * (L + 1.6 * mm), cx + sx * 2.6 * mm, cy + sy * (L + 1.6 * mm), cx + sx * 2.4 * mm, cy + sy * (L + .4 * mm))
        c.drawPath(p, stroke=1, fill=0)
        r = 1.05 * mm; dx, dy = cx + sx * 2.3 * mm, cy + sy * 2.3 * mm
        q = path_poly(c, [(dx, dy + r), (dx + r, dy), (dx, dy - r), (dx - r, dy)])
        rad_grad(c, q, dx - r * .3, dy + r * .3, r * 1.4, [m0, T['gem'], m2], [0, .5, 1])
        c.setStrokeColor(H(T['rim'])); c.setLineWidth(.35); c.drawPath(q, stroke=1, fill=0)
    # ромбики посередині боків
    for dx, dy in ((x0, (y0 + y1) / 2 + 8 * mm), (x1, (y0 + y1) / 2 + 8 * mm), ((x0 + x1) / 2, y0)):
        r = 1.2 * mm
        q = path_poly(c, [(dx, dy + r * 1.4), (dx + r, dy), (dx, dy - r * 1.4), (dx - r, dy)])
        rad_grad(c, q, dx - r * .3, dy + r * .3, r * 1.6, [m0, m1, m2], [0, .5, 1])
        c.setStrokeColor(H(T['rim'])); c.setLineWidth(.35); c.drawPath(q, stroke=1, fill=0)
    c.restoreState()


HP_STYLE = 'green'


def _hp_big_heart(c, cx, cy, val, T):
    from design2 import heart_path
    w, h = 13.5 * mm, 12.5 * mm
    c.saveState()
    c.setFillColor(_rgba('#000000', .45)); c.drawPath(heart_path(c, cx + .5 * mm, cy - .6 * mm, w + 1.6 * mm, h + 1.6 * mm), stroke=0, fill=1)
    o = heart_path(c, cx, cy, w + 1.6 * mm, h + 1.6 * mm)
    lin_grad(c, o, cx, cy + h / 2, cx, cy - h / 2, list(T['m']))
    p = heart_path(c, cx, cy, w, h)
    rad_grad(c, p, cx - w * .2, cy + h * .25, w * .9, ['#ff7060', '#d0241a', '#7a0c07', '#3a0402'], [0, .25, .75, 1])
    c.setStrokeColor(H(T['rim'])); c.setLineWidth(.5); c.drawPath(heart_path(c, cx, cy, w, h), stroke=1, fill=0)
    c.setFillColor(white); c.setFillAlpha(.22)
    c.ellipse(cx - w * .38, cy + h * .02, cx - w * .05, cy + h * .3, stroke=0, fill=1)
    c.restoreState()
    outlined_text(c, cx, cy - 20 * .30, str(val), 'Yeseva', 20, white, H('#420604'), 2.6)


def _hp_shield(c, cx, cy, val, T):
    m0, m1, m2 = T['m']
    w, h = 12 * mm, 14 * mm
    pts = [(cx - w / 2, cy + h / 2), (cx + w / 2, cy + h / 2), (cx + w / 2, cy - h * .05), (cx, cy - h / 2), (cx - w / 2, cy - h * .05)]
    c.saveState()
    o = path_poly(c, pts); lin_grad(c, o, cx, cy + h / 2, cx, cy - h / 2, [m0, m1, m2])
    c.setStrokeColor(H(T['rim'])); c.setLineWidth(.6); c.drawPath(path_poly(c, pts), stroke=1, fill=0)
    k = 1.1 * mm
    ins = [(cx - w / 2 + k, cy + h / 2 - k), (cx + w / 2 - k, cy + h / 2 - k), (cx + w / 2 - k, cy - h * .05), (cx, cy - h / 2 + k * 1.5), (cx - w / 2 + k, cy - h * .05)]
    p = path_poly(c, ins)
    rad_grad(c, p, cx - w * .2, cy + h * .25, w, ['#ff7060', '#d0241a', '#7a0c07', '#3a0402'], [0, .25, .75, 1])
    c.restoreState()
    outlined_text(c, cx, cy - 18 * .2, str(val), 'Yeseva', 18, white, H('#420604'), 2.4)


def _hp_green(c, cx, cy, r, val, T):
    c.saveState()
    c.setFillColor(H('#14110c')); c.circle(cx, cy, r + 1.5 * mm, stroke=0, fill=1)
    ring = c.beginPath(); ring.circle(cx, cy, r + 1.1 * mm)
    lin_grad(c, ring, cx, cy + r, cx, cy - r, [T['m'][0], T['m'][1], T['m'][2]])
    p = c.beginPath(); p.circle(cx, cy, r)
    rad_grad(c, p, cx - r * .3, cy + r * .35, r * 1.35, ['#a6f585', '#33a53a', '#0f5a18', '#06300b'], [0, .35, .75, 1])
    c.setFillColor(white); c.setFillAlpha(.25)
    c.ellipse(cx - r * .62, cy + r * .2, cx + r * .1, cy + r * .72, stroke=0, fill=1)
    c.restoreState()
    outlined_text(c, cx, cy - 22 * .36, str(val), 'Yeseva', 22, white, H('#0b2e0e'), 2.6)
    outlined_text(c, cx, cy - r - 3.4 * mm, (i18n.ui(i18n.cur(), 'health') or "ЗДОРОВ'Я"), 'Phil-B', 5.6, H(LIGHT), H(T['rim']), 1.4)


def _crown(c, cx, cy, god, T):
    """Божественний медальйон-ореол угорі по центру."""
    import math
    r = 5.0 * mm
    c.saveState()
    c.setStrokeColor(_rgba(T['acc'], .85)); c.setLineWidth(.7)
    for i in range(32):
        a = 2 * math.pi * i / 32
        l = r + (2.6 if i % 2 == 0 else 1.5) * mm
        c.line(cx + math.cos(a) * (r + .6 * mm), cy + math.sin(a) * (r + .6 * mm), cx + math.cos(a) * l, cy + math.sin(a) * l)
    c.setFillColor(H(T['rim'])); c.circle(cx, cy, r + 1.0 * mm, stroke=0, fill=1)
    ring = c.beginPath(); ring.circle(cx, cy, r + .7 * mm)
    lin_grad(c, ring, cx, cy + r, cx, cy - r, list(T['m']))
    inner = c.beginPath(); inner.circle(cx, cy, r - .4 * mm)
    rad_grad(c, inner, cx, cy + r * .2, r * 1.2, [T['mid'], T['near'], T['rim']], [0, .6, 1])
    c.restoreState()
    emblem(c, god, cx, cy, r * .62, H(T['acc']))


def draw_god(c, x, y, god):
    G = i18n.god_info(i18n.cur(), god, GODS[god]); T = THEME[god]
    LU = i18n.data(i18n.cur())
    m0, m1, m2 = T['m']; t = 2.4 * mm
    c.saveState()
    outer = c.beginPath(); outer.roundRect(x, y, CW, CH, 3.2 * mm); c.clipPath(outer, stroke=0, fill=0)
    body = c.beginPath(); body.rect(x, y, CW, CH)
    lin_grad(c, body, x, y + CH, x + CW, y, [m0, m1, m2, m1, m0, m1, m2], [0, .18, .35, .5, .65, .82, 1])
    c.restoreState()
    c.saveState()
    ix, iy, iw, ih = x + t, y + t, CW - 2 * t, CH - 2 * t
    clip = c.beginPath(); clip.roundRect(ix, iy, iw, ih, 2 * mm); c.clipPath(clip, stroke=0, fill=0)
    c.setFillColor(H(T['rim'])); c.rect(x, y, CW, CH, stroke=0, fill=1)
    _portrait(c, x, y, god)
    _fade(c, x, y, CW, y + CH - 18 * mm, y + CH, T['rim'], 0, .6, 24)
    _fade(c, x, y, CW, y + 47 * mm, y + 30 * mm, T['rim'], 0, .82, 40)
    c.setFillColor(_rgba(T['rim'], .82)); c.rect(x, y, CW, 30 * mm, stroke=0, fill=1)
    c.restoreState()
    _frame(c, x, y, god, T)
    _inner(c, x, y, T)
    _crown(c, x + 10.4 * mm, y + CH - 11.6 * mm, god, T)

    # ім'я і титул
    nm = (LU['gods'][god]['name'] if LU else god).upper()
    fs = fit(c, nm, 'Ruslan', 21, CW - 12 * mm)
    outlined_text(c, x + CW / 2, y + 36.2 * mm, nm, 'Ruslan', fs, H(T['m'][0]), H(T['rim']), 2.6)
    c.setFillColor(H(LIGHT)); c.setFont('Phil-I', 7.2)
    c.drawCentredString(x + CW / 2, y + 31.6 * mm, f"{G['title']} · {G['domain']}")
    # роздільник
    yl = y + 28.6 * mm
    c.setStrokeColor(H(T['m'][1])); c.setLineWidth(.6)
    c.line(x + 9 * mm, yl, x + CW / 2 - 3 * mm, yl); c.line(x + CW / 2 + 3 * mm, yl, x + CW - 9 * mm, yl)
    emblem(c, god, x + CW / 2, yl, 1.7 * mm, H(T['acc']))

    # сила бога
    gx, gy = x + 11.2 * mm, y + 18.6 * mm
    _gem(c, gx, gy, 5.0 * mm, G['power_cost'])
    c.setFillColor(H(T['m'][0])); c.setFont('Phil-B', 6.0)
    c.drawCentredString(gx, gy - 8.6 * mm, LU['ui']['mana'] if LU else 'МАНА')
    tx, tw = x + 18.6 * mm, CW - 18.6 * mm - 5.2 * mm
    pn = fit(c, G['power'], 'Phil-B', 10.5, tw)
    c.setFillColor(H(T['acc'])); c.setFont('Phil-B', pn); c.drawString(tx, y + 22.6 * mm, G['power'])
    text_box(c, f'<font color="{LIGHT}">' + rich(G['power_text']) + '</font>',
             tx, y + 11.4 * mm, tw, 10 * mm, 8.6, align=0)
    c.setFillColor(_rgba(LIGHT, .75)); c.setFont('Phil-I', 5.6)
    if 'Борг' in GODS[god]['power_text']:       # нове слово — коротке пояснення під текстом сили
        c.drawString(tx, y + 10.0 * mm, LU['ui']['debt_note'] if LU else 'Борг: 3 мітки (Атака 3+ — 4) — ваша.')
    c.drawCentredString(x + CW / 2, y + 6.4 * mm, LU['ui']['god_power'] if LU else 'Божественна сила · 1 раз за хід')

    # здоров'я бога
    hx, hy = x + CW - 10.4 * mm, y + CH - 11.6 * mm
    if HP_STYLE == 'green':
        _hp_green(c, hx, hy, 6.0 * mm, _d2().GOD_HP, T)
    elif HP_STYLE == 'medallion':
        _hp(c, hx, hy, 5.0 * mm, _d2().GOD_HP, T)
    elif HP_STYLE == 'shield':
        _hp_shield(c, hx, hy - .6 * mm, _d2().GOD_HP, T)
    else:
        _hp_big_heart(c, hx - .3 * mm, hy - .4 * mm, _d2().GOD_HP, T)


def _d2():
    import design2
    return design2
