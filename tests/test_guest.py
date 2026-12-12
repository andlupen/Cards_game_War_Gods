# -*- coding: utf-8 -*-
"""Тести гостьового входу (браузер без Telegram): токен, uid, ім'я, вимикач, ліміт на IP, нагороди гість-гість.
Запуск: PYTHONUTF8=1 python tests/test_guest.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, importlib
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


def load(guests, key='k1'):
    os.environ['VB_GUESTS'] = '1' if guests else ''
    os.environ['VB_GUEST_KEY'] = key
    os.environ['VB_DB'] = os.path.join(tempfile.mkdtemp(), 't.sqlite')
    import server
    return importlib.reload(server)


S = load(True)
tok = S.guest_token()
a = S.verify_guest(tok, 'Alex')
b = S.verify_guest(tok, 'Alex2')
check('токен дає uid gw…', a and a[0].startswith('gw') and len(a[0]) == 26, a)
check('той самий токен → той самий uid', a and b and a[0] == b[0])
check('інший токен → інший uid', S.verify_guest(S.guest_token(), 'x')[0] != a[0])
check('підроблений підпис відхиляється', S.verify_guest(tok[:-1] + ('0' if tok[-1] != '0' else '1'), 'x') is None)
check('сміття відхиляється', S.verify_guest('abc', 'x') is None and S.verify_guest(None, 'x') is None)
check('ім\'я обрізане до 20', len(S.verify_guest(tok, 'А' * 50)[1]) == 20)
check('керівні символи прибрано', S.verify_guest(tok, 'Al\x00‮ex')[1] == 'Alex')
check('порожнє ім\'я → Guest-XXXX', S.verify_guest(tok, '   ')[1].startswith('Guest-'))
check('гість не адмін', not S.is_admin(a[0]))
check('гість без коду запрошення', S.ref_token(a[0]) == '')

# ліміт на IP
from fastapi.testclient import TestClient
c = TestClient(S.app)
codes = [c.post('/guest', headers={'cf-connecting-ip': '1.2.3.4'}).status_code for _ in range(S.GUEST_PER_HOUR + 1)]
check('ліміт нових гостей на IP', codes[:-1] == [200] * S.GUEST_PER_HOUR and codes[-1] == 429, codes)
check('інший IP не обмежений', c.post('/guest', headers={'cf-connecting-ip': '5.6.7.8'}).status_code == 200)
check('config.json каже guests', c.get('/config.json').json().get('guests') is True)

# вхід через WebSocket
with c.websocket_connect('/ws?guest=' + tok + '&name=Alex&lang=en') as w:
    m = w.receive_json()
    check('WS: гість входить', m.get('t') == 'hello' and m.get('admin') is False, m)
with c.websocket_connect('/ws?guest=bad&name=Alex&lang=en') as w:
    m = w.receive_json()
    check('WS: поганий токен → fatal auth', m.get('t') == 'fatal' and m.get('auth') == 1, m)

# гість запрошує гостя за кодом кімнати
t1, t2 = S.guest_token(), S.guest_token()
with c.websocket_connect('/ws?guest=' + t1 + '&name=Host&lang=en') as w1:
    code = w1.receive_json()['code']
    with c.websocket_connect('/ws?guest=' + t2 + '&name=Friend&lang=en&room=' + code) as w2:
        h2 = w2.receive_json()
        lob = None
        for _ in range(6):
            m = w2.receive_json()
            if m.get('t') == 'lobby':
                lob = m
                if len(m.get('seats', [])) == 2:
                    break
        names = [x.get('name') for x in (lob or {}).get('seats', [])]
        check('другий гість заходить у кімнату за кодом', h2.get('code') == code and names == ['Host', 'Friend'], (h2, names))

# гість проти гостя: без нагород
class _M:
    winner = 0
    conceded = None
    class _P:
        god = 'Аурелія'
    players = [_P(), _P()]
room = S.Room('TEST1')
g1, g2 = S.verify_guest(S.guest_token(), 'A')[0], S.verify_guest(S.guest_token(), 'B')[0]
room.seats = [{'uid': g1, 'name': 'A', 'deck': None}, {'uid': g2, 'name': 'B', 'deck': None}]
S.award(room, _M())
with S.db() as con:
    rows = con.execute('SELECT COUNT(*) FROM profile WHERE uid IN (?,?)', (g1, g2)).fetchone()[0]
check('гість проти гостя: перемоги не рахуються', rows == 0, rows)

# вимикач
S = load(False)
check('VB_GUESTS вимкнено → гість не входить', S.verify_guest(tok, 'Alex') is None)
c = TestClient(S.app)
check('VB_GUESTS вимкнено → /guest 403', c.post('/guest').status_code == 403)
S = load(True, key='other')
check('інший ключ → старий токен недійсний', S.verify_guest(tok, 'Alex') is None)

bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL'), n, '' if ok else d)
print(f'\nПройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
