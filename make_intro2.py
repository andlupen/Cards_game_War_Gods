# -*- coding: utf-8 -*-
"""Знайомство з грою для дружини — нова, «журнальна» версія (29.11). → deliver/viyna_bohiv_znaiomstvo.pdf"""
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, Color, white
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
import render, design
from design import emblem, THEME, corner_orn
from make_intro import card_png
from cards import GODS

PW, PH = A4
GOLD, GOLD2 = HexColor('#e8c868'), HexColor('#9c7a26')
TXT = HexColor('#f1e8d2'); SOFT = HexColor('#c9bb98')
TMP = '_tmp/zn2'; os.makedirs(TMP, exist_ok=True)
GCOL = {'Аурелія': '#e2b04a', 'Мортесса': '#8fb4e8', 'Ферон': '#8cc66a', 'Селестор': '#b393ff'}
TINT = {'Аурелія': (255, 190, 90), 'Мортесса': (110, 160, 235), 'Ферон': (120, 190, 90), 'Селестор': (165, 115, 255)}

BODY = ParagraphStyle('b', fontName='Phil', fontSize=12.6, leading=17.5, textColor=TXT)
BODYC = ParagraphStyle('bc', parent=BODY, alignment=TA_CENTER)
SMALL = ParagraphStyle('s', fontName='Phil', fontSize=11, leading=14.6, textColor=TXT)


def jpg(im, name, q=82):
    p = f'{TMP}/{name}.jpg'; im.convert('RGB').save(p, 'JPEG', quality=q, optimize=True); return p


def card_jpg(key, w_px=520):
    im = Image.open(card_png(key)).convert('RGB')
    im = im.resize((w_px, int(w_px * im.height / im.width)), Image.LANCZOS)
    return jpg(im, 'card_' + key.replace(':', '_'), 88)


def art_bg(src, w, h, blur=0, bright=.5, tint=None, focus=(.5, .4), name='bg'):
    """Кроп арту під розмір сторінки/смуги, затемнення, тонування."""
    im = Image.open(src).convert('RGB')
    W, H = im.size; r = w / h
    if W / H > r:
        nw = int(H * r); x0 = int(max(0, min(W - nw, W * focus[0] - nw / 2))); im = im.crop((x0, 0, x0 + nw, H))
    else:
        nh = int(W / r); y0 = int(max(0, min(H - nh, H * focus[1] - nh / 2))); im = im.crop((0, y0, W, y0 + nh))
    im = im.resize((int(w), int(h)), Image.LANCZOS)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    if tint: im = Image.blend(im, Image.new('RGB', im.size, tint), .15)
    im = ImageEnhance.Brightness(im).enhance(bright)
    return im


def fade_bottom(im, start=.45, col=(8, 11, 26)):
    w, h = im.size; m = Image.new('L', (1, h))
    for y in range(h):
        t = max(0, (y / h - start) / (1 - start)); m.putpixel((0, y), int(255 * min(1, t ** 1.2)))
    m = m.resize((w, h)); return Image.composite(Image.new('RGB', (w, h), col), im, m)


def page_bg(c, img_path=None):
    c.setFillColor(HexColor('#080b1a')); c.rect(0, 0, PW, PH, stroke=0, fill=1)
    if img_path: c.drawImage(ImageReader(img_path), 0, 0, PW, PH)
    # рамка
    c.setStrokeColor(GOLD); c.setLineWidth(1.1); c.roundRect(7 * mm, 7 * mm, PW - 14 * mm, PH - 14 * mm, 3 * mm, stroke=1, fill=0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.4); c.roundRect(9 * mm, 9 * mm, PW - 18 * mm, PH - 18 * mm, 2.4 * mm, stroke=1, fill=0)
    for (x, y, sx, sy) in [(11 * mm, 11 * mm, 1, 1), (PW - 11 * mm, 11 * mm, -1, 1), (11 * mm, PH - 11 * mm, 1, -1), (PW - 11 * mm, PH - 11 * mm, -1, -1)]:
        corner_orn(c, x, y, sx, sy, GOLD, 4.5 * mm)


def glow_text(c, x, y, s, font, size, col=GOLD):
    for i, a in ((5, .05), (3, .08), (1.6, .12)):
        c.setFillColor(Color(1, .85, .45, alpha=a)); c.setFont(font, size)
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            c.drawCentredString(x + dx, y + dy, s)
    c.setFillColor(HexColor('#2a1a04')); c.drawCentredString(x + .8, y - .8, s)
    c.setFillColor(col); c.drawCentredString(x, y, s)


def heading(c, y, s, sub=None, size=26):
    glow_text(c, PW / 2, y, s, 'Ruslan', size)
    c.setStrokeColor(GOLD2); c.setLineWidth(.6)
    c.line(PW / 2 - 60 * mm, y - 5 * mm, PW / 2 - 6 * mm, y - 5 * mm); c.line(PW / 2 + 6 * mm, y - 5 * mm, PW / 2 + 60 * mm, y - 5 * mm)
    c.setFillColor(GOLD); p = c.beginPath(); cx, cy = PW / 2, y - 5 * mm
    p.moveTo(cx, cy + 1.6 * mm); p.lineTo(cx + 2.4 * mm, cy); p.lineTo(cx, cy - 1.6 * mm); p.lineTo(cx - 2.4 * mm, cy); p.close(); c.drawPath(p, stroke=0, fill=1)
    if sub:
        c.setFillColor(SOFT); c.setFont('Phil-I', 11.5); c.drawCentredString(PW / 2, y - 12 * mm, sub)


def para(c, html, x, y_top, w, st=BODY):
    p = Paragraph(html, st); _, h = p.wrap(w, 1000); p.drawOn(c, x, y_top - h); return y_top - h


def panel(c, x, y, w, h, a=.62):
    c.setFillColor(Color(.03, .04, .1, alpha=a)); c.setStrokeColor(GOLD2); c.setLineWidth(.5)
    c.roundRect(x, y, w, h, 3 * mm, stroke=1, fill=1)


def draw_card_img(c, path, x, y, w, shadow=True):
    h = w * 88 / 63
    if shadow:
        c.saveState()
        for i in range(6, 0, -1):
            c.setFillColor(Color(0, 0, 0, alpha=.07)); c.roundRect(x - i * .4 * mm + 1 * mm, y - i * .4 * mm - 1 * mm, w + i * .8 * mm, h + i * .8 * mm, 3 * mm, stroke=0, fill=1)
        c.restoreState()
    c.drawImage(ImageReader(path), x, y, w, h)
    return h


# ---------------- сторінки ----------------
def cover(c):
    W, H = 1240, 1754
    base = Image.new('RGB', (W, H), (8, 11, 26))
    quads = [('Аурелія', 0, 0), ('Ферон', W // 2, 0), ('Селестор', 0, H // 2), ('Мортесса', W // 2, H // 2)]
    for g, px, py in quads:
        im = art_bg(f'art/БОГ-{g}.png', W // 2 + 240, H // 2 + 240, blur=1, bright=.78, tint=TINT[g], focus=(.45, .3))
        m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rectangle([120, 120, im.size[0] - 120, im.size[1] - 120], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(80))
        base.paste(im, (px - 120, py - 120), m)
    v = Image.new('L', (W, H), 0); d = ImageDraw.Draw(v)
    d.ellipse([W * .18, H * .3, W * .82, H * .7], fill=255); v = v.filter(ImageFilter.GaussianBlur(160))
    base = Image.composite(Image.new('RGB', (W, H), (6, 8, 20)), base, v.point(lambda a: int(a * .78)))
    page_bg(c, jpg(base, 'cover'))
    cx, cy = PW / 2, PH / 2
    for i in range(20, 0, -1):
        c.setFillColor(Color(1, .82, .4, alpha=.018)); c.circle(cx, cy + 8 * mm, 30 * mm + i * 2.2 * mm, stroke=0, fill=1)
    c.setFillColor(SOFT); c.setFont('Phil-I', 13); c.drawCentredString(cx, cy + 42 * mm, 'настільна карткова дуель для нас двох')
    glow_text(c, cx, cy + 18 * mm, 'ЗНАМЕНА', 'Ruslan', 48)
    glow_text(c, cx, cy - 4 * mm, 'БОГІВ', 'Ruslan', 58)
    c.setStrokeColor(GOLD); c.setLineWidth(.8); c.line(cx - 45 * mm, cy - 13 * mm, cx + 45 * mm, cy - 13 * mm)
    for i, g in enumerate(['Аурелія', 'Мортесса', 'Ферон', 'Селестор']):
        ex = cx + (i - 1.5) * 18 * mm; ey = cy - 23 * mm
        c.setFillColor(HexColor('#0b1022')); c.circle(ex, ey, 6 * mm, stroke=0, fill=1)
        c.setStrokeColor(GOLD); c.setLineWidth(.7); c.circle(ex, ey, 6 * mm, stroke=1, fill=0)
        emblem(c, g, ex, ey, 3.8 * mm, HexColor(GCOL[g]))
    para(c, 'Четверо богів ведуть свої армії.<br/>Ти обираєш одного — і ведеш його до перемоги.',
         PW / 2 - 70 * mm, cy - 34 * mm, 140 * mm, ParagraphStyle('cv', parent=BODYC, fontSize=13.5, leading=19))
    c.setFillColor(SOFT); c.setFont('Phil-I', 10); c.drawCentredString(cx, 16 * mm, 'Кожна партія інша · кожна карта — маленька історія')
    c.showPage()


def what(c):
    band = fade_bottom(art_bg('art/Ф1-07.png' if os.path.exists('art/Ф1-07.png') else 'art/А1-07.png', 1240, 560, bright=.85, focus=(.5, .45)), .35)
    page_bg(c)
    c.drawImage(ImageReader(jpg(band, 'what_band')), 7 * mm + .6, PH - 7 * mm - 85 * mm, PW - 14 * mm - 1.2, 85 * mm)
    page_bg_frame_only(c)
    heading(c, PH - 70 * mm, 'Що це за гра')
    y = para(c, 'Це дуель на двох. Кожен грає за <b>бога</b> зі своєю колодою з 30 карт: воїни, чудовиська, '
                'закляття, зброя і пастки. По черзі ми викладаємо карти на поле і б\'ємося.',
             22 * mm, PH - 90 * mm, PW - 44 * mm)
    # три «плитки»
    tiles = [('25', "здоров'я в кожного бога", '#2f9a37'), ('30', 'карт у колоді', '#3a6fd8'), ('20–30', 'хвилин триває партія', '#c9962a')]
    tw = (PW - 44 * mm - 2 * 6 * mm) / 3; ty = y - 30 * mm
    for i, (big, small, col) in enumerate(tiles):
        tx = 22 * mm + i * (tw + 6 * mm)
        panel(c, tx, ty, tw, 24 * mm, .7)
        c.setFillColor(HexColor(col)); c.setFont('Yeseva', 24); c.drawCentredString(tx + tw / 2, ty + 11 * mm, big)
        c.setFillColor(TXT); c.setFont('Phil', 10.5); c.drawCentredString(tx + tw / 2, ty + 4.5 * mm, small)
    y = para(c, '<b>Мета проста:</b> звести здоров\'я бога суперника з 25 до 0. Мана росте щоходу — спершу граєш '
                'маленьких бійців, а ближче до кінця виходять дракони й архангели.', 22 * mm, ty - 6 * mm, PW - 44 * mm)
    # як читати карту
    glow_text(c, PW / 2, y - 12 * mm, 'Як читати карту', 'Ruslan', 19)
    cw = 54 * mm; cx0 = 30 * mm; cy0 = max(16 * mm, y - 20 * mm - cw * 88 / 63)
    path = card_jpg('А1-07', 640)
    ch = draw_card_img(c, path, cx0, cy0, cw)
    import design2 as D
    D.use('Аурелія'); Z = D.Z
    def pt(px, py): return cx0 + px / D.SW * cw, cy0 + (D.SH - py) / D.SH * ch
    feats = [('Ціна', 'скільки мани коштує', pt(*Z['gem'])),
             ('Назва', '', pt((Z['banner'][0] + Z['banner'][1]) / 2, Z['banner'][2])),
             ('Вміння', 'що робить карта', pt(1450, (Z['text'][1] + Z['text'][3]) / 2)),
             ('Атака', 'сила удару', pt(*Z['atk'])),
             ("Здоров'я", 'скільки ударів витримає', pt(*Z['shield']))]
    lx = cx0 + cw + 14 * mm; top = cy0 + ch - 6 * mm; bot = cy0 + 8 * mm
    for i, (lab, sub, (fx, fy)) in enumerate(feats):
        ly = top - i * (top - bot) / (len(feats) - 1)
        c.setStrokeColor(GOLD); c.setLineWidth(.6); c.line(fx, fy, lx - 2 * mm, ly + 1.2 * mm)
        c.setFillColor(GOLD); c.circle(fx, fy, .9 * mm, stroke=0, fill=1); c.circle(lx - 2 * mm, ly + 1.2 * mm, .6 * mm, stroke=0, fill=1)
        c.setFillColor(GOLD); c.setFont('Ruslan', 14); c.drawString(lx, ly, lab)
        if sub: c.setFillColor(TXT); c.setFont('Phil', 10.5); c.drawString(lx, ly - 4.6 * mm, sub)
    c.showPage()


def page_bg_frame_only(c):
    c.setStrokeColor(GOLD); c.setLineWidth(1.1); c.roundRect(7 * mm, 7 * mm, PW - 14 * mm, PH - 14 * mm, 3 * mm, stroke=1, fill=0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.4); c.roundRect(9 * mm, 9 * mm, PW - 18 * mm, PH - 18 * mm, 2.4 * mm, stroke=1, fill=0)
    for (x, y, sx, sy) in [(11 * mm, 11 * mm, 1, 1), (PW - 11 * mm, 11 * mm, -1, 1), (11 * mm, PH - 11 * mm, 1, -1), (PW - 11 * mm, PH - 11 * mm, -1, -1)]:
        corner_orn(c, x, y, sx, sy, GOLD, 4.5 * mm)


GODINFO = [
    ('Аурелія', 'Світло й захист', 'Щити, охоронці, лікування. Її армію важко пробити, а перемагає вона в довгій грі.',
     'Підійде, якщо любиш надійний захист і спокійну гру.', ['А1-07', 'А1-02']),
    ('Мортесса', 'Смерть і зима', 'Кістяки, отрута, вампіри. Її загиблі воїни повертаються, а за силу вона платить власною кров\'ю.',
     'Підійде, якщо любиш хитрі обміни й ризик.', ['М1-07', 'М2-05']),
    ('Ферон', 'Звірі й ліс', 'Вовча зграя, ведмеді, древні дерева, буря. Швидкий натиск — звірі сильніші разом.',
     'Підійде, якщо любиш атакувати з першого ходу.', ['Ф1-02', 'Ф3-09']),
    ('Селестор', 'Магія й зорі', 'Закляття, дзеркала, пастки, вогняні елементалі. Суперник ніколи не знає, що його чекає.',
     'Підійде, якщо любиш задумати план і перехитрити.', ['С3-07', 'С2-06']),
]


def gods(c):
    page_bg(c)
    heading(c, PH - 26 * mm, 'Четверо богів', 'кожен грає по-своєму — обери того, хто ближчий')
    bh = 58 * mm; gap = 4.5 * mm; y0 = PH - 46 * mm
    for i, (g, dom, desc, fit, sig) in enumerate(GODINFO):
        y = y0 - (i + 1) * bh - i * gap; x = 13 * mm; w = PW - 26 * mm
        band = art_bg(f'art/БОГ-{g}.png', 1100, int(1100 * bh / w), bright=.5, tint=TINT[g], focus=(.5, .32))
        g2 = Image.new('L', band.size, 0); d = ImageDraw.Draw(g2)
        for xx in range(band.size[0]):
            d.line([(xx, 0), (xx, band.size[1])], fill=int(255 * max(0, min(1, (xx / band.size[0] - .25) / .45))))
        band = Image.composite(Image.new('RGB', band.size, (8, 11, 26)), band, g2.point(lambda a: int(a * .85)))
        c.saveState(); p = c.beginPath(); p.roundRect(x, y, w, bh, 3 * mm); c.clipPath(p, stroke=0, fill=0)
        c.drawImage(ImageReader(jpg(band, f'band_{i}')), x, y, w, bh); c.restoreState()
        c.setStrokeColor(HexColor(GCOL[g])); c.setLineWidth(.8); c.roundRect(x, y, w, bh, 3 * mm, stroke=1, fill=0)
        # мініатюра карти бога
        gw = 34 * mm; draw_card_img(c, card_jpg('GOD:' + g, 420), x + 5 * mm, y + (bh - gw * 88 / 63) / 2, gw)
        tx = x + 45 * mm; tw = w - 45 * mm - 44 * mm
        c.setFillColor(HexColor(GCOL[g])); c.setFont('Ruslan', 21); c.drawString(tx, y + bh - 12 * mm, g.upper())
        c.setFillColor(SOFT); c.setFont('Phil-I', 10.5); c.drawString(tx, y + bh - 17.5 * mm, f"{GODS[g]['title']} · {dom}")
        yy = para(c, desc, tx, y + bh - 21 * mm, tw, SMALL)
        para(c, f'<i><font color="{GCOL[g]}">{fit}</font></i>', tx, yy - 2 * mm, tw, SMALL)
        for k, cid in enumerate(sig):
            sw = 19 * mm; draw_card_img(c, card_jpg(cid, 300), x + w - 43 * mm + k * (sw + 2 * mm), y + (bh - sw * 88 / 63) / 2, sw, shadow=False)
    c.showPage()


def flow(c):
    page_bg(c)
    heading(c, PH - 26 * mm, 'Як проходить гра', 'по черзі, хід за ходом')
    steps = [('1', 'Нова мана', 'На початку ходу додаємо кристал мани і беремо карту з колоди.'),
             ('2', 'Граємо карти', 'Скільки дозволяє мана: істоти стають на поле, закляття спрацьовують одразу.'),
             ('3', 'Атакуємо', 'Істоти б\'ють бога суперника або його істот. Нова істота атакує з наступного ходу.'),
             ('4', 'Сила бога', 'Раз за хід можна використати особливу силу свого бога.')]
    sw = (PW - 30 * mm - 3 * 5 * mm) / 4; sy = PH - 108 * mm
    for i, (n, t, d) in enumerate(steps):
        sx = 15 * mm + i * (sw + 5 * mm)
        panel(c, sx, sy, sw, 60 * mm, .7)
        c.setFillColor(HexColor('#0b1022')); c.circle(sx + sw / 2, sy + 60 * mm, 7 * mm, stroke=0, fill=1)
        c.setStrokeColor(GOLD); c.setLineWidth(.9); c.circle(sx + sw / 2, sy + 60 * mm, 7 * mm, stroke=1, fill=0)
        c.setFillColor(GOLD); c.setFont('Yeseva', 18); c.drawCentredString(sx + sw / 2, sy + 60 * mm - 6, n)
        c.setFillColor(GOLD); c.setFont('Ruslan', 13.5); c.drawCentredString(sx + sw / 2, sy + 46 * mm, t)
        para(c, d, sx + 3.5 * mm, sy + 41 * mm, sw - 7 * mm, ParagraphStyle('st', parent=SMALL, alignment=TA_CENTER, fontSize=10.5, leading=13.6))
    glow_text(c, PW / 2, sy - 14 * mm, 'Що робить гру цікавою', 'Ruslan', 19)
    feats = [('М1-12', 'Карти долі', 'кидаєш кубик — і доля може посміхнутися… або ні.'),
             ('С2-11', 'Пастки', 'кладеш карту сорочкою догори — вона спрацює сама в хід суперника.'),
             ('С3-06', 'Вогонь, гниль, кров', 'тривалі ефекти, що поступово виснажують ворогів.'),
             ('А1-03', 'Охоронці', 'поки охоронець на полі, суперник мусить бити спершу його.'),
             ('АЛ-01', 'Скарбниця нагород', 'за дві перемоги поспіль тягнеш рідкісну карту — і колода росте разом з нами.')]
    rh = 25 * mm; ry0 = sy - 24 * mm
    for i, (aid, t, d) in enumerate(feats):
        ry = ry0 - (i + 1) * rh + 2 * mm
        th = art_bg(f'art/{aid}.png', 360, 220, bright=.95)
        c.saveState(); p = c.beginPath(); p.roundRect(15 * mm, ry, 36 * mm, rh - 4 * mm, 2 * mm); c.clipPath(p, stroke=0, fill=0)
        c.drawImage(ImageReader(jpg(th, f'feat_{i}')), 15 * mm, ry, 36 * mm, rh - 4 * mm); c.restoreState()
        c.setStrokeColor(GOLD2); c.setLineWidth(.5); c.roundRect(15 * mm, ry, 36 * mm, rh - 4 * mm, 2 * mm, stroke=1, fill=0)
        c.setFillColor(GOLD); c.setFont('Ruslan', 14); c.drawString(57 * mm, ry + rh - 10.5 * mm, t)
        para(c, d, 57 * mm, ry + rh - 12.5 * mm, PW - 57 * mm - 18 * mm, SMALL)
    c.showPage()


def start(c):
    bgim = art_bg('art/БОГ-Ферон.png', 1240, 1754, blur=6, bright=.32, focus=(.45, .4))
    page_bg(c, jpg(bgim, 'start_bg'))
    heading(c, PH - 26 * mm, 'Як почнемо')
    panel(c, 18 * mm, PH - 112 * mm, PW - 36 * mm, 72 * mm, .66)
    y = para(c, 'Усе для гри ми надрукуємо самі: карти, поле бою, планшети з треками здоров\'я й мани, фішки і навіть '
                'кубик. На кожного — пам\'ятки, тож нічого не треба запам\'ятовувати.', 25 * mm, PH - 48 * mm, PW - 50 * mm)
    y = para(c, '<b>Перша партія — навчальна:</b> граємо з відкритими картами, радимося вголос. '
                'Уже за дві-три партії все стане зрозуміло.', 25 * mm, y - 4 * mm, PW - 50 * mm)
    para(c, '<b>Потім</b> — власні колоди, нейтральні знамена з найманцями, механізмами, магами й чудовиськами '
            'і полювання за рідкісними картами зі Скарбниці. Ведемо «Літопис перемог» — кожна партія має значення.',
         25 * mm, y - 4 * mm, PW - 50 * mm)
    glow_text(c, PW / 2, PH - 140 * mm, 'Обирай свого бога!', 'Ruslan', 30)
    gw = 42 * mm; gap = 4.5 * mm; x0 = (PW - 4 * gw - 3 * gap) / 2
    for i, g in enumerate(['Аурелія', 'Мортесса', 'Ферон', 'Селестор']):
        draw_card_img(c, card_jpg('GOD:' + g, 520), x0 + i * (gw + gap), PH - 152 * mm - gw * 88 / 63, gw)
    c.setFillColor(SOFT); c.setFont('Phil-I', 12); c.drawCentredString(PW / 2 - 3 * mm, 22 * mm, 'Чекаю на першу партію')
    c.setFillColor(HexColor('#d9534f')); c.setFont('Sans', 13); c.drawString(PW / 2 + c.stringWidth('Чекаю на першу партію', 'Phil-I', 12) / 2 - 1 * mm, 22 * mm, '♥')
    c.showPage()


def build(out='deliver/viyna_bohiv_znaiomstvo.pdf'):
    c = canvas.Canvas(out, pagesize=A4); c.setTitle('Знамена Богів — знайомство')
    cover(c); what(c); gods(c); flow(c); start(c)
    c.save(); return out


if __name__ == '__main__':
    print(build())
