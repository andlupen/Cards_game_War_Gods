# -*- coding: utf-8 -*-
"""Додаткові аркуші: Літопис перемог, Роздільники знамен, Пам'ятка правил на 1 аркуш.
python3 make_extras.py outR
"""
import os, sys
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, Color, white
from reportlab.platypus import Paragraph, Frame, KeepInFrame
from reportlab.lib.styles import ParagraphStyle
import render  # шрифти
import design  # Ruslan, emblem, THEME, corner_orn
from cards import PACKS, GODS, pack_list
from rares import RARES

PW, PH = A4
INK = HexColor('#2b1f06'); GOLD = HexColor('#b8912f'); GOLD_L = HexColor('#e2bf5c'); GOLD2 = HexColor('#9c7a26')
SOFT = HexColor('#7a6634'); PAPER = HexColor('#f6efdc'); NAVY = HexColor('#0b1022')
GOD_COL = {'Аурелія': '#c9962a', 'Мортесса': '#5d6b8a', 'Ферон': '#3f7a3a', 'Селестор': '#3b5bb5', 'Нейтральні': '#8a6a3a'}


def title(c, y, text, sub=None):
    c.setFillColor(INK); c.setFont('Ruslan', 22); c.drawCentredString(PW / 2, y, text)
    c.setStrokeColor(GOLD); c.setLineWidth(1)
    c.line(PW / 2 - 70 * mm, y - 4 * mm, PW / 2 + 70 * mm, y - 4 * mm)
    if sub:
        c.setFillColor(SOFT); c.setFont('Sans', 8.5); c.drawCentredString(PW / 2, y - 9 * mm, sub)


def page_frame(c):
    c.setFillColor(PAPER); c.rect(0, 0, PW, PH, stroke=0, fill=1)
    c.setStrokeColor(GOLD2); c.setLineWidth(1.2); c.roundRect(8 * mm, 8 * mm, PW - 16 * mm, PH - 16 * mm, 3 * mm, stroke=1, fill=0)
    c.setLineWidth(.4); c.roundRect(10 * mm, 10 * mm, PW - 20 * mm, PH - 20 * mm, 2.4 * mm, stroke=1, fill=0)
    for (x, y, sx, sy) in [(12.5 * mm, 12.5 * mm, 1, 1), (PW - 12.5 * mm, 12.5 * mm, -1, 1), (12.5 * mm, PH - 12.5 * mm, 1, -1), (PW - 12.5 * mm, PH - 12.5 * mm, -1, -1)]:
        design.corner_orn(c, x, y, sx, sy, GOLD, 4 * mm)


# ---------------- 1. Літопис перемог ----------------
def chronicle(path):
    c = canvas.Canvas(path, pagesize=A4); c.setTitle('Знамена Богів — Літопис перемог')
    cols = [('№', 9), ('Дата', 18), ('Бог гравця 1', 30), ('Бог гравця 2', 30), ('Переміг', 22),
            ('Серія 1', 16), ('Серія 2', 16), ('Нагорода', 40)]
    x0 = 14 * mm
    for page in range(2):
        page_frame(c)
        title(c, PH - 24 * mm, 'Літопис перемог',
              'Після кожної партії — один рядок. Серія: «+2» = 2 перемоги поспіль, «−3» = 3 поразки поспіль.')
        # імена
        c.setFillColor(INK); c.setFont('Sans-B', 9)
        c.drawString(x0, PH - 41 * mm, 'Гравець 1: ______________________')
        c.drawRightString(PW - x0, PH - 41 * mm, 'Гравець 2: ______________________')
        # правила нагород — коротко
        st = ParagraphStyle('r', fontName='Sans', fontSize=7.6, leading=9.6, textColor=INK)
        rules = ('<b>Як рахувати серію.</b> Переможець: якщо в нього була серія перемог, додайте +1 (напр. +1 → +2), інакше пишіть +1. '
                 'Той, хто програв: −1, −2, −3… (серія поразок). '
                 '<b>Нагорода:</b> на +2, +4, +6… переможець тягне наосліп 1 карту зі спільного мішечка. Карта його бога — забирає; '
                 'чужого бога — повертає в мішечок (не пощастило, наступного разу). '
                 '<b>Утішна:</b> на −3 гравець так само тягне 1 карту, а його серія обнуляється (0). '
                 'У колонці «Нагорода» запишіть, хто й що витягнув (напр. «Г1: АР-03»).')
        p = Paragraph(rules, st); w, h = p.wrap(PW - 2 * x0, 40 * mm); p.drawOn(c, x0, PH - 46 * mm - h)
        # таблиця
        ty = PH - 46 * mm - h - 5 * mm
        rh = 7.6 * mm
        tw = sum(cw for _, cw in cols) * mm
        sc = (PW - 2 * x0) / tw
        xs = [x0]
        for _, cw in cols: xs.append(xs[-1] + cw * mm * sc)
        c.setFillColor(HexColor('#e9dcb6')); c.rect(x0, ty - rh, PW - 2 * x0, rh, stroke=0, fill=1)
        c.setFillColor(INK); c.setFont('Sans-B', 7.8)
        for (name, _), xa, xb in zip(cols, xs, xs[1:]):
            c.drawCentredString((xa + xb) / 2, ty - rh + 2.6 * mm, name)
        nrows = int((ty - rh - 16 * mm) // rh)
        c.setStrokeColor(GOLD2); c.setLineWidth(.4)
        for r in range(nrows + 1):
            y = ty - rh - r * rh
            c.line(x0, y, PW - x0, y)
            if r < nrows:
                c.setFont('Sans', 7); c.setFillColor(SOFT)
                c.drawCentredString((xs[0] + xs[1]) / 2, y - rh + 2.6 * mm, str(page * nrows + r + 1))
        ybot = ty - rh - nrows * rh
        c.setLineWidth(.8); c.rect(x0, ybot, PW - 2 * x0, ty - ybot, stroke=1, fill=0)
        c.setLineWidth(.4)
        for xx in xs[1:-1]: c.line(xx, ty, xx, ybot)
        c.showPage()
    c.save()


# ---------------- 2. Роздільники ----------------
DW, DH = 63 * mm, 95 * mm  # трохи вищі за карту — «вушко» видно над колодою


def divider(c, x, y, head, name, sub, god, lines):
    col = HexColor(GOD_COL.get(god, '#8a6a3a'))
    c.setFillColor(NAVY); c.rect(x, y, DW, DH, stroke=0, fill=1)
    design.rad_grad(c, design.rrect(c, x, y, DW, DH, 0), x + DW / 2, y + DH * .62, DH * .7, ['#26305e', '#121a3c', '#070a18'], [0, .55, 1])
    # вушко зверху
    c.setFillColor(col); c.rect(x, y + DH - 13 * mm, DW, 13 * mm, stroke=0, fill=1)
    c.setFillColor(white); c.setFont('Ruslan', 13); c.drawCentredString(x + DW / 2, y + DH - 8.6 * mm, head)
    c.setStrokeColor(GOLD_L); c.setLineWidth(.8); c.line(x + 3 * mm, y + DH - 13 * mm, x + DW - 3 * mm, y + DH - 13 * mm)
    c.setLineWidth(.6); c.roundRect(x + 2.5 * mm, y + 2.5 * mm, DW - 5 * mm, DH - 17 * mm, 2 * mm, stroke=1, fill=0)
    if god in GODS:
        design.emblem(c, god, x + DW / 2, y + DH - 31 * mm, 9 * mm, HexColor(design.THEME[god]['acc']))
    else:
        c.setStrokeColor(GOLD_L); c.setLineWidth(1)
        c.circle(x + DW / 2, y + DH - 31 * mm, 8 * mm, stroke=1, fill=0)
        if god == 'Нейтральні':
            c.setFillColor(GOLD_L); c.setFont('Ruslan', 16); c.drawCentredString(x + DW / 2, y + DH - 33.5 * mm, 'Н')
        else:
            import math
            cx, cy = x + DW / 2, y + DH - 31 * mm; pth = c.beginPath()
            for k in range(8):
                r = (5.5 if k % 2 == 0 else 1.8) * mm; a = math.pi / 2 + k * math.pi / 4
                (pth.moveTo if k == 0 else pth.lineTo)(cx + r * math.cos(a), cy + r * math.sin(a))
            pth.close(); c.setFillColor(GOLD_L); c.drawPath(pth, stroke=0, fill=1)
    c.setFillColor(GOLD_L); c.setFont('Ruslan', 12.5)
    c.drawCentredString(x + DW / 2, y + DH - 47 * mm, name)
    c.setFillColor(HexColor('#d9cfae')); c.setFont('Sans', 7.4)
    c.drawCentredString(x + DW / 2, y + DH - 52.5 * mm, sub)
    c.setFont('Sans', 6.6)
    for i, l in enumerate(lines):
        c.drawCentredString(x + DW / 2, y + 22 * mm - i * 3.6 * mm, l)


def dividers(path):
    items = []
    for k, (god, name, theme) in PACKS.items():
        cl = pack_list(k)
        ids = sorted({cc['id'] for cc in cl})
        items.append((k, name, theme, god, [f'{god}' if god != 'Нейтральні' else 'для будь-якого бога',
                                          f'{ids[0]} … {ids[-1]}', f'{len(cl)} карт у знамені']))
    items.append(('НАГОРОДИ', 'Скарбниця', 'спільний мішечок', '', [f'{len(RARES)} карт усіх богів', 'тягнути наосліп;', 'чужий бог — повернути']))
    items.append(('ЖЕТОНИ', 'Жетони', 'Вартові, Кістяки, Вовченята', '', ['', 'істоти, покликані ефектами', '']))
    items.append(('СЛУЖБОВІ', 'Службові', 'боги, Іскри, пам\'ятки', '', ['', 'карти богів і довідки', '']))
    while len(items) % 9: items.append(('', '', '', '', ['', 'вільний роздільник —', 'підпишіть самі']))
    c = canvas.Canvas(path, pagesize=A4); c.setTitle('Знамена Богів — роздільники')
    gx = (PW - 3 * DW) / 2; gy = (PH - 3 * DH) / 2
    for p0 in range(0, len(items), 9):
        c.setFillColor(HexColor('#0c0c10')); c.rect(0, 0, PW, PH, stroke=0, fill=1)
        for i, it in enumerate(items[p0:p0 + 9]):
            col, row = i % 3, i // 3
            divider(c, gx + col * DW, gy + (2 - row) * DH, *it)
        # мітки різу
        c.setStrokeColor(white); c.setLineWidth(.3)
        for i in range(4):
            x = gx + i * DW; c.line(x, gy - 6 * mm, x, gy - 2 * mm); c.line(x, gy + 3 * DH + 2 * mm, x, gy + 3 * DH + 6 * mm)
            y = gy + i * DH; c.line(gx - 6 * mm, y, gx - 2 * mm, y); c.line(gx + 3 * DW + 2 * mm, y, gx + 3 * DW + 6 * mm, y)
        c.showPage()
    c.save()
    return len(items)


# ---------------- 3. Пам'ятка на 1 аркуш ----------------
def cheat(path):
    c = canvas.Canvas(path, pagesize=A4); c.setTitle('Знамена Богів — правила на 1 аркуші')
    page_frame(c)
    title(c, PH - 24 * mm, 'Знамена Богів · правила коротко')
    H2 = ParagraphStyle('h2', fontName='Ruslan', fontSize=14.5, leading=17, textColor=HexColor('#7a5a14'), spaceBefore=6, spaceAfter=2)
    B = ParagraphStyle('b', fontName='Sans', fontSize=9.6, leading=12.4, textColor=INK, spaceAfter=2.2)
    L = ParagraphStyle('l', parent=B, leftIndent=7, bulletIndent=0)
    def h(t): return Paragraph(t, H2)
    def p(t): return Paragraph(t, B)
    def li(t): return Paragraph(t, L, bulletText='•')
    left = [
        h('Мета'), p('Звести здоров\'я ворожого бога з 25 до 0. Обидва одночасно на 0 — нічия.'),
        h('Колода'),
        li('Колода: 2 знамена <b>одного бога</b> (або 1 знамено бога + 1 нейтральне) = 32 карти, <b>відкладіть 2</b> на вибір → 30.'),
        li('Карти двох різних богів в одній колоді — заборонено.'),
        li('Карта бога лежить на планшеті: його <b>сила</b> — 1 раз за хід за ману.'),
        h('Старт'),
        li('Перетасуйте колоду. Хто ходить першим — бере 3 карти; другий — 5 карт і <b>Іскру</b> (+1 мана один раз).'),
        li('<b>Перездача:</b> один раз покладіть будь-які карти під низ колоди й візьміть стільки ж нових.'),
        h('Хід'),
        li('<b>Світанок:</b> Максимум мани +1 (до 10), Мана = Максимум; розверніть істот; ефекти «на початку ходу»; візьміть 1 карту.'),
        li('<b>Головна фаза</b> — у будь-якому порядку: грайте карти, сила бога (1 раз), атаки. Можна нічого не робити — «пас».'),
        li('<b>Сутінки:</b> ефекти «наприкінці ходу»; у руці не більше 9 карт. Невитрачена мана згорає.'),
        h('Бій'),
        li('Нова істота атакує лише з наступного ходу (крім <b>Ривок</b> і <b>Наскок</b>).'),
        li('Атакуєте ворожого бога або істоту. Істоти б\'ють <b>одночасно</b>, пошкодження лишаються до кінця гри.'),
        li('Здоров\'я 0 — істота гине і йде в <b>Склеп</b>.'),
        li('Якщо у ворога є <b>Охоронець</b> — атакувати можна лише його.'),
        li('Поле — до 6 істот; Пасток — до 2. Порожня колода: 2, 3, 4… пошкодження за кожну спробу взяти карту.'),
        h('Кузня колод'),
        li('30 карт свого бога з будь-яких його знамен + до 10 нейтральних; не більше 2 однакових.'),
        li('Нейтральні беріть драфтом — по одній по черзі, першим той, хто програв минулу партію.'),
        li('Селестор у «Кузні колод» бере на старті на 1 карту більше.'),
    ]
    right = [h('Ключові слова')]
    kws = [('Охоронець', 'поки він на полі, вороги б\'ють тільки його (не інших істот і не бога).'), ('Щит', 'скасовує перше пошкодження (і Смертоносність).'),
           ('Броня N', 'сірий щит над атакою: удар істоти чи бога з Атакою N або менше не завдає шкоди; закляття її ігнорують. «+1 Броні» — сіра фішка-щит на карту.'),
           ('Ривок', 'атакує одразу, будь-яку ціль.'), ('Наскок', 'атакує одразу, але лише істот.'),
           ('Смертоносність', 'знищує істоту, якій завдала пошкодження.'), ('Вампіризм', 'скільки пошкоджень завдала істота, стільки здоров\'я отримує ваш бог.'),
           ('Клич', 'спрацьовує, коли розігруєте карту з руки.'), ('Передсмертний хрип', 'спрацьовує, коли істота гине.'),
           ('Зростання N', 'істота назавжди отримує +N/+N.'), ('Зграя', 'діє, якщо у вас є інший Звір.'),
           ('Чари +X', 'ваші закляття б\'ють на X сильніше.'), ('Приспати', 'не атакує свій наступний хід.'),
           ('Прокляти', 'істота втрачає весь текст і здібності.'), ('Пожертвувати', 'знищити свою істоту.'),
           ('Пастка', 'кладіть сорочкою догори; спрацьовує сама в хід суперника.'),
           ('Опік X', 'на початку свого ходу 1 пошкодження, X ходів.'), ('Гниль', 'на початку свого ходу −1 Атаки.'),
           ('Кровотеча', 'після кожної своєї атаки 1 пошкодження.'),
           ('Кубик', 'D6; результат 1 — невдача, чим більше, тим краще.'),
           ('Реліквія', 'зброя бога: бог б\'є її Атакою раз за хід, кожна атака −1 Міцності; 0 — у Склеп.'),
           ('Жетони', 'Вартовий 0/2 Охоронець, Кістяк 1/1, Вовченя 1/1 (Звір).')]
    for k, v in kws: right.append(li(f'<b>{k}</b> — {v}'))
    right += [p('<i>Зцілення й Прокляття знімають Опік, Гниль і Кровотечу.</i>'),
              p('<b>Нові вміння</b> (Шипи, Оберіг, Тінь, Лють, Подвійний удар, Регенерація, Відродження, Передбачення, Відлуння) — на пам\'ятці «Ключові слова 3».'),
              h('Нагороди'),
              li('Кожні 2 перемоги поспіль — переможець тягне наосліп 1 карту зі спільного мішечка. Свій бог — забирає, чужий — повертає.'),
              li('3 поразки поспіль — утішна спроба так само. Записуйте все в «Літопис перемог».'),
              li('Нагорода замінює звичайну карту: ★ — до 3, ★★ — до 1 у колоді.')]
    top = PH - 34 * mm; bottom = 14 * mm
    colw = (PW - 32 * mm - 8 * mm) / 2
    for i, flow in enumerate((left, right)):
        x = 16 * mm + i * (colw + 8 * mm)
        f = Frame(x, bottom, colw, top - bottom, 0, 0, 0, 0, showBoundary=0)
        f.addFromList([KeepInFrame(colw, top - bottom, flow, mode='shrink')], c)
    c.setStrokeColor(GOLD); c.setLineWidth(.5); c.line(PW / 2, bottom + 4 * mm, PW / 2, top - 2 * mm)
    c.showPage(); c.save()


def build(out):
    os.makedirs(out, exist_ok=True)
    a = os.path.join(out, 'viyna_bohiv_8_litopys_peremoh.pdf'); chronicle(a)
    b = os.path.join(out, 'viyna_bohiv_9_rozdilnyky.pdf'); n = dividers(b)
    d = os.path.join(out, 'viyna_bohiv_10_pravyla_1_arkush.pdf'); cheat(d)
    return a, b, n, d


if __name__ == '__main__':
    print(build(sys.argv[1] if len(sys.argv) > 1 else 'outR'))
