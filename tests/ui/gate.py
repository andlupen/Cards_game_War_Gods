"""Запобіжник перед комітом: зміни вигляду не проходять без свіжої перевірки.
    python tests/ui/gate.py            перевірити (так кличе git pre-commit)
    python tests/ui/gate.py --install  поставити хук у .git/hooks/pre-commit
    python tests/ui/gate.py --ok "що переглянуто"   вердикт помічника ui-tester після перегляду знімків
Потрібні обидва: звіт ui_check.py (повний, 0 помилок) і вердикт — для тієї самої версії файлів."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'ui_reports', 'latest'))
PATHS = ('online/static/index.html', 'online/static/i18n', 'online/static/ui/', 'online/static/march/', 'online/static/fonts/', 'online/static/cards/')
def load(n):
    try: return json.load(open(os.path.join(OUT, n), encoding='utf-8'))
    except Exception: return {}
def state():
    from ui_check import ui_hash
    h, r, v = ui_hash(), load('report.json'), load('verdict.json')
    if r.get('hash') != h: return h, 'немає звіту для цієї версії файлів. Запусти: python tests/ui/ui_check.py'
    if not r.get('full'): return h, 'звіт частковий. Потрібен повний: python tests/ui/ui_check.py'
    if r['counts']['error']: return h, f"у звіті {r['counts']['error']} помилок: ui_reports/latest/report.md"
    return h, '' if v.get('hash') == h else 'помічник ui-tester ще не переглянув знімки цієї версії'
def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if '--install' in sys.argv:
        p = os.path.join(ROOT, '.git', 'hooks', 'pre-commit')
        if os.path.exists(p) and 'tests/ui/gate.py' not in open(p, encoding='utf-8').read(): print('є інший pre-commit, не чіпаю:', p); return 1
        open(p, 'w', encoding='utf-8', newline='\n').write('#!/bin/sh\nPYTHONUTF8=1 python tests/ui/gate.py\n'); print('встановлено', p); return 0
    if '--ok' in sys.argv:
        h, why = state()
        if why and 'ui-tester' not in why: print('вердикт не прийнято:', why); return 1
        json.dump(dict(hash=h, time=time.strftime('%Y-%m-%d %H:%M'), note=' '.join(sys.argv[sys.argv.index('--ok') + 1:])), open(os.path.join(OUT, 'verdict.json'), 'w', encoding='utf-8'), ensure_ascii=False); print('вердикт записано'); return 0
    ch = subprocess.run(['git', 'diff', '--cached', '--name-only'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout.split('\n')
    if not any(c.startswith(PATHS) for c in ch): return 0
    _, why = state()
    if why: print('\nКОМІТ ЗУПИНЕНО (перевірка інтерфейсу):', why, '\nПорядок — скіл vb-ui-check.\n'); return 1
    print('перевірка інтерфейсу: свіжа, без помилок'); return 0
if __name__ == '__main__': sys.exit(main())
