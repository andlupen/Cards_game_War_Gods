# -*- coding: utf-8 -*-
"""Картинки карти «Походу»: бере схвалений прототип (assets/territory_map/img) і складає online/static/march/img.
    python online/tools/make_march.py [тека прототипу]
Місцевість обрізано до поля на 91 ділянку, край м'яко тане в пергамент. Після зміни картинок збільшити ASSET_V в index.html."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else 'D:/Cadg Game/assets/territory_map/img'
CHEST = 'D:/Cadg Game/viyna_bohiv/ui_dzherela/codex/lobby_assets/sheet/icon_chest.png'
OUT = os.path.join(HERE, '..', 'static', 'march', 'img')
CW, CX, CY, RADIUS = 118, 1052, 640, 5                      # сітка прототипу (map.js): ширина ділянки, центр, радіус поля
RY = 1.5 * CW / 3 ** .5 * .8
BOX = (252, 60, 1852, 1220)                                 # у march.js: центр = (CX - 252, CY - 60), розмір 1600 x 1160
SPRITES = 'cap_white_1 cap_white_2 cap_white_3 shrine vault siege banner pennant'.split()
NATURE = 'volcano crystal mushroom swamp dragon'.split()
CARD = 'tl tr bl br t b l r paper crest stud rule x go_l go_m go_r no_l no_m no_r i_guard i_fort i_win i_gift i_state'.split()


def mask():
    """Непрозорість місцевості: 1 над полем, далі тане. Відстань рахуємо в кроках сітки."""
    x, y = np.meshgrid(np.arange(BOX[0], BOX[2]), np.arange(BOX[1], BOX[3]))
    r = (y - CY) / RY
    q = (x - CX) / CW - r / 2
    d = np.maximum(np.maximum(abs(q), abs(r)), abs(q + r))
    a = np.clip((RADIUS + 1.55 - d) / .95, 0, 1)
    a = a * a * (3 - 2 * a)
    return Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))


def patch(im, to, src, f=26):
    """Закрити прямокутник to (ліво, верх, право, низ) шматком місцевості з src (ліво, верх) із м'яким краєм."""
    w, h = to[2] - to[0], to[3] - to[1]
    m = Image.new('L', (w, h), 0)
    m.paste(255, (f, f, w - f, h - f))
    im.paste(im.crop((src[0], src[1], src[0] + w, src[1] + h)), to[:2], m.filter(ImageFilter.GaussianBlur(f / 2.4)))


def realm():
    """Спільний край росте без меж: безшовна плитка з великої карти (без Кратера й озер) і окремо Кратер."""
    im = Image.open(f'{SRC}/big.webp').convert('RGB')
    k = im.width / 1400                                     # координати нижче — на зменшеній карті 1400 x 1050
    b = lambda *v: tuple(round(x * k) for x in v)
    cr = im.crop(b(603, 458, 792, 552))
    w, h = cr.size
    y, x = np.mgrid[0:h, 0:w]
    d = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
    cr.putalpha(Image.fromarray((np.clip((1 - d) / .16, 0, 1) * 255).astype(np.uint8)))
    cr.save(f'{OUT}/crater.webp', quality=88, method=6)
    patch(im, b(590, 450, 800, 565), b(610, 590))            # Кратер
    patch(im, b(760, 545, 985, 690), b(985, 490))            # озеро праворуч
    patch(im, b(55, 650, 215, 775), b(985, 520))             # озеро ліворуч
    a = np.asarray(im.crop(b(60, 440, 1330, 965))).astype(np.float32)
    for ov in (200, 150):                                   # край переходить у протилежний край; спершу по ширині, потім по висоті
        t = np.linspace(0, 1, ov)[None, :, None]
        a = np.concatenate([a[:, -ov:] * (1 - t) + a[:, :ov] * t, a[:, ov:-ov]], axis=1).transpose(1, 0, 2)
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    out = out.resize((round(out.width * .85), round(out.height * .85)), Image.LANCZOS)
    out.save(f'{OUT}/land.webp', quality=80, method=6)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    m, size = mask(), 0
    for n in ('terrain', 'terrain_calm'):
        im = Image.open(f'{SRC}/{n}.webp').convert('RGB').crop(BOX)
        im.putalpha(m)
        im.save(f'{OUT}/{n}.webp', quality=84, method=6)
    for names, d, pre in ((SPRITES, '', ''), (NATURE, 'nature/n_', 'n_'), (CARD, 'card/', 'c_')):
        for n in names:
            Image.open(f'{SRC}/{d}{n}.webp').save(f'{OUT}/{pre}{n}.webp', quality=90, method=6)
    i = Image.open(CHEST).convert('RGBA')                   # скриня на кнопці «Данина»
    i.thumbnail((96, 96))
    i.save(f'{OUT}/chest.webp', quality=90, method=6)
    realm()
    size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(len(os.listdir(OUT)), 'файлів,', round(size / 1e6, 2), 'МБ')


if __name__ == '__main__':
    main()
