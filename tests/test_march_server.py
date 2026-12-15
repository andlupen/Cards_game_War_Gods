# -*- coding: utf-8 -*-
"""«Похід» на сервері: вимикач, облога, бій проти гарнізону, вихід із бою, перезапуск, данина, лічильники.
Запуск: PYTHONUTF8=1 python tests/test_march_server.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, asyncio, json, sqlite3, time
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))
DB = os.path.join(tempfile.mkdtemp(), 't.sqlite')
os.environ.update(VB_DB=DB, ALLOW_DEV='1', VB_MARCH='1')
import server as S
import march as M

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


class WS:
    def __init__(self, lang='uk'):
        self.out = []
        self.state = type('st', (), {'lang': lang})()

    async def send_text(self, s):
        self.out.append(json.loads(s))

    async def close(self, code=1000):
        pass


def sql(q, *a):
    con = sqlite3.connect(DB)
    try:
        with con:
            return con.execute(q, a).fetchall()
    finally:
        con.close()


def room(uid):
    r = S.Room(S.new_code()); S.ROOMS[r.code] = r
    r.seats.append({'uid': uid, 'name': uid, 'deck': None})
    return r


async def cmd(r, uid, /, lang='uk', **msg):
    """Надіслати команду, повернути все, що прийшло у відповідь."""
    ws = WS(lang)
    r.socks.setdefault(uid, set()).add(ws)
    await S.dispatch(r, uid, json.dumps(msg), ws)
    await S.drain(ws)
    r.socks[uid].discard(ws); S.stop_writer(ws)
    return ws.out


def of(out, t):
    return next((m for m in reversed(out) if m['t'] == t), {})


async def march(r, uid, a, /, **kw):
    return of(await cmd(r, uid, t='march', a=a, **kw), 'march')


async def veteran(uid):
    """Гравець із 5 партіями, відкритим походом і облогою легкої ділянки."""
    S.seen(uid, uid)
    for i in range(5):
        sql('INSERT INTO games(ts, room, p0, p1, g0, g1, winner, turns, gid) VALUES (0,?,?,?,?,?,0,9,?)', 'X', uid, 'bot', 'Ферон', 'Аурелія', f'{uid}{i}')
    r = room(uid)
    s = await march(r, uid, 'begin', patron='Ферон')
    return r, s


def easy(s):
    return next(h for h in s['hexes'] if h['can'] and h['level'] == 0)


async def deck(r, uid, god='Каліксар', p='К'):
    return await cmd(r, uid, t='deck', god=god, packs=[p + '1', p + '2', p + '3'])


def end(r, human_wins):
    """Закінчити партію здачею однієї зі сторін."""
    m, bot = r.match, r.seat_of(S.BOT_UID)
    m.concede(bot if human_wins else 1 - bot)
    S.after_action(r)
    return m


async def t_access():
    S.seen('tgNew', 'n')
    r = room('tgNew')
    e = of(await cmd(r, 'tgNew', lang='en', t='march', a='begin', patron='Ферон'), 'error')
    check('новачок до 5 партій: похід закрито, пояснення перекладено', '5' in e.get('msg', '') and 'games' in e['msg'], e)
    S.MARCH = False
    e = of(await cmd(r, 'tgNew', t='march', a='state'), 'error')
    check('вимикач VB_MARCH закриває режим', e)
    S.MARCH = True
    s = await march(r, 'tgNew', 'state')
    check('стан новачка: похід не почато, видно скільки партій лишилось', s.get('state') is None and s.get('games_left') == 5, s)


async def t_fight():
    r, s = await veteran('tgA')
    s = s['state']
    check('початок походу: 91 ділянка, 7 своїх', len(s['hexes']) == 91 and s['lands'] == 7)
    h = easy(s)
    s = await march(r, 'tgA', 'siege', q=h['q'], r=h['r'])
    check('облога почалась, наказ витрачено', s['state']['siege'] and s['state']['orders'] == 1, s)
    await cmd(r, 'tgA', t='march', a='fight')
    check('бій чекає на колоду гравця', r.match is None and S.is_bot_room(r))
    out = await deck(r, 'tgA')
    m, bot = r.match, r.seat_of(S.BOT_UID)
    check('гарнізон грає богом ділянки', m and r.seats[bot]['deck']['god'] == h['god'], h['god'])
    check('рівень бота — рівень ділянки, а не досвід гравця', m.BOT_LEVEL == h['level'] == 0)
    s = await march(r, 'tgA', 'state')
    check('карта показує, де йде бій', s.get('battle') == r.code, s.get('battle'))
    m1 = end(r, False)
    s = (await march(r, 'tgA', 'state'))['state']
    check('поразка: облога триває', s['siege'] and s['siege']['losses'] == 1 and s['lands'] == 7)
    await cmd(r, 'tgA', t='rematch')
    check('реванш — новий бій тієї самої облоги', r.match is not m1 and r.seats[bot]['deck']['god'] == h['god'])
    end(r, True)
    v = of(await cmd(r, 'tgA', t='lang', lang='uk'), 'state')
    check('після перемоги стан партії показує підсумок облоги', (v.get('march') or {}).get('siege') == 'won', v.get('march'))
    s = (await march(r, 'tgA', 'state'))['state']
    check('перемога: ділянка твоя', s['lands'] == 8 and s['siege'] is None)
    S.after_action(r)
    check('повторний запис партії землі не додає', (await march(r, 'tgA', 'state'))['state']['lands'] == 8)
    e = of(await cmd(r, 'tgA', t='rematch'), 'error')
    check('реванш без облоги не починає звичайну партію', e and r.match.phase == 'over')
    await cmd(r, 'tgA', t='newdecks')
    check('«нові колоди» після облоги повертає у звичайне лобі', not S.is_bot_room(r) and r.match is None)
    await cmd(r, 'tgA', t='bot'); await deck(r, 'tgA')
    check('звичайна партія з ботом не чіпає походу', r.match and (await march(r, 'tgA', 'state')).get('battle') is None)
    end(r, False)


async def t_leave():
    r, s = await veteran('tgB')
    h = easy(s['state'])
    await march(r, 'tgB', 'siege', q=h['q'], r=h['r'])
    await cmd(r, 'tgB', t='march', a='fight'); await deck(r, 'tgB')
    r2 = room('tgB')                                             # закрив гру й зайшов у нову кімнату
    e = of(await cmd(r2, 'tgB', t='march', a='fight'), 'error')
    check('розпочатий бій не можна кинути заради нового', e and not S.is_bot_room(r2))
    s = await march(r2, 'tgB', 'state')
    check('видно кімнату, куди повернутись', s['battle'] == r.code)
    s = await march(r2, 'tgB', 'giveup')
    check('здача покинутого бою — поразка', s['state']['siege']['losses'] == 1 and s.get('battle') is None and r.match.phase == 'over', s.get('battle'))
    await cmd(r2, 'tgB', t='march', a='fight'); await deck(r2, 'tgB')
    S.ROOMS.pop(r2.code)                                         # перезапуск сервера: кімнати зникли
    r3 = room('tgB')
    s = await march(r3, 'tgB', 'state')
    check('після перезапуску бою немає, облога лишилась', s.get('battle') is None and s['state']['siege']['losses'] == 1)
    await cmd(r3, 'tgB', t='march', a='fight'); await deck(r3, 'tgB')
    end(r3, True)
    check('бій після перезапуску зараховано', (await march(r3, 'tgB', 'state'))['state']['lands'] == 8)


async def t_friend_room():
    r, s = await veteran('tgC')
    h = easy(s['state'])
    await march(r, 'tgC', 'siege', q=h['q'], r=h['r'])
    r.seats.append({'uid': 'tgFriend', 'name': 'f', 'deck': None})
    e = of(await cmd(r, 'tgC', t='march', a='fight'), 'error')
    check('у кімнаті з другом бій походу не починається', e and not S.is_bot_room(r))
    r.seats.pop()
    await march(r, 'tgC', 'leave')
    check('облогу можна зняти', (await march(r, 'tgC', 'state'))['state']['siege'] is None)


async def t_tribute():
    r, s = await veteran('tgD')
    free = [h for h in s['state']['hexes'] if not h['own'] and h['kind'] == 'treasury'] + [h for h in s['state']['hexes'] if h['kind'] == 'wild' and not h['own']]
    for h in free[:6]:
        sql('INSERT INTO march_own VALUES (?,1,?,?,0)', 'tgD', h['q'], h['r'])
    sql('UPDATE march SET tribute=1 WHERE uid=?', 'tgD')
    s = await march(r, 'tgD', 'tribute')
    n = sql('SELECT COUNT(*) FROM coll WHERE uid=?', 'tgD')[0][0]
    check('данина: +2 і скриня', s.get('got') == {'got': 2, 'chests': 1} and n == 1, (s.get('got'), n))
    e = of(await cmd(r, 'tgD', t='march', a='tribute'), 'error')
    check('данина двічі на день не видається', e and sql('SELECT COUNT(*) FROM coll WHERE uid=?', 'tgD')[0][0] == 1)
    why = [x['why'] for x in (S.profile('tgD', 'en'))['new']]
    check('причину скрині перекладено', why and not any('а' <= c <= 'я' for c in why[0].lower()), why)


async def t_two_tabs():
    r, s = await veteran('tgT')
    h = easy(s['state'])
    await march(r, 'tgT', 'siege', q=h['q'], r=h['r'])
    r2 = room('tgT')
    await cmd(r, 'tgT', t='march', a='fight'); await cmd(r2, 'tgT', t='march', a='fight')
    await deck(r, 'tgT')
    e = of(await deck(r2, 'tgT'), 'error')
    check('дві вкладки: другий бій не починається', e and r.match and r2.match is None, (e, r2.match))
    check('дві вкладки: перший бій лишився записаним', (await march(r2, 'tgT', 'state'))['battle'] == r.code)
    await march(r2, 'tgT', 'giveup')
    await cmd(r2, 'tgT', t='nobot'); await cmd(r2, 'tgT', t='mode', mode='forge'); await cmd(r2, 'tgT', t='march', a='fight')
    out = await cmd(r2, 'tgT', t='deck', mode='forge', god='Каліксар', cards=S.forge.autofill('Каліксар'))
    check('Кузня: гарнізон теж грає богом ділянки', r2.match and r2.seats[r2.seat_of(S.BOT_UID)]['deck']['god'] == h['god'], of(out, 'error'))
    end(r2, True)


async def called(uid):
    """Гравець із облогою легкої ділянки, який покликав підмогу."""
    r, s = await veteran(uid)
    h = easy(s['state'])
    await march(r, uid, 'siege', q=h['q'], r=h['r'])
    s = await march(r, uid, 'call')
    return r, h, s.get('call')


async def aid(r, uid, code):
    """Друг приймає заклик і обирає колоду; повертає помилку, якщо вона була."""
    e = of(await cmd(r, uid, t='march', a='aid', code=code), 'error')
    return e or of(await deck(r, uid), 'error')


def gained(uid):
    """Скільки очок до скрині дала підмога: усе, крім виконаних щоденних завдань (вони залежать від дня)."""
    con = sqlite3.connect(DB)
    try:
        return S.credit(con, uid) - sql('SELECT COUNT(*) FROM quests WHERE uid=? AND done=1', uid)[0][0]
    finally:
        con.close()


async def t_aid():
    r, h, code = await called('tgO')
    check('заклик: код є, повторний заклик дає той самий', code and (await march(r, 'tgO', 'call'))['call'] == code, code)
    e = of(await cmd(r, 'tgO', t='march', a='aid', code=code), 'error')
    check('сам собі допомогти не можна', e)
    S.seen('tgH', 'Друг')
    f = room('tgH')
    i = await march(f, 'tgH', 'aidinfo', code=code)
    check('друг бачить, кому й де допомагає', (i.get('aid') or {}).get('name') == 'tgO' and i['aid']['god'] == h['god'], i.get('aid'))
    e = of(await cmd(f, 'tgH', t='march', a='aid', code='хтозна'), 'error')
    check('чужий код не діє', e)
    e = await aid(f, 'tgH', code)
    check('друг без 5 партій може допомогти', not e and f.match, e)
    check('гарнізон — бог ділянки, бот легкий', f.match and f.seats[1]['deck']['god'] == h['god'] and f.match.BOT_LEVEL == 0)
    w = WS(); r.socks['tgO'] = {w}
    end(f, True); await asyncio.sleep(0.05); await S.drain(w)
    s = (await march(r, 'tgO', 'state'))['state']
    check('друг виграв — ділянка твоя', s['lands'] == 8 and s['siege'] is None, s['lands'])
    n = of(w.out, 'marchaid')
    check('власник одразу бачить, хто допоміг', n.get('name') == 'tgH' and n.get('won') is True, w.out[-2:])
    check('друг має +1 до скрині', gained('tgH') == 1 and S.profile('tgH')['next'] == 3 - (1 + sql('SELECT COUNT(*) FROM quests WHERE uid=? AND done=1', 'tgH')[0][0]) % 3, gained('tgH'))
    v = of(await cmd(f, 'tgH', t='lang', lang='uk'), 'state')
    check('друг бачить підсумок підмоги', (v.get('march') or {}).get('aid') and v['march']['siege'] == 'won', v.get('march'))
    e = of(await cmd(f, 'tgH', t='rematch'), 'error')
    check('реваншу в підмозі немає', e and f.match.phase == 'over')
    await cmd(f, 'tgH', t='newdecks')
    check('після підмоги кімната друга знову звичайна', not S.is_bot_room(f) and not f.aid)


async def t_aid_limits():
    r, h, code = await called('tgP')
    f = room('tgH2'); S.seen('tgH2', 'h2')
    e = await aid(f, 'tgH2', code); end(f, False)
    s = (await march(r, 'tgP', 'state'))['state']
    check('друг програв — облога не страждає', not e and s['siege']['losses'] == 0 and s['lands'] == 7, (e, s['siege']))
    check('за поразку прогресу немає', gained('tgH2') == 0, gained('tgH2'))
    f2 = room('tgH3'); S.seen('tgH3', 'h3')
    e = of(await cmd(f2, 'tgH3', t='march', a='aid', code=code), 'error')
    check('друга підмога того ж дня не приходить', e)
    r2, h2, code2 = await called('tgQ')
    e = of(await cmd(f, 'tgH2', t='march', a='aid', code=code2), 'error')
    check('один друг допомагає раз на день', e)
    # перезапуск сервера посеред підмоги
    e = await aid(f2, 'tgH3', code2)
    S.ROOMS.pop(f2.code)
    f3 = room('tgH3')
    e = await aid(f3, 'tgH3', code2)
    check('перезапуск не забирає підмогу', not e and f3.match, e)
    # покинута підмога: другий раз не почати, здатися можна
    f4 = room('tgH3')
    e = of(await cmd(f4, 'tgH3', t='march', a='aid', code=code2), 'error')
    s = await march(f4, 'tgH3', 'state')
    check('розпочату підмогу видно, нову не почати', e and s.get('aid_battle') == f3.code, (e, s.get('aid_battle')))
    # власник тим часом узяв ділянку сам
    await cmd(r2, 'tgQ', t='march', a='fight'); await deck(r2, 'tgQ'); end(r2, True)
    end(f3, True)
    s = (await march(r2, 'tgQ', 'state'))['state']
    check('власник устиг сам: ділянка одна, друг усе одно має +1', s['lands'] == 8 and gained('tgH3') == 1, (s['lands'], gained('tgH3')))
    e = of(await cmd(room('tgH4'), 'tgH4', t='march', a='aid', code=code2), 'error')
    check('облогу закінчено — заклик не діє', e)
    e = of(await cmd(r2, 'tgQ', t='march', a='call'), 'error')
    check('без облоги кликати нікуди', e)


async def t_aid_chest():
    """Третє очко дає скриню, і рівно одну."""
    r, h, code = await called('tgW')
    f = room('tgH5'); S.seen('tgH5', 'h5')
    await aid(f, 'tgH5', code)
    sql('INSERT INTO profile(uid, wins) VALUES (?, 2)', 'tgH5')
    S.my_quests('tgH5'); sql('UPDATE quests SET prog=-99 WHERE uid=?', 'tgH5')       # щоденні завдання не заважають рахунку
    end(f, True); S.after_action(f)
    w = sql("SELECT why FROM coll WHERE uid='tgH5'")
    check('третє очко за підмогу — рівно одна скриня', w == [('Нагорода за допомогу другові',)], w)


async def t_bad():
    r, s = await veteran('tgE')
    for kw in ({'a': 'siege'}, {'a': 'siege', 'q': 'x', 'r': None}, {'a': 'хтозна'}, {'a': 'aid'}, {'a': 'aidinfo', 'code': 5}, {}):
        out = await cmd(r, 'tgE', t='march', **kw)
        check(f'неправильна команда {kw} — помилка, а не збій', of(out, 'error'), out)
    check('чужий похід не видно', (await march(room('tgZ'), 'tgZ', 'state'))['state'] is None)


async def t_stats():
    x = await S.admin_stats({'dev': 'адмін'})
    a = x.get('march') or {}
    check('лічильники в адмінці: гравці, бої, облоги', a.get('players') == 10 and a.get('battles') == 7 and a.get('sieges', {}).get('won') == 6 and a.get('aid') == 4 and a.get('aid_won') == 3, a)


async def main():
    for t in (t_access, t_fight, t_leave, t_friend_room, t_two_tabs, t_aid, t_aid_limits, t_aid_chest, t_tribute, t_bad, t_stats, t_summary):
        try:
            await t()
        except Exception as e:
            check(f'{t.__name__}: без збоїв', False, f'{type(e).__name__}: {e}')
    for t in asyncio.all_tasks():
        if t is not asyncio.current_task():
            t.cancel()


async def t_summary():
    """Підсумок бою несе рахунок облоги; знята чи прострочена облога не лишає кімнату «боєм за ділянку»."""
    r, s = await veteran('tgSum')
    h = easy(s['state'])
    await march(r, 'tgSum', 'siege', q=h['q'], r=h['r'])
    await march(r, 'tgSum', 'fight'); await deck(r, 'tgSum')
    m = end(r, False)
    check('підсумок бою: рахунок облоги', (m.march.get('wins'), m.march.get('losses'), m.march.get('need')) == (0, 1, 1), m.march)
    await cmd(r, 'tgSum', t='newdecks')
    check('після поразки кімната чекає наступного бою', r.march == 'tgSum')
    await march(r, 'tgSum', 'leave')
    check('зняв облогу — кімната знову звичайна', r.march is None and r.seat_of(S.BOT_UID) is None, (r.march, r.seats))
    r, s = await veteran('tgExp')
    h = easy(s['state'])
    await march(r, 'tgExp', 'siege', q=h['q'], r=h['r'])
    await march(r, 'tgExp', 'fight')
    sql("UPDATE march_siege SET started=started-90000 WHERE uid='tgExp'")
    out = await deck(r, 'tgExp')
    check('облога минула, поки обирав колоду: пояснення й звичайна кімната', of(out, 'error') and r.march is None and r.match is None and of(out, 'lobby').get('march') is None, out)


asyncio.run(main())
bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{str(d)[:300]}]'))
print(f'Пройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
