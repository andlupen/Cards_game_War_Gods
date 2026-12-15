# -*- coding: utf-8 -*-
"""Незалежні кімнати: гравець із повільним зв'язком не затримує ні сусідні кімнати, ні суперника, а порядок станів зберігається.
Запуск: PYTHONUTF8=1 python tests/test_rooms.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, asyncio, json, time
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))
os.environ.update(VB_DB=os.path.join(tempfile.mkdtemp(), 't.sqlite'), ALLOW_DEV='1')
import server as S
from fastapi.testclient import TestClient

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


class WS:
    """Сокет, що приймає кожне повідомлення delay секунд; пам'ятає, коли воно дійшло."""
    def __init__(self, delay=0):
        self.delay, self.out, self.closed = delay, [], False
        self.state = type('st', (), {'lang': 'uk'})()

    async def send_text(self, s):
        await asyncio.sleep(self.delay)
        self.out.append((time.perf_counter(), json.loads(s)))

    async def close(self, code=1000):
        self.closed = True


async def room2(a, b, wa, wb):
    r = S.Room(S.new_code()); S.ROOMS[r.code] = r
    for u in (a, b):
        r.seats.append({'uid': u, 'name': u, 'deck': None})
    for u, god, p in ((a, 'Аурелія', 'А'), (b, 'Ферон', 'Ф')):
        await S.dispatch(r, u, json.dumps({'t': 'deck', 'god': god, 'packs': [p + '1', p + '2', p + '3']}), WS())
    r.socks = {a: {wa}, b: {wb}}
    return r


async def first(ws, t0, limit=5):
    """Через скільки секунд після t0 дійшло перше повідомлення."""
    while time.perf_counter() - t0 < limit:
        if ws.out:
            return ws.out[0][0] - t0
        await asyncio.sleep(0.005)
    return limit


async def t_neighbour():
    slow, fast, f2, f3 = WS(1), WS(), WS(), WS()
    r1, r2 = await room2('tgA', 'tgB', slow, fast), await room2('tgC', 'tgD', f2, f3)
    act = lambda: json.dumps({'t': 'act', 'a': 'mulligan', 'idx': []})
    t0 = time.perf_counter()
    t1 = asyncio.create_task(S.dispatch(r1, 'tgA', act(), slow))
    await asyncio.sleep(0)
    t2 = asyncio.create_task(S.dispatch(r2, 'tgC', act(), f2))
    opp, near = await asyncio.gather(first(fast, t0), first(f2, t0))
    check('повільний гравець не затримує сусідню кімнату', near < 0.3, f'{near:.2f} с')
    check('повільний гравець не затримує суперника', opp < 0.3, f'{opp:.2f} с')
    await asyncio.gather(t1, t2)


async def t_order():
    slow = WS(0.03)
    r = await room2('tgE', 'tgF', slow, WS())
    for i in range(8):
        r.ver += 1
        await S.push(r)
    end = time.perf_counter() + 5
    while len(slow.out) < 8 and time.perf_counter() < end:
        await asyncio.sleep(0.01)
    v = [m['ver'] for _, m in slow.out]
    check('повільний гравець отримує всі стани в правильному порядку', len(v) == 8 and v == sorted(set(v)), v)


async def t_overflow():
    dead = WS(3600)
    r = await room2('tgG', 'tgH', dead, WS())

    async def flood():
        for _ in range(400):
            await S.push(r)
            await asyncio.sleep(0)
    try:
        await asyncio.wait_for(flood(), 60)
    except asyncio.TimeoutError:
        pass
    await asyncio.sleep(0.05)
    check("завислий зв'язок закривається, а не накопичує повідомлення", dead.closed)


def t_socket():
    """Справжній /ws: привітання, лобі, партія з ботом, помилка, відмова."""
    c = TestClient(S.app)
    with c.websocket_connect('/ws?dev=Тест') as w:
        got = [w.receive_json() for _ in range(2)]
        check('сокет: привітання, потім лобі', [m['t'] for m in got] == ['hello', 'lobby'], [m['t'] for m in got])
        w.send_json({'t': 'bot'}); w.receive_json()
        w.send_json({'t': 'deck', 'god': 'Аурелія', 'packs': ['А1', 'А2', 'А3']})
        m = w.receive_json()
        check('сокет: партія з ботом починається', m['t'] == 'state', m['t'])
        w.send_json({'t': 'act', 'a': 'хтозна', 'v': m['ver']})
        seen = [w.receive_json()['t'] for _ in range(1)]
        while 'error' not in seen and len(seen) < 5:
            seen.append(w.receive_json()['t'])
        check('сокет: помилка правил доходить', 'error' in seen, seen)
        check('сокет: живий у кімнаті', any(r.socks.get('dev_Тест') for r in S.ROOMS.values()))
    end = time.time() + 2
    while time.time() < end and any(r.socks.get('dev_Тест') for r in S.ROOMS.values()):
        time.sleep(0.02)
    check('сокет: після виходу прибрано', not any(r.socks.get('dev_Тест') for r in S.ROOMS.values()))
    with c.websocket_connect('/ws?dev=Тест&room=ZZZZZ') as w:
        m = w.receive_json()
        check('сокет: відмова встигає дійти до закриття', m['t'] == 'fatal' and m.get('noroom') == 1, m)


async def main():
    await t_neighbour()
    await t_order()
    await t_overflow()


asyncio.run(main())
t_socket()
bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{d}]'))
print(f'Пройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
