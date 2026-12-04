# Фон столу «тріщина»: прибирає значок «Made with AI», зберігає static/ui/board_crack.webp
import numpy as np
from PIL import Image, ImageFilter
SRC = '../../ui_dzherela/table_crack.webp'
OUT = '../static/ui/board_crack.webp'
im = Image.open(SRC).convert('RGB')
a = np.asarray(im).astype(np.float32)
H, W = a.shape[:2]
# значок: рядки 11–60, стовпці 630–819 (+запас)
y0, y1, x0, x1 = 4, 68, 620, 828
dy = y1 - y0 + 6  # латка з текстури трохи нижче
patch = a[y0 + dy:y1 + dy, x0:x1].copy()
mask = np.zeros((H, W), np.float32); mask[y0:y1, x0:x1] = 1
m = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255
m = np.maximum(m, mask * 0)  # м'який край
full = a.copy(); full[y0:y1, x0:x1] = patch
out = a * (1 - m[..., None]) + full * m[..., None]
# дублюємо латку ще раз для країв розмиття поза прямокутником
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(OUT, quality=88)
# лінія тріщини: середній y найяскравішого жовтого пікселя в смузі 520–720
band = a[520:720]; yel = band[..., 0] + band[..., 1] - band[..., 2]
ys = yel.argmax(0) + 520
print('crack y median', np.median(ys[60:-60]), 'K=', np.median(ys[60:-60]) / H)
