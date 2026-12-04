import os, math, render
from rares import RARES
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
def go(path):
    items = [('card', c) for g in ['Аурелія','Мортесса','Ферон','Селестор'] for c in RARES if c['god']==g]
    c = canvas.Canvas(path, pagesize=A4); c.setTitle('Знамена Богів — Скарбниця богів')
    for p0 in range(0, len(items), 9):
        render.page_bg(c, '#0c0c10')
        for (x, y, col, r), it in zip(render.slots(), items[p0:p0+9]):
            render.draw_item(c, x, y, it)
        render.crop_marks(c)
        c.setFont('Sans', 6); c.drawString(render.GX, 6*mm, f"Знамена Богів · Скарбниця богів · аркуш {p0//9+1}/{math.ceil(len(items)/9)} · друк 100%")
        c.showPage()
    c.save()
if __name__ == '__main__':
    go('out_rares/viyna_bohiv_5_nahorody.pdf')
