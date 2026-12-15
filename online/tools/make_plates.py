"""Ріже пластини кнопок на 3 частини (лівий край, середина, правий край) → static/ui/plates/.
У CSS середина заходить під краї (14px із плавним переходом), тому на дробовому масштабі екрана між частинами немає щілин (на відміну від border-image).
Запуск з папки viyna_bohiv: python online/tools/make_plates.py"""
import os
import numpy as np
from PIL import Image
S = 'online/static/ui/lobby/'; D = 'online/static/ui/plates/'
CAP = {'tab_on': 78, 'btn_crimson': 78, 'tab_off': 34, 'btn_green': 34, 'btn_gray': 34, 'btn_brass': 34}
os.makedirs(D, exist_ok=True)
for n, c in CAP.items():
    i = Image.open(f'{S}{n}.webp').convert('RGBA'); i = i.crop(i.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox()); w, h = i.size
    F = 14                                              # перші/останні 14px середини краї перекривають з плавним переходом
    for side, box in (('l', (0, 0, c, h)), ('r', (w - c, 0, w, h))):
        a = np.array(i.crop(box)).astype(np.float32); k = np.ones(c, np.float32); k[-F:] = np.linspace(1, 0, F); a[..., 3] *= (k if side == 'l' else k[::-1])[None]
        Image.fromarray(a.astype(np.uint8)).save(f'{D}{n}_{side}.webp', quality=95, exact=True)
    i.crop((c - F, 0, w - c + F, h)).save(f'{D}{n}_m.webp', quality=95, exact=True)
    print(n, (w, h), 'cap/h = %.3f' % (c / h))
