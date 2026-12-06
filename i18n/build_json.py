# -*- coding: utf-8 -*-
"""Збирає i18n/cards_en.json і cards_ru.json з i18n/src/cards_<lang>*.txt (рядки «id || назва || текст») і src/meta.py.
Запуск:  python i18n/build_json.py"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'src'))
from meta import META  # noqa: E402


def read_txt(lang):
    out = {}
    for fn in sorted(glob.glob(os.path.join(HERE, 'src', f'cards_{lang}*.txt'))):
        for ln, line in enumerate(open(fn, encoding='utf-8'), 1):
            line = line.rstrip('\n')
            if not line.strip():
                continue
            parts = [p.strip() for p in re.split(r'\s*\|\|\s*', line.rstrip(), maxsplit=2)]
            if len(parts) != 3:
                raise SystemExit(f'{fn}:{ln}: очікувалось «id || назва || текст»: {line!r}')
            cid, name, text = parts
            if cid in out:
                raise SystemExit(f'{fn}:{ln}: дубль {cid}')
            out[cid] = {'name': name, 'text': text}
    return out


def build():
    for lang in ('en', 'ru'):
        m = META[lang]
        data = {'lang': lang, 'cards': read_txt(lang), 'gods': m['gods'],
                'packs': {k: {'name': v[0], 'theme': v[1]} for k, v in m['packs'].items()},
                'sub': m['sub'], 'type': m['type'], 'flavor': m['flavor'], 'ui': m['ui'], 'remind': m['remind'],
                'remind_long': m['remind_long'], 'bold': m['bold'], 'growth': m['growth'], 'die': m['die'],
                'neutral': m['neutral']}
        fn = os.path.join(HERE, f'cards_{lang}.json')
        with open(fn, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print(fn, len(data['cards']), 'карт')


if __name__ == '__main__':
    build()
