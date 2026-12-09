# -*- coding: utf-8 -*-
"""Нові службові карти-пам'ятки (29.11): Як читати карту (справжня карта з підписами), Хід гри,
Ключові слова 1–2, Підготовка. Іскра — без змін (design2)."""
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, Color, white
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph, Frame, KeepInFrame
from reportlab.lib.styles import ParagraphStyle
from design import H, CW, CH, lin_grad, outlined_text
import god_card as GC

T = dict(m=('#f6dc94', '#b8862f', '#5a3e12'), rim='#1a120a', acc='#e8c868', gem='#e8c868',
         mid='#3a2a14', near='#2a1d0e')
INK = HexColor('#2a1d0e')
PS = ParagraphStyle('u', fontName='Sans', fontSize=7.5, leading=9.1, textColor=INK, spaceAfter=1.6)
PB = ParagraphStyle('ub', parent=PS, leftIndent=6.5, bulletIndent=0)

KINDS = ['read', 'turn', 'kw1', 'kw2', 'kw3', 'start']
TITLE = {'read': 'ЯК ЧИТАТИ КАРТУ', 'turn': 'ХІД ГРИ', 'kw1': 'КЛЮЧОВІ СЛОВА · 1',
         'kw2': 'КЛЮЧОВІ СЛОВА · 2', 'kw3': 'КЛЮЧОВІ СЛОВА · 3', 'start': 'ПІДГОТОВКА'}
SUBT = {'read': 'на прикладі карти з колоди', 'turn': 'мета: звести бога суперника з 25 до 0',
        'kw1': 'бій і захист', 'kw2': 'ефекти та стани (фішки)', 'kw3': 'нові вміння', 'start': 'перед першою партією'}


def _base(c, x, y, kind):
    m0, m1, m2 = T['m']
    c.saveState()
    o = c.beginPath(); o.roundRect(x, y, CW, CH, 3.2 * mm); c.clipPath(o, stroke=0, fill=0)
    b = c.beginPath(); b.rect(x, y, CW, CH)
    lin_grad(c, b, x, y + CH, x + CW, y, [m0, m1, m2, m1, m0, m1, m2], [0, .18, .35, .5, .65, .82, 1])
    c.restoreState()
    t = 2.4 * mm
    c.saveState()
    p = c.beginPath(); p.roundRect(x + t, y + t, CW - 2 * t, CH - 2 * t, 2 * mm); c.clipPath(p, stroke=0, fill=0)
    bg = c.beginPath(); bg.rect(x, y, CW, CH)
    lin_grad(c, bg, x, y + CH, x, y, ['#fbf3dc', '#f1e2bb', '#e6d2a2'])
    c.restoreState()
    GC._frame(c, x, y, None, T)
    # шапка
    hy = y + CH - 13.4 * mm
    c.setFillColor(H('#2a1d0e')); c.roundRect(x + 4 * mm, hy, CW - 8 * mm, 9.6 * mm, 1.6 * mm, stroke=0, fill=1)
    c.setStrokeColor(H(T['acc'])); c.setLineWidth(.5); c.roundRect(x + 4.6 * mm, hy + .6 * mm, CW - 9.2 * mm, 8.4 * mm, 1.2 * mm, stroke=1, fill=0)
    from design import fit
    fs = fit(c, TITLE[kind], 'Ruslan', 10.5, CW - 12 * mm)
    c.setFillColor(H(T['acc'])); c.setFont('Ruslan', fs); c.drawCentredString(x + CW / 2, hy + 4.4 * mm, TITLE[kind])
    c.setFillColor(H('#e9dcb8')); c.setFont('Sans-I', 5.2); c.drawCentredString(x + CW / 2, hy + 1.6 * mm, SUBT[kind])
    return hy


def _flow(c, x, y, top, items, bottom=4.6 * mm):
    w = CW - 10 * mm; h = top - (y + bottom)
    f = Frame(x + 5 * mm, y + bottom, w, h, 0, 0, 0, 0, showBoundary=0)
    f.addFromList([KeepInFrame(w, h, items, mode='shrink')], c)


def P_(t): return Paragraph(t, PS)
def B_(t, bullet='•'): return Paragraph(t, PB, bulletText=bullet)


def dot(col): return f'<font color="{col}">●</font> '


def draw_read(c, x, y):
    hy = _base(c, x, y, 'read')
    import make_intro, design2 as D
    img = make_intro.card_png('Ф1-02')
    iw = 30 * mm; ih = iw * CH / CW
    ix, iy = x + 4.6 * mm, hy - 1.6 * mm - ih
    c.drawImage(ImageReader(img), ix, iy, iw, ih)
    D.use('Ферон')
    Z = D.Z
    def pt(px, py): return ix + px / D.SW * iw, iy + (D.SH - py) / D.SH * ih
    feats = [('Ціна', 'мана', pt(*Z['gem'])),
             ('Назва', '', pt((Z['banner'][0] + Z['banner'][1]) / 2, Z['banner'][2])),
             ('Малюнок', '', pt(1300, 800)),
             ('Тип · номер', 'бог і знамено', pt(1350, Z['typebar'][2])),
             ('Вміння', 'що робить', pt(1500, (Z['text'][1] + Z['text'][3]) / 2)),
             ('Атака', 'сила удару', pt(*Z['atk'])),
             ("Здоров'я", 'рани ≥ — гине', pt(*Z['shield']))]
    lx = ix + iw + 3.2 * mm
    top_y, bot_y = hy - 4.2 * mm, iy + 2 * mm
    n = len(feats)
    for i, (lab, sub, (fx, fy)) in enumerate(feats):
        ly = top_y - i * (top_y - bot_y) / (n - 1)
        c.setStrokeColor(H('#8a2a12')); c.setLineWidth(.45)
        c.line(fx, fy, lx - 1 * mm, ly + .8 * mm)
        c.setFillColor(H('#8a2a12')); c.circle(fx, fy, .55 * mm, stroke=0, fill=1)
        c.setFillColor(INK); c.setFont('Sans-B', 6.4); c.drawString(lx, ly, lab)
        if sub:
            c.setFont('Sans', 5.2); c.setFillColor(H('#5a4520')); c.drawString(lx, ly - 2.3 * mm, sub)
    items = [B_('<b>Червоний щит</b> замість зеленого кола — <b>Міцність</b> реліквії (−1 за атаку бога).'),
             B_('<b>Жирні слова</b> у вмінні — ключові, див. «Ключові слова».'),
             B_('<b>★ / ★★</b> над малюнком — рідкісна / легендарна нагорода.')]
    _flow(c, x, y, iy - 1.2 * mm, items)


def draw_turn(c, x, y):
    hy = _base(c, x, y, 'turn')
    items = [P_('<b><font color="#8a2a12">1 · СВІТАНОК</font></b><br/>+1 кристал мани (до 10), мана = максимум. '
                'Розверніть істот. Ефекти «на початку ходу». Візьміть 1 карту.'),
             P_('<b><font color="#8a2a12">2 · ДІЇ</font></b> — у будь-якому порядку:'),
             B_('грайте карти, платячи ману;'), B_('сила бога — 1 раз за хід;'),
             B_('атакуйте: кожна істота 1 раз.'),
             P_('<b><font color="#8a2a12">3 · СУТІНКИ</font></b><br/>Ефекти «наприкінці ходу». У руці ≤ 9. Невитрачена мана згорає.'),
             P_('<b><font color="#8a2a12">БІЙ</font></b>'),
             B_('б\'ють <b>одночасно</b>, рани лишаються;'),
             B_('нова істота б\'є з наступного ходу;'),
             B_('є <b>Охоронець</b> — бити спершу його.'),
             P_('<i>Поле — до 6 істот, пасток — до 2. Порожня колода: 2, 3, 4… пошкодження.</i>')]
    _flow(c, x, y, hy - 1.4 * mm, items)


def draw_kw1(c, x, y):
    hy = _base(c, x, y, 'kw1')
    kws = [('Охоронець', 'поки він на полі, вороги б\'ють тільки його.'),
           ('Щит', dot('#c9a23a') + 'гасить перше пошкодження (і Смертоносність).'),
           ('Броня N', 'сірий щит над атакою (+1 Броні — сіра фішка): удар з Атакою N або менше не проходить; закляття проходять.'),
           ('Ривок', 'атакує одразу, будь-яку ціль.'),
           ('Наскок', 'атакує одразу, але лише істот.'),
           ('Смертоносність', 'знищує істоту, якій завдала пошкодження.'),
           ('Вампіризм', 'скільки завдала — стільки здоров\'я вашому богові.'),
           ('Зграя', 'діє, якщо у вас є інший Звір.'),
           ('Приспати', dot('#3d8fd1') + 'не атакує свій наступний хід.'),
           ('Прокляти', dot('#5b5b66') + 'втрачає весь текст назавжди.'),
           ('Реліквія', 'зброя бога: б\'є раз за хід, −1 Міцності.')]
    _flow(c, x, y, hy - 1.4 * mm, [B_(f'<b>{k}</b> — {v}') for k, v in kws])


def draw_kw2(c, x, y):
    hy = _base(c, x, y, 'kw2')
    kws = [('Клич', 'коли граєте карту з руки.'),
           ('Передсмертний хрип', 'коли істота гине.'),
           ('Зростання N', dot('#2f7d32') + 'назавжди +N/+N.'),
           ('Чари +X', 'ваші закляття б\'ють на X сильніше.'),
           ('Пожертвувати', 'знищити свою істоту.'),
           ('Пастка', 'сорочкою догори; спрацює сама в хід суперника.'),
           ('Опік X', dot('#d4561a') + 'X ходів: 1 пошкодження на початку ходу.'),
           ('Гниль', dot('#5e6b1f') + 'щоходу −1 Атаки.'),
           ('Кровотеча', dot('#8e0f16') + '1 пошкодження після своєї атаки.'),
           ('Кубик', 'D6: 1 — невдача, більше — краще.'),
           ('Склеп', 'скидання: загиблі й зіграні карти.')]
    items = [B_(f'<b>{k}</b> — {v}') for k, v in kws]
    items.append(P_('<i>Зцілення знімає Опік, Гниль, Кровотечу.</i>'))
    _flow(c, x, y, hy - 1.4 * mm, items)


def draw_start(c, x, y):
    hy = _base(c, x, y, 'start')
    items = [B_('<b>Колода 30 карт:</b> бог + 2 його знамена (<b>або</b> 1 його + 1 нейтральне) — це 32, <b>відкладіть 2</b>.', '1'),
             B_('<b>Планшет:</b> бог і колода на місця. Фішки: здоров\'я <b>25</b>, мана <b>0</b>.', '2'),
             B_('<b>Кубик:</b> хто більше — той вирішує, хто ходить першим.', '3'),
             B_('<b>Рука:</b> перший — 3 карти, другий — 5 карт і <b>Іскра</b>.', '4'),
             B_('<b>Перездача</b> 1 раз: зайві під низ колоди, стільки ж нових.', '5'),
             P_('<b><font color="#8a2a12">Перша партія — легкі колоди:</font></b><br/>'
                '<b>Аурелія</b>: Небесна Варта + Священне Полум\'я<br/>проти<br/>'
                '<b>Ферон</b>: Вовча Зграя + Лісова Буря'),
             P_('<i>Після гри: кожне знамено — за свій роздільник.</i>')]
    _flow(c, x, y, hy - 1.4 * mm, items)


def draw_kw3(c, x, y):
    hy = _base(c, x, y, 'kw3')
    kws = [('Шипи N', 'хто б\'є цю істоту, сам отримує N пошкоджень.'),
           ('Оберіг', dot('#4f97ad') + 'перше вороже закляття на неї не діє, фішку знімаєте.'),
           ('Тінь', dot('#3b2a52') + 'її не можна атакувати, доки сама не вдарить.'),
           ('Лють', 'поки поранена — +2 Атаки.'),
           ('Подвійний удар', 'атакує двічі за хід.'),
           ('Регенерація N', 'наприкінці вашого ходу знімає з себе N пошкоджень.'),
           ('Відродження', dot('#2f5f4a') + 'уперше загинувши, повертається з 1 здоров\'ям; кладіть фішку «Відроджено».'),
           ('Передбачення N', 'подивіться N верхніх карт: одну в руку, решту під низ.'),
           ('Відлуння', 'після розіграшу карта лягає боком у Склеп — її можна зіграти звідти ще раз.')]
    _flow(c, x, y, hy - 1.4 * mm, [B_(f'<b>{k}</b> — {v}') for k, v in kws])


def draw(c, x, y, kind):
    {'read': draw_read, 'turn': draw_turn, 'kw1': draw_kw1, 'kw2': draw_kw2, 'kw3': draw_kw3, 'start': draw_start}[kind](c, x, y)
