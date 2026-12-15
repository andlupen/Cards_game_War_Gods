# -*- coding: utf-8 -*-
"""Спільний край на сервері: поселення, живий бій за землю, бот замість власника, перезапуск, безлад у кімнатах.
Запуск: PYTHONUTF8=1 python tests/test_realm_server.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, asyncio, json, sqlite3
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))
DB = os.path.join(tempfile.mkdtemp(), 't.sqlite')
os.environ.update(VB_DB=DB, ALLOW_DEV='1', VB_REALM='1')
import server as S
import realm as M

RES, SENT = [], []
S.tg_send = lambda uid, text: SENT.append((uid, text))       # у тестах нічого не йде в Telegram
MINE = {'god': 'Каліксар', 'packs': ['К1', 'К2', 'К3']}
HIS = {'god': 'Ферон', 'packs': ['Ф1', 'Ф2', 'Ф3']}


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
    ws = WS(lang)
    r.socks.setdefault(uid, set()).add(ws)
    await S.dispatch(r, uid, json.dumps(msg), ws)
    await S.drain(ws)
    r.socks[uid].discard(ws); S.stop_writer(ws)
    return ws.out


of = lambda out, t: next((m for m in reversed(out) if m['t'] == t), {})


async def realm(r, uid, a, /, **kw):
    out = await cmd(r, uid, t='realm', a=a, **kw)
    return of(out, 'realm') or of(out, 'error')


def games(uid, n=5):
    S.seen(uid, uid)
    for i in range(n):
        sql('INSERT INTO games(ts, room, p0, p1, g0, g1, winner, turns, gid) VALUES (0,?,?,?,?,?,0,9,?)', 'X', uid, 'bot', 'Ферон', 'Аурелія', f'{uid}{i}')


async def pair(a, b):
    """Двоє сусідів; a може викликати b за ділянку h."""
    games(a); games(b)
    ra, rb = room(a), room(b)
    await realm(ra, a, 'join', patron='Каліксар')
    await realm(rb, b, 'join', patron='Ферон', ref=S.ref_token(a))
    ca, cb = [sql('SELECT cap_q, cap_r FROM r_player WHERE uid=?', u)[0] for u in (a, b)]
    rid = sql('SELECT realm FROM r_player WHERE uid=?', a)[0][0]
    caps = sql('SELECT cap_q, cap_r FROM r_player WHERE realm=?', rid)
    free = lambda h: h != (0, 0) and all(M.dist(h, c) >= 3 for c in caps)
    h, n = next((h, n) for k in (3, 4, 5) for h in M.ring(k, cb) if free(h) for n in M.around(h) if free(n))
    for x, u in ((h, b), (n, a)):
        sql('INSERT OR REPLACE INTO r_hex(realm, q, r, owner, ts) VALUES (?,?,?,?,0)', rid, *x, u)
    return ra, rb, h, rid


def concede(r, uid):
    m = r.match
    m.concede(r.seat_of(uid)); S.after_action(r)
    return m


async def t_gods():
    """Бог кличе гравця: бій одразу проти комп'ютера, перемогу бога зараховано йому, Telegram мовчить."""
    games('tg77'); r = room('tg77')
    st = (await realm(r, 'tg77', 'join', patron='Ферон'))['state']
    rid, me = sql('SELECT realm, id FROM r_player WHERE uid=?', 'tg77')[0]
    gods = sql("SELECT uid FROM r_player WHERE realm=? AND uid LIKE 'god:%'", rid)
    check('після поселення на карті п\'ять богів', len(gods) == 5, len(gods))
    g = gods[0][0]; now = S.time.time()
    h = next(x for x in M.ring(40) if not sql('SELECT 1 FROM r_hex WHERE realm=? AND q=? AND r=?', rid, *x))
    sql('INSERT INTO r_hex(realm, q, r, owner, ts) VALUES (?,?,?,?,0)', rid, *h, 'tg77')
    sql('INSERT INTO r_siege(realm, q, r, attacker, defender, need, garrison, day, started, answer_by, ends) VALUES (?,?,?,?,?,2,?,?,?,?,?)',
        rid, *h, g, 'tg77', json.dumps({'god': g.split(':')[2], 'cards': None}), '2026-12-16', now, now + 86400, now + 86400)
    v = (await realm(r, 'tg77', 'state'))['state']; q = v['sieges'][0]
    check('виклик бога видно, ім\'я — бог, позначка комп\'ютера', not q['mine'] and v['players'][str(q['foe'])]['bot'] and v['players'][str(q['foe'])]['name'] == g.split(':')[2], v['players'])
    SENT.clear()
    for k, left in ((1, 'on'), (2, 'won')):
        if k == 1:
            await realm(r, 'tg77', 'fight', id=q['id'])
            check('за столом одразу комп\'ютер', S.is_bot_room(r) and r.realm == q['id'])
        else:
            r.seats = [{**x, 'deck': None} for x in r.seats]; r.match = None
        out = await cmd(r, 'tg77', t='deck', **HIS)
        check('бій почався проти бога', r.match and r.match.phase != 'over' and r.seats[r.seat_of(S.BOT_UID)]['deck']['god'] == g.split(':')[2], out[-1:])
        m = concede(r, 'tg77')
        check(f'перемогу бога зараховано ({k})', m.realm['siege'] == left and m.realm['wins'] == k, m.realm)
    check('землю забрав бог, Telegram мовчить', sql('SELECT owner FROM r_hex WHERE realm=? AND q=? AND r=?', rid, *h)[0][0] == g and not SENT, SENT)


async def t_tg_lang():
    """Повідомлення в Telegram приходить мовою гравця, з кнопкою входу в гру."""
    games('tg78'); r = room('tg78'); got = {}
    os.environ['WEBAPP_URL'] = 'https://example.test/'
    check('мову ще не знаємо — українська', 'облягає' in S.tg_message('tg78', 'call', 'Оля')['text'])
    for lang in ('uk', 'en', 'ru'):
        ws = WS(); await S.dispatch(r, 'tg78', json.dumps({'t': 'lang', 'lang': lang}), ws); S.stop_writer(ws)
        got[lang] = S.tg_message('tg78', 'call', 'Оля')
    check('виклик трьома мовами', len({m['text'] for m in got.values()}) == 3 and all('Оля' in m['text'] for m in got.values()), got)
    check('кнопка веде в гру', got['ru']['reply_markup']['inline_keyboard'][0][0] == {'text': 'Открыть игру Война за земли', 'web_app': {'url': 'https://example.test/'}}, got['ru'])
    check('усі тексти мають три мови', all(set(v) == {'uk', 'en', 'ru'} for v in S.TG_TEXT.values()))


async def t_access():
    S.seen('tgNew', 'n'); r = room('tgNew')
    check('новачок до 5 партій ще не селиться', '5' in (await realm(r, 'tgNew', 'join', patron='Ферон')).get('msg', ''))
    v = await realm(r, 'tgNew', 'state')
    check('стан без землі', v.get('state') is None and v.get('games_left') == 5, v)
    S.REALM = False
    check('вимикач закриває режим', (await realm(r, 'tgNew', 'state'))['t'] == 'error')
    S.REALM = True
    check('зіпсовані дані відхилено', [x['t'] for x in [await realm(r, 'tgNew', a, **k) for a, k in
          (('siege', {'q': 'x', 'r': None}), ('fight', {'id': 'x'}), ('leave', {'id': [1]}), ('claim', {}), ('хтозна', {}))]] == ['error'] * 5)


async def t_wild():
    games('tgW'); r = room('tgW')
    s = (await realm(r, 'tgW', 'join', patron='Каліксар'))['state']
    h = next(x for x in s['hexes'] if x['can'])
    sid = (await realm(r, 'tgW', 'siege', q=h['q'], r=h['r']))['state']['sieges'][0]['id']
    await realm(r, 'tgW', 'fight', id=sid)
    await cmd(r, 'tgW', t='deck', **MINE)
    check('дика земля: бій проти бота потрібного рівня й бога', r.match and S.is_bot_room(r) and r.match.BOT_LEVEL == h['level'] and r.seats[1]['deck']['god'] == h['god'])
    m = concede(r, S.BOT_UID)
    check('перемога бере землю', m.realm['siege'] == 'won' and (await realm(r, 'tgW', 'state'))['state']['lands'] == 8, m.realm)
    await cmd(r, 'tgW', t='newdecks')
    check('після облоги кімната звичайна', r.realm is None and len(r.seats) == 1)


async def t_live():
    ra, rb, h, rid = await pair('tg11', 'tg12')
    SENT.clear(); w = WS(); rb.socks.setdefault('tg12', set()).add(w)
    v = await realm(ra, 'tg11', 'siege', q=h[0], r=h[1])
    sid = v['state']['sieges'][0]['id']
    await asyncio.sleep(0.05); await S.drain(w)
    call = of(w.out, 'realmcall')
    check('власник одразу бачить виклик', call.get('id') == sid and call.get('name') == 'tg11' and not call.get('code') and call.get('mine') is False, w.out)
    check('і отримує одне повідомлення в Telegram', [u for u, _ in SENT] == ['tg12'], SENT)
    check('імена суперників є, uid немає', {p['name'] for p in v['state']['players'].values()} >= {'tg11', 'tg12'})
    check('лічильник викликів на кнопці', (S.realm_calls('tg12'), S.realm_calls('tg11')) == (1, 0))
    await realm(ra, 'tg11', 'fight', id=sid)
    await asyncio.sleep(0.05); await S.drain(w)
    check('нападник чекає в кімнаті, власник бачить її код', ra.realm == sid and of(w.out, 'realmcall').get('code') == ra.code)
    await cmd(ra, 'tg11', t='deck', **MINE)
    check('без власника бій не починається', ra.match is None)
    check('покинута кімната нікого не чекає', S.realm_room(sid) is None)
    ra.socks['tg11'].add(WS())
    j = await realm(rb, 'tg12', 'fight', id=sid)
    check('власника ведуть у ту саму кімнату', j.get('join') == ra.code, j)
    check('чужого за цей стіл не садять', S.seat_refusal(ra, 'tgX') and not S.seat_refusal(ra, 'tg12'))
    ra.seats.append({'uid': 'tg12', 'name': 'tg12', 'deck': None})
    await cmd(ra, 'tg12', t='deck', **HIS)
    check('обоє вибрали колоди — живий бій', ra.match and not S.is_bot_room(ra) and ra.match.realm['siege'] == 'on')
    live = (await realm(rb, 'tg12', 'state'))['battles']
    check('розпочатий бій видно з іншої кімнати', [b['code'] for b in live] == [ra.code], live)
    check('здача нападника записана', concede(ra, 'tg11').realm['siege'] == 'on' and ra.recorded and sql('SELECT losses FROM r_siege WHERE id=?', sid) == [(1,)])
    check('колоду переможця запам\'ятано для гарнізону', sql("SELECT god FROM r_deck WHERE uid='tg12'") == [('Ферон',)])
    for _ in range(2):
        for u in ('tg11', 'tg12'):
            await cmd(ra, u, t='rematch')
        m = concede(ra, 'tg12')
    check('дві перемоги в тій самій кімнаті беруть землю', m.realm['siege'] == 'won' and sql('SELECT owner FROM r_hex WHERE realm=? AND q=? AND r=?', rid, *h) == [('tg11',)], m.realm)
    for u in ('tg11', 'tg12'):
        await cmd(ra, u, t='rematch')
    check('далі — звичайний реванш, не за землю', ra.realm is None and ra.match.phase != 'over' and ra.match.realm is None)
    concede(ra, 'tg12')
    check('звичайна партія теж записується', ra.recorded)
    ra.match.realm = {'siege': 'won', 'id': 1}; ra.match.attacker = 'tg11'; a, b = WS(), WS()
    ra.socks['tg11'].add(a); ra.socks['tg12'].add(b); await S.push(ra); await S.drain(a); await S.drain(b)
    check('кожен бачить підсумок зі свого боку', (of(a.out, 'state')['realm']['mine'], of(b.out, 'state')['realm']['mine']) == (True, False))


async def t_bot():
    ra, rb, h, rid = await pair('tg21', 'tg22')
    cards = S.G.deck_cards(HIS['packs'])[:S.G.DECK_SIZE]
    sql("INSERT INTO r_deck(uid, god, cards, ts) VALUES ('tg22','Ферон',?,0)", json.dumps(cards))
    sid = (await realm(ra, 'tg21', 'siege', q=h[0], r=h[1]))['state']['sieges'][0]['id']
    await realm(ra, 'tg21', 'fight', id=sid)
    sql('UPDATE r_siege SET answer_by=1 WHERE id=?', sid)
    e = await realm(rb, 'tg22', 'fight', id=sid)
    check('власник запізнився', e['t'] == 'error', e)
    await realm(ra, 'tg21', 'fight', id=sid)
    await cmd(ra, 'tg21', t='deck', **MINE)
    check('через добу грає бот колодою власника', S.is_bot_room(ra) and ra.seats[1]['deck'] == {'god': 'Ферон', 'packs': [], 'cards': cards} and ra.match.BOT_LEVEL == 2)
    S.ROOMS.pop(ra.code)                          # перезапуск сервера
    r2 = room('tg21')
    check('після перезапуску бій можна почати знову', not (await realm(r2, 'tg21', 'state'))['battles'])
    await realm(r2, 'tg21', 'fight', id=sid); await cmd(r2, 'tg21', t='deck', **MINE)
    concede(r2, S.BOT_UID); await cmd(r2, 'tg21', t='rematch')
    check('реванш — другий бій тієї самої облоги', r2.match.phase != 'over' and r2.match.realm['siege'] == 'on')
    check('друга перемога бере землю', concede(r2, S.BOT_UID).realm['siege'] == 'won')


async def t_deadline():
    ra, rb, h, rid = await pair('tg51', 'tg52')
    sid = (await realm(ra, 'tg51', 'siege', q=h[0], r=h[1]))['state']['sieges'][0]['id']
    await realm(ra, 'tg51', 'fight', id=sid); ra.socks['tg51'].add(WS())
    sql('UPDATE r_siege SET answer_by=1 WHERE id=?', sid)
    check('нападник ще чекає в кімнаті — власника пускають і після 24 годин', (await realm(rb, 'tg52', 'fight', id=sid)).get('join') == ra.code)
    ra.seats.append({'uid': 'tg52', 'name': 'tg52', 'deck': None})
    await cmd(ra, 'tg51', t='deck', **MINE)
    j = await realm(ra, 'tg51', 'fight', id=sid)
    new = S.ROOMS.get(j.get('join'))
    check('власник сів і не обирає колоди — нападник іде битися з ботом', new and new is not ra and S.is_bot_room(new) and new.realm == sid and ra.realm is None, j)
    await realm(rb, 'tg52', 'state'); S.ROOMS.pop(new.code)
    ra.realm = sid
    await cmd(ra, 'tg52', t='deck', **HIS)
    check('обоє готові після строку — живий бій почався', ra.match and ra.match.phase != 'over' and ra.match.realm)
    concede(ra, 'tg51')
    for u in ('tg51', 'tg52'):
        await cmd(ra, u, t='rematch')
    check('і серія триває далі', ra.match.phase != 'over' and ra.match.realm['siege'] == 'on')


async def t_stall():
    ra, rb, h, rid = await pair('tg31', 'tg32')
    sid = (await realm(ra, 'tg31', 'siege', q=h[0], r=h[1]))['state']['sieges'][0]['id']
    await realm(ra, 'tg31', 'fight', id=sid)
    ra.seats.append({'uid': 'tg32', 'name': 'tg32', 'deck': None})
    await cmd(ra, 'tg31', t='deck', **MINE); await cmd(ra, 'tg32', t='deck', **HIS)
    for i in (0, 1):
        ra.match.mulligan(i, [])
    who = ra.seats[ra.match.active_seat()]['uid']; other = 'tg32' if who == 'tg31' else 'tg31'
    check('рано скаржитися', (await realm(ra, other, 'claim', id=sid))['t'] == 'error')
    check('кнопки «забрати перемогу» ще немає', not (await realm(ra, other, 'state'))['battles'][0]['claim'])
    ra.acted -= S.STALL + 1
    check('кнопка є лише в того, хто чекає', [(await realm(ra, u, 'state'))['battles'][0]['claim'] for u in (other, who)] == [True, False])
    check('той, хто сам зволікає, перемоги не отримає', (await realm(ra, who, 'claim', id=sid))['t'] == 'error')
    await realm(ra, other, 'claim', id=sid)
    check('10 хвилин без ходу — перемога тому, хто чекає', ra.match.phase == 'over' and ra.match.winner == ra.seat_of(other) and ra.recorded)


async def t_wait_room():
    ra, rb, h, rid = await pair('tg41', 'tg42')
    sid = (await realm(ra, 'tg41', 'siege', q=h[0], r=h[1]))['state']['sieges'][0]['id']
    await realm(ra, 'tg41', 'fight', id=sid)
    await cmd(ra, 'tg41', t='bot')
    check('не дочекався — грає з ботом, облога ні до чого', ra.realm is None)
    j = await realm(rb, 'tg42', 'fight', id=sid)
    check('власник сам відкриває кімнату', rb.realm == sid and not j.get('join'))
    await realm(ra, 'tg41', 'leave', id=sid)
    check('облогу знято — кімната очікування знову звичайна', rb.realm is None)
    check('сторонній не б\'ється', (await realm(room('tgZ'), 'tgZ', 'fight', id=sid))['t'] == 'error')


async def main():
    for t in [v for k, v in globals().items() if k.startswith('t_')]:
        S.ROOMS.clear()
        for x in ('r_realm', 'r_player', 'r_hex', 'r_siege', 'r_battle', 'r_deck'):
            with S.db() as con:
                con.execute(f'DELETE FROM {x}')
        try:
            await t()
        except Exception as e:
            import traceback; traceback.print_exc()
            check(f'{t.__name__}: без збоїв', False, f'{type(e).__name__}: {e}')
    for t in asyncio.all_tasks():
        if t is not asyncio.current_task():
            t.cancel()


asyncio.run(main())
bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{str(d)[:300]}]'))
print(f'Пройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
