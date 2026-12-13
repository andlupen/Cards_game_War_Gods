"""Кристали типів карт (13.12): перефарбований намальований смарагд stat_shield.png -> аметист / бурштин / рубін.
Оправа, грані й відблиски лишаються ті самі, тому стиль збігається з рамками. Запуск: python tools_type_gems.py"""
import cv2, numpy as np
from PIL import Image

GEMS = {'spell': (137, 1.0, 0.95), 'relic': (13, 1.45, 1.1), 'trap': (178, 1.05, 0.9)}   # відтінок H (0..180), насиченість×, яскравість×


def main():
    src = np.array(Image.open('frames/stat_shield.png').convert('RGBA'))
    rgb, al = src[..., :3], src[..., 3]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(float)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    gem = (h > 35) & (h < 95) & (s > 60)                       # зелений камінь; золота оправа H≈15-30
    gem = cv2.morphologyEx(gem.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    for name, (hue, sat, val) in GEMS.items():
        o = hsv.copy()
        o[..., 0][gem] = (h[gem] + hue - 68) % 180
        o[..., 1][gem] = np.clip(s[gem] * sat, 0, 255); o[..., 2][gem] = np.clip(v[gem] * val, 0, 255)
        out = cv2.cvtColor(o.astype(np.uint8), cv2.COLOR_HSV2RGB)
        Image.fromarray(np.dstack([out, al]), 'RGBA').save(f'frames/stat_{name}.png')


if __name__ == '__main__':
    main()
