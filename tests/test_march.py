# -*- coding: utf-8 -*-
"""Правила «Походу» (online/march.py): карта, накази, облоги, данина. Запуск: python tests/test_march.py ."""
import os, sqlite3, sys
from collections import Counter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'online'))
import march as M  # noqa: E402

GODS = ['Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар']
D1, D2, D9 = '2026-12-30', '2026-12-31', '2027-01-08'
ok = bad = 0


def check(name, cond):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    if not cond:
        print('ПОМИЛКА:', name)


def refuses(name, fn, *a):
    try:
        fn(*a)
    except ValueError:
        return check(name, True)
    check(name, False)


def fresh(uid='u'):
    con = sqlite3.connect(':memory:')
    M.init_db(con)
    M.init_db(con)                       # повторний запуск безпечний
    M.begin(con, uid, 'Ферон', GODS, D1, 0)
    return con


st = lambda con, day=D1, now=0: M.state(con, 'u', GODS, day, now)
cell = lambda s, h: next(x for x in s['hexes'] if (x['q'], x['r']) == h)
gid = iter(range(10 ** 6))


def fight(con, won, day=D1, now=0):
    g = f'g{next(gid)}'
    M.battle(con, 'u', g, GODS, day, now)
    return g, M.result(con, g, won, GODS, now)


# карта
shape = True
for k in range(300):
    c = M.build(f's{k}', GODS)
    n = Counter(x['kind'] for x in c.values())
    own = {h for h in c if c[h]['kind'] in ('capital', 'home')}
    start = [h for h in c if h not in own and any(x in own for x in M.around(h))]
    shape &= (len(c) == 91 and n['capital'] == 1 and n['home'] == 6 and n['crater'] == 1 and n['shrine'] == 5 and n['treasury'] == 7
              and len({c[h]['god'] for h in c if c[h]['kind'] == 'shrine'}) == 5 and any(c[h]['level'] == 0 for h in start))
check('склад карти на 300 зернах: 91 ділянка, рідні 7, святилища всіх богів, поруч є легка ділянка', shape)
check('те саме зерно — та сама карта', M.build('x', GODS) == M.build('x', GODS))

# початок
con = fresh()
s = st(con)
check('на старті 7 земель і 2 накази', s['lands'] == 7 and s['orders'] == 2 and s['siege'] is None and not s['won'])
check('без походу стану немає', M.state(con, 'інший', GODS, D1) is None)
refuses('другий похід поверх першого', M.begin, con, 'u', 'Ферон', GODS, D1)
refuses('невідомий бог', M.begin, con, 'v', 'Хтось', GODS, D1)
can = [(x['q'], x['r']) for x in s['hexes'] if x['can']]
own = [(x['q'], x['r']) for x in s['hexes'] if x['own']]
check('доступні лише сусідні чужі ділянки', can and all(h not in own and any(n in own for n in M.around(h)) for h in can))
refuses('своя ділянка', M.besiege, con, 'u', *own[0], GODS, D1, 0)
refuses('далека ділянка', M.besiege, con, 'u', *next((x['q'], x['r']) for x in s['hexes'] if not x['can'] and not x['own']), GODS, D1, 0)
refuses('ділянка поза картою', M.besiege, con, 'u', 99, 0, GODS, D1, 0)
check('відмови не витрачають накази', st(con)['orders'] == 2)

# облога
a, b = can[0], can[1]
M.besiege(con, 'u', *a, GODS, D1, 0)
refuses('дві облоги разом', M.besiege, con, 'u', *b, GODS, D1, 0)
check('наказ витрачено', st(con)['orders'] == 1)
g, out = fight(con, None)
check('нічия не рахується', out['siege'] == 'on' and st(con)['siege']['losses'] == 0)
g, out = fight(con, False)
check('перша поразка не знімає облогу', out['siege'] == 'on' and st(con)['siege']['losses'] == 1)
check('повтор того самого бою нічого не змінює', M.result(con, g, True, GODS) is None and st(con)['siege']['losses'] == 1)
M.battle(con, 'u', 'кинутий', GODS, D1, 0)
refuses('розпочатий бій не можна кинути заради нового', M.battle, con, 'u', 'інший', GODS, D1, 0)
M.battle(con, 'u', 'після перезапуску', GODS, D1, 0, True)
out = M.result(con, 'після перезапуску', True, GODS)
check('бій, скасований перезапуском, не зараховано', M.result(con, 'кинутий', True, GODS) is None)
check('перемога захоплює дику ділянку', out['siege'] == 'won' and cell(st(con), a)['own'] and st(con)['lands'] == 8)
refuses('бій без облоги', M.battle, con, 'u', 'x', GODS, D1, 0)
M.besiege(con, 'u', *b, GODS, D1, 0)
fight(con, False); g, out = fight(con, False)
check('друга поразка знімає облогу', out['siege'] == 'lost' and st(con)['siege'] is None and st(con)['lands'] == 8)
refuses('накази скінчилися', M.besiege, con, 'u', *next((x['q'], x['r']) for x in st(con)['hexes'] if x['can']), GODS, D1, 0)
check('відбиту ділянку сьогодні не облягти, завтра можна', not cell(st(con), b)['can'] and cell(st(con, D2), b)['can'])
check('наступного дня +2 накази', st(con, D2)['orders'] == 2)
check('накази накопичуються до 4', st(con, D9)['orders'] == 4)
check('годинник назад накази не додає', st(con, D1)['orders'] == 4)
M.besiege(con, 'u', *b, GODS, D9, 0)
check('прострочена облога закривається', M.state(con, 'u', GODS, D9, M.SIEGE_TTL + 1)['siege'] is None)
refuses('зняти облогу, якої немає', M.leave, con, 'u')
M.besiege(con, 'u', *b, GODS, D9, 0); M.leave(con, 'u')
check('облогу можна зняти самому', st(con, D9)['siege'] is None)

# данина
refuses('данина до 12 ділянок', M.tribute, con, 'u', GODS, D9)
seed = con.execute('SELECT seed FROM march').fetchone()[0]
cells = M.build(seed, GODS)
give = lambda hs: con.executemany('INSERT OR IGNORE INTO march_own VALUES (?,1,?,?,0)', [('u', *h) for h in hs])
plain = [h for h in cells if cells[h]['kind'] == 'wild']
give(plain[:8])
check('данина +1 без скарбниці', M.tribute(con, 'u', GODS, D9) == {'got': 1, 'chests': 0})
refuses('данина двічі на день', M.tribute, con, 'u', GODS, D9)
give([h for h in cells if cells[h]['kind'] == 'treasury'])
check('зі скарбницею +2, три одиниці — скриня', M.tribute(con, 'u', GODS, '2027-01-09') == {'got': 2, 'chests': 1} and st(con, '2027-01-09')['tribute'] == 0)

# Кратер
sh = [h for h in cells if cells[h]['kind'] == 'shrine']
give(M.ring(1)); give(sh[:1]); con.execute('DELETE FROM march_own WHERE q=? AND r=?', sh[1]); con.execute('DELETE FROM march_own WHERE q=? AND r=?', sh[2])
refuses('Кратер закритий без трьох святилищ', M.besiege, con, 'u', 0, 0, GODS, '2027-01-12', 0)
give(sh[:3])
M.besiege(con, 'u', 0, 0, GODS, '2027-01-12', 0)
check('гарнізон Кратера — сильний бот', M.battle(con, 'u', 'k1', GODS, '2027-01-12', 0)['level'] == 2)
check('одна перемога не бере Кратер', M.result(con, 'k1', True, GODS)['siege'] == 'on')
g, out = fight(con, True, '2027-01-12')
check('друга перемога завершує похід', out['campaign'] and st(con, '2027-01-12')['won'])
refuses('після перемоги облоги закрито', M.besiege, con, 'u', *plain[-1], GODS, '2027-01-12', 0)
left = st(con, '2027-01-12')['orders']
M.begin(con, 'u', 'Каліксар', GODS, '2027-01-12', 0)
s = st(con, '2027-01-12')
check('новий похід: чиста карта, накази ті самі', s['n'] == 2 and s['lands'] == 7 and s['orders'] == left and s['patron'] == 'Каліксар')

# підмога друга
con = fresh()
M.begin(con, 'друг', 'Аурелія', GODS, D1, 0)
x = next((x['q'], x['r']) for x in st(con)['hexes'] if x['can'])
refuses('заклик без облоги', M.call, con, 'u', 0)
M.besiege(con, 'u', *x, GODS, D1, 0)
code = M.call(con, 'u', 0)
refuses('заклик після кінця облоги', M.aid_info, con, code, 'друг', GODS, D1, M.SIEGE_TTL + 1)
M.battle(con, 'u', 'свій', GODS, D1, 0)
M.aid_start(con, 'п1', code, 'друг', GODS, D1, 0)
check('бій друга й власний бій ідуть одночасно', M.open_battle(con, 'u') == 'свій' and M.aid_open(con, 'друг') == 'п1')
check('нічия підмоги не рахується, можна ще раз', M.aid_result(con, 'п1', None, GODS, 0)['siege'] == 'on' and M.aid_info(con, code, 'друг', GODS, D1, 0))
M.aid_start(con, 'п2', code, 'друг', GODS, D1, 0)
check('перемога друга захоплює ділянку', M.aid_result(con, 'п2', True, GODS, 0)['siege'] == 'won' and cell(st(con), x)['own'])
check('повтор підмоги нічого не змінює', M.aid_result(con, 'п2', True, GODS, 0) is None)
check('свій бій після захоплення другом не рахується', M.result(con, 'свій', False, GODS, 0) is None and st(con)['lands'] == 8)

# переклади відмов, які повертає _blocked (їх не бачить test_i18n)
sys.path.insert(0, ROOT)
import inspect, re  # noqa: E402
from i18n import runtime as R  # noqa: E402
texts = [re.sub(r'\{[^}]*\}', '3', x) for x in re.findall(r"return f?'([^']+)'", inspect.getsource(M._blocked))]
check('відмови облоги перекладено англійською й російською', len(texts) == 5 and not [x for x in texts
      if re.search('[а-яіїєґ]', R.tr_msg('en', x), re.I) or R.tr_msg('ru', x) == x or re.search('[іїєґ]', R.tr_msg('ru', x), re.I)])

print(f'Пройдено {ok} з {ok + bad}')
sys.exit(bool(bad))
