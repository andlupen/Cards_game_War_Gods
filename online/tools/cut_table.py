"""Вирізає кам'яну плиту столу з ui_dzherela/table_gothic.webp і вирівнює перспективу -> static/ui/board_gothic.webp (900x1600)."""
import os, numpy as np
from PIL import Image
B = os.path.dirname(__file__)
src = Image.open(os.path.join(B, '..', '..', 'ui_dzherela', 'table_gothic.webp')).convert('RGB')
W, H = 900, 1600
# кути плити в джерелі (TL, TR, BR, BL) — трохи всередині кам'яного бортика
quad = [(150, 278), (686, 278), (808, 1020), (32, 1020)]
dst = [(0, 0), (W, 0), (W, H), (0, H)]
A, b = [], []
for (x, y), (u, v) in zip(quad, dst):          # вихід (u,v) -> вхід (x,y)
    A.append([u, v, 1, 0, 0, 0, -x*u, -x*v]); b.append(x)
    A.append([0, 0, 0, u, v, 1, -y*u, -y*v]); b.append(y)
coef = np.linalg.solve(np.array(A, float), np.array(b, float))
out = src.transform((W, H), Image.PERSPECTIVE, tuple(coef), Image.BICUBIC)
out.save(os.path.join(B, '..', 'static', 'ui', 'board_gothic.webp'), quality=88)
print('ok')
