# -*- coding: utf-8 -*-
"""Сторінка адмінки /admin: вхід за одноразовим посиланням від бота, сесія в cookie, чужих не пускає.
Запуск: PYTHONUTF8=1 python tests/test_admin_page.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, time
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))
os.environ.update(VB_DB=os.path.join(tempfile.mkdtemp(), 't.sqlite'), ALLOW_DEV='', VB_ADMINS='111', BOT_TOKEN='1:test', VB_GUESTS='1', WEBAPP_URL='https://g.test')
import server as S
import adminlink as A
import bot as B
from fastapi.testclient import TestClient

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


def client():
    return TestClient(S.app, base_url='https://play.test')


def login(c, key):
    return c.post('/admin/login', json={'key': key})


c = client()
r = c.get('/admin')
check('сторінка відкривається, даних у ній немає', r.status_code == 200 and 'text/html' in r.headers['content-type'], r.status_code)
check('сторінку не індексують і не вбудовують', 'noindex' in r.headers.get('x-robots-tag', '') and r.headers.get('x-frame-options') == 'DENY' and r.headers.get('referrer-policy') == 'no-referrer', dict(r.headers))
check('без входу статистики немає', c.post('/admin/stats', json={}).status_code == 403)

link = A.make('tg111', 'link')
r = login(c, link)
ck = r.headers.get('set-cookie', '')
check('посилання адміна впускає', r.status_code == 200, r.text)
check('cookie захищена', all(x in ck.lower() for x in ('httponly', 'secure', 'samesite=strict', 'path=/admin')), ck)
d = c.post('/admin/stats', json={})
check('після входу є статистика з метриками', d.status_code == 200 and 'metrics' in d.json(), d.status_code)
check('посилання одноразове', login(client(), link).status_code == 403)
c.post('/admin/logout', json={})
check('вихід закриває доступ', c.post('/admin/stats', json={}).status_code == 403)

bad = {'не адмін': A.make('tg222', 'link'), 'прострочене': A.make('tg111', 'link', time.time() - A.TTL['link'] - 1),
       'сесія замість посилання': A.make('tg111', 'session'), 'порожнє': '', 'не рядок': 5, 'сміття': 'a.b.c.d', 'кирилиця': 'link.tg111.9999999999.ї'}
t = A.make('tg111', 'link')
bad['змінений підпис'] = t[:-1] + ('0' if t[-1] != '0' else '1')
bad['змінений гравець'] = A.make('tg222', 'link').replace('tg222', 'tg111')
for n, k in bad.items():
    check(f'не пускає: {n}', login(client(), k).status_code == 403, login(client(), k).status_code)


def with_cookie(v):
    return client().post('/admin/stats', json={}, headers={'cookie': f'{S.ADM_COOKIE}={v}'}).status_code


check('сесія діє', with_cookie(A.make('tg111', 'session')) == 200)
check('посилання як cookie не діє', with_cookie(A.make('tg111', 'link')) == 403)
check('прострочена сесія не діє', with_cookie(A.make('tg111', 'session', time.time() - A.TTL['session'] - 1)) == 403)
s = A.make('tg111', 'session')
S.ADMINS.discard('tg111')
check('забрали права — сесія більше не діє', with_cookie(s) == 403)
S.ADMINS.add('tg111')


def bot_run(uid, text='/admin', kind='private'):
    calls, ups = [], [{'result': [{'update_id': 1, 'message': {'text': text, 'chat': {'id': 5, 'type': kind}, 'from': {'id': uid, 'language_code': 'uk'}}}]}]

    def call(m, **k):
        calls.append((m, k))
        if m == 'getUpdates':
            if not ups:
                raise KeyboardInterrupt
            return ups.pop()
        return {}
    B.call = call
    try:
        B.main()
    except KeyboardInterrupt:
        pass
    return [k for m, k in calls if m == 'sendMessage']


m = bot_run(111)
url = m[0]['reply_markup']['inline_keyboard'][0][0]['url'] if m else ''
check('бот дає адміну посилання', url.startswith('https://g.test/admin#k=link.tg111.'), url)
check('посилання від бота справді впускає', login(client(), url.split('#k=')[-1]).status_code == 200)
check('чужому бот не відповідає', bot_run(222) == [])
check('у груповому чаті бот посилання не дає', bot_run(111, kind='group') == [])

bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{str(d)[:300]}]'))
print(f'Пройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
