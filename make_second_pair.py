# -*- coding: utf-8 -*-
"""Комплект для другої пари (гра двома парами одночасно): поле 2×А4, планшети Гравець 3/4, фішки пошкоджень і станів."""
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from pypdf import PdfReader, PdfWriter
import render  # шрифти
import make_field as F

OUT = 'deliver/viyna_bohiv_11_druha_para.pdf'


def build():
    PW, PH = landscape(A4)
    bg = 'art/planshet_bg.png' if os.path.exists('art/planshet_bg.png') else F.stone_bg('_tmp/planshet_bg.jpg', 1754, split=False)
    tmp = '_tmp/planshety_34.pdf'
    c = canvas.Canvas(tmp, pagesize=(PW, PH))
    for who in ('Гравець 3', 'Гравець 4'):
        F.player_board(c, who, bg); c.showPage()
    c.save()
    w = PdfWriter()
    for f, pages in (('deliver/viyna_bohiv_6_pole_2xA4.pdf', (0, 1)), (tmp, (0, 1)),
                     ('deliver/viyna_bohiv_4_zhetony.pdf', (0, 1, 2))):
        r = PdfReader(f)
        for i in pages:
            w.add_page(r.pages[i])
    w.add_metadata({'/Title': 'Знамена Богів — комплект для другої пари'})
    with open(OUT, 'wb') as fh:
        w.write(fh)
    return OUT


if __name__ == '__main__':
    print(build())
