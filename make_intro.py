# -*- coding: utf-8 -*-
"""Знайомство з грою для дружини: deliver/viyna_bohiv_znaiomstvo.pdf (без згадок про інші ігри)."""
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.chdir(os.path.dirname(os.path.abspath(__file__)))
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, Color, white
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import render, design, design2
from cards import CARDS

PW, PH = A4
GOLD, GOLD2 = HexColor('#e2bf5c'), HexColor('#9c7a26')
TXT = HexColor('#ece4cf'); SOFT = HexColor('#b9ad8d')
CW, CH = 63 * mm, 88 * mm
byid = {c['id']: c for c in CARDS}

# --- картинки карт ---
def card_png(key, lang='uk'):
    out = f'_tmp/intro_{key.replace(":", "_")}' + ('' if lang == 'uk' else '_' + lang)
    c = canvas.Canvas(out + '.pdf', pagesize=(CW, CH))
    if key.startswith('GOD:'): design2.draw_god(c, 0, 0, key[4:])
    elif key == 'BACK':
        import back_card; back_card.draw_back(c, 0, 0)
    else: design2.draw_card(c, 0, 0, byid[key])
    c.save()
    try:  # pymupdf (Windows/без poppler); інакше — pdftoppm, як на Linux
        import pymupdf
        with pymupdf.open(out + '.pdf') as d: d[0].get_pixmap(dpi=220).save(out + '.png')
    except ImportError:
        subprocess.run(['pdftoppm', '-r', '220', '-png', '-singlefile', out + '.pdf', out], check=True)
    return out + '.png'


P = ParagraphStyle('p', fontName='Sans', fontSize=12.5, leading=18.5, textColor=TXT)
PC = ParagraphStyle('pc', parent=P, alignment=TA_CENTER)
SM = ParagraphStyle('sm', fontName='Sans', fontSize=11.5, leading=16, textColor=TXT)
SMC = ParagraphStyle('smc', parent=SM, alignment=TA_CENTER)


def bg(c):
    c.setFillColor(HexColor('#070a18')); c.rect(0, 0, PW, PH, stroke=0, fill=1)
    design.rad_grad(c, design.rrect(c, 0, 0, PW, PH, 0), PW / 2, PH * .62, PH * .75, ['#26305e', '#121a3c', '#070a18'], [0, .5, 1])
    c.setStrokeColor(GOLD); c.setLineWidth(1.2); c.roundRect(8 * mm, 8 * mm, PW - 16 * mm, PH - 16 * mm, 3 * mm, stroke=1, fill=0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.4); c.roundRect(10 * mm, 10 * mm, PW - 20 * mm, PH - 20 * mm, 2.4 * mm, stroke=1, fill=0)
    for (x, y, sx, sy) in [(12.5 * mm, 12.5 * mm, 1, 1), (PW - 12.5 * mm, 12.5 * mm, -1, 1), (12.5 * mm, PH - 12.5 * mm, 1, -1), (PW - 12.5 * mm, PH - 12.5 * mm, -1, -1)]:
        design.corner_orn(c, x, y, sx, sy, GOLD, 5 * mm)


def title(c, y, t, size=24):
    design.outlined_text(c, PW / 2, y, t, 'Ruslan', size, GOLD, HexColor('#3a2a08'), 1.0)
    c.setStrokeColor(GOLD2); c.setLineWidth(.6)
    c.line(PW / 2 - 55 * mm, y - 5 * mm, PW / 2 + 55 * mm, y - 5 * mm)


def para(c, html, x, ytop, w, style=P):
    p = Paragraph(html, style); _, h = p.wrap(w, 500 * mm); p.drawOn(c, x, ytop - h); return ytop - h


def img(c, path, x, y, w):
    c.drawImage(path, x, y, w, w * CH / CW, mask='auto')


def build():
    gods = {g: card_png('GOD:' + g) for g in ['Аурелія', 'Мортесса', 'Ферон', 'Селестор']}
    back = card_png('BACK')
    samples = {k: card_png(k) for k in ['А1-07', 'М2-05', 'А3-08', 'М1-07', 'Н4-12' if 'Н4-12' in byid else 'М1-07']}
    out = 'deliver/viyna_bohiv_znaiomstvo.pdf'
    c = canvas.Canvas(out, pagesize=A4); c.setTitle('Знамена Богів — знайомство з грою')

    # 1. Обкладинка
    bg(c)
    design.outlined_text(c, PW / 2, PH - 52 * mm, 'ЗНАМЕНА', 'Ruslan', 44, GOLD, HexColor('#3a2a08'), 1.6)
    design.outlined_text(c, PW / 2, PH - 74 * mm, 'БОГІВ', 'Ruslan', 54, GOLD, HexColor('#3a2a08'), 1.6)
    para(c, 'настільна карткова дуель для нас двох', PW / 2 - 70 * mm, PH - 84 * mm, 140 * mm,
         ParagraphStyle('s', parent=PC, fontSize=13, textColor=SOFT))
    w = 42 * mm; gap = 3 * mm; x0 = (PW - 4 * w - 3 * gap) / 2
    for i, g in enumerate(gods.values()):
        img(c, g, x0 + i * (w + gap), PH - 96 * mm - w * CH / CW, w)
    para(c, 'Чотири боги ведуть свої армії. Ти обираєш одного з них — і ведеш його до перемоги. '
            'Кожна партія інша, кожна карта — маленька історія.', 26 * mm, 118 * mm, PW - 52 * mm,
         ParagraphStyle('s2', parent=PC, fontSize=14, leading=20))
    img(c, back, PW / 2 - 22 * mm, 22 * mm, 44 * mm)
    c.showPage()

    # 2. Що це за гра
    bg(c); title(c, PH - 30 * mm, 'Що це за гра')
    y = para(c, 'Це дуель на двох. Кожен з нас грає за бога зі своєю колодою з 30 карт: у ній воїни, чудовиська, '
                'закляття, зброя і пастки. Ми по черзі викладаємо карти на поле бою, б\'ємося істотами й закляттями.<br/><br/>'
                '<b>Мета проста:</b> звести здоров\'я бога суперника з <b>25 до 0</b>. Партія триває 20–30 хвилин.<br/><br/>'
                'Мана росте щоходу: на початку маєш 1 кристал, далі 2, 3… до 10. Тож спочатку граєш маленьких бійців, '
                'а ближче до кінця — драконів і архангелів.', 22 * mm, PH - 42 * mm, PW - 44 * mm)
    y -= 8 * mm
    c.setFillColor(GOLD); c.setFont('Ruslan', 18); c.drawCentredString(PW / 2, y, 'Як читати карту'); y -= 8 * mm
    cw = 64 * mm; cx = 22 * mm; cy = y - cw * CH / CW
    img(c, samples['А1-07'], cx, cy, cw)
    lx = cx + cw + 10 * mm
    notes = [('Синій кристал зліва вгорі', 'скільки мани коштує карта'),
             ('Назва посередині', 'а під нею — що карта робить'),
             ('Золотий кружок знизу ліворуч', 'сила удару (Атака)'),
             ('Зелений кружок знизу праворуч', 'Здоров\'я: стільки ударів витримає'),
             ('Слова жирним', 'спеціальні вміння — під ними підказка курсивом')]
    yy = y - 4 * mm
    for h, t in notes:
        c.setFillColor(GOLD); c.setFont('Sans-B', 12); c.drawString(lx, yy, h)
        yy = para(c, t, lx, yy - 2 * mm, PW - lx - 20 * mm, SM) - 7 * mm
    c.showPage()

    # 3. Чотири боги
    bg(c); title(c, PH - 30 * mm, 'Чотири боги')
    info = [('Аурелія', 'Владарка Світанку', 'Світло й захист. Щити, охоронці, лікування. Пережидає натиск і перемагає в довгій грі.'),
            ('Мортесса', 'Королева Зими', 'Смерть і некромантія. Кістяки, отрута, жертви. Її загиблі воїни повертаються.'),
            ('Ферон', 'Владика Звірів', 'Природа й звірі. Вовчі зграї, ведмеді, велетенські дерева. Швидкий натиск і сила.'),
            ('Селестор', 'Ткач Зірок', 'Магія й контроль. Закляття, лід, пастки. Хитрий бог: суперник ніколи не знає, що чекає.')]
    w = 40 * mm
    for i, (g, t, d) in enumerate(info):
        ytop = PH - 42 * mm - i * 62 * mm
        x = 22 * mm
        img(c, gods[g], x, ytop - w * CH / CW, w)
        tx = x + w + 8 * mm; tw = PW - tx - 22 * mm
        c.setFillColor(GOLD); c.setFont('Ruslan', 20); c.drawString(tx, ytop - 9 * mm, g)
        c.setFillColor(SOFT); c.setFont('Sans-I', 11); c.drawString(tx, ytop - 15 * mm, t)
        para(c, d, tx, ytop - 21 * mm, tw, P)
    c.showPage()

    # 4. Як проходить гра + фішки
    bg(c); title(c, PH - 30 * mm, 'Як проходить гра')
    y = para(c, '<b>1. Початок ходу.</b> Додаємо кристал мани, беремо карту з колоди.<br/>'
                '<b>2. Граємо карти.</b> Скільки дозволяє мана: істоти стають на поле, закляття спрацьовують одразу.<br/>'
                '<b>3. Атакуємо.</b> Істоти б\'ють бога суперника або його істот. Нова істота атакує з наступного ходу.<br/>'
                '<b>4. Сила бога.</b> Раз за хід можна використати особливу силу свого бога.<br/>'
                'Можна й нічого не робити — сказати «пас» і почекати кращого моменту.', 22 * mm, PH - 42 * mm, PW - 44 * mm)
    y -= 8 * mm
    c.setFillColor(GOLD); c.setFont('Ruslan', 19); c.drawCentredString(PW / 2, y, 'Що робить гру цікавою'); y -= 7 * mm
    feats = [('Карти долі', 'кидаєш кубик — і доля може посміхнутися… або ні.'),
             ('Пастки', 'кладеш карту сорочкою догори — вона спрацює сама в хід суперника.'),
             ('Опік, Гниль, Кровотеча', 'тривалі ефекти, що поступово виснажують ворожих істот.'),
             ('Охоронці', 'поки на полі є Охоронець, суперник мусить бити спершу його.'),
             ('Скарбниця нагород', 'за дві перемоги поспіль тягнеш рідкісну карту — і вона стає твоєю назавжди. '
                                  'Тож колода росте разом з нами.')]
    for h, t in feats:
        y = para(c, f'<font color="#e2bf5c"><b>{h}</b></font> — {t}', 26 * mm, y, PW - 52 * mm) - 3 * mm
    y -= 4 * mm
    w = 44 * mm; keys = ['М2-05', 'А3-08', 'М1-07']; x0 = (PW - 3 * w - 2 * 6 * mm) / 2
    for i, k in enumerate(keys):
        img(c, samples[k], x0 + i * (w + 6 * mm), max(18 * mm, y - w * CH / CW), w)
    c.showPage()

    # 5. Що потрібно і як почати
    bg(c); title(c, PH - 30 * mm, 'Як почнемо')
    y = para(c, 'Усе для гри ми надрукуємо самі: карти, поле бою, планшети з треками здоров\'я й мани, жетони і '
                'коротку пам\'ятку правил на один аркуш. З нашого — тільки кубик і пара монеток.<br/><br/>'
                '<b>Перша партія:</b> кожен обирає бога, бере дві готові мініколоди цього бога — і вперед. '
                'Пам\'ятка лежатиме поруч, а я підкажу по ходу. Уже за дві-три партії все буде зрозуміло.<br/><br/>'
                '<b>Потім</b> можна буде збирати колоду самій, змішувати свого бога з нейтральними картами — найманцями, '
                'механізмами, магами й чудовиськами — і полювати за рідкісними картами зі Скарбниці. '
                'Ми ведемо «Літопис перемог», тож кожна партія має значення.', 22 * mm, PH - 42 * mm, PW - 44 * mm)
    y -= 14 * mm
    design.outlined_text(c, PW / 2, y, 'Обирай свого бога!', 'Ruslan', 24, GOLD, HexColor('#3a2a08'), 1.0)
    w = 40 * mm; gap = 3 * mm; x0 = (PW - 4 * w - 3 * gap) / 2
    for i, g in enumerate(gods.values()):
        img(c, g, x0 + i * (w + gap), max(18 * mm, y - 10 * mm - w * CH / CW), w)
    c.showPage(); c.save()
    return out


if __name__ == '__main__':
    print(build())
