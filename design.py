# -*- coding: utf-8 -*-
"""Дизайн карт «Знамена Богів»: фентезійна рамка, сцени-заглушки, різні вікна для типів карт."""
import math, os, random, re
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, Color, white, black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from cards import PACKS, GODS

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + os.sep
pdfmetrics.registerFont(TTFont('Ruslan', FONTS + 'CormorantSC-Bold.ttf'))  # титульний шрифт (без стилізації під старослов'янське письмо)
pdfmetrics.registerFont(TTFont('Yeseva', FONTS + 'YesevaOne-Regular.ttf'))
pdfmetrics.registerFont(TTFont('Phil', FONTS + 'Philosopher-Regular.ttf'))
pdfmetrics.registerFont(TTFont('Phil-B', FONTS + 'Philosopher-Bold.ttf'))
pdfmetrics.registerFont(TTFont('Phil-I', FONTS + 'Philosopher-Italic.ttf'))
registerFontFamily('Phil', normal='Phil', bold='Phil-B', italic='Phil-I', boldItalic='Phil-B')

CW, CH = 63 * mm, 88 * mm

# метал рамки (світлий, середній, темний), фон-окантовка, акцент, небо сцени
THEME = {
    'Аурелія':   dict(m=('#fbe7a1', '#d2a43c', '#7a5413'), rim='#2a1d05', pat='#3d2c0b', acc='#ffe08a', gem='#f0b429',
                   sky=('#fff2c4', '#f6c25e', '#c9662a'), far='#e2a35a', mid='#b8743a', near='#6e4019', ink='#3a2708'),
    'Мортесса': dict(m=('#e8eef7', '#9aa9c0', '#3e4a60'), rim='#090d16', pat='#141c2c', acc='#cfe0f7', gem='#8fb3e6',
                   sky=('#0e1626', '#2c3d5c', '#7c93b6'), far='#5a6c8c', mid='#3a4964', near='#1a2234', ink='#0d1320'),
    'Ферон': dict(m=('#e6f0c2', '#8fae5a', '#33481f'), rim='#0a1508', pat='#152612', acc='#c6e59a', gem='#7fc24a',
                   sky=('#2a3b2a', '#7b8f5a', '#e3b56a'), far='#5f7a54', mid='#2f4a2c', near='#132213', ink='#0f1d0e'),
    'Селестор':  dict(m=('#ece4ff', '#9d8ad6', '#3c2c78'), rim='#0e0820', pat='#1c1238', acc='#d7ccff', gem='#a98cff',
                   sky=('#070414', '#21154a', '#5a3fa0'), far='#3a2a6e', mid='#26194d', near='#120b28', ink='#140c2a'),
    'Каліксар': dict(m=('#f6dfa0', '#c08a2e', '#5a1a12'), rim='#140606', pat='#2a0c0a', acc='#f3c96a', gem='#d4a017',
                   sky=('#1a0808', '#5a1a14', '#c9842a'), far='#7a3a1c', mid='#4a1a12', near='#200a08', ink='#1c0806'),
    'Нейтр':  dict(m=('#f2f2f5', '#a7a7b3', '#4a4a55'), rim='#121216', pat='#1d1d24', acc='#e6e6ee', gem='#c9c9d6',
                   sky=('#1b1b24', '#4b4b5c', '#a2a2b5'), far='#6a6a7c', mid='#43434f', near='#22222a', ink='#16161c'),
}
PARCH1, PARCH2 = HexColor('#f7efd9'), HexColor('#e6d6ad')
INK = HexColor('#22190c')
RED, BLACKV = HexColor('#b3261e'), HexColor('#1b1410')

KW = ['Передсмертний хрип', 'Надмір', "Сум'яття", 'Посилення', 'Перетворіть', 'Охоронець', 'Шипи', 'Оберіг', 'Оберегу', 'Тінь', 'Лють', 'Подвійний удар', 'Регенерація', 'Відродження', 'Передбачення', 'Відлуння', 'Броня', 'Броні', 'Щит', 'Ривок', 'Наскок', 'Смертоносність', 'Вампіризм', 'Клич', 'Зграя',
      'Зростання', 'Чари', 'Приспати', 'Прокляти', 'Зцілення', 'Пастка', 'Пожертвуйте', 'пожертвувати',
      'Не атакує', 'Міцність', 'Борг', 'Найм', 'Опік', 'Гниль', 'Кровотечу', 'Кровотеча', 'Киньте кубик', 'киньте кубик']
KW_RE = re.compile(r'(?<![\w\'])(' + '|'.join(sorted(map(re.escape, KW), key=len, reverse=True)) + r')(?![\w\'])')
TYPE_UA = {'creature': 'Істота', 'spell': 'Закляття', 'trap': 'Пастка', 'relic': 'Реліквія', 'banner': 'Знамено'}
FLAVOR = {
    'Нічний злодюжка': '«Твій гаманець був важкий. Я допоміг.»',
    'Вільний клинок': 'Служить тому, хто платить. Сьогодні — тобі.',
    'Заводний солдат': 'Тік-так. Крок. Тік-так. Удар.',
    'Голем горнила': 'Викуваний із міді та жару. Не знає ні болю, ні страху.',
    'Самостріл мурів': 'Йому не треба спати. Тільки нові болти.',
    'Гоблін-шкуродер': 'Малий, злий і завжди голодний.',
    'Огр-людожер': 'Спершу б\'є. Потім думає. Іноді.',
    'Вивідач Сірої зграї': 'Перший чує здобич. Перший кличе зграю.',
    'Саламандра горнила': 'Маленька, але жар від неї — справжній.',
    'Рукавиці перевертня': 'Зняті з того, хто не повернувся з повні.',
    'Кістяк': 'Склеп не відпускає своїх.',
    'Вовченя': 'Скоро виросте.',
    'Кістяк-мандрівець': 'Він ще пам\'ятає дорогу додому. Але дому вже немає.',
    'Вовк праліса': 'У пралісі не буває самотніх вовків — лише ті, що відстали.',
    'Кабан-іклань': 'Не звертає. Ніколи.',
    'Бурий ведмідь': 'Хазяїн лісу не поспішає. Він і так усе встигне.',
}
ART_DIR = os.path.join(os.path.dirname(__file__), 'art')


def H(s):
    return HexColor(s) if isinstance(s, str) else s


def clean(t):
    return t.replace('−', '–').replace('≤', 'до').replace('♥', '')


ZR_RE = re.compile(r'Зростання(</b>)?\s(\d+)')
DICE_RE = re.compile(r'\.\s(\d(?:–\d)?)\s—')


def rich(t):
    t = clean(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    import i18n
    lang = i18n.cur()
    if lang != 'uk':      # ru/en: власний список слів і правило «Growth N (+N/+N)»
        t = i18n.kw_re(lang).sub(r'<b>\1</b>', t)
        zr, g = i18n.growth_re(lang)
        t = zr.sub(lambda m: f'{g}{m.group(1) or ""} {m.group(2)} (+{m.group(2)}/+{m.group(2)})', t)
        if i18n.data(lang)['die'] in t.lower():
            t = DICE_RE.sub(lambda m: f'.<br/><b>{m.group(1)}</b> —', t)
        return t
    t = KW_RE.sub(r'<b>\1</b>', t)
    t = ZR_RE.sub(lambda m: f'Зростання{m.group(1) or ""} {m.group(2)} (+{m.group(2)}/+{m.group(2)})', t)
    if 'кубик' in t:
        t = DICE_RE.sub(lambda m: f'.<br/><b>{m.group(1)}</b> —', t)
    return t


def mixc(a, b, f):
    a, b = H(a), H(b)
    return Color(a.red + (b.red - a.red) * f, a.green + (b.green - a.green) * f, a.blue + (b.blue - a.blue) * f)


# ---------------- примітиви ----------------
def path_poly(c, pts, close=True):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def lin_grad(c, path, x0, y0, x1, y1, cols, pos=None):
    c.saveState()
    c.clipPath(path, stroke=0, fill=0)
    c.linearGradient(x0, y0, x1, y1, [H(x) for x in cols], pos, extend=True)
    c.restoreState()


def rad_grad(c, path, cx, cy, r, cols, pos=None):
    c.saveState()
    c.clipPath(path, stroke=0, fill=0)
    c.radialGradient(cx, cy, r, [H(x) for x in cols], pos, extend=True)
    c.restoreState()


def rrect(c, x, y, w, h, r):
    p = c.beginPath(); p.roundRect(x, y, w, h, r); return p


def outlined_text(c, x, y, s, font, size, fill=white, stroke=None, sw=1.2, center=True):
    t = c.beginText()
    t.setFont(font, size)
    w = c.stringWidth(s, font, size)
    t.setTextOrigin(x - w / 2 if center else x, y)
    if stroke is not None:
        c.saveState()
        c.setStrokeColor(stroke); c.setLineWidth(sw); c.setLineJoin(1)
        t.setTextRenderMode(1)
        t.textOut(s); c.drawText(t)
        c.restoreState()
        t = c.beginText(); t.setFont(font, size); t.setTextOrigin(x - w / 2 if center else x, y)
    c.setFillColor(fill)
    t.setTextRenderMode(0)
    t.textOut(s); c.drawText(t)


def fit(c, s, font, size, maxw, minsize=5.5):
    while size > minsize and c.stringWidth(s, font, size) > maxw:
        size -= 0.2
    return size


# ---------------- емблеми ----------------
def emblem(c, god, cx, cy, r, col):
    c.saveState()
    c.setFillColor(col); c.setStrokeColor(col)
    if god == 'Аурелія':
        c.circle(cx, cy, r * 0.42, stroke=0, fill=1)
        for i in range(12):
            a = i * math.pi / 6
            c.drawPath(path_poly(c, [(cx + math.cos(a - .13) * r * .55, cy + math.sin(a - .13) * r * .55),
                                     (cx + math.cos(a) * r, cy + math.sin(a) * r),
                                     (cx + math.cos(a + .13) * r * .55, cy + math.sin(a + .13) * r * .55)]), stroke=0, fill=1)
    elif god == 'Мортесса':
        c.setLineWidth(r * 0.12); c.setLineCap(1)
        for i in range(6):
            a = i * math.pi / 3 + math.pi / 2
            c.line(cx, cy, cx + math.cos(a) * r, cy + math.sin(a) * r)
            for tt in (0.55, 0.8):
                bx, by = cx + math.cos(a) * r * tt, cy + math.sin(a) * r * tt
                for s in (-1, 1):
                    b = a + s * 0.7
                    c.line(bx, by, bx + math.cos(b) * r * .26, by + math.sin(b) * r * .26)
    elif god == 'Ферон':
        for w, y0, h in [(1.0, -.45, .6), (.78, -.08, .55), (.55, .3, .55)]:
            c.drawPath(path_poly(c, [(cx - r * w, cy + r * y0), (cx + r * w, cy + r * y0), (cx, cy + r * (y0 + h + .15))]),
                       stroke=0, fill=1)
        c.rect(cx - r * .12, cy - r * .85, r * .24, r * .42, stroke=0, fill=1)
    elif god == 'Каліксар':       # терези угоди
        c.setLineWidth(r * 0.1); c.setLineCap(1)
        c.line(cx, cy - r * .75, cx, cy + r * .7)                       # стовп
        c.line(cx - r * .85, cy + r * .45, cx + r * .85, cy + r * .45)  # коромисло
        c.circle(cx, cy + r * .8, r * .13, stroke=0, fill=1)
        c.drawPath(path_poly(c, [(cx - r * .42, cy - r * .9), (cx + r * .42, cy - r * .9), (cx, cy - r * .62)]), stroke=0, fill=1)
        for sx in (-1, 1):
            px = cx + sx * r * .85
            c.setLineWidth(r * 0.05)
            c.line(px, cy + r * .45, px - r * .28, cy - r * .1); c.line(px, cy + r * .45, px + r * .28, cy - r * .1)
            p = c.beginPath(); p.moveTo(px - r * .36, cy - r * .1); p.lineTo(px + r * .36, cy - r * .1)
            p.arcTo(px - r * .36, cy - r * .42, px + r * .36, cy + r * .22, 180, 180); p.close()
            c.drawPath(p, stroke=0, fill=1)
    elif god == 'Селестор':
        pts = []
        for i in range(16):
            a = i * math.pi / 8 + math.pi / 2
            rr = r if i % 2 == 0 else r * .42
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        c.drawPath(path_poly(c, pts), stroke=0, fill=1)
    else:
        world_tree(c, cx, cy, r, col)
    c.restoreState()


def world_tree(c, cx, cy, r, col, lw=None):
    c.saveState()
    c.setStrokeColor(col); c.setFillColor(col); c.setLineCap(1); c.setLineJoin(1)
    c.setLineWidth(lw or r * 0.07)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.setLineWidth((lw or r * 0.07) * 1.6)
    c.line(cx, cy - r * .62, cx, cy + r * .55)
    def br(x, y, a, L, d):
        if d == 0:
            c.circle(x, y, r * .045, stroke=0, fill=1); return
        x2, y2 = x + math.cos(a) * L, y + math.sin(a) * L
        c.setLineWidth(max(0.4, r * .02 * d))
        c.line(x, y, x2, y2)
        br(x2, y2, a + 0.42, L * .66, d - 1); br(x2, y2, a - 0.42, L * .66, d - 1)
    br(cx, cy + r * .1, math.pi / 2 + .55, r * .38, 3)
    br(cx, cy + r * .1, math.pi / 2 - .55, r * .38, 3)
    br(cx, cy + r * .45, math.pi / 2, r * .25, 2)
    # коріння
    for s in (-1, 1):
        p = c.beginPath(); p.moveTo(cx, cy - r * .45)
        p.curveTo(cx + s * r * .15, cy - r * .6, cx + s * r * .45, cy - r * .55, cx + s * r * .62, cy - r * .78)
        c.setLineWidth(r * .05); c.drawPath(p, stroke=1, fill=0)
        p = c.beginPath(); p.moveTo(cx, cy - r * .55)
        p.curveTo(cx + s * r * .1, cy - r * .75, cx + s * r * .25, cy - r * .8, cx + s * r * .3, cy - r * .95)
        c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


# ---------------- вишиванка ----------------
def vyshyvanka_strip(c, x, y, w, h, c1=None, c2=None, step=None):
    """Нейтральний розділювач: подвійна золота лінія з ромбом по центру."""
    gold = H('#c9a24a')
    c.saveState(); c.setStrokeColor(gold); c.setFillColor(gold)
    cy = y + h / 2
    c.setLineWidth(.5); c.line(x, cy + h * .22, x + w, cy + h * .22); c.line(x, cy - h * .22, x + w, cy - h * .22)
    cx = x + w / 2; r = h * .55
    p = c.beginPath(); p.moveTo(cx - r, cy); p.lineTo(cx, cy + r); p.lineTo(cx + r, cy); p.lineTo(cx, cy - r); p.close()
    c.setFillColor(H('#14110d')); c.drawPath(p, stroke=1, fill=1)
    c.restoreState()

def rim_pattern(c, x, y, w, h, col):
    c.saveState()
    c.clipPath(rrect(c, x, y, w, h, 0), stroke=0, fill=0)
    c.setFillColor(col)
    s = 1.1 * mm; st = 3.2 * mm
    yy = y
    row = 0
    while yy < y + h + st:
        xx = x + (st / 2 if row % 2 else 0)
        while xx < x + w + st:
            c.drawPath(path_poly(c, [(xx, yy + s), (xx + s, yy), (xx, yy - s), (xx - s, yy)]), stroke=0, fill=1)
            xx += st
        yy += st * .55; row += 1
    c.restoreState()


def corner_orn(c, x, y, sx, sy, col, r=3.2 * mm):
    c.saveState()
    c.setFillColor(col); c.setStrokeColor(col); c.setLineWidth(0.7); c.setLineCap(1)
    s = r * .42
    c.drawPath(path_poly(c, [(x, y + sy * s), (x + sx * s, y), (x, y - sy * s), (x - sx * s, y)]), stroke=0, fill=1)
    p = c.beginPath(); p.moveTo(x + sx * s * 1.2, y)
    p.curveTo(x + sx * r * .9, y, x + sx * r, y + sy * r * .25, x + sx * r * 1.25, y + sy * r * .05)
    c.drawPath(p, stroke=1, fill=0)
    p = c.beginPath(); p.moveTo(x, y + sy * s * 1.2)
    p.curveTo(x, y + sy * r * .9, x + sx * r * .25, y + sy * r, x + sx * r * .05, y + sy * r * 1.25)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


# ---------------- рамка ----------------
def frame(c, x, y, god, token=False):
    T = THEME[god]
    # окантовка з орнаментом
    c.setFillColor(H(T['rim'])); c.rect(x, y, CW, CH, stroke=0, fill=1)
    rim_pattern(c, x, y, CW, CH, H(T['pat']))
    # металева рамка
    fx, fy, fw, fh = x + 1.6 * mm, y + 1.6 * mm, CW - 3.2 * mm, CH - 3.2 * mm
    m1, m2, m3 = T['m']
    if token:
        m1, m2, m3 = THEME['Нейтр']['m']
    lin_grad(c, rrect(c, fx, fy, fw, fh, 2.6 * mm), fx, fy + fh, fx + fw, fy, [m1, m2, m3, m2, m1], [0, .3, .55, .8, 1])
    c.setStrokeColor(H(m3)); c.setLineWidth(0.9)
    c.roundRect(fx, fy, fw, fh, 2.6 * mm, stroke=1, fill=0)
    # внутрішня панель
    ix, iy, iw, ih = x + 3.3 * mm, y + 3.3 * mm, CW - 6.6 * mm, CH - 6.6 * mm
    lin_grad(c, rrect(c, ix, iy, iw, ih, 1.8 * mm), ix, iy + ih, ix, iy,
             [mixc(T['rim'], m2, .35), H(T['rim']), mixc(T['rim'], m2, .25)], [0, .55, 1])
    c.setStrokeColor(H(m1)); c.setLineWidth(0.45)
    c.roundRect(ix, iy, iw, ih, 1.8 * mm, stroke=1, fill=0)
    for (cx, cy, sx, sy) in [(ix + 1.4 * mm, iy + 1.4 * mm, 1, 1), (ix + iw - 1.4 * mm, iy + 1.4 * mm, -1, 1),
                             (ix + 1.4 * mm, iy + ih - 1.4 * mm, 1, -1), (ix + iw - 1.4 * mm, iy + ih - 1.4 * mm, -1, -1)]:
        corner_orn(c, cx, cy, sx, sy, H(m1), 2.2 * mm)


def window_path(c, kind, x, y, w, h):
    p = c.beginPath()
    if kind == 'creature':      # арка
        r = w / 2
        rise = h * .28
        p.moveTo(x, y); p.lineTo(x + w, y); p.lineTo(x + w, y + h - rise)
        p.curveTo(x + w, y + h - rise * .1, x + w * .78, y + h, x + w / 2, y + h)
        p.curveTo(x + w * .22, y + h, x, y + h - rise * .1, x, y + h - rise)
        p.close()
    elif kind == 'spell':       # медальйон
        p.roundRect(x, y, w, h, h * .48)
    elif kind == 'relic':       # восьмикутник
        k = 5 * mm
        return path_poly(c, [(x + k, y), (x + w - k, y), (x + w, y + k), (x + w, y + h - k), (x + w - k, y + h),
                             (x + k, y + h), (x, y + h - k), (x, y + k)])
    elif kind == 'trap':        # гострі боки
        k = 4.5 * mm
        return path_poly(c, [(x + k, y), (x + w - k, y), (x + w, y + h / 2), (x + w - k, y + h),
                             (x + k, y + h), (x, y + h / 2)])
    else:
        p.roundRect(x, y, w, h, 1.5 * mm)
    return p


# ---------------- сцени-заглушки ----------------
def hills(c, x, y, w, h, base, amp, col, rnd, n=5, alpha=1.0):
    pts = [(x - 2, y - 2)]
    k = n * 4
    ph = rnd.random() * 6
    for i in range(k + 1):
        xx = x + w * i / k
        yy = y + base + amp * (math.sin(i / k * math.pi * n / 2 + ph) * .6 + math.sin(i / k * math.pi * n * 1.3 + ph * 2) * .4)
        pts.append((xx, yy))
    pts.append((x + w + 2, y - 2))
    c.saveState(); c.setFillColor(col)
    if alpha < 1: c.setFillAlpha(alpha)
    c.drawPath(path_poly(c, pts), stroke=0, fill=1); c.restoreState()


def pine(c, x, y, s, col):
    c.setFillColor(col)
    for i, (w, y0, hh) in enumerate([(1.0, 0.0, .55), (.78, .32, .5), (.55, .62, .48)]):
        c.drawPath(path_poly(c, [(x - s * w * .5, y + s * y0), (x + s * w * .5, y + s * y0), (x, y + s * (y0 + hh))]),
                   stroke=0, fill=1)
    c.rect(x - s * .05, y - s * .15, s * .1, s * .2, stroke=0, fill=1)


def mound(c, x, y, w, h, col):
    p = c.beginPath(); p.moveTo(x - w / 2, y)
    p.curveTo(x - w * .35, y + h * 1.1, x + w * .35, y + h * 1.1, x + w / 2, y); p.close()
    c.setFillColor(col); c.drawPath(p, stroke=0, fill=1)


def scene(c, god, x, y, w, h, seed, ctype):
    T = THEME[god] if god in THEME else THEME['Нейтр']
    rnd = random.Random(seed)
    box = rrect(c, x - 1, y - 1, w + 2, h + 2, 0)
    s1, s2, s3 = T['sky']
    lin_grad(c, box, x, y + h, x, y, [s1, s2, s3], [0, .55, 1])
    c.saveState()
    gx = x + w * rnd.uniform(.25, .75); gy = y + h * rnd.uniform(.5, .72)
    if god == 'Аурелія':
        c.setFillColor(white); c.setFillAlpha(.18)
        for i in range(14):
            a = i * math.pi / 7 + rnd.random() * .2
            c.drawPath(path_poly(c, [(gx, gy), (gx + math.cos(a - .07) * w, gy + math.sin(a - .07) * w),
                                     (gx + math.cos(a + .07) * w, gy + math.sin(a + .07) * w)]), stroke=0, fill=1)
        c.setFillAlpha(1)
        rad_grad(c, rrect(c, gx - h * .5, gy - h * .5, h, h, h * .5), gx, gy, h * .5,
                 [Color(1, 1, .9), Color(1, .9, .55, alpha=0) if False else H('#ffd77a'), H(s2)], [0, .3, 1])
        c.setFillColor(H('#fff6d8')); c.circle(gx, gy, h * .14, stroke=0, fill=1)
        hills(c, x, y, w, h, h * .42, h * .06, H(T['far']), rnd, 3)
        hills(c, x, y, w, h, h * .28, h * .07, H(T['mid']), rnd, 4)
        hills(c, x, y, w, h, h * .13, h * .06, H(T['near']), rnd, 5)
        c.setStrokeColor(H(T['near'])); c.setLineWidth(.6)
        for _ in range(rnd.randint(2, 4)):
            bx, by = x + w * rnd.uniform(.1, .9), y + h * rnd.uniform(.6, .9); s = rnd.uniform(1, 1.8) * mm
            p = c.beginPath(); p.moveTo(bx - s, by + s * .4); p.curveTo(bx - s * .5, by + s * .6, bx - s * .2, by + s * .3, bx, by)
            p.curveTo(bx + s * .2, by + s * .3, bx + s * .5, by + s * .6, bx + s, by + s * .4); c.drawPath(p, stroke=1, fill=0)
    elif god == 'Мортесса':
        for _ in range(40):
            c.setFillColor(white); c.setFillAlpha(rnd.uniform(.3, .9))
            c.circle(x + w * rnd.random(), y + h * rnd.uniform(.35, 1), rnd.uniform(.15, .45), stroke=0, fill=1)
        c.setFillAlpha(1)
        rad_grad(c, rrect(c, gx - h * .35, gy - h * .35, h * .7, h * .7, h * .35), gx, gy, h * .35,
                 [H('#f4f7ff'), H('#8fa3c8'), H(s2)], [0, .35, 1])
        c.setFillColor(H('#f4f7ff')); c.circle(gx, gy, h * .12, stroke=0, fill=1)
        c.setFillColor(H(s2)); c.circle(gx + h * .05, gy + h * .03, h * .1, stroke=0, fill=1)
        hills(c, x, y, w, h, h * .3, h * .03, H(T['far']), rnd, 2)
        for _ in range(rnd.randint(3, 5)):
            mound(c, x + w * rnd.random(), y + h * rnd.uniform(.12, .22), w * rnd.uniform(.25, .45), h * rnd.uniform(.1, .2),
                  H(T['mid']))
        hills(c, x, y, w, h, h * .1, h * .03, H('#cfd9ea'), rnd, 3)
        c.setStrokeColor(H(T['near'])); c.setLineWidth(.7)
        for _ in range(rnd.randint(1, 2)):
            tx = x + w * rnd.uniform(.1, .9); ty = y + h * .12
            c.line(tx, ty, tx, ty + h * .35)
            for k in range(4):
                yy = ty + h * (.12 + k * .06); d = (1 if k % 2 else -1) * h * .1
                c.line(tx, yy, tx + d, yy + h * .07)
    elif god == 'Ферон':
        rad_grad(c, rrect(c, gx - h * .4, gy - h * .4, h * .8, h * .8, h * .4), gx, gy, h * .4,
                 [H('#fff3c8'), H('#e3b56a'), H(s2)], [0, .3, 1])
        c.setFillColor(H('#fff6dc')); c.circle(gx, gy, h * .13, stroke=0, fill=1)
        hills(c, x, y, w, h, h * .45, h * .12, H(T['far']), rnd, 2)
        rows = [(T['far'], .32, .22, 9), (T['mid'], .18, .32, 7), (T['near'], .02, .48, 5)]
        if ctype == 'creature':
            rows = [(T['far'], .36, .2, 9), (T['mid'], .22, .26, 7)]
        for row, (col, base, sz, n) in enumerate(rows):
            for i in range(n):
                px = x + w * (i + rnd.uniform(.1, .9)) / n
                pine(c, px, y + h * base + rnd.uniform(-1, 1) * mm, h * sz * rnd.uniform(.8, 1.15), H(col))
            if row == 0 or ctype == 'creature':
                c.saveState(); c.setFillColor(white); c.setFillAlpha(.18)
                c.rect(x, y + h * .28, w, h * .08, stroke=0, fill=1); c.restoreState()
    elif god == 'Селестор':
        for _ in range(70):
            c.setFillColor(white); c.setFillAlpha(rnd.uniform(.25, 1))
            c.circle(x + w * rnd.random(), y + h * rnd.uniform(.2, 1), rnd.uniform(.12, .5), stroke=0, fill=1)
        c.setFillAlpha(1)
        pts = [(x + w * rnd.uniform(.1, .9), y + h * rnd.uniform(.5, .95)) for _ in range(5)]
        c.setStrokeColor(H('#cbbcff')); c.setStrokeAlpha(.55); c.setLineWidth(.35)
        for a, b in zip(pts, pts[1:]):
            c.line(a[0], a[1], b[0], b[1])
        c.setStrokeAlpha(1); c.setFillColor(H('#f3eeff'))
        for px, py in pts:
            c.circle(px, py, .6, stroke=0, fill=1)
        rad_grad(c, rrect(c, gx - h * .3, gy - h * .3, h * .6, h * .6, h * .3), gx, gy, h * .3,
                 [H('#e9e2ff'), H('#7b62d0'), H(s2)], [0, .3, 1])
        hills(c, x, y, w, h, h * .2, h * .08, H(T['far']), rnd, 3)
        tx = x + w * rnd.uniform(.2, .8)
        c.setFillColor(H(T['near']))
        c.rect(tx - w * .04, y + h * .12, w * .08, h * .42, stroke=0, fill=1)
        c.drawPath(path_poly(c, [(tx - w * .06, y + h * .54), (tx + w * .06, y + h * .54), (tx, y + h * .68)]), stroke=0, fill=1)
        c.setFillColor(H('#ffd97a')); c.rect(tx - .5, y + h * .45, 1, 1.4, stroke=0, fill=1)
        hills(c, x, y, w, h, h * .1, h * .05, H(T['near']), rnd, 4)
    else:
        rad_grad(c, box, x + w / 2, y + h / 2, w * .6, [H('#fff2b0'), H('#f2a73a'), H('#3a1f05')], [0, .3, 1])
    c.restoreState()
    # емблема фракції ледь помітно в небі
    if ctype != 'creature' and god in GODS:
        c.saveState(); c.setFillAlpha(.85); c.setStrokeAlpha(.85)
        emblem(c, god, x + w / 2, y + h * .5, h * .26, H(T['acc'])); c.restoreState()


def art(c, kind, x, y, w, h, god, cid, seed, sub=None, name=''):
    p = window_path(c, kind, x, y, w, h)
    c.saveState()
    c.clipPath(p, stroke=0, fill=0)
    img = None
    if cid:
        for ext in ('png', 'jpg', 'jpeg', 'webp'):
            f = os.path.join(ART_DIR, f'{cid}.{ext}')
            if os.path.exists(f):
                img = f; break
    if img:
        from reportlab.lib.utils import ImageReader
        ir = ImageReader(img); iw, ih = ir.getSize(); sc = max(w / iw, h / ih)
        c.drawImage(ir, x + (w - iw * sc) / 2, y + (h - ih * sc) / 2, iw * sc, ih * sc)
    else:
        scene(c, god, x, y, w, h, seed, kind)
        if sub and god in THEME:
            T0 = THEME[god]
            silhouette(c, sub, name, x + w * .5, y + h * .06, h * .78, H(T0['near']) if god != 'Аурелія' else H('#3d230b'),
                       H(T0['acc']))
    # внутрішня тінь
    c.setStrokeColor(black); c.setStrokeAlpha(.35); c.setLineWidth(3)
    c.drawPath(window_path(c, kind, x, y, w, h), stroke=1, fill=0)
    c.restoreState()
    T = THEME.get(god, THEME['Нейтр'])
    c.setStrokeColor(H(T['m'][2])); c.setLineWidth(1.6)
    c.drawPath(window_path(c, kind, x, y, w, h), stroke=1, fill=0)
    c.setStrokeColor(H(T['m'][0])); c.setLineWidth(.5)
    c.drawPath(window_path(c, kind, x - .9, y - .9, w + 1.8, h + 1.8), stroke=1, fill=0)


# ---------------- значки ----------------
def gem(c, x, y, r, base, val):
    pts = [(x, y + r), (x + r * .87, y + r * .5), (x + r * .87, y - r * .5), (x, y - r), (x - r * .87, y - r * .5),
           (x - r * .87, y + r * .5)]
    c.setFillColor(H('#0a1630'))
    c.drawPath(path_poly(c, [(px + (px - x) * .16, py + (py - y) * .16) for px, py in pts]), stroke=0, fill=1)
    lin_grad(c, path_poly(c, pts), x - r, y + r, x + r, y - r, ['#9cc4ff', base, '#0d2a6b'], [0, .45, 1])
    c.saveState(); c.setFillColor(white); c.setFillAlpha(.3)
    c.drawPath(path_poly(c, [pts[5], pts[0], (x, y + r * .35), (x - r * .55, y + r * .2)]), stroke=0, fill=1)
    c.restoreState()
    c.setStrokeColor(H('#d8e8ff')); c.setLineWidth(.5); c.drawPath(path_poly(c, pts), stroke=1, fill=0)
    s = str(val); fs = 14 if len(s) == 1 else 11.5
    outlined_text(c, x, y - fs * .34, s, 'Yeseva', fs, white, H('#0a1630'), 1.6)


def atk_badge(c, x, y, r, val, dim=False):
    c.setFillColor(H('#2b1a05')); c.circle(x, y, r + .7 * mm, stroke=0, fill=1)
    rad_grad(c, rrect(c, x - r, y - r, 2 * r, 2 * r, r), x - r * .3, y + r * .35, r * 1.4,
             ['#ffe8a0', '#e7a92a', '#8a5a0c'], [0, .5, 1])
    c.setStrokeColor(H('#ffe9a8')); c.setLineWidth(.45); c.circle(x, y, r - .5 * mm, stroke=1, fill=0)
    s = str(val); fs = 14 if len(s) == 1 else 11.5
    outlined_text(c, x, y - fs * .34, s, 'Yeseva', fs, white, H('#3a2405'), 1.6)


def hp_badge(c, x, y, r, val, colors=('#ff8a7a', '#c62d22', '#5e0e09'), edge='#3b0805', light='#ffc2b8'):
    def shp(rr):
        p = c.beginPath(); p.moveTo(x - rr, y + rr * .85); p.lineTo(x + rr, y + rr * .85)
        p.lineTo(x + rr, y - rr * .05)
        p.curveTo(x + rr, y - rr * .65, x + rr * .3, y - rr * 1.0, x, y - rr * 1.15)
        p.curveTo(x - rr * .3, y - rr * 1.0, x - rr, y - rr * .65, x - rr, y - rr * .05); p.close(); return p
    c.setFillColor(H(edge)); c.drawPath(shp(r + .7 * mm), stroke=0, fill=1)
    lin_grad(c, shp(r), x - r, y + r, x + r, y - r, list(colors), [0, .5, 1])
    c.setStrokeColor(H(light)); c.setLineWidth(.45); c.drawPath(shp(r - .5 * mm), stroke=1, fill=0)
    s = str(val); fs = 14 if len(s) == 1 else 11.5
    outlined_text(c, x, y - fs * .34 - .2 * mm, s, 'Yeseva', fs, white, H(edge), 1.6)


def dur_badge(c, x, y, r, val):
    hp_badge(c, x, y, r, val, ('#e6ebf2', '#8a95a6', '#3a4352'), '#1c222c', '#f2f5fa')


# ---------------- стрічка з назвою ----------------
def ribbon(c, x, y, w, h, name, T, font='Phil-B', size=9.5):
    t = 2.6 * mm
    pts_l = [(x - t, y + h * .15), (x + 1, y + h * .15), (x + 1, y + h * .85), (x - t, y + h * .85), (x - t * .45, y + h * .5)]
    pts_r = [(x + w + t, y + h * .15), (x + w - 1, y + h * .15), (x + w - 1, y + h * .85), (x + w + t, y + h * .85),
             (x + w + t * .45, y + h * .5)]
    for pts in (pts_l, pts_r):
        c.setFillColor(mixc(PARCH2, T['m'][2], .2)); c.setStrokeColor(H(T['m'][2])); c.setLineWidth(.6)
        c.drawPath(path_poly(c, pts), stroke=1, fill=1)
    body = rrect(c, x, y, w, h, 1.2 * mm)
    lin_grad(c, body, x, y + h, x, y, [PARCH1, PARCH2], [0, 1])
    c.setStrokeColor(H(T['m'][2])); c.setLineWidth(.8); c.drawPath(rrect(c, x, y, w, h, 1.2 * mm), stroke=1, fill=0)
    c.setStrokeColor(H(T['m'][1])); c.setLineWidth(.35)
    c.drawPath(rrect(c, x + .8, y + .8, w - 1.6, h - 1.6, 1 * mm), stroke=1, fill=0)
    fs = fit(c, name, font, size, w - 4 * mm)
    c.setFillColor(INK); c.setFont(font, fs)
    c.drawCentredString(x + w / 2, y + h / 2 - fs * .33, name)


def text_box(c, html, x, y, w, h, size=9.0, italic=False, align=TA_CENTER):
    while size >= 5.4:
        st = ParagraphStyle('t', fontName='Phil-I' if italic else 'Phil', fontSize=size, leading=size * 1.16,
                            alignment=align, textColor=INK)
        p = Paragraph(html(size) if callable(html) else html, st)
        pw, ph = p.wrap(w, h)
        if ph <= h:
            p.drawOn(c, x, y + (h - ph) / 2); return
        size -= .25
    p.drawOn(c, x, y)


def parchment(c, x, y, w, h, T, mark=None):
    body = rrect(c, x, y, w, h, 1.4 * mm)
    rad_grad(c, body, x + w / 2, y + h * .6, w * .75, [PARCH1, PARCH1, PARCH2], [0, .45, 1])
    if mark:
        emblem(c, mark, x + w / 2, y + h / 2, min(w, h) * .36, mixc(PARCH1, PARCH2, .55))
    c.setStrokeColor(H(T['m'][2])); c.setLineWidth(.8); c.drawPath(rrect(c, x, y, w, h, 1.4 * mm), stroke=1, fill=0)
    c.setStrokeColor(mixc(PARCH2, T['m'][2], .4)); c.setLineWidth(.3)
    c.drawPath(rrect(c, x + 1, y + 1, w - 2, h - 2, 1.1 * mm), stroke=1, fill=0)


def type_plaque(c, x, y, w, h, left, right, T):
    body = rrect(c, x, y, w, h, h / 2)
    lin_grad(c, body, x, y + h, x, y, [T['m'][1], T['m'][2]], [0, 1])
    c.setStrokeColor(H(T['m'][0])); c.setLineWidth(.4); c.drawPath(rrect(c, x, y, w, h, h / 2), stroke=1, fill=0)
    c.setFillColor(white); c.setFont('Phil-B', 6.5)
    c.drawString(x + 2.2 * mm, y + h / 2 - 2.2, left)
    c.setFont('Phil-I', 5.8); c.setFillColor(H(T['m'][0]))
    c.drawRightString(x + w - 2.2 * mm, y + h / 2 - 2.0, right)


# ---------------- карти ----------------
def draw_card(c, x, y, card, token=False):
    god = card['god']; T = THEME[god]; t = card['type']
    frame(c, x, y, god, token)
    kind = t if not token else 'creature'
    # ілюстрація
    ax, ay, aw, ah = x + 4.6 * mm, y + 44.6 * mm, CW - 9.2 * mm, 30.4 * mm
    art(c, kind, ax, ay, aw, ah, god, None if token else card['id'], (card.get('id') or card['name']) + 'x',
        card.get('sub') if t == 'creature' else None, card['name'])
    # назва
    ribbon(c, x + 13.2 * mm, y + CH - 12.6 * mm, CW - 19 * mm, 6.6 * mm, card['name'], T)
    # мана / позначка жетона
    if token:
        c.setFillColor(H(THEME['Нейтр']['m'][2])); c.circle(x + 8.6 * mm, y + CH - 9.3 * mm, 5 * mm, stroke=0, fill=1)
        rad_grad(c, rrect(c, x + 4.2 * mm, y + CH - 13.7 * mm, 8.8 * mm, 8.8 * mm, 4.4 * mm), x + 8 * mm, y + CH - 8.6 * mm,
                 5 * mm, [THEME['Нейтр']['m'][0], THEME['Нейтр']['m'][1]], [0, 1])
        emblem(c, god, x + 8.6 * mm, y + CH - 9.3 * mm, 3.1 * mm, H(T['rim']))
    else:
        gem(c, x + 8.6 * mm, y + CH - 9.3 * mm, 5.4 * mm, '#2d6ee0', card['cost'])
    # тип
    if token:
        tl = f"Жетон — {card['sub']}"
    else:
        tl = TYPE_UA[t] + (f" — {card['sub']}" if t == 'creature' and card.get('sub') else '')
    right = 'Знамена Богів' if token else f"{card['pack']} · {PACKS[card['pack']][1]}"
    type_plaque(c, x + 4.3 * mm, y + 39.2 * mm, CW - 8.6 * mm, 4.4 * mm, tl, right, T)
    # текст
    stats = t in ('creature', 'relic')
    bx, bw = x + 4.8 * mm, CW - 9.6 * mm
    by = y + (12.8 * mm if stats else 9.4 * mm)
    bh = y + 38.2 * mm - by
    parchment(c, bx, by, bw, bh, T, god)
    txt = card.get('text') or ''
    if t == 'trap' and txt.startswith('Пастка. '):
        txt = txt[8:]
    note_h = 0
    if t == 'trap':
        note_h = 3.2 * mm
        c.setFillColor(H(T['m'][2])); c.setFont('Phil-I', 5.3)
        c.drawCentredString(bx + bw / 2, by + 1.3 * mm, 'Кладіть сорочкою догори. Спрацьовує в хід суперника.')
    if txt:
        text_box(c, rich(txt), bx + 2 * mm, by + 1.2 * mm + note_h, bw - 4 * mm, bh - 2.4 * mm - note_h)
    elif card['name'] in FLAVOR:
        text_box(c, FLAVOR[card['name']], bx + 3 * mm, by + 1.2 * mm, bw - 6 * mm, bh - 2.4 * mm, 7.6, italic=True)
    # вишиванка внизу
    vy = y + (6.2 * mm if stats else 5.2 * mm)
    vyshyvanka_strip(c, x + (16 * mm if stats else 8 * mm), vy, CW - (32 * mm if stats else 16 * mm), 2.2 * mm)
    c.setFillColor(H(T['m'][0])); c.setFont('Phil', 4.8)
    c.drawCentredString(x + CW / 2, y + 3.75 * mm, 'Знамена Богів · жетон' if token else f"{card['id']} · {god}")
    if t == 'spell':
        lab = 'ЗАКЛЯТТЯ'
    elif t == 'trap':
        lab = 'ПАСТКА'
    else:
        lab = None
    # характеристики
    if t == 'creature':
        atk_badge(c, x + 8.6 * mm, y + 8.4 * mm, 4.6 * mm, card['atk'])
        hp_badge(c, x + CW - 8.6 * mm, y + 8.7 * mm, 4.6 * mm, card['hp'])
    elif t == 'relic':
        if card.get('no_attack'):
            c.setFillColor(H(T['m'][0])); c.setFont('Phil-B', 5.4)
            c.drawCentredString(x + 9 * mm, y + 7.6 * mm, 'не атакує')
        else:
            atk_badge(c, x + 8.6 * mm, y + 8.4 * mm, 4.6 * mm, card['atk'])
        dur_badge(c, x + CW - 8.6 * mm, y + 8.7 * mm, 4.4 * mm, card['hp'])


def draw_god(c, x, y, god):
    G = GODS[god]; T = THEME[god]
    frame(c, x, y, god)
    art(c, 'creature', x + 4.6 * mm, y + 31 * mm, CW - 9.2 * mm, 50.5 * mm, god, f'БОГ-{god}', god + 'god')
    c.saveState(); c.setFillAlpha(.9)
    emblem(c, god, x + CW / 2, y + 60 * mm, 10 * mm, H(T['acc'])); c.restoreState()
    # ім'я
    nx, ny, nw, nh = x + 6 * mm, y + 27.6 * mm, CW - 12 * mm, 10 * mm
    body = rrect(c, nx, ny, nw, nh, 1.6 * mm)
    lin_grad(c, body, nx, ny + nh, nx, ny, [PARCH1, PARCH2])
    c.setStrokeColor(H(T['m'][2])); c.setLineWidth(.9); c.drawPath(rrect(c, nx, ny, nw, nh, 1.6 * mm), stroke=1, fill=0)
    fs = fit(c, god.upper(), 'Ruslan', 13, nw - 4 * mm)
    c.setFillColor(INK); c.setFont('Ruslan', fs); c.drawCentredString(x + CW / 2, ny + 5.0 * mm, god.upper())
    c.setFont('Phil-I', 5.9); c.drawCentredString(x + CW / 2, ny + 1.0 * mm, f"{G['title']} · {G['domain']}")
    # сила
    bx, by, bw, bh = x + 4.8 * mm, y + 11.5 * mm, CW - 9.6 * mm, 15 * mm
    parchment(c, bx, by, bw, bh, T)
    gem(c, bx + 4.6 * mm, by + bh - 4.2 * mm, 3.6 * mm, '#2d6ee0', G['power_cost'])
    c.setFillColor(INK); c.setFont('Phil-B', 8.6); c.drawString(bx + 9.6 * mm, by + bh - 5.2 * mm, G['power'])
    text_box(c, rich(G['power_text']), bx + 2 * mm, by + 3.4 * mm, bw - 4 * mm, bh - 9.5 * mm, 7.6)
    c.setFillColor(H(T['m'][2])); c.setFont('Phil-I', 5.2)
    c.drawCentredString(bx + bw / 2, by + 1.2 * mm, 'Божественна сила · 1 раз за хід')
    vyshyvanka_strip(c, x + 16 * mm, y + 6.2 * mm, CW - 32 * mm, 2.2 * mm)
    hp_badge(c, x + CW - 8.6 * mm, y + 8.7 * mm, 4.8 * mm, 25)
    c.setFillColor(H(T['m'][0])); c.setFont('Phil-B', 5.4)
    c.drawCentredString(x + 9.6 * mm, y + 7.8 * mm, 'КАРТА')
    c.drawCentredString(x + 9.6 * mm, y + 5.6 * mm, 'БОГА')
    c.setFont('Phil', 4.8); c.drawCentredString(x + CW / 2, y + 3.75 * mm, 'здоров\'я бога — 25')


def draw_util(c, x, y, kind):
    T = THEME['Нейтр']
    frame(c, x, y, 'Нейтр')
    if kind == 'iskra':
        art(c, 'spell', x + 4.6 * mm, y + 44.6 * mm, CW - 9.2 * mm, 30.4 * mm, 'Іскра', None, 'iskra')
        emblem(c, 'Селестор', x + CW / 2, y + 59.8 * mm, 9 * mm, H('#fff1b8'))
        ribbon(c, x + 13.2 * mm, y + CH - 12.6 * mm, CW - 19 * mm, 6.6 * mm, 'Іскра', T)
        type_plaque(c, x + 4.3 * mm, y + 39.2 * mm, CW - 8.6 * mm, 4.4 * mm, 'Службова карта', 'Знамена Богів', T)
        parchment(c, x + 4.8 * mm, y + 9.4 * mm, CW - 9.6 * mm, 28.8 * mm, T)
        text_box(c, '<b>Бере гравець, що ходить другим.</b><br/><br/>Один раз за гру, у свій хід: скиньте цю карту — '
                    'отримайте <b>+1 ману</b> цього ходу.', x + 7 * mm, y + 10.5 * mm, CW - 14 * mm, 26.6 * mm, 8.2)
        vyshyvanka_strip(c, x + 8 * mm, y + 5.2 * mm, CW - 16 * mm, 2.2 * mm)
    elif kind == 'quick1':
        parchment(c, x + 4.4 * mm, y + 4.4 * mm, CW - 8.8 * mm, CH - 8.8 * mm, T)
        c.setFillColor(INK); c.setFont('Ruslan', 10.5)
        c.drawCentredString(x + CW / 2, y + CH - 11.0 * mm, 'ЯК ЧИТАТИ КАРТУ')
        vyshyvanka_strip(c, x + 10 * mm, y + CH - 16.4 * mm, CW - 20 * mm, 1.8 * mm)
        rows = [('gem', '3', '<b>Ціна.</b> Скільки мани треба, щоб зіграти карту.'),
                ('bar', '', '<b>Назва</b> — посередині. Під нею — <b>що робить</b> карта.'),
                ('gold', '2', '<b>Атака.</b> Скільки пошкоджень завдає за удар.'),
                ('green', '4', '<b>Здоров\'я.</b> Пошкодження лишаються; на 0 істота гине.'),
                ('shield', '3', '<b>Міцність зброї.</b> Мінус 1 після кожної атаки бога.')]
        ty = y + CH - 22 * mm
        for icon, num, txt in rows:
            ix, iy = x + 10 * mm, ty
            if icon == 'gem':
                p = path_poly(c, [(ix, iy + 3.4 * mm), (ix + 3 * mm, iy), (ix, iy - 3.4 * mm), (ix - 3 * mm, iy)])
                c.setFillColor(H('#2d6ee0')); c.setStrokeColor(H('#0b2a66')); c.setLineWidth(.6); c.drawPath(p, stroke=1, fill=1)
            elif icon == 'bar':
                c.setFillColor(H('#3a3226')); c.roundRect(ix - 3.6 * mm, iy - 1.4 * mm, 7.2 * mm, 2.8 * mm, .8 * mm, stroke=0, fill=1)
            elif icon == 'gold':
                c.setFillColor(H('#d8b25a')); c.setStrokeColor(H('#6b4a1c')); c.setLineWidth(.6); c.circle(ix, iy, 3.1 * mm, stroke=1, fill=1)
            elif icon == 'green':
                c.setFillColor(H('#2f9a37')); c.setStrokeColor(H('#c9a24a')); c.setLineWidth(.9); c.circle(ix, iy, 3.1 * mm, stroke=1, fill=1)
            elif icon == 'shield':
                p = path_poly(c, [(ix - 2.8 * mm, iy + 3 * mm), (ix + 2.8 * mm, iy + 3 * mm), (ix + 2.6 * mm, iy - .6 * mm),
                                  (ix, iy - 3.4 * mm), (ix - 2.6 * mm, iy - .6 * mm)])
                c.setFillColor(H('#b3221c')); c.setStrokeColor(H('#c9a24a')); c.setLineWidth(.7); c.drawPath(p, stroke=1, fill=1)
            if num:
                c.setFillColor(white if icon != 'gold' else INK); c.setFont('Yeseva', 8.5)
                c.drawCentredString(ix, iy - 1.1 * mm, num)
            text_box(c, txt, x + 15 * mm, ty - 4.6 * mm, CW - 21 * mm, 9.2 * mm, 7.4, align=TA_LEFT)
            ty -= 11.6 * mm
    elif kind == 'quick2':
        parchment(c, x + 4.4 * mm, y + 4.4 * mm, CW - 8.8 * mm, CH - 8.8 * mm, T)
        c.setFillColor(INK); c.setFont('Ruslan', 10.5)
        c.drawCentredString(x + CW / 2, y + CH - 11.0 * mm, 'ЯК ГРАТИ')
        vyshyvanka_strip(c, x + 10 * mm, y + CH - 16.4 * mm, CW - 20 * mm, 1.8 * mm)
        html = ('<b>1. Старт.</b> У бога 25 здоров\'я. Хто ходить першим, бере 3 карти; другий — 5 карт і Іскру.<br/>'
                '<b>2. Початок ходу.</b> +1 кристал мани (до 10), розверніть своїх істот, візьміть 1 карту.<br/>'
                '<b>3. Грайте карти</b>, поки вистачає мани. Нова істота атакує лише з наступного ходу.<br/>'
                '<b>4. Атакуйте.</b> Оберіть свою істоту і ціль: ворожого бога або істоту. Обидві б\'ють одночасно.<br/>'
                '<b>5. Охоронець</b> ворога треба вбити першим.<br/>'
                '<b>6. Сила бога</b> — один раз за хід, за ману.<br/>'
                '<b>7. Перемога</b> — здоров\'я ворожого бога впало до 0.')
        text_box(c, html, x + 7 * mm, y + 7 * mm, CW - 14 * mm, CH - 25 * mm, 7.9, align=TA_LEFT)
    else:
        parchment(c, x + 4.4 * mm, y + 4.4 * mm, CW - 8.8 * mm, CH - 8.8 * mm, T)
        c.setFillColor(INK); c.setFont('Ruslan', 10.5)
        c.drawCentredString(x + CW / 2, y + CH - 11.0 * mm, 'ПАМ\'ЯТКА ХОДУ')
        vyshyvanka_strip(c, x + 10 * mm, y + CH - 16.4 * mm, CW - 20 * mm, 1.8 * mm)
        html = ('<b>1. Світанок:</b> +1 кристал (до 10), мана = максимум; розверніть істот; ефекти «на початку ходу»; '
                'візьміть 1 карту.<br/>'
                '<b>2. Головна фаза</b> (будь-який порядок): карти · сила бога 1 раз · атаки. Нова істота не атакує, '
                'крім <b>Ривок</b> (будь-яка ціль) і <b>Наскок</b> (лише істоти). <b>Охоронець</b> — бити спершу його.<br/>'
                '<b>3. Сутінки:</b> ефекти «наприкінці ходу»; зніміть Сон (якщо істота спить з минулого ходу); у руці до 9 карт.'
                '<br/><br/><b>Бій:</b> б\'ють одночасно, пошкодження лишаються. <b>Щит</b> гасить перший удар (і Смертоносність). '
                '<b>Вампіризм</b> лікує на реально втрачене. Поле — до 6 істот, Пасток — до 2.<br/>'
                '<b>Виснаження:</b> 2, 3, 4… за кожну спробу взяти карту з порожньої колоди.<br/>'
                '<b>Старт:</b> 25 здоров\'я; 1-й гравець — 3 карти, 2-й — 5 карт + Іскра.')
        text_box(c, html, x + 7 * mm, y + 7 * mm, CW - 14 * mm, CH - 25 * mm, 7.8, align=TA_LEFT)


def draw_back(c, x, y):
    gold, gold2, navy = H('#e2bf5c'), H('#9c7a26'), H('#0b1022')
    c.setFillColor(navy); c.rect(x, y, CW, CH, stroke=0, fill=1)
    rad_grad(c, rrect(c, x, y, CW, CH, 0), x + CW / 2, y + CH * .56, CH * .62, ['#2a3a78', '#121a3c', '#070a18'], [0, .5, 1])
    rim_pattern(c, x, y, CW, CH, Color(1, 1, 1, alpha=.035))
    # рамки
    c.setStrokeColor(gold); c.setLineWidth(1.1)
    c.roundRect(x + 3 * mm, y + 3 * mm, CW - 6 * mm, CH - 6 * mm, 2.4 * mm, stroke=1, fill=0)
    c.setStrokeColor(gold2); c.setLineWidth(.4)
    c.roundRect(x + 4.3 * mm, y + 4.3 * mm, CW - 8.6 * mm, CH - 8.6 * mm, 1.8 * mm, stroke=1, fill=0)
    for (cx, cy, sx, sy) in [(x + 5.6 * mm, y + 5.6 * mm, 1, 1), (x + CW - 5.6 * mm, y + 5.6 * mm, -1, 1),
                             (x + 5.6 * mm, y + CH - 5.6 * mm, 1, -1), (x + CW - 5.6 * mm, y + CH - 5.6 * mm, -1, -1)]:
        corner_orn(c, cx, cy, sx, sy, gold, 3.4 * mm)
    vyshyvanka_strip(c, x + 10 * mm, y + CH - 9.4 * mm, CW - 20 * mm, 2.4 * mm, H('#c33a2c'), gold2)
    vyshyvanka_strip(c, x + 10 * mm, y + 7 * mm, CW - 20 * mm, 2.4 * mm, H('#c33a2c'), gold2)
    # сяйво і дерево
    cx, cy = x + CW / 2, y + CH / 2 + 7 * mm
    rad_grad(c, rrect(c, cx - 22 * mm, cy - 22 * mm, 44 * mm, 44 * mm, 22 * mm), cx, cy, 22 * mm,
             ['#6a5a2a', '#1e2650', '#0f1530'], [0, .55, 1])
    for k in range(16):
        a = k * math.pi / 8
        r1 = 15.5 * mm if k % 2 == 0 else 8.5 * mm
        p = c.beginPath(); p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a - .09) * 3 * mm, cy + math.sin(a - .09) * 3 * mm)
        p.lineTo(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        p.lineTo(cx + math.cos(a + .09) * 3 * mm, cy + math.sin(a + .09) * 3 * mm); p.close()
        c.setFillColor(gold if k % 2 == 0 else gold2); c.drawPath(p, stroke=0, fill=1)
    c.setFillColor(H('#0b1022')); c.circle(cx, cy, 3.4 * mm, stroke=0, fill=1)
    c.setStrokeColor(gold); c.setLineWidth(.8); c.circle(cx, cy, 3.4 * mm, stroke=1, fill=0)
    c.setFillColor(gold); c.circle(cx, cy, 1.4 * mm, stroke=0, fill=1)
    for i, g in enumerate(['Аурелія', 'Мортесса', 'Ферон', 'Селестор']):
        a = math.pi / 4 + i * math.pi / 2
        ex, ey = cx + math.cos(a) * 21 * mm, cy + math.sin(a) * 21 * mm
        c.setFillColor(H('#0b1022')); c.circle(ex, ey, 3.6 * mm, stroke=0, fill=1)
        c.setStrokeColor(gold2); c.setLineWidth(.5); c.circle(ex, ey, 3.6 * mm, stroke=1, fill=0)
        emblem(c, g, ex, ey, 2.4 * mm, H(THEME[g]['acc']))
    outlined_text(c, x + CW / 2, y + 17.5 * mm, 'ЗНАМЕНА', 'Ruslan', 14, gold, H('#3a2a08'), 1.2)
    outlined_text(c, x + CW / 2, y + 11.6 * mm, 'БОГІВ', 'Ruslan', 17, gold, H('#3a2a08'), 1.2)


# ---------------- силуети істот ----------------
def _p(c, pts, sx, sy, ox, oy):
    return path_poly(c, [(ox + px * sx, oy + py * sy) for px, py in pts])


def silhouette(c, sub, name, cx, by, s, col, glow):
    """cx — центр, by — лінія землі, s — висота фігури."""
    c.saveState()
    # м'яке сяйво позаду
    c.setFillColor(glow); c.setFillAlpha(.28)
    c.ellipse(cx - s * .55, by + s * .05, cx + s * .55, by + s * 1.05, stroke=0, fill=1)
    c.setFillAlpha(1); c.setFillColor(col); c.setStrokeColor(col)
    n = name.lower()
    big = 'ведмед' in n or 'зубр' in n or 'тур' in n
    if sub == 'Звір' and ('павук' in n):
        c.ellipse(cx - s * .22, by + s * .05, cx + s * .22, by + s * .32, stroke=0, fill=1)
        c.circle(cx, by + s * .38, s * .1, stroke=0, fill=1)
        c.setLineWidth(s * .03); c.setLineCap(1)
        for k in range(4):
            for d in (-1, 1):
                x0, y0 = cx + d * s * .15, by + s * (.12 + k * .05)
                c.line(x0, y0, x0 + d * s * .22, y0 + s * .14); c.line(x0 + d * s * .22, y0 + s * .14, x0 + d * s * .38, by)
    elif sub == 'Звір' and ('птах' in n or 'сокіл' in n or 'грифон' in n):
        w = s * .95
        c.drawPath(_p(c, [(0, .55), (-.5, .9), (-.95, .85), (-.6, .62), (-.3, .48), (-.12, .3), (0, .1), (.12, .3), (.3, .48),
                          (.6, .62), (.95, .85), (.5, .9)], w, s, cx, by), stroke=0, fill=1)
        c.circle(cx, by + s * .6, s * .09, stroke=0, fill=1)
    elif sub == 'Звір' and ('коник' in n or 'олень' in n):
        c.drawPath(_p(c, [(-.45, 0), (-.4, .35), (-.42, .5), (.25, .5), (.35, .6), (.45, .9), (.55, .88), (.5, .6), (.42, .45),
                          (.4, 0), (.32, 0), (.28, .3), (-.28, .3), (-.32, 0)], s, s, cx, by), stroke=0, fill=1)
        if 'олень' in n:
            c.setLineWidth(s * .03)
            for d in (-.06, .06):
                c.line(cx + s * (.47 + d), by + s * .88, cx + s * (.4 + d * 3), by + s * 1.1)
                c.line(cx + s * (.44 + d * 2), by + s * .98, cx + s * (.6 + d * 3), by + s * 1.05)
    elif sub == 'Звір':
        k = 1.25 if big else 1.0
        # вовк / ведмідь / рись / щур — чотириногий профіль
        pts = [(-.55, 0), (-.5, .32), (-.62, .5), (-.5, .55), (-.3, .52), (.2, .55), (.32, .62), (.38, .78), (.44, .7),
               (.5, .78), (.52, .66), (.66, .6), (.62, .52), (.48, .5), (.42, .32), (.45, 0), (.36, 0), (.3, .26), (-.3, .26),
               (-.38, 0)]
        if big:
            pts = [(-.6, 0), (-.6, .4), (-.45, .62), (.1, .66), (.35, .6), (.52, .68), (.62, .6), (.66, .48), (.5, .42),
                   (.48, 0), (.36, 0), (.3, .25), (-.35, .25), (-.42, 0)]
        c.drawPath(_p(c, pts, s * k, s * k * .9, cx, by), stroke=0, fill=1)
    elif sub == 'Нежить':
        # кістяна постать із черепом
        c.circle(cx, by + s * .82, s * .13, stroke=0, fill=1)
        c.drawPath(_p(c, [(-.12, .7), (.12, .7), (.3, .45), (.22, .42), (.1, .55), (.12, .3), (.2, 0), (.1, 0), (0, .25),
                          (-.1, 0), (-.2, 0), (-.12, .3), (-.1, .55), (-.22, .42), (-.3, .45)], s, s, cx, by), stroke=0, fill=1)
        c.setFillColor(glow)
        c.circle(cx - s * .045, by + s * .83, s * .028, stroke=0, fill=1); c.circle(cx + s * .045, by + s * .83, s * .028, stroke=0, fill=1)
        if 'дракон' in n or 'велетень' in n or 'голем' in n:
            c.setFillColor(col)
            c.drawPath(_p(c, [(.1, .65), (.7, 1.0), (.55, .75), (.85, .78), (.5, .5)], s, s, cx, by), stroke=0, fill=1)
            c.drawPath(_p(c, [(-.1, .65), (-.7, 1.0), (-.55, .75), (-.85, .78), (-.5, .5)], s, s, cx, by), stroke=0, fill=1)
    elif sub in ('Ангел',):
        c.drawPath(_p(c, [(0, .55), (-.35, .95), (-.75, 1.0), (-.55, .8), (-.7, .72), (-.4, .62), (-.55, .5), (-.2, .45)],
                      s, s, cx, by), stroke=0, fill=1)
        c.drawPath(_p(c, [(0, .55), (.35, .95), (.75, 1.0), (.55, .8), (.7, .72), (.4, .62), (.55, .5), (.2, .45)],
                      s, s, cx, by), stroke=0, fill=1)
        c.circle(cx, by + s * .78, s * .09, stroke=0, fill=1)
        c.drawPath(_p(c, [(-.12, .68), (.12, .68), (.22, 0), (-.22, 0)], s, s, cx, by), stroke=0, fill=1)
        c.setStrokeColor(glow); c.setLineWidth(s * .025); c.ellipse(cx - s * .1, by + s * .9, cx + s * .1, by + s * .95, stroke=1, fill=0)
    elif sub in ('Дух',):
        p = c.beginPath(); p.moveTo(cx, by + s * .95)
        p.curveTo(cx + s * .35, by + s * .85, cx + s * .3, by + s * .4, cx + s * .12, by + s * .1)
        p.curveTo(cx + s * .05, by, cx - s * .05, by + s * .2, cx - s * .1, by + s * .05)
        p.curveTo(cx - s * .3, by + s * .4, cx - s * .35, by + s * .85, cx, by + s * .95); p.close()
        c.setFillAlpha(.85); c.drawPath(p, stroke=0, fill=1); c.setFillAlpha(1)
        c.setFillColor(glow); c.circle(cx - s * .07, by + s * .7, s * .035, stroke=0, fill=1); c.circle(cx + s * .07, by + s * .7, s * .035, stroke=0, fill=1)
    elif sub == 'Дракон':
        c.drawPath(_p(c, [(-.7, .1), (-.4, .3), (-.2, .3), (-.6, .95), (-.1, .6), (0, .65), (.25, .95), (.15, .55), (.4, .55),
                          (.55, .75), (.7, .7), (.55, .5), (.4, .3), (.3, 0), (.2, 0), (.1, .2), (-.2, .15), (-.25, 0), (-.35, 0),
                          (-.4, .15)], s, s, cx, by), stroke=0, fill=1)
    elif sub == 'Елементаль':
        for k, (r, h_) in enumerate([(.42, .55), (.3, .85), (.18, 1.05)]):
            p = c.beginPath(); p.moveTo(cx - s * r, by)
            p.curveTo(cx - s * r * 1.1, by + s * h_ * .6, cx - s * r * .2, by + s * h_ * .7, cx, by + s * h_)
            p.curveTo(cx + s * r * .3, by + s * h_ * .6, cx + s * r * 1.2, by + s * h_ * .5, cx + s * r, by); p.close()
            c.setFillColor(col if k == 0 else mixc(col, glow, .35 * k)); c.drawPath(p, stroke=0, fill=1)
    elif sub == 'Конструкт':
        c.rect(cx - s * .28, by + s * .25, s * .56, s * .45, stroke=0, fill=1)
        c.rect(cx - s * .13, by + s * .72, s * .26, s * .2, stroke=0, fill=1)
        c.rect(cx - s * .45, by + s * .3, s * .14, s * .38, stroke=0, fill=1); c.rect(cx + s * .31, by + s * .3, s * .14, s * .38, stroke=0, fill=1)
        c.rect(cx - s * .25, by, s * .18, s * .26, stroke=0, fill=1); c.rect(cx + s * .07, by, s * .18, s * .26, stroke=0, fill=1)
        c.setFillColor(glow); c.circle(cx, by + s * .5, s * .06, stroke=0, fill=1)
    elif sub == 'Тотем':
        for k in range(3):
            c.rect(cx - s * .16, by + s * k * .3, s * .32, s * .27, stroke=0, fill=1)
            c.drawPath(_p(c, [(-.16, .2 + k * .3), (-.32, .26 + k * .3), (-.16, .1 + k * .3)], s, s, cx, by), stroke=0, fill=1)
            c.drawPath(_p(c, [(.16, .2 + k * .3), (.32, .26 + k * .3), (.16, .1 + k * .3)], s, s, cx, by), stroke=0, fill=1)
        c.setFillColor(glow)
        for k in range(3):
            c.circle(cx - s * .06, by + s * (.17 + k * .3), s * .025, stroke=0, fill=1); c.circle(cx + s * .06, by + s * (.17 + k * .3), s * .025, stroke=0, fill=1)
    elif sub == 'Демон':
        c.circle(cx, by + s * .74, s * .11, stroke=0, fill=1)
        c.drawPath(_p(c, [(-.08, .8), (-.2, 1.0), (-.06, .86)], s, s, cx, by), stroke=0, fill=1)
        c.drawPath(_p(c, [(.08, .8), (.2, 1.0), (.06, .86)], s, s, cx, by), stroke=0, fill=1)
        c.drawPath(_p(c, [(-.15, .66), (.15, .66), (.45, .5), (.3, .45), (.2, .52), (.25, 0), (-.25, 0), (-.2, .52), (-.3, .45),
                          (-.45, .5)], s, s, cx, by), stroke=0, fill=1)
        c.setFillColor(glow); c.circle(cx - s * .04, by + s * .75, s * .022, stroke=0, fill=1); c.circle(cx + s * .04, by + s * .75, s * .022, stroke=0, fill=1)
    else:  # Людина: постать у плащі; зброя за назвою
        c.circle(cx, by + s * .8, s * .1, stroke=0, fill=1)
        c.drawPath(_p(c, [(-.12, .74), (.12, .74), (.2, .6), (.3, 0), (-.3, 0), (-.2, .6)], s, s, cx, by), stroke=0, fill=1)
        hood = ('маг' in n or 'жри' in n or 'відьм' in n or 'некромант' in n or 'провид' in n or 'учень' in n or 'шаман' in n
                or 'друїд' in n or 'ткач' in n or 'хранит' in n or 'гробокоп' in n or 'жрец' in n)
        if hood:
            c.drawPath(_p(c, [(-.13, .78), (0, 1.0), (.13, .78)], s, s, cx, by), stroke=0, fill=1)
            c.setLineWidth(s * .035); c.line(cx + s * .3, by, cx + s * .34, by + s * .95)
            c.setFillColor(glow); c.circle(cx + s * .34, by + s * .97, s * .05, stroke=0, fill=1)
        else:
            c.setLineWidth(s * .04); c.setLineCap(1)
            c.line(cx + s * .22, by + s * .45, cx + s * .5, by + s * .95)
            c.line(cx + s * .28, by + s * .52, cx + s * .38, by + s * .44)
            c.ellipse(cx - s * .48, by + s * .2, cx - s * .14, by + s * .62, stroke=0, fill=1)
            c.setFillColor(glow); c.circle(cx - s * .31, by + s * .41, s * .05, stroke=0, fill=1)
    c.restoreState()
