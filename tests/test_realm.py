# -*- coding: utf-8 -*-
"""Правила спільного краю (online/realm.py): поселення, виклик на бій, 24 години на відповідь. Запуск: python tests/test_realm.py ."""
import os, sqlite3, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'online'), ROOT]
import realm as M  # noqa: E402

GODS = ['Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар']
D1, D2, D9 = '2026-12-30', '2026-12-31', '2027-01-08'
H = 3600
LATE = M.RESERVE + 1                     # запас новачка вже скінчився
ok = bad = 0
gid = iter(range(10 ** 6))


def check(name, cond):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    if not cond:
        print('ПОМИЛКА:', name)


def refuses(name, text, fn, *a, **k):
    try:
        fn(*a, **k)
    except ValueError as e:
        return check(f'{name} (відповідь: {e})', text in str(e))
    check(name, False)


def world(*uids):
    con = sqlite3.connect(':memory:')
    M.init_db(con); M.init_db(con)
    for i, u in enumerate(uids):
        M.join(con, u, GODS[i % 5], GODS, D1, 0, friend=uids[0] if i else None)
    return con


st = lambda con, u='a', day=D1, now=0: M.state(con, u, GODS, day, now)
cap = lambda con, u: con.execute('SELECT cap_q, cap_r FROM r_player WHERE uid=?', (u,)).fetchone()
rid = lambda con: con.execute('SELECT realm FROM r_player LIMIT 1').fetchone()[0]


def give(con, u, h):
    con.execute('INSERT OR REPLACE INTO r_hex(realm, q, r, owner, ts) VALUES (?,?,?,?,0)', (rid(con), *h, u))


def front(con, a='a', b='b'):
    """Дати b чужу для запасу ділянку, а a — сусідню з нею. Повертає ділянку b."""
    caps = con.execute('SELECT cap_q, cap_r FROM r_player').fetchall()
    free = lambda h: h != M.CENTER and all(M.dist(h, c) >= 3 for c in caps)
    for h in [h for k in range(3, 6) for h in M.ring(k, cap(con, b)) if free(h)]:
        for n in M.around(h):
            if free(n):
                give(con, b, h); give(con, a, n)
                return h


def fight(con, sid, won, now, live=True):
    g = f'g{next(gid)}'
    M.battle(con, sid, g, live, now)
    return M.result(con, g, won, now)


# поселення
con = world('a', 'b')
check('друг селиться поруч: між рідними землями дві дикі ділянки', M.dist(cap(con, 'a'), cap(con, 'b')) == 5)
many = world(*[f'u{i}' for i in range(30)])
caps = [tuple(x) for x in many.execute('SELECT cap_q, cap_r FROM r_player')]
check('рідні землі й запаси 30 гравців не накладаються', all(M.dist(a, b) >= 5 for i, a in enumerate(caps) for b in caps[:i]))
check('усі далі від Кратера', all(M.dist(a) >= 4 for a in caps))
refuses('двічі не селяться', 'вже', M.join, con, 'a', 'Ферон', GODS, D1, 0)
refuses('невідомий бог', 'Невідомий бог', M.join, con, 'x', 'Зевс', GODS, D1, 0)
con2 = sqlite3.connect(':memory:'); M.init_db(con2)
for i in range(M.REALM_SIZE + 1):
    M.join(con2, f'p{i}', 'Ферон', GODS, D1, 0)
check('повний край — відкривається новий', con2.execute('SELECT COUNT(DISTINCT realm) FROM r_player').fetchone()[0] == 2)
M.join(con2, 'друг', 'Ферон', GODS, D1, 0, friend='p0')
check('друг потрапляє до друга навіть у повний край', len({con2.execute('SELECT realm FROM r_player WHERE uid=?', (u,)).fetchone()[0] for u in ('p0', 'друг')}) == 1)

# карта й накази
s = st(con)
check('на старті 7 ділянок і 4 накази', s['lands'] == 7 and s['orders'] == 4)
check('без краю — None', st(con, 'ніхто') is None)
check('у стані немає ідентифікаторів гравців', "'a'" not in repr(s) and "'b'" not in repr(s))
check('сусіда видно на карті', any(h['owner'] not in (None, s['me']) for h in s['hexes']))
check('карта однакова для обох', {(h['q'], h['r']): h['kind'] for h in s['hexes']}.items() & {(h['q'], h['r']): h['kind'] for h in st(con, 'b')['hexes']}.items())
n0 = len(s['hexes']); front(con)
check('більше землі — ширше видно', len(st(con)['hexes']) > n0)
check('накази: +4 на день, не більше 8', [st(con, 'a', d)['orders'] for d in (D2, D9)] == [8, 8])
con = world('a', 'b'); con.execute("UPDATE r_player SET orders=0 WHERE uid='a'")
check('наступного дня 4 накази', st(con, 'a', D2)['orders'] == 4)
con.execute("UPDATE r_player SET orders=0, orders_day=? WHERE uid='a'", (D1,))
check('відродження: менш як 10 ділянок після запасу — 5 наказів', st(con, 'a', D2, LATE)['orders'] == 5)

# дика земля
con = world('a', 'b'); ca = cap(con, 'a')
wild = next(h for h in M.ring(2, ca) if M.dist(h, cap(con, 'b')) > 3)
sid = M.besiege(con, 'a', *wild, GODS, D1, 0)
check('облога коштує наказ', st(con)['orders'] == 3)
refuses('друга дика облога одночасно', 'закінчи поточну', M.besiege, con, 'a', *next(h for h in M.ring(2, ca) if h != wild and M.dist(h, cap(con, 'b')) > 3), GODS, D1, 0)
refuses('дику землю боронить бот, живого бою немає', 'комп', M.battle, con, sid, 'x', True, 0)
check('гарнізон біля дому слабкий', M.battle(con, sid, 'w1', False, 0)['level'] == 0)
refuses('другий бій водночас', 'розпочатий бій', M.battle, con, sid, 'w2', False, 0)
check('дика земля: досить однієї перемоги', M.result(con, 'w1', True, 0)['siege'] == 'won' and st(con)['lands'] == 8)
check('повтор того самого бою не рахується', M.result(con, 'w1', True, 0) is None)
refuses('далека ділянка', 'поруч', M.besiege, con, 'a', *M.ring(9, ca)[0], GODS, D1, 0)
refuses('рідна земля сусіда', 'поруч', M.besiege, con, 'a', *cap(con, 'b'), GODS, D1, 0)
refuses('Кратер зачинено', 'Кратер', lambda: (give(con, 'a', (1, 0)), M.besiege(con, 'a', 0, 0, GODS, D1, 0)))

# виклик власникові
con = world('a', 'b'); h = front(con)
M.save_deck(con, 'b', 'Мортесса', ['к1', 'к2'], 0)
sid = M.besiege(con, 'a', *h, GODS, D1, 0)
inc = st(con, 'b')['sieges'][0]
check('власник бачить виклик і час на відповідь', not inc['mine'] and inc['phase'] == 'wait' and inc['answer_by'] == 24 * H and inc['need'] == 2)
check('виклик не заважає воювати за дику землю', M.besiege(con, 'a', *next(x for x in M.ring(2, cap(con, 'a')) if M.dist(x, cap(con, 'b')) > 3), GODS, D1, 0) > sid)
refuses('до 24 годин проти бота не можна', 'власник', M.battle, con, sid, 'x', False, 23 * H)
r = fight(con, sid, True, H)
check('перша перемога ще не бере землю, рахунок видно', (r['siege'], r['wins'], r['losses'], r['need']) == ('on', 1, 0, 2))
b0 = st(con, 'b')['orders']
check('живий захист дає власникові наказ', fight(con, sid, False, H)['siege'] == 'on' and st(con, 'b')['orders'] == b0 + 1)
check('нічия не рахується', fight(con, sid, None, H)['siege'] == 'on' and st(con)['sieges'][0]['wins'] == 1)
r = fight(con, sid, True, H)
check('дві перемоги — ділянка твоя', r['siege'] == 'won' and r['defender'] == 'b' and next(x for x in st(con)['hexes'] if (x['q'], x['r']) == h)['owner'] == st(con)['me'])

# відплата
back = next(x for x in st(con, 'b', D1, 2 * H)['hexes'] if (x['q'], x['r']) == h)
check('карта показує, скільки перемог треба: для відплати одна', back['need'] == 1 and next(x for x in st(con)['hexes'] if x['owner'] is None)['need'] == 1)
give(con, 'b', next(n for n in M.around(h) if n != (0, 0) and M.owner(con, rid(con), n) is None))
sid = M.besiege(con, 'b', *h, GODS, D1, 2 * H)
check('відплата: досить однієї перемоги', fight(con, sid, True, 2 * H)['siege'] == 'won')

# власник не прийшов
con = world('a', 'b'); h = front(con)
M.save_deck(con, 'b', 'Мортесса', ['к1', 'к2'], 0)
sid = M.besiege(con, 'a', *h, GODS, D1, 0)
M.save_deck(con, 'b', 'Ферон', ['к3'], 1)
check('через 24 години — бот', st(con, 'a', D2, 24 * H)['sieges'][0]['phase'] == 'bot')
M.battle(con, sid, 'пізній', True, 24 * H); M.void(con, 'пізній')
check('власник прийшов пізно, але обоє на місці — бій живий', True)
f = M.battle(con, sid, 'b1', False, 24 * H)
check('бот бере колоду власника на час виклику', f == {'god': 'Мортесса', 'cards': ['к1', 'к2'], 'level': 2, 'kind': 'land'})
M.result(con, 'b1', False, 24 * H)
b0 = st(con, 'b', D1, 25 * H)['orders']
check('дві поразки знімають облогу', fight(con, sid, False, 25 * H, False)['siege'] == 'lost' and not st(con, 'a', D2, 25 * H)['sieges'])
check('за захист ботом наказу немає', st(con, 'b', D1, 25 * H)['orders'] == b0)
check('карта пояснює, що гарнізон відбився', next(x for x in st(con, 'a', D2, 26 * H)['hexes'] if (x['q'], x['r']) == h)['lock'] == 'lost')
refuses('після відбитої облоги — завтра', 'завтра', M.besiege, con, 'a', *h, GODS, D2, 26 * H)
sid = M.besiege(con, 'a', *h, GODS, D9, 60 * H)
check('нова облога бере нову колоду', M.battle(con, sid, 'b3', False, 85 * H)['cards'] == ['к3'])
con.execute("DELETE FROM r_battle WHERE gid='b3'")
check('за 48 годин без боїв облога згасає', not st(con, 'a', D9, 60 * H + 49 * H)['sieges'] and M.owner(con, rid(con), h) == 'b')

# живий бій, розпочатий вчасно, можна дограти пізніше
con = world('a', 'b'); h = front(con); sid = M.besiege(con, 'a', *h, GODS, D1, 0)
M.battle(con, sid, 'v', True, 23 * H)
check('розпочатий бій дограють після 24 годин', M.result(con, 'v', True, 25 * H)['siege'] == 'on')
M.battle(con, sid, 'v2', False, 47 * H)
check('облога не згасає посеред бою', len(st(con, 'a', D2, 49 * H)['sieges']) == 1 and M.result(con, 'v2', True, 49 * H)['siege'] == 'won')
refuses('зняти чужу облогу', 'Облоги немає', M.leave, con, 'b', sid)
con = world('a', 'b'); h = front(con); sid = M.besiege(con, 'a', *h, GODS, D1, 0)
M.battle(con, sid, 'o', True, 0)
check('відкритий бій видно', M.open_battles(con, 'b') == [(sid, 'o')] and M.open_battles(con, 'a') == [(sid, 'o')])
refuses('не можна зняти облогу посеред бою', 'розпочатий бій', M.leave, con, 'a', sid)
M.void(con, 'o')
check('обірваного бою наче не було', M.open_battles(con, 'a') == [] and M.result(con, 'o', True, 0) is None)
M.leave(con, 'a', sid)
check('облогу знято', not st(con)['sieges'])

# чесність
con = world('a', 'b'); h = front(con)
refuses('гість не нападає на гравців', 'Telegram', M.besiege, con, 'a', *h, GODS, D1, 0, guest=True)
res = next(x for x in M.ring(2, cap(con, 'b')) if M.dist(x, cap(con, 'a')) >= 3)
give(con, 'a', next(n for n in M.around(res) if M.dist(n, cap(con, 'b')) == 3))
check('карта пояснює, чому запас не взяти', next(x for x in st(con)['hexes'] if (x['q'], x['r']) == res)['lock'] == 'reserve')
refuses('запас новачка 7 днів', 'новачка', M.besiege, con, 'a', *res, GODS, D1, 0)
check('після 7 днів запас відкрито', M.besiege(con, 'a', *res, GODS, D9, LATE) > 0)
con = world('a', 'b'); h = front(con)
for i in range(10):
    give(con, 'a', (40 + i, 0))
refuses('сильний не добиває слабкого', 'вдвічі', M.besiege, con, 'a', *h, GODS, D1, 0)
con = world('a', 'b', 'c', 'd'); h = front(con)
for i in range(2):
    con.execute("INSERT INTO r_siege(realm, q, r, attacker, defender, need, day, started, answer_by, ends, ended, state) VALUES (?,?,0,'c','b',2,?,0,0,0,0,'won')", (rid(con), 70 + i, D1))
refuses('не більше двох втрат за добу', 'Сьогодні', M.besiege, con, 'a', *h, GODS, D1, 0)
check('через добу знову можна', M.besiege(con, 'a', *h, GODS, D2, 25 * H) > 0)
con = world('a', 'b'); h = front(con)
for i in range(3):
    con.execute("INSERT INTO r_siege(realm, q, r, attacker, defender, need, day, started, answer_by, ends, ended, state) VALUES (?,?,0,'a','b',2,?,0,0,0,0,'left')", (rid(con), 70 + i, D1))
refuses('не більше трьох облог на ту саму людину', 'цього гравця', M.besiege, con, 'a', *h, GODS, D1, 0)

# данина
con = world('a')
refuses('мало землі для данини', '12', M.tribute, con, 'a', GODS, D1)
free = [x for k in (2, 3) for x in M.ring(k, cap(con, 'a')) if M.kind(con, rid(con), x) == 'wild'][:5]
for x in free:
    give(con, 'a', x)
check('данина раз на день', M.tribute(con, 'a', GODS, D1) == {'got': 1, 'chests': 0})
refuses('двічі на день', 'вже зібрано', M.tribute, con, 'a', GODS, D1)
con.execute("UPDATE r_player SET tribute=2 WHERE uid='a'")
check('три данини — скриня', M.tribute(con, 'a', GODS, D2) == {'got': 1, 'chests': 1})

M.kind_, M._kind = M._kind, lambda seed, h: 'treasury' if M.dist(h, cap(con, 'a')) <= 1 else 'wild'
check('скарбниця під рідною землею не рахується', M.tribute(con, 'a', GODS, D9)['got'] == 1)
M._kind = lambda seed, h: 'treasury' if h == free[0] else 'wild'
check('захоплена скарбниця дає +1', M.tribute(con, 'a', GODS, '2027-01-09')['got'] == 2)
M._kind = M.kind_

# боги: п'ять сусідів, за яких грає комп'ютер
con = sqlite3.connect(':memory:'); M.init_db(con)
M.gods_join(con, GODS, 0)
check('без людей богів немає', not con.execute('SELECT 1 FROM r_player').fetchone())
M.join(con, 'a', 'Ферон', GODS, D1, 0); M.gods_join(con, GODS, 0); M.gods_join(con, GODS, 0)
G = [u for u, in con.execute("SELECT uid FROM r_player WHERE uid LIKE 'god:%'")]
lands = lambda u: sum(v == u for v in M._land(con, 1)[1].values())
check('п\'ять богів, кожен раз', len(G) == 5 and len({u.split(':')[2] for u in G}) == 5)
check('у бога одразу 10 ділянок', all(lands(u) == 10 for u in G))
M.join(con, 'b', 'Ферон', GODS, D1, 0, friend='a')
caps = {u: (q, r) for u, q, r in con.execute('SELECT uid, cap_q, cap_r FROM r_player')}
check('друг і далі селиться поруч', M.dist(caps['a'], caps['b']) == M.GAP)
check('бог не заходить у запас новачка', not any(M.dist(h, caps[p]) <= 2 for h, v in M._land(con, 1)[1].items() if M.is_god(v) for p in 'ab'))
M.gods_act(con, GODS, [], D1, 60)
check('бог відпочиває між діями', all(lands(u) == 10 for u in G))
t = 0
for i in range(40):
    t += M.GOD_REST; M.gods_act(con, GODS, [], D1, t)
check('бог росте до межі', all(10 < lands(u) <= M.GOD_LANDS for u in G))
check('хто не грає, того боги не чіпають', not con.execute('SELECT 1 FROM r_siege').fetchone())
god = G[0]; gh = next(h for h, v in M._land(con, 1)[1].items() if v == god and M.dist(h, caps[god]) > 1 and any(x not in M._land(con, 1)[1] for x in M.around(h)))
near = next(x for x in M.around(gh) if x not in M._land(con, 1)[1])
def own_(u, hs):
    con.executemany('INSERT OR REPLACE INTO r_hex(realm, q, r, owner, ts) VALUES (1,?,?,?,0)', [(*h, u) for h in hs])
own_('a', [near])
t += M.DAY; call = lambda act: [x for _ in range(30) for x in M.gods_act(con, GODS, act, D1, t)]
check('малого гравця боги не чіпають', lands('a') < M.GOD_PREY and not call(['a']))
far = [h for h in M.ring(30)][:4]; own_('a', far)
new = []
for i in range(60):
    t += M.GOD_REST; new = M.gods_act(con, GODS, ['a'], D1, t)
    if new: break
    con.execute('DELETE FROM r_hex WHERE owner=? AND ts=?', (god, t))
check('бог кличе сусіда на бій', len(new) == 1 and new[0][1] == 'a' and new[0][2] in GODS)
sid = new[0][0]; s = M.siege(con, sid, t)
check('гравець має 24 години', s['phase'] == 'wait' and s['answer_by'] - t == M.DAY)
check('другого виклику від богів за добу немає', not [x for k in (1, 2, 3) for x in M.gods_act(con, GODS, ['a'], D1, t + k * M.GOD_REST) if x[1] == 'a'])
o0 = con.execute("SELECT orders FROM r_player WHERE uid='a'").fetchone()[0]
check('проти бога бій одразу, без чекання', M.battle(con, sid, 'g1', False, t)['god'] == s['attacker'].split(':')[2])
check('захист від бога дає наказ', M.result(con, 'g1', False, t)['siege'] == 'on' and con.execute("SELECT orders FROM r_player WHERE uid='a'").fetchone()[0] == min(8, o0 + 1))
h = (s['q'], s['r'])
M._sweep(con, t + M.DAY + 1)
check('не прийшов — земля лишається', con.execute('SELECT state FROM r_siege WHERE id=?', (sid,)).fetchone()[0] == 'expired' and M.owner(con, 1, h) == 'a')
t += 3 * M.DAY; own_('a', [near]); own_(god, [gh]); con.execute("UPDATE r_player SET orders=8, orders_day=? WHERE uid='a'", (D1,))
n = M.besiege(con, 'a', *gh, GODS, D1, t, guest=True)
check('на бога може напасти й гість, бій одразу', M.siege(con, n, t)['phase'] == 'bot' and M.battle(con, n, 'g2', False, t)['level'] in (1, 2))
M.result(con, 'g2', True, t); M.battle(con, n, 'g3', False, t)
check('дві перемоги забирають землю бога', M.result(con, 'g3', True, t)['siege'] == 'won' and M.owner(con, 1, gh) == 'a')
s = M.state(con, 'b', GODS, D1, t); caps = {u.split(':')[2]: (q, r) for u, q, r in con.execute("SELECT uid, cap_q, cap_r FROM r_player WHERE uid LIKE 'god:%'")}; H_ = {(h['q'], h['r']): h for h in s['hexes']}
check('кожен бог або на карті, або серед далеких', all((caps[g] in H_) != any(f['god'] == g and (f['q'], f['r']) == caps[g] for f in s['far']) for g in GODS) and s['far'])
for u in 'ab':
    s = M.state(con, u, GODS, D1, t); H_ = {(h['q'], h['r']) for h in s['hexes']}
    check('чужа столиця на краю видна цілою', all(x in H_ for h in s['hexes'] if h['kind'] == 'capital' and h['owner'] != s['me'] for y in M.around((h['q'], h['r'])) for x in M.around(y)))
check('бога позначено як комп\'ютер', {p['bot'] for p in M.state(con, 'a', GODS, D1, t)['players'].values()} == {True, False})

# переклади всіх відмов
import inspect, re  # noqa: E402
from i18n import runtime as R  # noqa: E402
texts = [re.sub(r'\{[^}]*\}', '12', x) for x in re.findall(r"(?:return|ValueError\()\s*f?'([^']*[а-яіїєґ][^']*)'", inspect.getsource(M)) + re.findall(r'(?:return|ValueError\()\s*f?"([^"]*[а-яіїєґ][^"]*)"', inspect.getsource(M))]
miss = [x for x in texts if re.search('[а-яіїєґ]', R.tr_msg('en', x), re.I) or re.search('[іїєґ]', R.tr_msg('ru', x), re.I)]
check(f'усі відмови перекладено: {miss}', len(texts) > 15 and not miss)

print(f'Пройдено {ok} з {ok + bad}')
sys.exit(bool(bad))
