# -*- coding: utf-8 -*-
"""Рендер картинок для Mini App: повні карти (static/cards/*.webp) і арти для поля (static/art/*.webp)."""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
OUT = os.path.join(ROOT, 'online', 'static')


def one(key):
    import make_intro as m, cards, design2
    design2.ONLINE = True
    sys.path.insert(0, os.path.join(ROOT, 'online'))
    import game_core
    design2.GOD_HP = game_core.DECK['hp']          # здоров'я бога на карті — за режимом колоди
    from PIL import Image
    import rares
    for t in list(cards.TOKENS.values()) + rares.RARES:
        m.byid.setdefault(t['id'], t)
    name = key.replace('GOD:', 'GOD_')
    dst = os.path.join(OUT, 'cards', name + '.webp')
    if os.path.exists(dst):
        return key
    im = Image.open(m.card_png(key)).convert('RGB')
    w = 420; im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(dst, 'WEBP', quality=82, method=6)
    return key


def art(fn):
    from PIL import Image
    src = os.path.join(ROOT, 'art', fn)
    key = fn[:-4].replace('БОГ-', 'GOD_')
    im = Image.open(src).convert('RGB')
    w = 360; im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(os.path.join(OUT, 'art', key + '.webp'), 'WEBP', quality=78, method=6)


if __name__ == '__main__':
    import cards, rares
    keys = [c['id'] for c in cards.CARDS] + [r['id'] for r in rares.RARES] + [t['id'] for t in cards.TOKENS.values()] + ['GOD:' + g for g in cards.GODS] + ['BACK']
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(one, keys))
    arts = [f for f in os.listdir(os.path.join(ROOT, 'art')) if f.endswith('.png') and not f.startswith('_')]
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(art, arts))
    # запасний арт для поля: поки справжнього немає, вирізаємо вікно ілюстрації з картки
    from PIL import Image
    for k in keys:
        name = k.replace('GOD:', 'GOD_')
        dst, src = os.path.join(OUT, 'art', name + '.webp'), os.path.join(OUT, 'cards', name + '.webp')
        if not os.path.exists(dst) and os.path.exists(src) and not k.startswith(('GOD:', 'BACK')):
            im = Image.open(src); w, h = im.size
            im.crop((round(w * .12), round(h * .17), round(w * .88), round(h * .54))).resize((360, 360 * 37 // 76)).save(dst, 'WEBP', quality=78)
    print(len(os.listdir(os.path.join(OUT, 'cards'))), len(os.listdir(os.path.join(OUT, 'art'))))
