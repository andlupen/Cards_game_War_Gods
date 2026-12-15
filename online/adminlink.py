# -*- coding: utf-8 -*-
"""Вхід на сторінку /admin без пароля. Бот (знає, хто пише) дає підписане посилання на 10 хвилин,
сервер міняє його на сесію в cookie. Ключ підпису виводиться з BOT_TOKEN: зміна токена закриває всі сесії."""
import hashlib
import hmac
import os
import re
import secrets
import time

KEY = hashlib.sha256(b'vb-admin:' + (os.environ.get('BOT_TOKEN') or secrets.token_hex(32)).encode()).digest()
TTL = {'link': 600, 'session': 30 * 86400}
TOK = re.compile(r'(link|session)\.(tg\d{1,18})\.(\d{10})\.([0-9a-f]{12})\.([0-9a-f]{64})')


def admins():
    """Адміни з VB_ADMINS=123,456 → {'tg123', 'tg456'}."""
    return {'tg' + x.strip().removeprefix('tg') for x in os.environ.get('VB_ADMINS', '').split(',') if x.strip()}


def _sig(s):
    return hmac.new(KEY, s.encode(), hashlib.sha256).hexdigest()


def make(uid, kind, now=None):
    s = f'{kind}.{uid}.{int((now or time.time()) + TTL[kind])}.{secrets.token_hex(6)}'
    return s + '.' + _sig(s)


def check(tok, kind):
    """uid, якщо підпис справжній, вид той самий і строк не минув; інакше None."""
    m = TOK.fullmatch(tok) if isinstance(tok, str) else None
    if not m or m[1] != kind or int(m[3]) < time.time() or not hmac.compare_digest(_sig(tok.rsplit('.', 1)[0]), m[5]):
        return None
    return m[2]
