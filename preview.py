import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import render, design, design2 as design
import design as d1
render.draw_back=d1.draw_back
for n in ['draw_card','draw_god','draw_util']:
    setattr(render, n, getattr(design, n))
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from cards import CARDS, TOKENS
import sys
picks = sys.argv[1:] or ['Ф1-07','А1-07','М1-07','С2-11','С1-11','С3-05','Ф3-05','М3-05','А2-02']
byid={c['id']:c for c in CARDS}
from rares import RARES as _RR
byid.update({c['id']:c for c in _RR})
c=canvas.Canvas('_tmp/preview.pdf', pagesize=(3*63*mm+8*mm, 2*88*mm+6*mm))
for i,p in enumerate(picks[:6]):
    x=2*mm+(i%3)*(63*mm+2*mm); y=2*mm+(1-i//3)*(88*mm+2*mm)
    if p.startswith('GOD:'): design.draw_god(c,x,y,p[4:])
    elif p=='BACK': d1.draw_back(c,x,y)
    elif p.startswith('TOK:'): design.draw_card(c,x,y,render.TOKENS[p[4:]],token=True)
    elif p.startswith('U:'): design.draw_util(c,x,y,p[2:])
    else: design.draw_card(c,x,y,byid[p])
c.save()
