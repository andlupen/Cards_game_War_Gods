# -*- coding: utf-8 -*-
"""PDF-список карт розширення: python3 make_exp_list.py"""
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
import render  # шрифти
import expansion as E
RC = {'З': '#5a5a5a', 'Н': '#1f5fbf', 'Р': '#7a2fb0', 'Л': '#b8860b'}
H1 = ParagraphStyle('h1', fontName='Serif-B', fontSize=17, leading=21, spaceAfter=4, textColor=HexColor('#2b1f06'))
H2 = ParagraphStyle('h2', fontName='Serif-B', fontSize=11.5, leading=14, spaceBefore=7, spaceAfter=3, textColor=HexColor('#7a5a14'))
B = ParagraphStyle('b', fontName='Sans', fontSize=8.6, leading=10.8, spaceAfter=1.6, leftIndent=8, firstLineIndent=-8)
N = ParagraphStyle('n', fontName='Sans', fontSize=9, leading=11.5, spaceAfter=4)
def line(c):
    st = E.stats_line(c); cost = c['cost'] if c['cost'] is not None else '—'
    meta = f"{cost} мана · {E.TYP[c['type']]}" + (f" {st}" if st != '—' else '')
    cop = f" ×{c['n']}" if c.get('n', 1) > 1 else ''
    return Paragraph(f"<font color='{RC[c['rar']]}'>●</font> <b>{c['name']}</b>{cop} <font color='#777777'>({meta})</font> — {c['text'] or 'без особливостей'}", B)
cs = E.all_cards()
story = [Paragraph('Знамена Богів — нові карти розширення (372)', H1),
         Paragraph("Колір кружечка = рідкість: <font color='#5a5a5a'>●</font> звичайна, <font color='#1f5fbf'>●</font> незвичайна, "
                   "<font color='#7a2fb0'>●</font> рідкісна, <font color='#b8860b'>●</font> легендарна. ×2 — дві копії у знамені. "
                   "Чернетка: цифри ще балансуватимуться.", N)]
for gi, g in enumerate(E.GODS):
    if gi: story.append(PageBreak())
    story.append(Paragraph(g, H1))
    for code, (god, wave, name, theme, cards) in E.BANNERS.items():
        if god != g: continue
        story.append(Paragraph(f"Хвиля {wave} · {code} {name} — {theme}", H2))
        story += [line(c) for c in cs if c['pack'] == code]
    story.append(Paragraph('Хвиля 3 · Скарбниця 2.0 (57 карт, лише нагороди)', H2))
    story += [line(c) for c in cs if c['god'] == g and c['pack'] == 'Скарбниця']
SimpleDocTemplate('deliver/viyna_bohiv_rozshyrennia_spysok.pdf', pagesize=A4, leftMargin=14*mm, rightMargin=14*mm,
                  topMargin=12*mm, bottomMargin=12*mm, title='Знамена Богів — нові карти').build(story)
print('ok')
