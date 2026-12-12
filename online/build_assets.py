# -*- coding: utf-8 -*-
"""Рендер картинок для Mini App: повні карти (static/cards/*.webp) і арти для поля (static/art/*.webp).

Мови: українська лежить у static/cards/<ID>.webp, російська й англійська — у static/cards/ru/ і static/cards/en/.
  python build_assets.py                    — як раніше: uk-карти й арти (наявні файли пропускаються)
  python build_assets.py --lang en,ru       — лише карти en і ru (всі: базові, нагороди, жетони, боги, сорочка)
  python build_assets.py --lang all --force — перерендерити все (інакше наявні webp пропускаються)
  python build_assets.py --lang en --ids А1-01,GOD:Аурелія  — лише вказані карти
"""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); os.chdir(ROOT)
OUT = os.path.join(ROOT, 'online', 'static')


def card_dir(lang):
    return os.path.join(OUT, 'cards') if lang == 'uk' else os.path.join(OUT, 'cards', lang)


def one(args):
    key, lang, force = args if isinstance(args, tuple) else (args, 'uk', False)
    import make_intro as m, cards, design2, i18n
    design2.ONLINE = True
    i18n.set_lang(lang)                            # воркер — окремий процес: мову задаємо тут
    sys.path.insert(0, os.path.join(ROOT, 'online'))
    import game_core
    design2.GOD_HP = game_core.DECK['hp']          # здоров'я бога на карті — за режимом колоди
    from PIL import Image
    import rares
    for t in list(cards.TOKENS.values()) + rares.RARES:
        m.byid.setdefault(t['id'], t)
    name = key.replace('GOD:', 'GOD_')
    os.makedirs(card_dir(lang), exist_ok=True)
    dst = os.path.join(card_dir(lang), name + '.webp')
    if os.path.exists(dst) and not force:
        return key
    im = Image.open(m.card_png(key, lang)).convert('RGB')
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


def all_keys():
    import cards, rares
    return [c['id'] for c in cards.CARDS] + [r['id'] for r in rares.RARES] + [t['id'] for t in cards.TOKENS.values()] + ['GOD:' + g for g in cards.GODS] + ['BACK']


def main(argv):
    langs, force, ids = ['uk'], False, None
    for i, a in enumerate(argv):
        if a == '--lang':
            v = argv[i + 1]
            langs = ['uk', 'ru', 'en'] if v == 'all' else v.split(',')
        elif a == '--force':
            force = True
        elif a == '--ids':
            ids = argv[i + 1].split(',')
    keys = all_keys()
    sel = ids or keys
    with ProcessPoolExecutor(6) as ex:
        for lang in langs:
            list(ex.map(one, [(k, lang, force) for k in sel]))
    if ids:      # арти для поля теж, інакше нові істоти на полі без картинки
        for k in ids:
            if os.path.exists(os.path.join(ROOT, 'art', k + '.png')):
                art(k + '.png')
    if 'uk' not in langs or ids:
        for lang in langs:
            print(lang, len([f for f in os.listdir(card_dir(lang)) if f.endswith('.webp')]))
        return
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


if __name__ == '__main__':
    main(sys.argv[1:])
