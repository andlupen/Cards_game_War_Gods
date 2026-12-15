"""Текст на картах не заходить на монету атаки, камінь здоров'я й вирізані кути рамки. Усі карти × uk/ru/en, ~20 с.
    PYTHONUTF8=1 python tests/test_card_text.py . [список.json]   — другим аргументом зберегти ID карт, де текст довелося посунути"""
import io, json, os, sys
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.'); sys.path[:0] = [R, os.path.join(R, 'online')]
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
os.chdir(R)
from concurrent.futures import ProcessPoolExecutor


def go(lang):
    import cards, rares, design2, i18n
    from reportlab.pdfgen import canvas
    design2.ONLINE = True; design2.put_art = design2.base = lambda *a, **k: None      # арти не потрібні, міряємо лише текст
    i18n.set_lang(lang); moved, bad = [], []
    cs = [(x, False) for x in cards.CARDS + rares.RARES] + [(x, True) for x in cards.TOKENS.values()]
    for c, tok in cs:
        design2.MOVED.clear(); design2.draw_card(canvas.Canvas(io.BytesIO()), 0, 0, c, token=tok)
        if design2.MOVED: moved.append(c['id'])
        if 2 in design2.MOVED: bad.append(c['id'])
    return lang, len(cs), moved, bad


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as ex: res = list(ex.map(go, ('uk', 'ru', 'en')))
    for l, n, m, b in res: print(f'{l}: карт {n}, посунуто {len(m)}, не вміщується {len(b)} {b}')
    if OUT: json.dump({l: m for l, n, m, b in res}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    sys.exit(any(b for *_, b in res))
