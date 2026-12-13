# -*- coding: utf-8 -*-
"""Перевірка рамок (OpenCV): монета атаки й камінь здоров'я — цілі в межах карти, розмітка цифр по центру кола; залишки заливки вікна."""
import json, sys
import cv2, numpy as np

def circle(img, near, rmin, rmax, span=260):
    """Коло (монета/камінь) поблизу очікуваної точки; береться найближче до неї."""
    H, W = img.shape[:2]; px, py = near
    x0, y0, x1, y1 = max(0, px - span), max(0, py - span), min(W, px + span), min(H, py + span)
    g = cv2.medianBlur(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), 5)
    c = cv2.HoughCircles(g, cv2.HOUGH_GRADIENT, 1.2, 40, param1=110, param2=35, minRadius=rmin, maxRadius=rmax)
    if c is None: return None
    x, y, r = min(c[0], key=lambda t: (t[0] + x0 - px) ** 2 + (t[1] + y0 - py) ** 2)
    return int(x + x0), int(y + y0), int(r)

bad = 0
names = sys.argv[1:] or ['vovkun', 'yasna', 'morana', 'zoryan', 'kaliksar', 'bronze']
for n in names:
    for s in 'curl':
        im = cv2.imread(f'frames/{n}_r{s}.png', cv2.IMREAD_UNCHANGED)
        if im is None: continue
        H, W = im.shape[:2]; z = json.load(open(f'frames/{n}_r{s}.json'))
        a = im[..., 3]; bgr = im[..., :3]
        msg = []
        for key in ('atk', 'shield'):
            c = circle(bgr, z[key], 85, 175)
            if not c: msg.append(f'{key}: коло не знайдено'); continue
            x, y, r = c
            if y + r > H - 12 or x - r < 8 or x + r > W - 8: msg.append(f'{key}: виходить за край (y+r={y + r})')
            # прозорість на колі = обрізано кутом
            ring = np.zeros_like(a); cv2.circle(ring, (x, y), int(r * .92), 255, -1)
            tr = ((a < 128) & (ring > 0)).mean() / max((ring > 0).mean(), 1e-9)
            if tr > .02: msg.append(f'{key}: {tr:.0%} кола прозоре (обрізано)')
            dx, dy = z[key][0] - x, z[key][1] - y
            if abs(dx) > 30 or abs(dy) > 30: msg.append(f'{key}: цифра зміщена на ({dx},{dy}) від центру ({x},{y})')
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        mag = ((hsv[..., 0] > 140) & (hsv[..., 0] < 160) & (hsv[..., 1] > 200) & (hsv[..., 2] > 200) & (a > 128)).sum()
        if mag > 300 and n not in ('zoryan',): msg.append(f'пурпур: {mag} px')
        print(n, s, 'OK' if not msg else '; '.join(msg)); bad += bool(msg)
print('проблем:', bad)
