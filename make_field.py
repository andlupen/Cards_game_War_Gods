# -*- coding: utf-8 -*-
"""Ігрове поле (лише поле бою): один аркуш А3 альбомно, 2 ряди по 6 місць під істот.
Фон — art/pole_bg.png (якщо згенеровано в Gemini) або процедурна кам'яна арена.
Здоров'я, мана, колода, склеп, пастки — на окремих планшетах (render_boards).
python3 make_field.py outR
"""
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor, Color
import render  # шрифти
import design  # 'Ruslan', corner_orn, emblem, THEME

W, H = landscape(A3)
SW, SH, GAP = 64 * mm, 90 * mm, 2.6 * mm
ROW = 6 * SW + 5 * GAP
X0 = (W - ROW) / 2
MID = 22 * mm  # висота центральної смуги
GOLD, GOLD2 = HexColor('#e2bf5c'), HexColor('#9c7a26')


def fractal(h, w, rng, octaves=6):
    out = np.zeros((h, w))
    amp, tot = 1.0, 0
    for o in range(octaves):
        s = 2 ** (o + 2)
        g = rng.random((s + 1, int(s * w / h) + 2))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(im, float) / 255; tot += amp; amp *= .55
    return out / tot


def stone_bg(path, px_w=2480, split=True):
    px_h = int(px_w * H / W)
    rng = np.random.default_rng(7)
    n = fractal(px_h, px_w, rng)
    veins = np.abs(fractal(px_h, px_w, np.random.default_rng(11), 5) - .5)
    veins = np.clip(1 - veins * 18, 0, 1) ** 3
    base = np.array([62, 64, 78], float)
    img = base[None, None, :] * (0.70 + 0.65 * n[..., None]) + veins[..., None] * 22
    # теплe світло від центру, темні краї
    yy, xx = np.mgrid[0:px_h, 0:px_w]
    d = np.sqrt(((xx - px_w / 2) / (px_w * .55)) ** 2 + ((yy - px_h / 2) / (px_h * .6)) ** 2)
    light = np.clip(1.35 - 0.8 * d, 0.45, 1.3)
    warm = np.array([1.18, 1.05, 0.86])
    img = img * light[..., None] * (1 + (warm - 1)[None, None, :] * np.clip(1 - d, 0, 1)[..., None])
    half = (yy > px_h / 2)[..., None]
    if split:
        img = np.where(half, img * np.array([1.06, 1.0, 0.92]), img * np.array([0.92, 0.98, 1.08]))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    # великі плити підлоги + гравіювання арени
    dr = ImageDraw.Draw(im, 'RGBA')
    k = px_w / (W / mm)  # px на мм
    for i in range(1, 7):
        x = int(i * px_w / 7 + rng.integers(-8, 8)); dr.line([(x, 0), (x, px_h)], fill=(10, 10, 14, 70), width=3)
    for j in range(1, 5):
        y = int(j * px_h / 5 + rng.integers(-8, 8)); dr.line([(0, y), (px_w, y)], fill=(10, 10, 14, 70), width=3)
    cx, cy = px_w / 2, px_h / 2
    for r_mm, a in ((128, 60), (122, 40), (70, 50)):
        r = r_mm * k; dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(200, 170, 90, a), width=4)
    for s in range(24):
        ang = s * math.pi / 12
        dr.line([(cx + math.cos(ang) * 70 * k, cy + math.sin(ang) * 70 * k),
                 (cx + math.cos(ang) * 122 * k, cy + math.sin(ang) * 122 * k)], fill=(200, 170, 90, 22), width=3)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(path, quality=92)
    return path


def slot(c, x, y, flip, title=None, sub=None):
    # напівпрозора «ніша» під карту
    c.setFillColor(Color(0.02, 0.02, 0.05, alpha=0.38)); c.setStrokeColor(GOLD2); c.setLineWidth(0.8)
    c.roundRect(x, y, SW, SH, 3.2 * mm, stroke=1, fill=1)
    c.setStrokeColor(Color(0.89, 0.75, 0.36, alpha=0.55)); c.setLineWidth(0.35)
    c.roundRect(x + 1.6 * mm, y + 1.6 * mm, SW - 3.2 * mm, SH - 3.2 * mm, 2.2 * mm, stroke=1, fill=0)
    for (cx, cy, sx, sy) in [(x + 3 * mm, y + 3 * mm, 1, 1), (x + SW - 3 * mm, y + 3 * mm, -1, 1),
                             (x + 3 * mm, y + SH - 3 * mm, 1, -1), (x + SW - 3 * mm, y + SH - 3 * mm, -1, -1)]:
        design.corner_orn(c, cx, cy, sx, sy, GOLD, 2.6 * mm)
    # ледь помітний ромб у центрі
    c.setStrokeColor(Color(0.89, 0.75, 0.36, alpha=0.25)); c.setLineWidth(0.6)
    mx, my, s = x + SW / 2, y + SH / 2, 7 * mm
    p = c.beginPath(); p.moveTo(mx, my + s); p.lineTo(mx + s * .7, my); p.lineTo(mx, my - s); p.lineTo(mx - s * .7, my); p.close()
    c.drawPath(p, stroke=1, fill=0)
    if title:
        c.setFillColor(GOLD); c.setFont('Ruslan', 12); c.drawCentredString(mx, my - 14 * mm, title)
        if sub:
            c.setFillColor(Color(0.89, 0.8, 0.55, alpha=0.85)); c.setFont('Sans', 6.8)
            for i, line in enumerate(sub.split('\n')):
                c.drawCentredString(mx, my - 19 * mm - i * 3.3 * mm, line)


def medallion(c, cx, cy):
    design.rad_grad(c, design.rrect(c, cx - 15 * mm, cy - 15 * mm, 30 * mm, 30 * mm, 15 * mm), cx, cy, 15 * mm,
                    ['#6a5a2a', '#1e2650', '#0b1022'], [0, .55, 1])
    c.setStrokeColor(GOLD); c.setLineWidth(1.2); c.circle(cx, cy, 15 * mm, stroke=1, fill=0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.5); c.circle(cx, cy, 13.4 * mm, stroke=1, fill=0)
    for k in range(16):
        a = k * math.pi / 8; r1 = 11 * mm if k % 2 == 0 else 6 * mm
        p = c.beginPath(); p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a - .1) * 2.2 * mm, cy + math.sin(a - .1) * 2.2 * mm)
        p.lineTo(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        p.lineTo(cx + math.cos(a + .1) * 2.2 * mm, cy + math.sin(a + .1) * 2.2 * mm); p.close()
        c.setFillColor(GOLD if k % 2 == 0 else GOLD2); c.drawPath(p, stroke=0, fill=1)
    c.setFillColor(HexColor('#0b1022')); c.circle(cx, cy, 2.6 * mm, stroke=0, fill=1)
    c.setFillColor(GOLD); c.circle(cx, cy, 1.1 * mm, stroke=0, fill=1)


def divider(c):
    cy = H / 2
    for side in (-1, 1):
        x1, x2 = (W / 2 - 19 * mm, X0) if side < 0 else (W / 2 + 19 * mm, X0 + ROW)
        c.setStrokeColor(GOLD); c.setLineWidth(1.0); c.line(x1, cy + 1.2 * mm, x2, cy + 1.2 * mm); c.line(x1, cy - 1.2 * mm, x2, cy - 1.2 * mm)
        c.setStrokeColor(GOLD2); c.setLineWidth(.4); c.line(x1, cy + 3.2 * mm, x2, cy + 3.2 * mm); c.line(x1, cy - 3.2 * mm, x2, cy - 3.2 * mm)
        # ромбики вздовж лінії
        for i in range(1, 8):
            x = x1 + (x2 - x1) * i / 8; s = 1.8 * mm
            p = c.beginPath(); p.moveTo(x, cy + s); p.lineTo(x + s, cy); p.lineTo(x, cy - s); p.lineTo(x - s, cy); p.close()
            c.setFillColor(GOLD); c.drawPath(p, stroke=0, fill=1)
    # емблеми богів по краях лінії
    for i, (g, x) in enumerate([('Аурелія', X0 - 0.2 * mm), ('Мортесса', X0 + ROW + 0.2 * mm)]):
        pass
    medallion(c, W / 2, cy)
    c.setFillColor(GOLD)
    for txt, y, rot in (('ЗНАМЕНА БОГІВ', cy - 7.5 * mm, 0),):
        pass


def frame(c):
    c.setStrokeColor(GOLD); c.setLineWidth(1.6); c.roundRect(5 * mm, 5 * mm, W - 10 * mm, H - 10 * mm, 4 * mm, stroke=1, fill=0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.5); c.roundRect(7.5 * mm, 7.5 * mm, W - 15 * mm, H - 15 * mm, 3 * mm, stroke=1, fill=0)
    for (cx, cy, sx, sy) in [(10 * mm, 10 * mm, 1, 1), (W - 10 * mm, 10 * mm, -1, 1), (10 * mm, H - 10 * mm, 1, -1), (W - 10 * mm, H - 10 * mm, -1, -1)]:
        design.corner_orn(c, cx, cy, sx, sy, GOLD, 7 * mm)
    # підписи гравців (кожен читає зі свого боку)
    for flip in (0, 1):
        c.saveState()
        if flip: c.translate(W, H); c.rotate(180)
        c.setFillColor(GOLD); c.setFont('Ruslan', 13)
        c.drawCentredString(W / 2, 13 * mm, 'В І Й Н А   Б О Г І В')
        c.restoreState()


def player_board(c, who, bg):
    from reportlab.lib.pagesizes import A4
    PW, PH = landscape(A4)
    c.drawImage(bg, 0, 0, PW, PH)
    c.setStrokeColor(GOLD); c.setLineWidth(1.3); c.roundRect(4 * mm, 4 * mm, PW - 8 * mm, PH - 8 * mm, 3.5 * mm, stroke=1, fill=0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.45); c.roundRect(6 * mm, 6 * mm, PW - 12 * mm, PH - 12 * mm, 2.6 * mm, stroke=1, fill=0)
    for (cx, cy, sx, sy) in [(8.5 * mm, 8.5 * mm, 1, 1), (PW - 8.5 * mm, 8.5 * mm, -1, 1), (8.5 * mm, PH - 8.5 * mm, 1, -1), (PW - 8.5 * mm, PH - 8.5 * mm, -1, -1)]:
        design.corner_orn(c, cx, cy, sx, sy, GOLD, 5 * mm)
    # ліва колонка: Бог і Реліквія
    lx = 11 * mm
    slot(c, lx, PH - 11 * mm - SH, 0, 'БОГ', 'карта бога\nсила — 1 раз за хід')
    slot(c, lx, 11 * mm, 0, 'РЕЛІКВІЯ', 'зброя бога\nміцність — жетонами')
    # праворуч знизу: Колода, Склеп, Пастки
    rx = lx + SW + 9 * mm
    rw = PW - 11 * mm - rx
    g3 = (rw - 3 * SW) / 2
    for i, (t, sub) in enumerate([('КОЛОДА', 'сорочкою догори'), ('СКЛЕП', 'загиблі істоти\nй зіграні карти'), ('ПАСТКИ', 'сорочкою догори\nне більше 2')]):
        slot(c, rx + i * (SW + g3), 11 * mm, 0, t, sub)
    # праворуч зверху: треки
    top = PH - 13 * mm
    c.setFillColor(GOLD); c.setFont('Ruslan', 15); c.drawString(rx, top - 3 * mm, f'Знамена Богів · {who}')
    c.setFillColor(Color(0.89, 0.8, 0.55, alpha=0.85)); c.setFont('Sans', 6.8)
    c.drawRightString(rx + rw, top - 2.5 * mm, 'ставте монетку на поточне значення')
    c.setFillColor(GOLD); c.setFont('Sans-B', 7.5); c.drawString(rx, top - 11 * mm, "ЗДОРОВ'Я БОГА")
    r = 4.9 * mm; st = (rw - 2 * r) / 12
    for i in range(26):
        row, col = divmod(i, 13); v = 25 - i
        cx = rx + r + col * st; cy = top - 18.5 * mm - row * 11.5 * mm
        c.setFillColor(HexColor('#c0392b') if v > 10 else HexColor('#7a1f16')); c.setStrokeColor(GOLD2); c.setLineWidth(.6)
        c.circle(cx, cy, r, stroke=1, fill=1)
        c.setFillColor(HexColor('#ffffff')); c.setFont('Serif-B', 10); c.drawCentredString(cx, cy - 3.5, str(v))
    for k, (label, col) in enumerate([('МАКСИМУМ КРИСТАЛІВ', HexColor('#1b3f86')), ('МАНА ЗАРАЗ', HexColor('#2a62c9'))]):
        yy = top - 50 * mm - k * 14.5 * mm
        c.setFillColor(GOLD); c.setFont('Sans-B', 7.5); c.drawString(rx, yy + 6 * mm, label)
        stp = (rw - 9 * mm) / 10
        for i in range(11):
            cx = rx + 4.5 * mm + i * stp; s5 = 4.6 * mm
            p = c.beginPath(); p.moveTo(cx, yy + s5 * .9); p.lineTo(cx + s5 * .8, yy); p.lineTo(cx, yy - s5 * .9); p.lineTo(cx - s5 * .8, yy); p.close()
            c.setFillColor(col); c.setStrokeColor(GOLD2); c.setLineWidth(.5); c.drawPath(p, stroke=1, fill=1)
            c.setFillColor(HexColor('#ffffff')); c.setFont('Serif-B', 9); c.drawCentredString(cx, yy - 3.2, str(i))
    c.setFillColor(Color(0.89, 0.8, 0.55, alpha=0.8)); c.setFont('Sans', 6.2)
    c.drawString(rx, 11 * mm + SH + 2.5 * mm, 'Початок ходу: Максимум +1 (до 10) → Мана зараз = Максимум → розверніть істот → візьміть карту. Виснаження: 2, 3, 4…')


def build_boards(out):
    from reportlab.lib.pagesizes import A4
    PW, PH = landscape(A4)
    bg = 'art/planshet_bg.png' if os.path.exists('art/planshet_bg.png') else stone_bg('_tmp/planshet_bg.jpg', 1754, split=False)
    path = os.path.join(out, 'viyna_bohiv_7_planshety_A4.pdf')
    c = canvas.Canvas(path, pagesize=(PW, PH)); c.setTitle('Знамена Богів — планшети гравців (А4)')
    for who in ('Гравець 1', 'Гравець 2'):
        player_board(c, who, bg); c.showPage()
    c.save()
    return path


def draw_field(c, bg):
    c.drawImage(bg, 0, 0, W, H)
    frame(c)
    y_low = H / 2 - MID / 2 - SH
    y_high = H / 2 + MID / 2
    for i in range(6):
        slot(c, X0 + i * (SW + GAP), y_low, 0)
        slot(c, X0 + i * (SW + GAP), y_high, 1)
    divider(c)


def field_bg():
    return 'art/pole_bg.png' if os.path.exists('art/pole_bg.png') else stone_bg('_tmp/pole_bg.jpg')


def build(out):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'viyna_bohiv_6_pole_A3.pdf')
    c = canvas.Canvas(path, pagesize=(W, H)); c.setTitle('Знамена Богів — поле бою (А3)')
    draw_field(c, field_bg())
    c.showPage(); c.save()
    return path


def build_home(out):
    """Поле А3 на 2 аркушах А4 (книжкова). Лівий аркуш обрізати по пунктиру й накласти на правий (6 мм напуск)."""
    from reportlab.lib.pagesizes import A4
    aw, ah = A4
    bg = field_bg()
    path = os.path.join(out, 'viyna_bohiv_6_pole_2xA4.pdf')
    c = canvas.Canvas(path, pagesize=A4); c.setTitle('Знамена Богів — поле бою (2×А4, вдома)')
    for x0, label in ((6 * mm, 'ЛІВА половина: обріжте по пунктиру праворуч і наклейте на праву половину'),
                      (W / 2 - 6 * mm, 'ПРАВА половина: ліва смужка 6 мм — під клей, на неї ляже ліва половина')):
        c.saveState(); c.translate(-x0, 0); draw_field(c, bg); c.restoreState()
        cut = W / 2 - x0  # лінія стику в координатах сторінки
        c.setStrokeColor(HexColor('#ffffff')); c.setLineWidth(0.5); c.setDash(2, 2)
        c.line(cut, 0, cut, ah); c.setDash()
        for yy in (60 * mm, ah / 2, ah - 60 * mm):  # мітки суміщення
            c.line(cut - 3 * mm, yy, cut + 3 * mm, yy)
        c.setFillColor(HexColor('#ffffff')); c.setFont('Sans', 6.5)
        c.drawCentredString(aw / 2, ah - 7.5 * mm, label)
        c.showPage()
    c.save()
    return path


if __name__ == '__main__':
    o = sys.argv[1] if len(sys.argv) > 1 else 'outR'
    print(build(o), build_home(o), build_boards(o))
