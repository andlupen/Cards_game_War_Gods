# -*- coding: utf-8 -*-
"""Відновлює папку art/ (PNG) з art_jpg/ (JPEG, щоб архів був меншим). Запуск: python3 restore_art.py"""
import os
from PIL import Image
os.makedirs('art', exist_ok=True)
n = 0
for f in sorted(os.listdir('art_jpg')):
    if f.endswith('.jpg'):
        Image.open(os.path.join('art_jpg', f)).save(os.path.join('art', f[:-4] + '.png')); n += 1
print('Відновлено артів:', n)
