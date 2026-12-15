# -*- coding: utf-8 -*-
"""Запуск тестів із пам'яттю: пройдений тест не повторюється, доки не змінився жоден файл, який він читав.

  python tests/run.py            лише те, що зачепили зміни
  python tests/run.py --all      усе наново (перед деплоєм)
  python tests/run.py rooms i18n лише названі (теж із пам'яттю)

Залежності не пишемо руками: під час запуску записуються всі файли й папки проєкту, які тест відкрив або імпортував.
Пам'ять лежить у tests/.passed.json (не в git). Зберігаються тільки успішні запуски."""
import glob, hashlib, json, os, runpy, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEM = os.path.join(ROOT, 'tests', '.passed.json')
TESTS = {'mech': ('test_mech.py', '.'), 'guest': ('test_guest.py', '.'), 'i18n': ('test_i18n.py', '.'), 'review': ('test_review_fixes.py', '.'),
         'rooms': ('test_rooms.py', '.'), 'march': ('test_march.py', '.'), 'march_server': ('test_march_server.py', '.'), 'realm': ('test_realm.py', '.'), 'realm_server': ('test_realm_server.py', '.'), 'metrics': ('test_metrics.py', '.'), 'admin_page': ('test_admin_page.py', '.'), 'card_text': ('test_card_text.py', '.'), 'smart': ('test_bot_smart.py',),
         'fuzz': ('fuzz_match.py', '.', '500'), 'fuzz_rew': ('fuzz_match.py', '.', '300', 'rew')}

# файли, які тест читає в дочірніх процесах: звідси їх не видно, тому перелічено явно
EXTRA = {'card_text': ('*.py', 'i18n/**/*.*', 'fonts/*.*')}


def rel(p):
    """Шлях усередині проєкту (через /) або None: чужі файли, кеш Python і git не рахуємо."""
    try:
        p = os.path.relpath(os.path.abspath(os.fsdecode(p)), ROOT)
    except (TypeError, ValueError):
        return None
    parts = p.split(os.sep)
    return None if parts[0] in ('..', '.git') or '__pycache__' in parts or p.endswith('.passed.json') else '/'.join(parts)


def child(out, script, *args):
    """Виконати тест у цьому процесі й записати, що він читав."""
    reads, writes, busy = set(), set(), [False]

    def hook(event, a):
        if busy[0] or event not in ('open', 'os.listdir', 'os.scandir'):
            return
        busy[0] = True
        try:
            if event != 'open':
                p = rel(a[0] if a[0] is not None else '.')
                p and reads.add(p + '/')
            elif not isinstance(a[0], int):
                p = rel(a[0])
                mode, flags = a[1], a[2] or 0
                wr = any(c in mode for c in 'wax+') if isinstance(mode, str) else flags & (os.O_WRONLY | os.O_RDWR)
                p and (writes if wr else reads).add(p)
        finally:
            busy[0] = False
    sys.addaudithook(hook)
    path = os.path.join(ROOT, 'tests', script)
    sys.argv = [path, *args]
    sys.path[0] = os.path.dirname(path)
    code = 1
    try:
        runpy.run_path(path, run_name='__main__')
        code = 0
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else int(e.code is not None)
    finally:
        mods = {rel(m.__file__) for m in list(sys.modules.values()) if getattr(m, '__file__', None)}    # з кешу .pyc файл не відкривається
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(sorted((reads | mods | {'tests/' + script}) - writes - {None, 'tests/run.py'}), f)
    sys.exit(code)


def mark(p):
    """Відбиток файла або списку файлів папки; None — немає."""
    full = os.path.join(ROOT, p)
    try:
        if p.endswith('/'):
            data = '\n'.join(sorted(x for x in os.listdir(full) if x not in ('__pycache__', '.passed.json'))).encode()
        else:
            with open(full, 'rb') as f:
                data = f.read()
    except OSError:
        return None
    return hashlib.sha1(data).hexdigest()


def main(argv):
    force, names = '--all' in argv, [a for a in argv if a != '--all'] or list(TESTS)
    if set(names) - set(TESTS):
        sys.exit('Є такі тести: ' + ', '.join(TESTS))
    try:
        with open(MEM, encoding='utf-8') as f:
            mem = json.load(f)
    except (OSError, ValueError):
        mem = {}
    bad, memo = [], {}
    now = lambda p: memo[p] if p in memo else memo.setdefault(p, mark(p))
    for n in names:
        if not os.path.exists(os.path.join(ROOT, 'tests', TESTS[n][0])):
            print(f'?  {n}: файлу тесту немає, пропущено')
            continue
        old, cmd = mem.get(n), list(TESTS[n])
        diff = [p for p, h in old['files'].items() if now(p) != h] if old else []
        if old and not force and not diff and old['cmd'] == cmd and old['py'] == sys.version:
            print(f'=  {n}: без змін, пройдено {old["when"]}')
            continue
        fd, out = tempfile.mkstemp('.json')
        os.close(fd)
        t = time.time()
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--child', out, *cmd], cwd=ROOT, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1'})
        lines = [x for x in (r.stdout or '').strip().split('\n') if x]
        why = f' (змінилось: {", ".join(diff[:3])}{"…" if len(diff) > 3 else ""})' if diff else ''
        print(f'{"OK" if not r.returncode else "!!"} {n}: {lines[-1] if lines else ""} · {time.time() - t:.0f} с{why}', flush=True)
        mem.pop(n, None)
        if r.returncode:
            bad.append(n)
            print('\n'.join(x for x in lines if 'FAIL' in x or 'ПОМИЛ' in x) or (r.stdout or '')[-1500:], (r.stderr or '')[-1500:], sep='\n')
        else:
            with open(out, encoding='utf-8') as f:
                files = {p: mark(p) for p in json.load(f)}
            for g in EXTRA.get(n, ()):
                files.update((p, mark(p)) for p in map(rel, glob.glob(os.path.join(ROOT, g), recursive=True)) if p)
            if any(v is None and not p.endswith('/') for p, v in files.items()):
                files = {p: v for p, v in files.items() if v is not None}        # тимчасові файли, які тест сам прибрав
            mem[n] = {'cmd': cmd, 'py': sys.version, 'when': time.strftime('%d.%m %H:%M'), 'files': files}
        os.unlink(out)
        with open(MEM, 'w', encoding='utf-8') as f:
            json.dump(mem, f, ensure_ascii=False, indent=0)
    print('Усе пройдено' if not bad else 'НЕ ПРОЙДЕНО: ' + ', '.join(bad))
    return bool(bad)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        child(*sys.argv[2:])
    sys.exit(main(sys.argv[1:]))
