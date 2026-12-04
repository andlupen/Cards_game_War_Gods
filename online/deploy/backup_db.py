# -*- coding: utf-8 -*-
"""Щоденна копія бази гри (перемоги, скрині, колекції, історія партій).

Копіює через SQLite backup API — безпечно, поки сервер працює.
Кладе в /root/viyna_bohiv_backups/viyna_YYYYmmdd_HHMM.sqlite, зберігає останні KEEP_DAYS днів.
Запуск: systemd-таймер viyna-bohiv-backup.timer (раз на добу).
"""
import os
import sqlite3
import sys
import time

SRC = os.environ.get('VB_DB', '/root/viyna_bohiv/online/viyna.sqlite')
DST = os.environ.get('VB_BACKUP_DIR', '/root/viyna_bohiv_backups')
KEEP_DAYS = int(os.environ.get('VB_BACKUP_KEEP_DAYS', '14'))


def main():
    if not os.path.exists(SRC):
        print('немає бази:', SRC)
        return 1
    os.makedirs(DST, mode=0o700, exist_ok=True)
    out = os.path.join(DST, time.strftime('viyna_%Y%m%d_%H%M.sqlite'))
    src = sqlite3.connect(f'file:{SRC}?mode=ro', uri=True)
    dst = sqlite3.connect(out)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    os.chmod(out, 0o600)
    ok = sqlite3.connect(out).execute('PRAGMA integrity_check').fetchone()[0]
    print('копія:', out, os.path.getsize(out), 'байт, перевірка:', ok)
    cutoff = time.time() - KEEP_DAYS * 86400
    for f in sorted(os.listdir(DST)):
        p = os.path.join(DST, f)
        if f.startswith('viyna_') and f.endswith('.sqlite') and os.path.getmtime(p) < cutoff:
            os.remove(p)
            print('видалено стару копію:', f)
    return 0 if ok == 'ok' else 2


if __name__ == '__main__':
    sys.exit(main())
