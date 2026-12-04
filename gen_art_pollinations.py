# -*- coding: utf-8 -*-
"""Генерація артів для нових нагород через Pollinations.ai (модель Flux), за готовими промтами.

Читає deliver/prompts_nahorody_2_*.txt і prompts_nahorody_3_*.txt (блоки «=== ID · Назва — текст ===» + рядок промту),
зберігає картинки в art_gen/<ID>.png. Уже готові файли пропускає, тож скрипт можна перезапускати.
У art/ нічого не пише — спершу переглядаємо, потім переносимо.

Запуск: python gen_art_pollinations.py [скільки_максимум] [фільтр_ID]
"""
import os
import re
import sys
import time
import glob
import hashlib
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'art_gen')
W, H = 1248, 832          # 3:2, як решта артів
API = 'https://image.pollinations.ai/prompt/'


def prompts():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'deliver', 'prompts_nahorody_[23]_*.txt'))):
        lines = open(f, encoding='utf-8').read().split('\n')
        for i, l in enumerate(lines):
            m = re.match(r'=== (\S+) · ', l)
            if m and i + 1 < len(lines):
                out.append((m.group(1), lines[i + 1].strip()))
    return out


def fetch(cid, prompt):
    seed = int(hashlib.md5(cid.encode()).hexdigest()[:6], 16)      # той самий ID → та сама картинка
    url = API + urllib.parse.quote(prompt) + f'?width={W}&height={H}&model=flux&nologo=true&seed={seed}'
    req = urllib.request.Request(url, headers={'User-Agent': 'card-art-script/1.0'})
    with urllib.request.urlopen(req, timeout=240) as r:
        ct = r.headers.get('Content-Type', '')
        data = r.read()
    if not ct.startswith('image/') or len(data) < 20000:
        raise RuntimeError(f'не картинка: {ct} {len(data)} байт')
    return data


def main():
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 6
    flt = sys.argv[2] if len(sys.argv) > 2 else ''
    os.makedirs(OUT, exist_ok=True)
    todo = [(c, p) for c, p in prompts() if flt in c and not os.path.exists(os.path.join(OUT, c + '.png'))]
    print('до генерації:', len(todo), flush=True)
    done = 0
    for cid, p in todo[:lim]:
        for attempt in range(4):
            try:
                data = fetch(cid, p)
                from PIL import Image
                import io
                Image.open(io.BytesIO(data)).convert('RGB').save(os.path.join(OUT, cid + '.png'))
                done += 1
                print('ok', cid, flush=True)
                break
            except Exception as e:
                print('  повтор', cid, type(e).__name__, str(e)[:80], flush=True)
                time.sleep(15 * (attempt + 1))
        time.sleep(3)       # не перевантажуємо безкоштовний сервіс
    print('готово:', done, flush=True)


if __name__ == '__main__':
    main()
