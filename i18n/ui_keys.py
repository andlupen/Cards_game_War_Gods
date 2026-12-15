"""Ключі інтерфейсу з online/static/index.html (+ i18n.js): українські фрази для t('…') / tn([...]) і динамічні списки.

Використовується збіркою словників (i18n/build_ui.py) і тестом tests/test_i18n.py: кожен ключ має бути у ui_ru.js та ui_en.js.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'online', 'static', 'index.html')
MARCH = os.path.join(ROOT, 'online', 'static', 'march', 'march.js')      # екран «Походу»

# динамічні ключі, що не стоять у літералі t('…'): вміння/стани й назви, які показуються через t(змінна) або kt()
EXTRA = [
    'Охоронець', 'Ривок', 'Наскок', 'Смертоносність', 'Вампіризм', 'Лють', 'Подвійний удар', 'Шипи', 'Регенерація', 'Відродження', 'Надмір',
    "Сум'яття", 'Наказ', 'Сусідство', 'Пара', 'Поглинання', 'Щит', 'Броня', 'Тінь', 'Оберіг', 'Сон', 'Прокляття', 'Опік', 'Гниль',
    'Кровотеча', 'Борг', 'Найм', 'Найнятий', 'Перекуплений', 'Відроджено', 'Реліквія', 'Склеп',
    'Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар', 'Нейтральні', 'Гравець', 'Знамена Богів',
]


def _unjs(s):
    q = s[0]
    body = s[1:-1]
    body = re.sub(r"\\(['\"\\])", r'\1', body)
    return body.replace('\\n', '\n')


STR = r"""('(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*")"""


def extract(html=None):
    """-> (simple: [ключ], plural: [[forms]]) у порядку появи, без дублікатів."""
    s = html if html is not None else open(HTML, encoding='utf-8').read() + '\n' + open(MARCH, encoding='utf-8').read()
    simple, plural = [], []
    seen = set()
    for m in re.finditer(r"(?<![\w$.])t\(\s*" + STR, s):
        k = _unjs(m.group(1))
        if k not in seen:
            seen.add(k)
            simple.append(k)
    for m in re.finditer(r"data-i18n(?:-title|-aria)?=\"([^\"]+)\"", s):
        k = m.group(1)
        if k not in seen:
            seen.add(k)
            simple.append(k)
    for m in re.finditer(r"(?<![\w$.])tn\(\s*\[\s*" + STR + r"\s*,\s*" + STR + r"\s*,\s*" + STR + r"\s*\]", s):
        f = [_unjs(m.group(i)) for i in (1, 2, 3)]
        if f[2] not in [p[2] for p in plural]:
            plural.append(f)
    # LEGS = [...] у guideHtml
    for m in re.finditer(r"\[\s*" + STR + r"\s*,\s*" + STR + r"\s*,\s*" + STR + r"\s*\]", s):
        f = [_unjs(m.group(i)) for i in (1, 2, 3)]
        if all('{n}' in x for x in f) and f[2] not in [p[2] for p in plural]:
            plural.append(f)
    # масиви: GUIDE_TABS, EMOTES
    for name in ('GUIDE_TABS', 'EMOTES'):
        m = re.search(r"const " + name + r" = \[(.*?)\];", s, re.S)
        for x in re.findall(STR, m.group(1)):
            k = _unjs(x)
            if k not in seen:
                seen.add(k)
                simple.append(k)
    # TERMS: перші елементи рядків
    m = re.search(r"const TERMS = \[(.*?)\n\];", s, re.S)
    for x in re.findall(r"^\s*\[(" + STR + ")", m.group(1), re.M):
        pass
    for line in m.group(1).split('\n'):
        mm = re.match(r"\s*\[" + STR, line)
        if mm:
            k = _unjs(mm.group(1))
            if k not in seen:
                seen.add(k)
                simple.append(k)
    # ключі HELP
    m = re.search(r"const HELP = \{(.*?)\n\};", s, re.S)
    for line in m.group(1).split('\n'):
        mm = re.match(r"\s*" + STR + ":", line)
        if mm:
            k = _unjs(mm.group(1))
            if k not in seen:
                seen.add(k)
                simple.append(k)
    for k in EXTRA:
        if k not in seen:
            seen.add(k)
            simple.append(k)
    plural_third = {p[2] for p in plural}
    simple = [k for k in simple if k not in plural_third]
    return simple, plural


if __name__ == '__main__':
    a, b = extract()
    print(len(a), 'simple,', len(b), 'plural')
