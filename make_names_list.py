# Список перейменувань: стара → нова назва (по богах/знаменах)
import render, cards, rares, renames
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
inv = {**{v: k for k, v in renames.MAIN.items()}, **{v: k for k, v in renames.REWARDS.items()}}
H = ParagraphStyle('h', fontName='Serif-B', fontSize=13, leading=16, spaceBefore=6, spaceAfter=3)
def tbl(rows):
    t = Table([['№', 'Було', 'Стало']] + rows, colWidths=[18 * mm, 70 * mm, 85 * mm])
    t.setStyle(TableStyle([('FONT', (0, 0), (-1, -1), 'Sans', 8.6), ('FONT', (0, 0), (-1, 0), 'Sans-B', 8.6),
        ('FONT', (2, 1), (2, -1), 'Sans-B', 8.6), ('TEXTCOLOR', (1, 1), (1, -1), colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f3efe6')]),
        ('LINEBELOW', (0, 0), (-1, 0), 0.6, colors.black), ('TOPPADDING', (0, 0), (-1, -1), 1.6), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.6)]))
    return t
story = [Paragraph('Знамена Богів — нові назви карт', ParagraphStyle('t', fontName='Serif-B', fontSize=18, leading=22, spaceAfter=6))]
for pk, (god, pname, _) in cards.PACKS.items():
    rows = [[c['id'], inv.get(c['name'], c['name']), c['name']] for c in cards.CARDS if c['pack'] == pk]
    story += [Paragraph(f'{pk} · {pname} ({god})', H), tbl(rows)]
for g in ['Аурелія', 'Мортесса', 'Ферон', 'Селестор']:
    rows = [[c['id'], inv.get(c['name'], c['name']), c['name']] for c in rares.R if c['god'] == g]
    story += [Paragraph(f'Нагороди · {g}', H), tbl(rows)]
SimpleDocTemplate('deliver/viyna_bohiv_novi_nazvy.pdf', pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm).build(story)
