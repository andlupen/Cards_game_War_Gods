# -*- coding: utf-8 -*-
"""Верстка PDF для друку: 9 карт 63×88 мм на А4."""
import os, re, math
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white, black, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from cards import CARDS, PACKS, GODS, TOKENS

_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts') + os.sep
FD = _FONTS if os.path.exists(_FONTS + 'DejaVuSansCondensed.ttf') else '/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('Serif-B', FD + 'DejaVuSerifCondensed-Bold.ttf'))
pdfmetrics.registerFont(TTFont('Serif', FD + 'DejaVuSerifCondensed.ttf'))
pdfmetrics.registerFont(TTFont('Sans', FD + 'DejaVuSansCondensed.ttf'))
pdfmetrics.registerFont(TTFont('Sans-B', FD + 'DejaVuSansCondensed-Bold.ttf'))
pdfmetrics.registerFont(TTFont('Sans-I', FD + 'DejaVuSansCondensed-Oblique.ttf'))
pdfmetrics.registerFont(TTFont('Sans-BI', FD + 'DejaVuSansCondensed-BoldOblique.ttf'))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily('Sans', normal='Sans', bold='Sans-B', italic='Sans-I', boldItalic='Sans-BI')

CW, CH = 63 * mm, 88 * mm
PW, PH = A4
GX = (PW - 3 * CW) / 2
GY = (PH - 3 * CH) / 2
BLEED = 3 * mm
ART_DIR = os.path.join(os.path.dirname(__file__), 'art')

PAL = {
    'Аурелія':   dict(rim='#2b1f06', panel='#b8892a', light='#f4d77c', art1='#fff1c2', art2='#c9781f', ink='#3a2a08'),
    'Мортесса': dict(rim='#0b111c', panel='#465670', light='#b9cde8', art1='#dfe8f5', art2='#26314a', ink='#0e1420'),
    'Ферон': dict(rim='#0c1a0d', panel='#3c6634', light='#a8d58a', art1='#d8ecc0', art2='#1d3a1d', ink='#102010'),
    'Селестор':  dict(rim='#120a24', panel='#4a3a8c', light='#c4b4ff', art1='#e4dcff', art2='#1f1546', ink='#170e2a'),
    'Нейтр':  dict(rim='#15151a', panel='#5b5b66', light='#d7d7e0', art1='#eeeef3', art2='#2c2c36', ink='#15151a'),
}
PARCH = HexColor('#f1e7cc')
PARCH_EDGE = HexColor('#c9b98f')
TEXT = HexColor('#1d1a14')
MANA = HexColor('#2a62c9')
ATK = HexColor('#e2a524')
HP = HexColor('#c0392b')
DUR = HexColor('#7f8794')

KW = ['Передсмертний хрип', 'Охоронець', 'Шипи', 'Оберіг', 'Оберегу', 'Тінь', 'Лють', 'Подвійний удар', 'Регенерація', 'Відродження', 'Передбачення', 'Відлуння', 'Броня', 'Броні', 'Щит', 'Ривок', 'Наскок', 'Смертоносність', 'Вампіризм', 'Клич', 'Зграя',
      'Зростання', 'Чари', 'Приспати', 'Прокляти', 'Зцілення', 'Пастка', 'Пожертвуйте', 'пожертвувати',
      'Не атакує', 'Міцність']
KW_RE = re.compile(r'(?<![\w\'])(' + '|'.join(sorted(map(re.escape, KW), key=len, reverse=True)) + r')(?![\w\'])')

FLAVOR = {
    'Вивідач Сірої зграї': 'Перший чує здобич. Перший кличе зграю.',
    'Саламандра горнила': 'Маленька, але жар від неї — справжній.',
    'Рукавиці перевертня': 'Зняті з того, хто не повернувся з повні.',
    'Кістяк': 'Склеп не відпускає своїх.',
    'Вовченя': 'Скоро виросте.',
}
TYPE_UA = {'creature': 'Істота', 'spell': 'Закляття', 'trap': 'Пастка', 'relic': 'Реліквія'}


def hexc(s):
    return HexColor(s)


# ---------------- емблеми ----------------
def emblem(c, god, cx, cy, r, col, alpha=1.0):
    c.saveState()
    c.setFillColor(col); c.setStrokeColor(col)
    if alpha < 1:
        c.setFillAlpha(alpha); c.setStrokeAlpha(alpha)
    if god == 'Аурелія':
        c.circle(cx, cy, r * 0.42, stroke=0, fill=1)
        for i in range(12):
            a = i * math.pi / 6
            p = c.beginPath()
            p.moveTo(cx + math.cos(a - 0.12) * r * 0.55, cy + math.sin(a - 0.12) * r * 0.55)
            p.lineTo(cx + math.cos(a) * r, cy + math.sin(a) * r)
            p.lineTo(cx + math.cos(a + 0.12) * r * 0.55, cy + math.sin(a + 0.12) * r * 0.55)
            p.close(); c.drawPath(p, stroke=0, fill=1)
    elif god == 'Мортесса':
        c.setLineWidth(r * 0.11); c.setLineCap(1)
        for i in range(6):
            a = i * math.pi / 3 + math.pi / 2
            x2, y2 = cx + math.cos(a) * r, cy + math.sin(a) * r
            c.line(cx, cy, x2, y2)
            for t in (0.55, 0.8):
                bx, by = cx + math.cos(a) * r * t, cy + math.sin(a) * r * t
                for s in (-1, 1):
                    b = a + s * 0.7
                    c.line(bx, by, bx + math.cos(b) * r * 0.25, by + math.sin(b) * r * 0.25)
        c.circle(cx, cy, r * 0.14, stroke=0, fill=1)
    elif god == 'Ферон':
        for i, (w, y0, h) in enumerate([(1.0, -0.45, 0.6), (0.78, -0.08, 0.55), (0.55, 0.3, 0.55)]):
            p = c.beginPath()
            p.moveTo(cx - r * w, cy + r * y0)
            p.lineTo(cx + r * w, cy + r * y0)
            p.lineTo(cx, cy + r * (y0 + h + 0.15))
            p.close(); c.drawPath(p, stroke=0, fill=1)
        c.rect(cx - r * 0.12, cy - r * 0.85, r * 0.24, r * 0.42, stroke=0, fill=1)
    elif god == 'Селестор':
        p = c.beginPath()
        for i in range(16):
            a = i * math.pi / 8 + math.pi / 2
            rr = r if i % 2 == 0 else r * 0.42
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            (p.moveTo if i == 0 else p.lineTo)(x, y)
        p.close(); c.drawPath(p, stroke=0, fill=1)
    else:  # світове дерево
        c.setLineWidth(r * 0.09); c.setLineCap(1)
        c.line(cx, cy - r * 0.8, cx, cy + r * 0.3)
        for s in (-1, 1):
            c.line(cx, cy + r * 0.1, cx + s * r * 0.6, cy + r * 0.7)
            c.line(cx, cy - r * 0.2, cx + s * r * 0.75, cy + r * 0.25)
            c.line(cx, cy - r * 0.75, cx + s * r * 0.55, cy - r * 0.95)
        c.circle(cx, cy, r, stroke=1, fill=0)
    c.restoreState()


def gradient_rect(c, x, y, w, h, top, bottom, steps=28):
    t, b = hexc(top), hexc(bottom)
    for i in range(steps):
        f = i / (steps - 1)
        col = Color(b.red + (t.red - b.red) * f, b.green + (t.green - b.green) * f, b.blue + (t.blue - b.blue) * f)
        c.setFillColor(col)
        c.rect(x, y + h * i / steps, w, h / steps + 0.3, stroke=0, fill=1)


def fit_font(c, text, font, size, maxw, minsize=5):
    while size > minsize and c.stringWidth(text, font, size) > maxw:
        size -= 0.25
    return size


def stat_badge(c, x, y, r, col, val, shape='circle'):
    c.saveState()
    c.setFillColor(hexc('#111111'))
    if shape == 'circle':
        c.circle(x, y, r + 0.6 * mm, stroke=0, fill=1)
        c.setFillColor(col); c.circle(x, y, r, stroke=0, fill=1)
    elif shape == 'diamond':
        for rr, cc in ((r + 0.7 * mm, hexc('#0b1a3a')), (r, col)):
            c.setFillColor(cc)
            p = c.beginPath(); p.moveTo(x, y + rr); p.lineTo(x + rr, y); p.lineTo(x, y - rr); p.lineTo(x - rr, y); p.close()
            c.drawPath(p, stroke=0, fill=1)
    elif shape == 'shield':
        for rr, cc in ((r + 0.6 * mm, hexc('#111111')), (r, col)):
            c.setFillColor(cc)
            p = c.beginPath(); p.moveTo(x - rr, y + rr * 0.8); p.lineTo(x + rr, y + rr * 0.8)
            p.lineTo(x + rr, y - rr * 0.1); p.curveTo(x + rr, y - rr * 0.7, x, y - rr * 1.05, x, y - rr * 1.05)
            p.curveTo(x, y - rr * 1.05, x - rr, y - rr * 0.7, x - rr, y - rr * 0.1); p.close()
            c.drawPath(p, stroke=0, fill=1)
    elif shape == 'heart':
        for rr, cc in ((r + 0.6 * mm, hexc('#111111')), (r, col)):
            c.setFillColor(cc)
            p = c.beginPath(); p.moveTo(x, y - rr)
            p.curveTo(x - rr * 1.5, y + rr * 0.1, x - rr * 0.6, y + rr * 1.15, x, y + rr * 0.45)
            p.curveTo(x + rr * 0.6, y + rr * 1.15, x + rr * 1.5, y + rr * 0.1, x, y - rr)
            c.drawPath(p, stroke=0, fill=1)
    c.setFillColor(white)
    s = str(val)
    fs = 13 if len(s) == 1 else 11
    c.setFont('Serif-B', fs)
    c.drawCentredString(x, y - fs * 0.36 + (0.6 * mm if shape == 'heart' else 0), s)
    c.restoreState()


def rich(text):
    t = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return KW_RE.sub(r'<b>\1</b>', t)


def text_box(c, html, x, y, w, h, size=7.6, italic=False, align=TA_CENTER):
    while size >= 5.2:
        st = ParagraphStyle('t', fontName='Sans-I' if italic else 'Sans', fontSize=size, leading=size * 1.18,
                            alignment=align, textColor=TEXT)
        p = Paragraph(html, st)
        pw, ph = p.wrap(w, h)
        if ph <= h:
            p.drawOn(c, x, y + (h - ph) / 2)
            return
        size -= 0.3
    p.drawOn(c, x, y)


def card_frame(c, x, y, god):
    P = PAL[god]
    c.setFillColor(hexc(P['rim'])); c.rect(x, y, CW, CH, stroke=0, fill=1)
    c.setFillColor(hexc(P['panel']))
    c.roundRect(x + 2.3 * mm, y + 2.3 * mm, CW - 4.6 * mm, CH - 4.6 * mm, 2.2 * mm, stroke=0, fill=1)
    c.setStrokeColor(hexc(P['light'])); c.setLineWidth(0.5)
    c.roundRect(x + 2.9 * mm, y + 2.9 * mm, CW - 5.8 * mm, CH - 5.8 * mm, 1.8 * mm, stroke=1, fill=0)


def art_window(c, x, y, w, h, god, card_id=None):
    P = PAL[god]
    c.saveState()
    p = c.beginPath(); p.roundRect(x, y, w, h, 1.2 * mm); c.clipPath(p, stroke=0, fill=0)
    img = None
    if card_id:
        for ext in ('png', 'jpg', 'jpeg', 'webp'):
            f = os.path.join(ART_DIR, f"{card_id}.{ext}")
            if os.path.exists(f):
                img = f; break
    if img:
        from reportlab.lib.utils import ImageReader
        ir = ImageReader(img); iw, ih = ir.getSize()
        sc = max(w / iw, h / ih)
        c.drawImage(ir, x + (w - iw * sc) / 2, y + (h - ih * sc) / 2, iw * sc, ih * sc)
    else:
        gradient_rect(c, x, y, w, h, P['art1'], P['art2'])
        a, b, r_ = hexc(P['art1']), hexc(P['art2']), hexc(P['rim'])
        mid = Color((a.red + b.red) / 2, (a.green + b.green) / 2, (a.blue + b.blue) / 2)
        mix = Color(mid.red * 0.6 + r_.red * 0.4, mid.green * 0.6 + r_.green * 0.4, mid.blue * 0.6 + r_.blue * 0.4)
        emblem(c, god if god in GODS else None, x + w / 2, y + h / 2, min(w, h) * 0.36, mix)
    c.restoreState()
    c.setStrokeColor(hexc(P['rim'])); c.setLineWidth(1.2)
    c.roundRect(x, y, w, h, 1.2 * mm, stroke=1, fill=0)


def draw_card(c, x, y, card, token=False):
    god = card['god']
    P = PAL[god]
    t = card['type']
    card_frame(c, x, y, god)
    # Назва
    nx, ny, nw, nh = x + 11.5 * mm, y + CH - 11 * mm, CW - 15 * mm, 6.4 * mm
    c.setFillColor(PARCH); c.setStrokeColor(hexc(P['rim'])); c.setLineWidth(0.8)
    c.roundRect(nx, ny, nw, nh, 1.4 * mm, stroke=1, fill=1)
    fs = fit_font(c, card['name'], 'Serif-B', 9, nw - 3 * mm)
    c.setFillColor(TEXT); c.setFont('Serif-B', fs)
    c.drawCentredString(nx + nw / 2, ny + nh / 2 - fs * 0.35, card['name'])
    # Вартість
    if token:
        c.setFillColor(hexc(P['rim'])); c.circle(x + 8 * mm, y + CH - 7.8 * mm, 4.6 * mm, stroke=0, fill=1)
        emblem(c, god, x + 8 * mm, y + CH - 7.8 * mm, 3.2 * mm, hexc(P['light']))
    else:
        stat_badge(c, x + 8 * mm, y + CH - 7.8 * mm, 4.6 * mm, MANA, card['cost'], 'diamond')
    # Ілюстрація
    ax, ay, aw, ah = x + 4.2 * mm, y + 44 * mm, CW - 8.4 * mm, 32.5 * mm
    art_window(c, ax, ay, aw, ah, god, None if token else card['id'])
    # Тип
    ty = y + 38.6 * mm
    c.setFillColor(hexc(P['rim'])); c.roundRect(x + 4.2 * mm, ty, CW - 8.4 * mm, 4.6 * mm, 1 * mm, stroke=0, fill=1)
    if token:
        tl = f"ЖЕТОН — {card['sub']}"
    else:
        tl = TYPE_UA[t] + (f" — {card['sub']}" if t == 'creature' and card.get('sub') else '')
    c.setFillColor(hexc(P['light'])); c.setFont('Sans-B', 6.4)
    c.drawString(x + 5.6 * mm, ty + 1.45 * mm, tl.upper() if t == 'trap' else tl)
    pk = '' if token else PACKS[card['pack']][1]
    c.setFont('Sans', 5.6)
    c.drawRightString(x + CW - 5.6 * mm, ty + 1.5 * mm, pk)
    # Текст
    has_stats = t in ('creature', 'relic')
    bx, bw = x + 4.6 * mm, CW - 9.2 * mm
    by = y + (11.5 * mm if has_stats else 7.2 * mm)
    bh = ty - 1.2 * mm - by
    c.setFillColor(PARCH); c.setStrokeColor(PARCH_EDGE); c.setLineWidth(0.6)
    c.roundRect(bx, by, bw, bh, 1.4 * mm, stroke=1, fill=1)
    txt = card.get('text') or ''
    if t == 'trap' and txt.startswith('Пастка. '):
        txt = txt[len('Пастка. '):]
    if txt:
        text_box(c, rich(txt), bx + 1.8 * mm, by + 1.2 * mm, bw - 3.6 * mm, bh - 2.4 * mm)
    elif card['name'] in FLAVOR:
        text_box(c, FLAVOR[card['name']], bx + 2.5 * mm, by + 1.2 * mm, bw - 5 * mm, bh - 2.4 * mm, 7, italic=True)
    if t == 'trap':
        c.setFillColor(hexc(P['panel'])); c.setFont('Sans-B', 4.6)
        c.drawCentredString(bx + bw / 2, by + 1.5 * mm, 'кладіть сорочкою догори · спрацьовує в хід суперника')
    # Статистики
    if t == 'creature':
        stat_badge(c, x + 8.2 * mm, y + 8.2 * mm, 4.4 * mm, ATK, card['atk'], 'circle')
        stat_badge(c, x + CW - 8.2 * mm, y + 8.0 * mm, 4.4 * mm, HP, card['hp'], 'heart')
    elif t == 'relic':
        if card.get('no_attack'):
            c.setFillColor(hexc(P['light'])); c.setFont('Sans-B', 5.6)
            c.drawCentredString(x + 9.5 * mm, y + 7.2 * mm, 'не атакує')
        else:
            stat_badge(c, x + 8.2 * mm, y + 8.2 * mm, 4.4 * mm, ATK, card['atk'], 'circle')
        stat_badge(c, x + CW - 8.2 * mm, y + 8.6 * mm, 4.2 * mm, DUR, card['hp'], 'shield')
    # Футер
    c.setFillColor(hexc(P['light'])); c.setFont('Sans', 5)
    foot = 'Знамена Богів · жетон' if token else f"{card['id']} · {god}"
    c.drawCentredString(x + CW / 2, y + 3.6 * mm, foot)
    if has_stats:
        emblem(c, god, x + CW / 2, y + 8.0 * mm, 2.4 * mm, hexc(P['light']), alpha=0.9)


def draw_god(c, x, y, god):
    G = GODS[god]; P = PAL[god]
    card_frame(c, x, y, god)
    art_window(c, x + 4.2 * mm, y + 34 * mm, CW - 8.4 * mm, 46 * mm, god, f"БОГ-{god}")
    # плашка імені поверх нижнього краю арту
    c.setFillColor(PARCH); c.setStrokeColor(hexc(P['rim'])); c.setLineWidth(0.8)
    c.roundRect(x + 6 * mm, y + 30.5 * mm, CW - 12 * mm, 8.6 * mm, 1.5 * mm, stroke=1, fill=1)
    c.setFillColor(TEXT); c.setFont('Serif-B', 11.5)
    c.drawCentredString(x + CW / 2, y + 35 * mm, god.upper())
    c.setFont('Serif', 6.6)
    c.drawCentredString(x + CW / 2, y + 31.8 * mm, f"{G['title']} · {G['domain']}")
    # сила
    bx, by, bw, bh = x + 4.6 * mm, y + 11 * mm, CW - 9.2 * mm, 18 * mm
    c.setFillColor(PARCH); c.setStrokeColor(PARCH_EDGE)
    c.roundRect(bx, by, bw, bh, 1.4 * mm, stroke=1, fill=1)
    stat_badge(c, bx + 5 * mm, by + bh - 4.4 * mm, 3.4 * mm, MANA, G['power_cost'], 'diamond')
    c.setFillColor(TEXT); c.setFont('Serif-B', 8)
    c.drawString(bx + 10 * mm, by + bh - 5.4 * mm, G['power'])
    text_box(c, rich(G['power_text']) + '<br/><font size="5.6">Божественна сила: 1 раз за хід.</font>',
             bx + 2 * mm, by + 1 * mm, bw - 4 * mm, bh - 9 * mm, 7.4)
    stat_badge(c, x + CW / 2, y + 6.6 * mm, 4.2 * mm, HP, 25, 'heart')
    c.setFillColor(hexc(P['light'])); c.setFont('Sans', 5)
    c.drawString(x + 5 * mm, y + 4.2 * mm, 'КАРТА БОГА')
    c.drawRightString(x + CW - 5 * mm, y + 4.2 * mm, 'здоров\'я бога')


def draw_util(c, x, y, kind):
    P = PAL['Нейтр']
    card_frame(c, x, y, 'Нейтр')
    if kind == 'iskra':
        art_window(c, x + 4.2 * mm, y + 44 * mm, CW - 8.4 * mm, 32.5 * mm, 'Нейтр')
        c.saveState(); c.setFillColor(hexc('#f7c948'))
        emblem(c, 'Селестор', x + CW / 2, y + 60 * mm, 11 * mm, hexc('#f7c948')); c.restoreState()
        c.setFillColor(PARCH); c.roundRect(x + 11.5 * mm, y + CH - 11 * mm, CW - 15 * mm, 6.4 * mm, 1.4 * mm, stroke=0, fill=1)
        c.setFillColor(TEXT); c.setFont('Serif-B', 10); c.drawCentredString(x + CW / 2 + 2 * mm, y + CH - 8.9 * mm, 'Іскра')
        bx, by, bw, bh = x + 4.6 * mm, y + 8 * mm, CW - 9.2 * mm, 33 * mm
        c.setFillColor(PARCH); c.roundRect(bx, by, bw, bh, 1.4 * mm, stroke=0, fill=1)
        text_box(c, '<b>Бере гравець, що ходить другим.</b><br/><br/>Один раз за гру, у свій хід: скиньте цю карту — '
                    'отримайте <b>+1 ману</b> цього ходу.', bx + 2 * mm, by + 1 * mm, bw - 4 * mm, bh - 2 * mm, 8)
    else:
        c.setFillColor(PARCH); c.roundRect(x + 4 * mm, y + 4 * mm, CW - 8 * mm, CH - 8 * mm, 1.6 * mm, stroke=0, fill=1)
        html = ('<font name="Serif-B" size="8.5">ПАМ\'ЯТКА ХОДУ</font><br/>'
                '<b>1. Світанок:</b> +1 кристал (до 10), мана = максимум; розверніть істот; ефекти «на початку ходу»; візьміть 1 карту.<br/>'
                '<b>2. Головна фаза</b> (будь-який порядок): грайте карти · сила бога 1×/хід · атакуйте. '
                'Нова істота не атакує, крім <b>Ривок</b> (будь-яка ціль) і <b>Наскок</b> (лише істоти). '
                '<b>Охоронець</b> — атакувати спершу його.<br/>'
                '<b>3. Сутінки:</b> ефекти «наприкінці ходу»; зніміть Сон (якщо істота спить з минулого ходу); рука ≤ 9.<br/>'
                '<br/><b>Бій:</b> обидва б\'ють одночасно, пошкодження лишаються. <b>Щит</b> гасить перший удар (і Смертоносність). '
                '<b>Вампіризм</b> лікує на реально втрачене. Поле ≤ 6, Пастки ≤ 2.<br/>'
                '<b>Виснаження:</b> 2, 3, 4… за кожну спробу взяти карту з порожньої колоди.<br/>'
                '<b>Старт:</b> 25 ♥; 1-й гравець 3 карти, 2-й — 5 карт + Іскра.')
        text_box(c, html, x + 6 * mm, y + 6 * mm, CW - 12 * mm, CH - 12 * mm, 7.6, align=0)


def draw_back(c, x, y):
    c.setFillColor(hexc('#0d1226')); c.rect(x, y, CW, CH, stroke=0, fill=1)
    c.setStrokeColor(hexc('#c9a23a')); c.setLineWidth(1)
    c.roundRect(x + 3 * mm, y + 3 * mm, CW - 6 * mm, CH - 6 * mm, 2 * mm, stroke=1, fill=0)
    c.setLineWidth(0.4)
    c.roundRect(x + 4.2 * mm, y + 4.2 * mm, CW - 8.4 * mm, CH - 8.4 * mm, 1.6 * mm, stroke=1, fill=0)
    # орнамент-ромби по краю
    c.setFillColor(hexc('#c9a23a'))
    for i in range(9):
        yy = y + 10 * mm + i * 8.5 * mm
        for xx in (x + 3.6 * mm, x + CW - 3.6 * mm):
            p = c.beginPath(); s = 0.9 * mm
            p.moveTo(xx, yy + s); p.lineTo(xx + s, yy); p.lineTo(xx, yy - s); p.lineTo(xx - s, yy); p.close()
            c.drawPath(p, stroke=0, fill=1)
    emblem(c, None, x + CW / 2, y + CH / 2 + 6 * mm, 17 * mm, hexc('#e8c766'))
    for i, g in enumerate(['Аурелія', 'Мортесса', 'Ферон', 'Селестор']):
        a = math.pi / 4 + i * math.pi / 2
        emblem(c, g, x + CW / 2 + math.cos(a) * 22 * mm, y + CH / 2 + 6 * mm + math.sin(a) * 22 * mm, 3 * mm,
               hexc(PAL[g]['light']))
    c.setFillColor(hexc('#e8c766')); c.setFont('Serif-B', 20)
    c.drawCentredString(x + CW / 2, y + 17 * mm, 'ЗНАМЕНА БОГІВ')
    c.setFont('Serif', 7.5); c.drawCentredString(x + CW / 2, y + 12.5 * mm, 'Знамена Богів')


def crop_marks(c):
    c.setStrokeColor(black); c.setLineWidth(0.25)
    L = 4 * mm; G = BLEED + 1 * mm
    for i in range(4):
        xx = GX + i * CW
        c.line(xx, GY - G, xx, GY - G - L); c.line(xx, GY + 3 * CH + G, xx, GY + 3 * CH + G + L)
        yy = GY + i * CH
        c.line(GX - G, yy, GX - G - L, yy); c.line(GX + 3 * CW + G, yy, GX + 3 * CW + G + L, yy)


def page_bg(c, color):
    c.setFillColor(hexc(color))
    c.rect(GX - BLEED, GY - BLEED, 3 * CW + 2 * BLEED, 3 * CH + 2 * BLEED, stroke=0, fill=1)


def build_items():
    items = []
    for g in GODS:
        items.append(('god', g))
    items += [('util', k) for k in ('read', 'turn', 'kw1', 'kw2', 'kw3')] * 2 + [('util', 'start'), ('util', 'iskra')]
    items += [('tok', 'Вартовий')] * 8 + [('tok', 'Кістяк')] * 11 + [('tok', 'Вовченя')] * 6
    for pack in PACKS:
        for cd in CARDS:
            if cd['pack'] == pack:
                items += [('card', cd)] * cd['n']
    return items


def draw_item(c, x, y, it):
    k, v = it
    if k == 'god': draw_god(c, x, y, v)
    elif k == 'util': draw_util(c, x, y, v)
    elif k == 'tok': draw_card(c, x, y, TOKENS[v], token=True)
    else: draw_card(c, x, y, v)


def slots():
    for r in range(3):
        for col in range(3):
            yield GX + col * CW, GY + (2 - r) * CH, col, r


def render_fronts(path, items):
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle('Знамена Богів — лиця карт')
    for p0 in range(0, len(items), 9):
        page_bg(c, '#0c0c10')
        for (x, y, col, r), it in zip(slots(), items[p0:p0 + 9]):
            draw_item(c, x, y, it)
        crop_marks(c)
        c.setFont('Sans', 6); c.setFillColor(black)
        c.drawString(GX, 6 * mm, f"Знамена Богів · лиця · аркуш {p0 // 9 + 1}/{math.ceil(len(items) / 9)} · друк 100%, без масштабування")
        c.showPage()
    c.save()


def render_backs(path, pages=1):
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle('Знамена Богів — сорочки')
    for _ in range(pages):
        page_bg(c, '#070a18')
        for x, y, col, r in slots():
            draw_back(c, x, y)
        crop_marks(c)
        c.showPage()
    c.save()


def render_duplex(path, items):
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle('Знамена Богів — двосторонній друк')
    for p0 in range(0, len(items), 9):
        page_bg(c, '#0c0c10')
        for (x, y, col, r), it in zip(slots(), items[p0:p0 + 9]):
            draw_item(c, x, y, it)
        crop_marks(c); c.showPage()
        page_bg(c, '#070a18')
        for x, y, col, r in slots():
            draw_back(c, x, y)
        crop_marks(c); c.showPage()
    c.save()


def render_boards(path, with_boards=False):
    c = canvas.Canvas(path, pagesize=A4)
    c.setTitle('Знамена Богів — жетони')
    # Сторінка 1: два планшети
    for half, (who, god) in enumerate([('Гравець 1', 'Аурелія'), ('Гравець 2', 'Селестор')] if with_boards else []):
        oy = PH / 2 if half == 0 else 0
        x0, y0, w, h = 12 * mm, oy + 10 * mm, PW - 24 * mm, PH / 2 - 20 * mm
        c.setFillColor(hexc('#f3ead2')); c.setStrokeColor(hexc('#5b4a24')); c.setLineWidth(1.2)
        c.roundRect(x0, y0, w, h, 4 * mm, stroke=1, fill=1)
        c.setFillColor(hexc('#2b1f06')); c.setFont('Serif-B', 15)
        c.drawString(x0 + 6 * mm, y0 + h - 11 * mm, f"Знамена Богів · {who}")
        c.setFont('Sans', 7.5)
        c.drawRightString(x0 + w - 6 * mm, y0 + h - 10 * mm, 'Ставте маркер (монетку) на поточне значення')
        # здоров'я 0–25
        c.setFont('Sans-B', 9); c.drawString(x0 + 6 * mm, y0 + h - 20 * mm, 'ЗДОРОВ\'Я БОГА')
        r = 5.2 * mm
        for i in range(26):
            row, colm = divmod(i, 13)
            cx = x0 + 10 * mm + colm * 13.2 * mm
            cy = y0 + h - 30 * mm - row * 13 * mm
            v = 25 - i
            c.setFillColor(HP if v > 10 else hexc('#7a1f16')); c.circle(cx, cy, r, stroke=0, fill=1)
            c.setFillColor(white); c.setFont('Serif-B', 11); c.drawCentredString(cx, cy - 3.8, str(v))
        # мана
        for k, (label, col) in enumerate([('МАКСИМУМ КРИСТАЛІВ', hexc('#1b3f86')), ('МАНА ЗАРАЗ', MANA)]):
            yy = y0 + h - 64 * mm - k * 17 * mm
            c.setFillColor(hexc('#2b1f06')); c.setFont('Sans-B', 8.5); c.drawString(x0 + 6 * mm, yy + 7 * mm, label)
            for i in range(11):
                cx = x0 + 10 * mm + i * 15.6 * mm
                p = c.beginPath(); s = 5 * mm
                p.moveTo(cx, yy + s * 0.9); p.lineTo(cx + s * 0.8, yy); p.lineTo(cx, yy - s * 0.9); p.lineTo(cx - s * 0.8, yy); p.close()
                c.setFillColor(col); c.drawPath(p, stroke=0, fill=1)
                c.setFillColor(white); c.setFont('Serif-B', 10); c.drawCentredString(cx, yy - 3.5, str(i))
        bx0, by0 = x0 + 6 * mm, y0 + 10 * mm
        for j, (lab, txt) in enumerate([('КОЛОДА', 'сорочкою догори'), ('СКЛЕП', 'загиблі й зіграні карти'), ('ПАСТКИ (≤2)', 'сорочкою догори')]):
            zx = bx0 + j * 62 * mm
            c.setStrokeColor(hexc('#a08a55')); c.setDash(3, 2); c.setLineWidth(0.8)
            c.roundRect(zx, by0, 56 * mm, 26 * mm, 2 * mm, stroke=1, fill=0); c.setDash()
            c.setFillColor(hexc('#7a6634')); c.setFont('Sans-B', 9); c.drawCentredString(zx + 28 * mm, by0 + 14 * mm, lab)
            c.setFont('Sans', 7); c.drawCentredString(zx + 28 * mm, by0 + 9 * mm, txt)
        c.setFillColor(hexc('#5b4a24')); c.setFont('Sans', 6.5)
        c.drawString(x0 + 6 * mm, y0 + 4 * mm, 'Початок ходу: Максимум +1 (до 10), Мана зараз = Максимум. Виснаження: 2, 3, 4… — лічіть монеткою тут: ○ ○ ○ ○ ○')
    if with_boards: c.showPage()
    # Сторінка 2: жетони Ø18 мм
    D = 18 * mm
    cols, rows = 10, 14
    ox = (PW - cols * D) / 2 - 0.5 * mm
    oy = (PH - rows * D) / 2
    spec = [('1', HP, 50), ('3', HP, 16), ('5', hexc('#7a1f16'), 8), ('+1/+1', hexc('#2f7d32'), 28),
            ('Щит', hexc('#c9a23a'), 18), ('Сон', hexc('#3d8fd1'), 12), ('Прокляття', hexc('#5b5b66'), 8)]
    seq = [s for s in spec for _ in range(s[2])]
    for i, (lab, col, _) in enumerate(seq[:cols * rows]):
        rr, cc = divmod(i, cols)
        cx = ox + cc * D + D / 2; cy = PH - oy - rr * D - D / 2
        c.setFillColor(col); c.setStrokeColor(black); c.setLineWidth(0.3)
        c.circle(cx, cy, D / 2 - 0.4 * mm, stroke=1, fill=1)
        c.setStrokeColor(white); c.setLineWidth(0.6); c.circle(cx, cy, D / 2 - 1.6 * mm, stroke=1, fill=0)
        c.setFillColor(white)
        fs = 15 if len(lab) <= 1 else (8.5 if len(lab) <= 4 else 7.5)
        c.setFont('Serif-B', fs); c.drawCentredString(cx, cy - fs * 0.36, lab)
    c.setFont('Sans', 7); c.setFillColor(black)
    c.drawString(ox, 6 * mm, 'Жетони Ø18 мм: пошкодження 1/3/5, +1/+1, Щит, Сон, Прокляття. Наклейте на картон і виріжте.')
    c.showPage()
    # Сторінка 3: статуси — бафи й дебафи
    spec2 = [('Опік', hexc('#d4561a'), 30, 'flame'), ('Гниль', hexc('#5e6b1f'), 16, 'rot'),
             ('−1', hexc('#4b3a5c'), 30, 'minus'), ('Кров', hexc('#8e0f16'), 20, 'drop'),
             ('Щит', hexc('#c9a23a'), 14, None), ('Сон', hexc('#3d8fd1'), 14, None), ('Прокляття', hexc('#5b5b66'), 6, None),
             ('+1', hexc('#6f7b88'), 10, 'armor')]
    seq = [s for s in spec2 for _ in range(s[2])]
    for i, (lab, col, _, icon) in enumerate(seq[:cols * rows]):
        rr, cc = divmod(i, cols)
        cx = ox + cc * D + D / 2; cy = PH - oy - rr * D - D / 2
        c.setFillColor(col); c.setStrokeColor(black); c.setLineWidth(0.3)
        c.circle(cx, cy, D / 2 - 0.4 * mm, stroke=1, fill=1)
        c.setStrokeColor(white); c.setLineWidth(0.6); c.circle(cx, cy, D / 2 - 1.6 * mm, stroke=1, fill=0)
        c.setFillColor(white); c.setStrokeColor(white)
        if icon == 'flame':
            p = c.beginPath(); p.moveTo(cx, cy + 5.2 * mm)
            p.curveTo(cx + 3.6 * mm, cy + 1.6 * mm, cx + 3.2 * mm, cy - 1.2 * mm, cx, cy - 1.4 * mm)
            p.curveTo(cx - 3.2 * mm, cy - 1.2 * mm, cx - 3.4 * mm, cy + 2.2 * mm, cx - 1.2 * mm, cy + 3.4 * mm)
            p.curveTo(cx - 1.0 * mm, cy + 1.8 * mm, cx - 0.2 * mm, cy + 1.6 * mm, cx, cy + 5.2 * mm); p.close()
            c.drawPath(p, stroke=0, fill=1)
        elif icon == 'drop':
            p = c.beginPath(); p.moveTo(cx, cy + 5 * mm)
            p.curveTo(cx + 3 * mm, cy + 1 * mm, cx + 2.6 * mm, cy - 1.4 * mm, cx, cy - 1.4 * mm)
            p.curveTo(cx - 2.6 * mm, cy - 1.4 * mm, cx - 3 * mm, cy + 1 * mm, cx, cy + 5 * mm); p.close()
            c.drawPath(p, stroke=0, fill=1)
        elif icon == 'armor':
            p = c.beginPath(); w2, h2 = 3.2 * mm, 4.0 * mm; ty = cy + 1.2 * mm
            p.moveTo(cx - w2, ty + h2 * .75)
            p.curveTo(cx - w2 * .4, ty + h2 * .8, cx - w2 * .2, ty + h2, cx, ty + h2)
            p.curveTo(cx + w2 * .2, ty + h2, cx + w2 * .4, ty + h2 * .8, cx + w2, ty + h2 * .75)
            p.curveTo(cx + w2, ty - h2 * .05, cx + w2 * .6, ty - h2 * .6, cx, ty - h2)
            p.curveTo(cx - w2 * .6, ty - h2 * .6, cx - w2, ty - h2 * .05, cx - w2, ty + h2 * .75); p.close()
            c.drawPath(p, stroke=0, fill=1)
            c.setFillColor(hexc('#3a434d')); c.setFont('Serif-B', 8); c.drawCentredString(cx, ty - 2.6, lab); c.setFillColor(white)
        elif icon == 'rot':
            for dx, dy, r in ((-1.6, 2.6, 1.3), (1.4, 3.4, 1.0), (0.4, 0.8, 1.6)):
                c.circle(cx + dx * mm, cy + dy * mm, r * mm, stroke=1, fill=0)
        if icon == 'armor':
            c.setFont('Serif-B', 6); c.drawCentredString(cx, cy - 5.6 * mm, 'Броня')
        elif icon == 'minus':
            c.setFont('Serif-B', 13); c.drawCentredString(cx, cy - 1.0 * mm, lab)
            c.setFont('Serif-B', 6); c.drawCentredString(cx, cy - 5.0 * mm, 'Атака')
        elif icon:
            c.setFont('Serif-B', 6.5); c.drawCentredString(cx, cy - 5.0 * mm, lab)
        else:
            c.setFont('Serif-B', 8.5); c.drawCentredString(cx, cy - 8.5 * 0.36, lab)
    c.setFont('Sans', 7); c.setFillColor(black)
    c.drawString(ox, 6 * mm, 'Статуси: Опік (по 1 жетону за хід опіку), Гниль, −1 Атака (від Гнилі), Кровотеча, Щит, Сон, Прокляття, +1 Броня (сірий щит).')
    c.showPage()
    # Сторінка 3: фішки нових вмінь
    spec3 = [('Оберіг', hexc('#4f97ad'), 20), ('Тінь', hexc('#3b2a52'), 20), ('Відроджено', hexc('#2f5f4a'), 14),
             ('+1', hexc('#6f7b88'), 6)]
    seq = [s for s in spec3 for _ in range(s[2])]
    c.setFillColor(black); c.setFont('Serif-B', 14)
    c.drawCentredString(PW / 2, PH - 18 * mm, 'Фішки нових вмінь')
    for i, (lab, col, _) in enumerate(seq):
        rr, cc = divmod(i, cols)
        cx = ox + cc * D + D / 2; cy = PH - 26 * mm - rr * D - D / 2
        c.setFillColor(col); c.setStrokeColor(black); c.setLineWidth(0.3)
        c.circle(cx, cy, D / 2 - 0.4 * mm, stroke=1, fill=1)
        c.setStrokeColor(white); c.setLineWidth(0.6); c.circle(cx, cy, D / 2 - 1.6 * mm, stroke=1, fill=0)
        c.setFillColor(white)
        if lab == '+1':
            c.setFont('Serif-B', 12); c.drawCentredString(cx, cy - 0.6 * mm, '+1')
            c.setFont('Serif-B', 6); c.drawCentredString(cx, cy - 5.2 * mm, 'Броня')
        else:
            fs = 8.5 if len(lab) <= 6 else 5.2
            c.setFont('Serif-B', fs); c.drawCentredString(cx, cy - fs * 0.36, lab)
    c.setFont('Sans', 7.5); c.setFillColor(black)
    ty = PH - 26 * mm - 6 * D - 6 * mm
    for k, t in enumerate(['Оберіг — кладіть на істоту з Оберегом; перше вороже закляття на неї не діє — фішку знімаєте.',
                           'Тінь — кладіть на істоту з Тінню; доки фішка лежить, істоту не можна атакувати. Вдарила сама — знімайте.',
                           'Відроджено — коли істота з Відродженням загинула вперше: зніміть фішки ран, покладіть рани до 1 здоров\'я і цю фішку.',
                           'Відлуння — фішки не треба: зіграну карту кладіть у Склеп боком; зіграли звідти вдруге — кладіть рівно.']):
        c.drawString(ox, ty - k * 4.6 * mm, t)
    c.showPage()
    _markers_and_dice(c)
    c.save()


def _markers_and_dice(c):
    """Сторінка 3: фішки для треків планшета + 2 розгортки кубика D6."""
    from design import emblem, THEME
    c.setFillColor(black); c.setFont('Serif-B', 15)
    c.drawCentredString(PW / 2, PH - 18 * mm, 'Фішки для планшетів і кубик долі')
    c.setFont('Sans', 8.5)
    c.drawCentredString(PW / 2, PH - 24 * mm, 'Фішки: по 4 на гравця — Здоров\'я, Максимум мани, Мана зараз, Виснаження. Виріжте по колу.')
    D = 16 * mm
    sets = [('Аурелія', '#c9a23a'), ('Мортесса', '#3d6fb5'), ('Ферон', '#3f7d32'), ('Селестор', '#6b4bb8')]
    labels = [('♥', 'HP'), ('◆', 'MAX'), ('◇', 'МАНА'), ('✕', 'ВИСН')]
    for r, (g, col) in enumerate(sets):
        for k in range(2):
            for j, (sym, lab) in enumerate(labels):
                cx = 22 * mm + (k * 4 + j) * (D + 6 * mm) + D / 2
                cy = PH - 40 * mm - r * (D + 6 * mm)
                c.setFillColor(hexc(col)); c.setStrokeColor(black); c.setLineWidth(.3)
                c.circle(cx, cy, D / 2, stroke=1, fill=1)
                c.setStrokeColor(white); c.setLineWidth(.6); c.circle(cx, cy, D / 2 - 1.3 * mm, stroke=1, fill=0)
                emblem(c, g, cx, cy + 1.6 * mm, 2.6 * mm, white)
                c.setFillColor(white); c.setFont('Sans-B', 6.2); c.drawCentredString(cx, cy - 5 * mm, lab)
    # розгортки кубика
    s = 22 * mm
    pips = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
            5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}
    # хрестова розгортка: стовпчик 1-2-6-5, по боках 3 і 4 (протилежні грані дають 7)
    layout = [(1, 1, 3), (1, 2, 1), (0, 2, 4), (2, 2, 3), (1, 3, 6), (1, 0, 5)]
    layout = [(1, 0, 2), (1, 1, 1), (0, 1, 4), (2, 1, 3), (1, 2, 5), (1, 3, 6)]
    for n, bx in enumerate((22 * mm, 22 * mm + 3 * s + 14 * mm)):
        by = 22 * mm
        c.setFillColor(black); c.setFont('Sans-B', 9)
        c.drawCentredString(bx + 1.5 * s, by + 4 * s + 4 * mm, f'Кубик долі D6 №{n + 1}')
        for (gx, gy, val) in layout:
            x0 = bx + gx * s; y0 = by + (3 - gy) * s
            c.setFillColor(hexc('#f6efdc')); c.setStrokeColor(black); c.setLineWidth(.6)
            c.rect(x0, y0, s, s, stroke=1, fill=1)
            c.setFillColor(hexc('#7a1f16') if val == 1 else hexc('#1b1b22'))
            for px, py in pips[val]:
                c.circle(x0 + s / 2 + px * s * .27, y0 + s / 2 + py * s * .27, s * (.1 if val == 1 else .075), stroke=0, fill=1)
        # клапани
        c.setStrokeColor(black); c.setLineWidth(.4); c.setDash(2, 2)
        for (gx, gy) in [(0, 1), (2, 1)]:
            x0 = bx + gx * s; y0 = by + (3 - gy) * s
            for (ax, ay, bx2, by2) in [(x0, y0 + s, x0 + s, y0 + s), (x0, y0, x0 + s, y0)]:
                p = c.beginPath(); p.moveTo(ax, ay)
                d = 5 * mm if ay > y0 else -5 * mm
                p.lineTo(ax + 3 * mm, ay + d); p.lineTo(bx2 - 3 * mm, by2 + d); p.lineTo(bx2, by2)
                c.drawPath(p, stroke=1, fill=0)
        x0 = bx + 1 * s; y0 = by
        p = c.beginPath(); p.moveTo(x0, y0); p.lineTo(x0 - 5 * mm, y0 + 3 * mm); p.lineTo(x0 - 5 * mm, y0 + s - 3 * mm); p.lineTo(x0, y0 + s)
        c.drawPath(p, stroke=1, fill=0)
        c.setDash()
    c.setFont('Sans', 7); c.setFillColor(black)
    c.drawString(22 * mm, 10 * mm, 'Виріжте по суцільному контуру разом із клапанами (пунктир), загніть по лініях, склейте. Підійде й будь-який звичайний кубик D6.')
    c.showPage()


import design as _d, design2 as _d2
import back_card as _bc
import util_cards as _uc


def draw_util(c, x, y, kind):
    if kind in _uc.KINDS:
        return _uc.draw(c, x, y, kind)
    return _d2.draw_util(c, x, y, kind)


draw_card, draw_god, draw_back = _d2.draw_card, _d2.draw_god, _bc.draw_back


if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else 'out'
    os.makedirs(out, exist_ok=True)
    items = build_items()
    print('карт:', len(items), 'аркушів:', math.ceil(len(items) / 9))
    render_fronts(os.path.join(out, 'viyna_bohiv_1_lytsia_kart.pdf'), items)
    render_backs(os.path.join(out, 'viyna_bohiv_2_sorochky.pdf'))
    render_duplex(os.path.join(out, 'viyna_bohiv_3_dvostoronniy_druk.pdf'), items)
    render_boards(os.path.join(out, 'viyna_bohiv_4_zhetony.pdf'))
    import make_field; make_field.build(out); make_field.build_home(out); make_field.build_boards(out)
    import make_extras; make_extras.build(out)
