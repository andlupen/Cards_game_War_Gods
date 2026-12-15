# -*- coding: utf-8 -*-
"""Сервер Mini App «Знамена Богів»: кімнати, вибір колод, партії онлайн через WebSocket.

Запуск:  BOT_TOKEN=... uvicorn server:app --host 127.0.0.1 --port 8300
Для тесту в браузері без Telegram:  ALLOW_DEV=1  і відкрити  /?dev=Андрій
Гості в браузері (без Telegram):  VB_GUESTS=1  (ключ підпису — VB_GUEST_KEY, інакше з BOT_TOKEN)
"""
import os
import re
import json
import logging
import hmac
import time
import random
import string
import hashlib
import secrets
import urllib.request
import asyncio
import contextlib
import sqlite3
from urllib.parse import parse_qsl, unquote

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import adminlink
import game_core as G
import forge
import march
import metrics
import quests
import realm
import variants
import i18n as I18N                       # переклади (uk — першоджерело; ru, en — на межі виводу)
from i18n import runtime as I18R

quests.install(G.Match)      # лічильники щоденних завдань (збоку від рушія)

HERE = os.path.dirname(os.path.abspath(__file__))
BOT_TOKEN = os.environ.get('BOT_TOKEN', '')
ALLOW_DEV = os.environ.get('ALLOW_DEV', '') == '1'
DB = os.environ.get('VB_DB', os.path.join(HERE, 'viyna.sqlite'))
# адміни: Telegram id через кому (VB_ADMINS=123,456); локально з ALLOW_DEV адмін — будь-який dev-гравець
ADMINS = adminlink.admins()
# гості в браузері: токен (випадкова частина + підпис) живе лише в браузері гравця; uid = 'gw' + хеш токена
GUESTS = os.environ.get('VB_GUESTS', '') == '1'
GUEST_KEY = hashlib.sha256(b'vb-guest:' + (os.environ.get('VB_GUEST_KEY') or BOT_TOKEN or 'dev-only').encode()).digest()
MARCH = os.environ.get('VB_MARCH', '') == '1'    # «Похід» (march.py): вимкнено, доки немає екрана карти
REALM = os.environ.get('VB_REALM', '') == '1'    # спільний край (realm.py): вимкнено, доки немає екрана
STALL = 600              # стільки секунд без ходу в бою за землю — і суперник може забрати перемогу
MARCH_GAMES = 5          # режим відкривається після стількох партій
GUEST_PER_HOUR = 5       # нових гостей з одного IP за годину

class _HideQuery(logging.Filter):
    """uvicorn пише у журнал WebSocket-адресу з ?init=… (ім'я, username, підпис Telegram) — ховаємо все після «?»."""
    def filter(self, rec):
        if isinstance(rec.args, tuple):     # access-лог: (клієнт, метод, шлях, версія, статус) — форматер чекає саме їх
            rec.args = tuple(a.split('?')[0] + '?…' if isinstance(a, str) and '?' in a else a for a in rec.args)
        elif isinstance(rec.msg, str) and '?' in rec.msg:
            rec.msg = re.sub(r'\?[^"\s]*', '?…', rec.msg)
        return True


for _lg in ('uvicorn.error', 'uvicorn.access'):
    logging.getLogger(_lg).addFilter(_HideQuery())

app = FastAPI()
app.mount('/static', StaticFiles(directory=os.path.join(HERE, 'static')), name='static')


@app.get('/')
def index():
    return FileResponse(os.path.join(HERE, 'static', 'index.html'), headers={'Cache-Control': 'no-cache'})


@app.get('/config.json')
def config():
    return {'bot': os.environ.get('BOT_USERNAME', ''), 'app': os.environ.get('APP_NAME', ''), 'dev': ALLOW_DEV, 'guests': GUESTS}


@app.get('/health')
def health():
    return {'ok': True, 'rooms': len(ROOMS)}


# ------------------------------------------------------------------ «Поділитися перемогою»: картинка для історії Telegram
SHARE_DIR = os.path.join(HERE, 'static', 'share')
SHARE_MAX = 600 * 1024           # байт
SHARE_TTL = 7 * 86400
SHARE_PER_HOUR = 10              # завантажень на гравця за годину
_share_hits = {}                 # uid -> [час, ...]


def share_cleanup():
    try:
        now = time.time()
        for f in os.listdir(SHARE_DIR):
            fp = os.path.join(SHARE_DIR, f)
            if re.fullmatch(r'[0-9a-f]{24}\.(png|jpg)', f) and now - os.path.getmtime(fp) > SHARE_TTL:
                os.remove(fp)
    except OSError:
        pass


@app.post('/share/upload')
async def share_upload(request: Request):
    who = verify_init(request.headers.get('x-init', ''))
    if who is None and ALLOW_DEV and request.headers.get('x-dev'):
        d = unquote(request.headers['x-dev'])
        who = ('dev_' + d, d)
    if who is None:
        return JSONResponse({'error': 'Немає доступу'}, status_code=403)
    ctype = (request.headers.get('content-type') or '').split(';')[0].strip().lower()
    if ctype not in ('image/png', 'image/jpeg'):
        return JSONResponse({'error': 'Потрібна картинка png або jpeg'}, status_code=415)
    try:
        if int(request.headers.get('content-length') or 0) > SHARE_MAX:
            return JSONResponse({'error': 'Картинка завелика'}, status_code=413)
    except ValueError:
        return JSONResponse({'error': 'Хибний запит'}, status_code=400)
    now = time.time()
    hits = [t for t in _share_hits.get(who[0], []) if now - t < 3600]
    if len(hits) >= SHARE_PER_HOUR:
        return JSONResponse({'error': 'Забагато спроб, спробуйте пізніше'}, status_code=429)
    hits.append(now)
    _share_hits[who[0]] = hits
    data = b''
    async for chunk in request.stream():
        data += chunk
        if len(data) > SHARE_MAX:
            return JSONResponse({'error': 'Картинка завелика'}, status_code=413)
    png = data.startswith(b'\x89PNG\r\n\x1a\n')
    jpg = data.startswith(b'\xff\xd8\xff')
    if len(data) < 100 or not ((ctype == 'image/png' and png) or (ctype == 'image/jpeg' and jpg)):
        return JSONResponse({'error': 'Це не картинка'}, status_code=415)
    os.makedirs(SHARE_DIR, exist_ok=True)
    share_cleanup()
    name = os.urandom(12).hex() + ('.png' if png else '.jpg')
    with open(os.path.join(SHARE_DIR, name), 'wb') as f:
        f.write(data)
    return {'url': '/static/share/' + name}


# ------------------------------------------------------------------ дані карт для клієнта
def catalog():
    packs = {k: {'god': v[0], 'name': v[1], 'theme': v[2] if len(v) > 2 else '',
                 'cards': [c['id'] for c in G.C.pack_list(k)]} for k, v in G.C.PACKS.items()}
    cards = {c['id']: {'name': c['name'], 'type': c['type'], 'cost': c['cost'], 'atk': c.get('atk'), 'hp': c.get('hp'),
                       'text': c.get('text', ''), 'pack': c['pack']} for c in G.C.CARDS}
    for t in G.C.TOKENS.values():
        cards[t['id']] = {'name': t['name'], 'type': 'creature', 'cost': 0, 'atk': t['atk'], 'hp': t['hp'],
                          'text': t.get('text', ''), 'pack': 'Т'}
    for c in G.REWARDS:
        cards[c['id']] = {'name': c['name'], 'type': c['type'], 'cost': c['cost'], 'atk': c.get('atk'), 'hp': c.get('hp'),
                          'text': c.get('text', ''), 'pack': c['pack'], 'god': c['god'], 'rarity': c['rarity']}
    rewards = {g: [c['id'] for c in G.REWARDS if c['god'] == g] for g in list(G.C.GODS) + [G.NEU]}
    gods = {g: {'power': v['power'], 'power_cost': v['power_cost'], 'power_text': v.get('power_text', '')}
            for g, v in G.C.GODS.items()}
    return {'packs': packs, 'cards': cards, 'gods': gods, 'rewards': rewards, 'deck': G.DECK, 'forge': forge.config()}


CATALOG = catalog()
CATALOGS = {l: I18R.localize_catalog(CATALOG, l) for l in I18N.LANGS}      # назви й тексти карт кожною мовою
for _l, _c in CATALOGS.items():      # класичні тексти (variants.py): клієнт підставляє їх гравцям із CLASSIC_UIDS
    _c['classic'] = {i: variants.text(_l, i) for i in variants.IDS}


@app.get('/catalog.json')
def get_catalog(lang: str = 'uk'):
    return JSONResponse(CATALOGS[I18N.norm(lang)], headers={'Cache-Control': 'no-cache'})


# ------------------------------------------------------------------ «Літопис» у SQLite
_SCHEMA_OK = False
_TX = None               # відкрита транзакція finish_match: db() усередині неї повертає те саме з'єднання


@contextlib.contextmanager
def tx():
    """Одна транзакція на кілька функцій, що самі викликають db(): або всі зміни, або жодної."""
    global _TX
    with db() as con:
        _TX = con
        try:
            yield con
        finally:
            _TX = None


@contextlib.contextmanager
def db():
    """`with db() as con:` — комміт (або відкат при помилці) і ОБОВ'ЯЗКОВЕ закриття з'єднання.
    Голий sqlite3 `with con:` лише коммітить, а не закриває: на Python 3.14 з'єднання накопичувались,
    і за кілька годин процес упирався в ліміт 1024 відкритих файлів (не відкривались ні база, ні картинки)."""
    global _SCHEMA_OK
    if _TX is not None:
        yield _TX
        return
    con = sqlite3.connect(DB, timeout=10)
    try:
        with con:
            if not _SCHEMA_OK:
                _schema(con)
                _SCHEMA_OK = True
            yield con
    finally:
        con.close()


def _schema(con):
    con.execute('CREATE TABLE IF NOT EXISTS games(ts REAL, room TEXT, p0 TEXT, p1 TEXT, g0 TEXT, g1 TEXT, winner INTEGER, turns INTEGER)')
    try:                    # gid — унікальний ID партії (код кімнати повторюється на реваншах)
        con.execute('ALTER TABLE games ADD COLUMN gid TEXT')
    except sqlite3.OperationalError:
        pass
    con.execute('CREATE UNIQUE INDEX IF NOT EXISTS games_gid ON games(gid)')
    con.execute('CREATE TABLE IF NOT EXISTS profile(uid TEXT PRIMARY KEY, wins INTEGER NOT NULL DEFAULT 0, streak INTEGER NOT NULL DEFAULT 0)')
    con.execute('CREATE TABLE IF NOT EXISTS coll(uid TEXT, card TEXT, why TEXT, ts REAL, opened INTEGER NOT NULL DEFAULT 0)')
    con.execute('CREATE TABLE IF NOT EXISTS foils(uid TEXT, card TEXT, why TEXT, ts REAL, opened INTEGER NOT NULL DEFAULT 0)')   # сяйливі версії карт
    quests.init_db(con)
    march.init_db(con)
    realm.init_db(con)
    con.execute('CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, uid TEXT, kind TEXT, text TEXT, ctx TEXT)')
    con.execute('CREATE TABLE IF NOT EXISTS players(uid TEXT PRIMARY KEY, name TEXT, first_seen REAL, last_seen REAL, visits INTEGER NOT NULL DEFAULT 0)')
    # запрошення друзів: rewarded 0 = чекає першої партії, 1 = скриню видано, 2 = зараховано без скрині (ліміт за день)
    # Кузня колод: іменовані колоди гравця (на сервері, щоб були на будь-якому пристрої)
    con.execute('CREATE TABLE IF NOT EXISTS decks(uid TEXT, name TEXT, god TEXT, cards TEXT, ts REAL, PRIMARY KEY(uid, name))')
    con.execute('CREATE TABLE IF NOT EXISTS referrals(uid TEXT PRIMARY KEY, ref_uid TEXT NOT NULL, ts REAL, rewarded INTEGER NOT NULL DEFAULT 0, rday TEXT)')
    metrics.init_db(con)
    try:                    # мова гравця: нею пишемо йому в Telegram
        con.execute('ALTER TABLE players ADD COLUMN lang TEXT')
    except sqlite3.OperationalError:
        pass


def seen(uid, name, src='', visit=True):
    """Запам'ятати гравця: ім'я, перший і останній вхід, звідки прийшов (src — лише першого разу, див. metrics.py).
    visit=False — перепідключилась схована вкладка: день активності не рахуємо. Повертає True, якщо гравця бачимо вперше."""
    try:
        now = time.time()
        with db() as con:
            new = con.execute('SELECT 1 FROM players WHERE uid=?', (uid,)).fetchone() is None
            con.execute('INSERT INTO players(uid, name, first_seen, last_seen, visits, src) VALUES (?,?,?,?,1,?) '
                        'ON CONFLICT(uid) DO UPDATE SET name=excluded.name, last_seen=excluded.last_seen, visits=visits+1',
                        (uid, name, now, now, src))
        if new or visit:
            active(uid)
        return new
    except Exception as e:
        print('seen error:', type(e).__name__, e, flush=True)
        return False


_today = ('', set())     # (день, хто вже відмічений): щоб не писати в базу на кожну дію


def active(uid):
    """Гравець сьогодні був у грі: один запис на добу."""
    global _today
    day = quests.today()
    if _today[0] != day:
        _today = (day, set())
    if uid in _today[1]:
        return
    try:
        with db() as con:
            metrics.note_day(con, uid, day)
        _today[1].add(uid)
    except sqlite3.Error as e:
        print('activity error:', type(e).__name__, e, flush=True)


# ------------------------------------------------------------------ запрошення друзів
REF_DAILY_MAX = 3        # скринь за запрошення на день (за київською датою) для одного запрошувача
REF_TOK = re.compile(r'^r(?:[0-9a-z]{1,16}|d_[0-9a-f]{1,80})$')
B36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def ref_token(uid):
    """Код запрошувача для посилання (Telegram start_param: лише A-Za-z0-9_-)."""
    if re.fullmatch(r'tg\d{1,18}', uid):
        n, d = int(uid[2:]), ''
        while True:
            n, r = divmod(n, 36)
            d = B36[r] + d
            if not n:
                return 'r' + d
    if ALLOW_DEV and uid.startswith('dev_'):
        return 'rd_' + uid[4:].encode('utf-8').hex()
    return ''


def ref_uid(tok):
    """Зворотнє перетворення; None, якщо код хибний."""
    try:
        if not isinstance(tok, str) or not REF_TOK.match(tok):
            return None
        if tok.startswith('rd_'):
            return 'dev_' + bytes.fromhex(tok[3:]).decode('utf-8') if ALLOW_DEV else None
        return 'tg' + str(int(tok[1:], 36))
    except Exception:
        return None


def known_ref(uid, tok):
    """uid запрошувача, якщо це справжній інший гравець; інакше None."""
    inv = ref_uid(tok)
    if not inv or inv == uid or inv == BOT_UID:
        return None
    with db() as con:
        return inv if con.execute('SELECT 1 FROM players WHERE uid=?', (inv,)).fetchone() else None


def note_referral(uid, tok):
    """Новий гравець прийшов за посиланням друга: запам'ятати (один раз, не себе)."""
    try:
        inv = known_ref(uid, tok)
        if not inv:
            return                 # запрошувача ми не знаємо — вигаданий код
        with db() as con:
            con.execute('INSERT OR IGNORE INTO referrals(uid, ref_uid, ts, rewarded) VALUES (?,?,?,0)', (uid, inv, time.time()))
    except Exception as e:
        print('referral error:', type(e).__name__, e, flush=True)


def referral_end(room, m):
    """Запрошений зіграв першу партію → скриня запрошувачу (до REF_DAILY_MAX на київську добу). Повертає uid запрошувачів зі скринею."""
    if getattr(m, 'conceded', None) is not None and m.g.turn <= 2:
        return []                  # здався на самому початку — не рахуємо
    got = []
    with db() as con:
        for s in room.seats:
            uid = s['uid']
            if uid == BOT_UID:
                continue
            row = con.execute('SELECT ref_uid FROM referrals WHERE uid=? AND rewarded=0', (uid,)).fetchone()
            if not row:
                continue
            inv, day = row[0], quests.today()
            n = con.execute('SELECT COUNT(*) FROM referrals WHERE ref_uid=? AND rewarded=1 AND rday=?', (inv, day)).fetchone()[0]
            if n >= REF_DAILY_MAX:
                con.execute('UPDATE referrals SET rewarded=2, rday=? WHERE uid=?', (day, uid))
                continue
            con.execute('UPDATE referrals SET rewarded=1, rday=? WHERE uid=?', (day, uid))
            gods = [r[0] for r in con.execute('SELECT g0 FROM games WHERE p0=? UNION ALL SELECT g1 FROM games WHERE p1=?', (inv, inv))]
            god = random.choice(gods) if gods else random.choice(list(G.C.GODS))
            draw_reward(con, inv, god, 'Твій друг зіграв першу партію')
            got.append(inv)
        for inv in {r[0] for r in [con.execute('SELECT ref_uid FROM referrals WHERE uid=?', (s['uid'],)).fetchone()
                                   for s in room.seats if s['uid'] != BOT_UID] if r}:
            ref_card(con, inv)
    return got


REF_CARD_FRIENDS = 3


def ref_card_id():
    return next((c['id'] for c in G.REWARDS if c.get('ref_only')), None)


def ref_card(con, inv):
    """3 друзі зіграли першу партію → унікальна карта (один раз)."""
    cid = ref_card_id()
    n = con.execute('SELECT COUNT(*) FROM referrals WHERE ref_uid=? AND rewarded IN (1,2)', (inv,)).fetchone()[0]
    if cid and n >= REF_CARD_FRIENDS and cid not in owned(con, inv):
        con.execute('INSERT INTO coll(uid, card, why, ts, opened) VALUES (?,?,?,?,0)', (inv, cid, '3 друзі приєдналися — унікальна карта', time.time()))


async def notify_referral(invs):
    """Якщо запрошувач зараз у грі — одразу показати сповіщення й оновити профіль (скриня відкриється в лобі)."""
    for inv in invs:
        for r in list(ROOMS.values()):
            if r.socks.get(inv):
                for w in list(r.socks[inv]):
                    await send(w, {'t': 'refnote', 'msg': I18R.tr_msg(wlang(w), 'Твій друг зіграв першу партію — ось скриня!')})
                await push(r)
                break


def is_admin(uid):
    return uid in ADMINS or (ALLOW_DEV and uid.startswith('dev_'))


# ------------------------------------------------------------------ нагороди: скрині за перемоги
CHEST_EVERY = 3          # кожна 3-тя перемога (не обов'язково поспіль)
STREAK_WIN = 3           # 3 перемоги поспіль — ще одна скриня
STREAK_LOSE = 3          # 3 поразки поспіль — утішна скриня, серія обнуляється
RARITY_W = {'З': 5, 'Р': 3, 'Л': 1}   # вага кожної карти: звичайні частіше, легендарні рідко
DECK_LIMIT = {'Л': G.DECK['leg']}    # у колоді: легендарних (★★) і інших нагород — за режимом G.DECK_MODE
DECK_MAX_OTHER = G.DECK['other']


BOT_UID, BOT_NAME = 'bot', "Комп'ютер"
BOT_CHEST_EVERY = 5      # скриня за кожну 5-ту перемогу над комп'ютером (менше, ніж у грі з людиною)
_bot_col = False


def ensure_bot_col(con):
    global _bot_col
    if not _bot_col:
        try:
            con.execute('ALTER TABLE profile ADD COLUMN bot_wins INTEGER NOT NULL DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        _bot_col = True


def credit(con, uid):
    """Скільки завдань гравець виконав і скільком друзям допоміг за весь час: кожне рахується як +1 перемога до скрині."""
    try:
        return (con.execute('SELECT COUNT(*) FROM quests WHERE uid=? AND done=1', (uid,)).fetchone()[0]
                + con.execute('SELECT COUNT(*) FROM march_aid WHERE helper=? AND won=1', (uid,)).fetchone()[0])
    except sqlite3.OperationalError:
        return 0


def is_bot_room(room):
    return any(s['uid'] == BOT_UID for s in room.seats)


def human_uid(room):
    return next(s['uid'] for s in room.seats if s['uid'] != BOT_UID)


def bot_deck(room):
    """Колода комп'ютера: інший бог, знамена не перетинаються з людськими."""
    if room.realm:
        try:
            with db() as con:
                f = json.loads(realm.siege(con, room.realm)['garrison'])
        except ValueError:          # облогу вже закінчено: звичайний суперник
            f = None
        if f:                       # колода власника або, якщо її немає, зібрана для його бога
            return {'god': f['god'], 'packs': [], 'cards': f['cards'] or forge.autofill(f['god'])}
    if room.march or room.aid:      # гарнізон ділянки: бог відомий, може збігатися з богом гравця
        with db() as con:
            god = (march.aid_info(con, room.aid, human_uid(room), list(G.C.GODS), quests.today()) if room.aid
                   else march.foe(con, room.march, list(G.C.GODS), quests.today()))['god']
        if room.mode == 'forge':
            return {'god': god, 'packs': [], 'cards': forge.autofill(god)}
        packs = random.sample(G.packs_of(god), G.DECK['packs'])
        return {'god': god, 'packs': packs, 'cards': random.sample(G.deck_cards(packs), G.DECK_SIZE)}
    human = [s['deck'] for s in room.seats if s['uid'] != BOT_UID and s.get('deck')]
    if room.mode == 'forge':        # Кузня колод: будь-який інший бог і розумно зібрана колода з 30 карт
        gods = [g for g in G.C.GODS if g not in {d['god'] for d in human}] or list(G.C.GODS)
        god = random.choice(gods)
        return {'god': god, 'packs': [], 'cards': forge.autofill(god)}
    taken_g = {d['god'] for d in human}
    taken_p = {p for d in human for p in d['packs']}
    import itertools
    opts = []
    for god in G.C.GODS:
        if god in taken_g:
            continue
        pool = [p for p in G.packs_of(god) + G.neutral_packs() if p not in taken_p]
        opts += [(god, list(c)) for c in itertools.combinations(pool, G.DECK['packs']) if G.deck_ok(god, list(c))]
    god, packs = random.choice(opts)
    return {'god': god, 'packs': packs, 'cards': random.sample(G.deck_cards(packs), G.DECK_SIZE)}


def owned(con, uid):
    return {r[0] for r in con.execute('SELECT card FROM coll WHERE uid=? AND card IS NOT NULL', (uid,))}


FOIL_EVERY = 10          # сяйлива карта за кожну 10-ту перемогу над людиною (поки безкоштовно, без магазину)


def my_foils(con, uid):
    return {r[0] for r in con.execute('SELECT card FROM foils WHERE uid=?', (uid,))}


def draw_foil(con, uid, god, why, rng=random):
    """Сяйлива версія карти, яку гравець уже має: нагорода його бога / нейтральна або базова карта його бога."""
    have, fo = owned(con, uid), my_foils(con, uid)
    pool = [c['id'] for c in G.REWARDS if c['id'] in have and c['god'] in (god, G.NEU) and c['id'] not in fo]
    pool += [c['id'] for c in G.C.CARDS if c['god'] == god and c['id'] not in fo and c['id'] not in pool]
    if pool:
        con.execute('INSERT INTO foils(uid, card, why, ts, opened) VALUES (?,?,?,?,0)', (uid, rng.choice(pool), why, time.time()))


def draw_reward(con, uid, god, why, rng=random):
    have = owned(con, uid)
    pool = [c for c in G.REWARDS if c['id'] not in have and not c.get('ref_only')]      # будь-якого бога (14.12: не залежить від бога партії); карта за друзів — окремо
    card = rng.choices(pool, weights=[RARITY_W[c['rarity']] for c in pool])[0]['id'] if pool else None
    con.execute('INSERT INTO coll(uid, card, why, ts, opened) VALUES (?,?,?,?,0)', (uid, card, why, time.time()))


def award(room, m):
    """Після партії: оновити перемоги/серії обох гравців і видати скрині."""
    if is_bot_room(room):          # гра з комп'ютером: окремий лічильник, серії не чіпаємо
        with db() as con:
            ensure_bot_col(con)
            for i, s in enumerate(room.seats):
                if s['uid'] == BOT_UID or m.winner != i:
                    continue
                con.execute('INSERT INTO profile(uid) VALUES (?) ON CONFLICT(uid) DO NOTHING', (s['uid'],))
                con.execute('UPDATE profile SET bot_wins = bot_wins + 1 WHERE uid=?', (s['uid'],))
                bw = con.execute('SELECT bot_wins FROM profile WHERE uid=?', (s['uid'],)).fetchone()[0]
                if bw % BOT_CHEST_EVERY == 0:
                    draw_reward(con, s['uid'], m.players[i].god, f"{bw}-та перемога над комп'ютером")
        return
    if all(is_guest(s['uid']) for s in room.seats):
        return                     # гість проти гостя: без скринь і сяйливих карт (захист від гри самому з собою у двох вкладках)
    with db() as con:
        for i in range(2):
            uid, god = room.seats[i]['uid'], m.players[i].god
            row = con.execute('SELECT wins, streak FROM profile WHERE uid=?', (uid,)).fetchone() or (0, 0)
            wins, streak = row
            cr = credit(con, uid)
            whys = []
            if m.winner == i:
                wins += 1
                streak = streak + 1 if streak > 0 else 1
                if (wins + cr) % CHEST_EVERY == 0:
                    whys.append(f'{wins}-та перемога' if not cr else 'Скриня за перемоги й завдання')
                if streak % STREAK_WIN == 0:
                    whys.append(f"{streak} {'перемоги' if streak % 10 in (2, 3, 4) and streak % 100 not in (12, 13, 14) else 'перемог'} поспіль")
            elif m.winner == 1 - i:
                streak = streak - 1 if streak < 0 else -1
                if streak <= -STREAK_LOSE:
                    whys.append(f'{STREAK_LOSE} поразки поспіль — утішна скриня')
                    streak = 0
            con.execute('INSERT INTO profile(uid, wins, streak) VALUES (?,?,?) '
                        'ON CONFLICT(uid) DO UPDATE SET wins=excluded.wins, streak=excluded.streak', (uid, wins, streak))
            for why in whys:
                draw_reward(con, uid, god, why)
            if m.winner == i and wins % FOIL_EVERY == 0:
                draw_foil(con, uid, god, f'{wins}-та перемога — сяйлива карта')


def profile(uid, lang='uk'):
    try:
        with db() as con:
            ensure_bot_col(con)
            wins, streak, bw = con.execute('SELECT wins, streak, bot_wins FROM profile WHERE uid=?', (uid,)).fetchone() or (0, 0, 0)
            cr = credit(con, uid)
            rows = con.execute('SELECT rowid, card, why, opened FROM coll WHERE uid=? ORDER BY rowid', (uid,)).fetchall()
            frows = con.execute('SELECT rowid, card, why, opened FROM foils WHERE uid=? ORDER BY rowid', (uid,)).fetchall()
            friends = con.execute('SELECT COUNT(*) FROM referrals WHERE ref_uid=? AND rewarded IN (1,2)', (uid,)).fetchone()[0]
        return {'classic': variants.is_classic(uid), 'friends': friends, 'ref_card': ref_card_id(), 'ref_need': REF_CARD_FRIENDS, 'ref': ref_token(uid), 'wins': wins, 'streak': streak, 'next': CHEST_EVERY - (wins + cr) % CHEST_EVERY,
                'bot_wins': bw, 'bot_next': BOT_CHEST_EVERY - bw % BOT_CHEST_EVERY,
                'coll': [r[1] for r in rows if r[1]],
                'foils': [r[1] for r in frows],
                'new': [{'id': r[0], 'card': r[1], 'why': I18R.tr_msg(lang, r[2])} for r in rows if not r[3]]
                       + [{'id': 'f%d' % r[0], 'card': r[1], 'why': I18R.tr_msg(lang, r[2]), 'foil': True} for r in frows if not r[3]],
                'quests': my_quests(uid, lang), 'decks': my_decks(uid)}
    except Exception as e:
        print('profile error:', type(e).__name__, e, flush=True)
        return {'classic': variants.is_classic(uid), 'friends': 0, 'ref': ref_token(uid), 'wins': 0, 'streak': 0, 'next': CHEST_EVERY, 'coll': [], 'new': [], 'quests': []}


DECKS_MAX, DECK_NAME_MAX = 3, 30


def my_decks(uid):
    try:
        with db() as con:
            rows = con.execute('SELECT name, god, cards FROM decks WHERE uid=? ORDER BY ts DESC', (uid,)).fetchall()
        return [{'name': n, 'god': g, 'cards': json.loads(c)} for n, g, c in rows]
    except Exception as e:
        print('decks error:', type(e).__name__, e, flush=True)
        return []


def deck_save(uid, name, god, cards):
    name = ' '.join(str(name or '').split())[:DECK_NAME_MAX]
    if not name:
        raise ValueError('Введіть назву колоди')
    if not isinstance(god, str) or god not in G.C.GODS:
        raise ValueError('Спершу оберіть бога')
    if not isinstance(cards, list) or not cards or len(cards) > forge.SIZE or any(not isinstance(c, str) or c not in G.BYID for c in cards):
        raise ValueError('Колода порожня або має зайві карти')
    with db() as con:
        new = con.execute('SELECT 1 FROM decks WHERE uid=? AND name=?', (uid, name)).fetchone() is None
        if new and con.execute('SELECT COUNT(*) FROM decks WHERE uid=?', (uid,)).fetchone()[0] >= DECKS_MAX:
            raise ValueError('Можна зберегти не більше 3 колод — видаліть зайву')
        con.execute('INSERT INTO decks(uid, name, god, cards, ts) VALUES (?,?,?,?,?) '
                    'ON CONFLICT(uid, name) DO UPDATE SET god=excluded.god, cards=excluded.cards, ts=excluded.ts',
                    (uid, name, god, json.dumps(cards, ensure_ascii=False), time.time()))


def deck_del(uid, name):
    with db() as con:
        con.execute('DELETE FROM decks WHERE uid=? AND name=?', (uid, str(name or '')))


def my_quests(uid, lang='uk'):
    try:
        with db() as con:
            return quests.todays(con, uid, list(G.C.GODS), lang)
    except Exception as e:
        print('quests error:', type(e).__name__, e, flush=True)
        return []


def quest_end(room, m):
    """Після партії зарахувати щоденні завдання обом людям (і в грі з комп'ютером); виконане = +1 до скрині."""
    room.qnew = {}
    with db() as con:
        for i, s in enumerate(room.seats):
            uid = s['uid']
            if uid == BOT_UID:
                continue
            before = credit(con, uid)
            fin = quests.apply(con, uid, m.players[i].god, quests.match_stats(m, i), list(G.C.GODS))
            if not fin:
                continue
            room.qnew[uid] = fin
            row = con.execute('SELECT wins FROM profile WHERE uid=?', (uid,)).fetchone()
            wins = row[0] if row else 0
            for n in range(before + 1, credit(con, uid) + 1):
                if (wins + n) % CHEST_EVERY == 0:
                    draw_reward(con, uid, m.players[i].god, 'Нагорода за щоденні завдання')


def mark_opened(uid, ids):
    with db() as con:
        ids = [str(i) for i in ids][:200]
        con.executemany('UPDATE coll SET opened=1 WHERE uid=? AND rowid=?', [(uid, int(i)) for i in ids if i.isdigit()])
        con.executemany('UPDATE foils SET opened=1 WHERE uid=? AND rowid=?', [(uid, int(i[1:])) for i in ids if i[:1] == 'f' and i[1:].isdigit()])


def history(uid, limit=40):
    """Останні партії гравця: дата, суперник, боги, результат, кількість ходів."""
    with db() as con:
        names = dict(con.execute('SELECT uid, name FROM players').fetchall())
        rows = con.execute('SELECT ts, p0, p1, g0, g1, winner, turns FROM games WHERE p0=? OR p1=? ORDER BY ts DESC LIMIT ?',
                           (uid, uid, limit)).fetchall()
    out = []
    for ts, p0, p1, g0, g1, w, turns in rows:
        me = 0 if p0 == uid else 1
        opp = (p1, p0)[me]
        out.append({'ts': ts, 'opp': BOT_NAME if opp == BOT_UID else names.get(opp, 'Гравець'), 'bot': opp == BOT_UID,
                    'god': (g0, g1)[me], 'opp_god': (g1, g0)[me], 'res': 'win' if w == me else 'draw' if w not in (0, 1) else 'loss',
                    'turns': turns})
    return out


def record(room, m):
    with db() as con:
        a, b = m.players
        con.execute('INSERT INTO games(ts, room, p0, p1, g0, g1, winner, turns, gid) VALUES (?,?,?,?,?,?,?,?,?)',
                    (time.time(), room.code, room.seats[0]['uid'], room.seats[1]['uid'], a.god, b.god, m.winner, m.g.turn,
                     getattr(m, 'gid', None)))


def chronicle(room):
    """Рахунок у кімнаті між цими двома гравцями."""
    try:
        u0, u1 = room.seats[0]['uid'], room.seats[1]['uid']
        with db() as con:
            rows = con.execute('SELECT p0,p1,winner FROM games WHERE (p0=? AND p1=?) OR (p0=? AND p1=?)', (u0, u1, u1, u0)).fetchall()
        w = {u0: 0, u1: 0}
        for p0, p1, win in rows:
            if win in (0, 1):
                w[[p0, p1][win]] = w.get([p0, p1][win], 0) + 1
        return [w.get(u0, 0), w.get(u1, 0)]
    except Exception:
        return [0, 0]


# ------------------------------------------------------------------ автентифікація Telegram
def verify_init(init_data):
    """Перевірка підпису initData з Telegram WebApp. Повертає (uid, ім'я) або None."""
    if not init_data or not BOT_TOKEN:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        h = pairs.pop('hash', '')
        dcs = '\n'.join(f'{k}={v}' for k, v in sorted(pairs.items()))
        secret = hmac.new(b'WebAppData', BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, h):
            return None
        if time.time() - int(pairs.get('auth_date', '0')) > 7 * 86400:
            return None
        u = json.loads(pairs.get('user', '{}'))
        name = (u.get('first_name') or '') + ((' ' + u['last_name']) if u.get('last_name') else '')
        return 'tg' + str(u['id']), name.strip() or 'Гравець'
    except Exception:
        return None


# ------------------------------------------------------------------ гості (браузер без Telegram)
GUEST_TOK = re.compile(r'^([A-Za-z0-9_-]{22})\.([0-9a-f]{32})$')
GUEST_NEW = {}           # ip -> [час видачі токенів за останню годину]


def is_guest(uid):
    return isinstance(uid, str) and uid.startswith('gw')


def guest_sig(rnd):
    return hmac.new(GUEST_KEY, rnd.encode(), hashlib.sha256).hexdigest()[:32]


def guest_token():
    rnd = secrets.token_urlsafe(16)[:22]
    return rnd + '.' + guest_sig(rnd)


def guest_name(name, uid):
    """Ім'я гостя: без керівних символів і зайвих пробілів, до 20 символів."""
    name = re.sub(r'[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u206f]', '', str(name or ''))
    name = re.sub(r'\s+', ' ', name).strip()[:20].strip()
    return name or 'Guest-' + uid[-4:].upper()


def verify_guest(tok, name):
    """Повертає (uid, ім'я) для підписаного токена гостя або None."""
    if not GUESTS or not isinstance(tok, str):
        return None
    mt = GUEST_TOK.match(tok)
    if not mt or not hmac.compare_digest(guest_sig(mt.group(1)), mt.group(2)):
        return None
    uid = 'gw' + hashlib.sha256(tok.encode()).hexdigest()[:24]
    return uid, guest_name(name, uid)


@app.post('/guest')
async def guest_new(request: Request):
    """Видати новий токен гостя (ліміт на IP)."""
    if not GUESTS:
        return JSONResponse({'error': 'off'}, status_code=403)
    ip = request.headers.get('cf-connecting-ip') or (request.client.host if request.client else '?')
    now = time.time()
    for k in [k for k, v in GUEST_NEW.items() if not v or now - v[-1] > 3600]:
        GUEST_NEW.pop(k, None)
    recent = [t for t in GUEST_NEW.get(ip, []) if now - t < 3600]
    if len(recent) >= GUEST_PER_HOUR:
        return JSONResponse({'error': 'limit'}, status_code=429)
    GUEST_NEW[ip] = recent + [now]
    return {'token': guest_token()}


# ------------------------------------------------------------------ кімнати
class Room:
    def __init__(self, code):
        self.code = code
        self.seats = []          # [{'uid','name','deck':None|{...},'ready':bool}]
        self.match = None
        self.lock = asyncio.Lock()   # команди й ходи бота в цій кімнаті — по черзі; сусідні кімнати не чекають
        self.socks = {}          # uid -> set(WebSocket)
        self.rematch = set()
        self.mode = 'znamena'    # режим кімнати: 'znamena' (бог + знамена) або 'forge' (Кузня колод); міняє той, хто створив кімнату
        self.qnew = {}           # uid -> назви завдань, виконаних у щойно завершеній партії
        self.ver = 0             # версія стану: росте з кожною зміною партії; команда зі старою версією відхиляється
        self.march = None        # uid гравця, чия облога зараз у цій кімнаті (див. march_cmd)
        self.realm = None        # номер облоги спільного краю, за яку тут б'ються (див. realm_cmd)
        self.acted = time.time()     # остання дія в партії
        self.aid = None          # код заклику, якщо тут б'ється підмога другові
        self.emo_t = {}          # uid -> час останньої емоції (ліміт 1 на 3 с)
        self.created = time.time()
        self.touched = time.time()

    def seat_of(self, uid):
        for i, s in enumerate(self.seats):
            if s['uid'] == uid:
                return i
        return None


ROOMS = {}


def new_code():
    while True:
        c = ''.join(random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
        if c not in ROOMS:
            return c


def lobby_view(room, uid, lang='uk'):
    seat = room.seat_of(uid)
    forge_mode = room.mode == 'forge'          # у Кузні боги й карти можуть повторюватись
    taken_gods = [] if forge_mode else [s['deck']['god'] for s in room.seats if s.get('deck')]
    taken_packs = [] if forge_mode else [p for s in room.seats if s.get('deck') for p in s['deck']['packs']]
    return {'t': 'lobby', 'code': room.code, 'you': seat, 'mode': room.mode, 'host': 0,
            'seats': [{'name': s['name'], 'ready': bool(s.get('deck')),
                       'god': s['deck']['god'] if s.get('deck') else None,
                       'packs': s['deck']['packs'] if s.get('deck') else None,
                       'online': s['uid'] == BOT_UID or bool(room.socks.get(s['uid'])), 'bot': s['uid'] == BOT_UID}
                      for s in room.seats],
            'taken_gods': taken_gods, 'taken_packs': taken_packs,
            'score': chronicle(room) if len(room.seats) == 2 else [0, 0],
            'march': 'aid' if room.aid else 'siege' if room.march else None,       # бій «Походу»: гравець обирає колоду проти гарнізону
            'in_match': room.match is not None, 'prof': profile(uid, lang)}


def wlang(ws):
    """Мова сокета (ws.state.lang ставиться при підключенні з ?lang= або повідомленням {t:'lang'})."""
    return getattr(ws.state, 'lang', 'uk')


OUT_MAX = 100            # стільки повідомлень може чекати один сокет; більше — зв'язок завис, закриваємо (клієнт під'єднається знову)


async def send(ws, msg):
    """Поставити повідомлення в чергу сокета. Ніколи не чекає мережу: повільний гравець не затримує ні суперника, ні інші кімнати.
    Текст готується одразу, тому це знімок стану; порядок тримає один писар на сокет."""
    if getattr(ws.state, 'dead', False):
        return
    q = getattr(ws.state, 'outbox', None)
    if q is None:
        q = ws.state.outbox = asyncio.Queue()
        ws.state.writer = asyncio.create_task(_writer(ws, q))
    if q.qsize() >= OUT_MAX:
        ws.state.dead = True
        ws.state.writer.cancel()
        ws.state.closer = asyncio.create_task(_hang_up(ws))
        return
    q.put_nowait(json.dumps(msg, ensure_ascii=False))


async def _writer(ws, q):
    while True:
        text = await q.get()
        try:
            await ws.send_text(text)
        except Exception:
            pass
        finally:
            q.task_done()


async def _hang_up(ws):
    try:
        await asyncio.wait_for(ws.close(), 5)
    except Exception:
        pass


async def drain(ws, limit=5):
    """Дочекатися, поки черга сокета дійде (перед закриттям)."""
    q = getattr(ws.state, 'outbox', None)
    if q is not None:
        try:
            await asyncio.wait_for(q.join(), limit)
        except asyncio.TimeoutError:
            pass


def stop_writer(ws):
    ws.state.dead = True
    w = getattr(ws.state, 'writer', None)
    if w:
        w.cancel()


async def refuse(ws, msg):
    """Відмовити в підключенні: показати причину й закрити сокет."""
    await send(ws, msg)
    await drain(ws)
    stop_writer(ws)
    await _hang_up(ws)


async def push(room):
    """Розіслати кожному його подання стану."""
    for s_i, s in enumerate(room.seats):
        for ws in list(room.socks.get(s['uid'], ())):
            lang = wlang(ws)
            if room.match:
                v = room.match.view(s_i)
                v['t'] = 'state'
                v['code'] = room.code
                v['score'] = chronicle(room)
                v['rematch'] = [room.seats[i]['uid'] in room.rematch for i in range(2)]
                v['prof'] = profile(s['uid'], lang)
                v['mode'] = room.mode
                v['qnew'] = room.qnew.get(s['uid'], [])
                v['ver'] = room.ver
                v['realm'] = getattr(room.match, 'realm', None) and {**room.match.realm, 'mine': room.match.attacker == s['uid']}      # підсумок облоги після бою за землю в спільному краю
                v['march'] = getattr(room.match, 'march', None)      # підсумок облоги після бою «Походу»
                await send(ws, I18R.localize_view(v, lang))
            else:
                await send(ws, I18R.localize_lobby({**lobby_view(room, s['uid'], lang), 'realm': room.realm}, lang))


def seat_foils(room):
    try:
        with db() as con:
            return [my_foils(con, s['uid']) if s['uid'] != BOT_UID else set() for s in room.seats]
    except Exception as e:
        print('foils error:', type(e).__name__, e, flush=True)
        return [set(), set()]


BOT_LEVELS = ((5, 0), (10, 1))   # менше 5 партій — легкий бот, менше 10 — простий, далі — сильний


def games_played(uid):
    try:
        with db() as con:
            return con.execute('SELECT COUNT(*) FROM games WHERE p0=? OR p1=?', (uid, uid)).fetchone()[0]
    except Exception as e:
        print('games count error:', type(e).__name__, e, flush=True)
        return 99


def bot_level(uid):
    n = games_played(uid)
    return next((lv for lim, lv in BOT_LEVELS if n < lim), 2)


def march_live(uid):
    """(gid розпочатого бою походу, кімната, де він іде). Кімнати немає — бій обірвав перезапуск сервера."""
    with db() as con:
        return _live(march.open_battle(con, uid))


def aid_live(uid):
    """Те саме для бою, у якому uid допомагає другові. Обірваний перезапуском бій одразу скасовує."""
    with db() as con:
        gid = march.aid_open(con, uid)
    gid, room = _live(gid)
    if gid and not room:
        with db() as con:
            march.aid_void(con, gid)
        gid = None
    return gid, room


def _live(gid):
    room = next((r for r in ROOMS.values() if r.match and getattr(r.match, 'gid', None) == gid), None) if gid else None
    if room and room.match.phase == 'over' and finish_match(room, room.match):
        return None, None                  # партію дограно, а запис тоді не вдався — щойно дописали
    return gid, room


def march_view(uid, **extra):
    """Повідомлення для екрана карти. state = None, якщо похід ще не почато."""
    live, aid = march_live(uid)[1], aid_live(uid)[1]
    with db() as con:
        st = march.state(con, uid, list(G.C.GODS), quests.today())
    return {'t': 'march', 'state': st, 'battle': live.code if live else None, 'aid_battle': aid.code if aid else None, 'games_left': max(0, MARCH_GAMES - games_played(uid)), **extra}


async def march_cmd(room, uid, msg, ws):
    """Команди «Походу»: {t:'march', a: state|begin|siege|leave|fight|giveup|tribute|call|aidinfo|aid}. Відповідь — оновлена карта."""
    if not MARCH:
        raise ValueError('«Похід» ще не відкрито')
    a, gods, day, extra = msg.get('a'), list(G.C.GODS), quests.today(), {}
    if a not in ('state', 'aidinfo', 'aid', 'giveup') and games_played(uid) < MARCH_GAMES:     # допомогти другові може й новачок
        raise ValueError(f'«Похід» відкриється після {MARCH_GAMES} партій')
    if a == 'begin':
        with db() as con:
            march.begin(con, uid, msg.get('patron'), gods, day)
    elif a == 'siege':
        q, r = msg.get('q'), msg.get('r')
        if type(q) is not int or type(r) is not int:
            raise ValueError('Такої ділянки немає')
        with db() as con:
            march.besiege(con, uid, q, r, gods, day)
    elif a == 'leave':
        if march_live(uid)[1]:
            raise ValueError('Спершу закінчи розпочатий бій')
        with db() as con:
            march.leave(con, uid)
        for r in list(ROOMS.values()):         # кімната, де гравець уже обирав колоду, знову звичайна
            if r.march == uid and not r.match:
                march_over(r)
                await push(r)
    elif a == 'tribute':
        with tx() as con:
            extra['got'] = march.tribute(con, uid, gods, day)
            patron = con.execute('SELECT patron FROM march WHERE uid=?', (uid,)).fetchone()[0]
            for _ in range(extra['got']['chests']):
                draw_reward(con, uid, patron, 'Данина з володінь')
    elif a == 'call':
        with db() as con:
            extra['call'] = march.call(con, uid)
    elif a == 'aidinfo':
        aid_live(uid)
        with db() as con:
            f = march.aid_info(con, msg.get('code'), uid, gods, day)
            name = con.execute('SELECT name FROM players WHERE uid=?', (f['owner'],)).fetchone()
        extra['aid'] = {'name': name[0] if name else 'Гравець', 'god': f['god'], 'kind': f['kind']}
    elif a == 'giveup':                    # здатися в бою, який лишився в іншій кімнаті (тут немає await, тому її хід не перерветься посередині)
        live = (aid_live if msg.get('aid') else march_live)(uid)[1]
        if live:
            live.match.concede(live.seat_of(uid))
            after_action(live)
            await push(live)
    elif a in ('fight', 'aid'):
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
        if any(s['uid'] not in (uid, BOT_UID) for s in room.seats):
            raise ValueError('У кімнаті вже двоє')
        if (aid_live if a == 'aid' else march_live)(uid)[1]:
            raise ValueError('Спершу закінчи розпочатий бій')
        with db() as con:                      # облога має тривати
            march.aid_info(con, msg.get('code'), uid, gods, day) if a == 'aid' else march.foe(con, uid, gods, day)
        room.realm = None
        room.march, room.aid = (None, str(msg['code'])) if a == 'aid' else (uid, None)
        room.match = None
        room.seats = [{**s, 'deck': None} for s in room.seats if s['uid'] == uid] + [{'uid': BOT_UID, 'name': BOT_NAME, 'deck': None}]
        await push(room)                       # далі гравець обирає колоду, як у звичайній партії
    elif a != 'state':
        raise ValueError('Невідома дія')
    await send(ws, march_view(uid, **extra))
    if a == 'tribute' and extra['got']['chests']:
        await push(room)                       # нова скриня видна одразу


def aid_reward(con, uid, god):
    """Допоміг другові взяти бій: +1 до скрині, як за щоденне завдання (рахує credit)."""
    row = con.execute('SELECT wins FROM profile WHERE uid=?', (uid,)).fetchone()
    if ((row[0] if row else 0) + credit(con, uid)) % CHEST_EVERY == 0:
        draw_reward(con, uid, god, 'Нагорода за допомогу другові')


async def notify_aid(res, name, won):
    """Власник облоги зараз у грі — одразу показати, хто прийшов на підмогу."""
    for r in list(ROOMS.values()):
        for w in list(r.socks.get(res['owner'], ())):
            await send(w, {'t': 'marchaid', 'name': name, 'won': won, 'siege': res['siege'], 'q': res['q'], 'r': res['r']})


# ------------------------------------------------------------------ спільний край
# повідомлення в Telegram — мовою, якою гравець востаннє грав
TG_TEXT = {
    'call': {'uk': '⚔️ На тебе напали! {n} облягає твою землю у «Війні за землі». Маєш 24 години, щоб прийти на бій. Не прийдеш — за тебе битиметься бот твоєю колодою.',
             'en': '⚔️ You are under attack! {n} is besieging your land in War for the Lands. You have 24 hours to come to battle. If you don’t, a bot will fight with your deck.',
             'ru': '⚔️ На тебя напали! {n} осаждает твою землю в «Войне за земли». У тебя 24 часа, чтобы прийти на бой. Не придёшь — за тебя сразится бот твоей колодой.'},
    'lost': {'uk': '🏴 Твою ділянку захопили, поки тебе не було. Добу її можна відбити однією перемогою.',
             'en': '🏴 Your land was taken while you were away. For 24 hours one win takes it back.',
             'ru': '🏴 Твою землю захватили, пока тебя не было. Сутки её можно отбить одной победой.'},
    'held': {'uk': '🛡 Бот відстояв твою ділянку.', 'en': '🛡 The bot held your land.', 'ru': '🛡 Бот отстоял твою землю.'},
    'open': {'uk': 'Відкрити гру Війна за землі', 'en': 'Open War for the Lands', 'ru': 'Открыть игру Война за земли'}}


def save_lang(uid, lang):
    try:
        with db() as con:
            con.execute('UPDATE players SET lang=? WHERE uid=? AND lang IS NOT ?', (lang, uid, lang))
    except Exception as e:
        print('lang error:', type(e).__name__, flush=True)


def tg_message(uid, key, name=''):
    """Текст і кнопка «Відкрити гру» мовою гравця."""
    with db() as con:
        row = con.execute('SELECT lang FROM players WHERE uid=?', (uid,)).fetchone()
    lang = row[0] if row and row[0] in ('uk', 'en', 'ru') else 'uk'
    out, url = {'text': TG_TEXT[key][lang].format(n=name)}, os.environ.get('WEBAPP_URL', '').strip()
    if url.startswith('https://'):
        out['reply_markup'] = {'inline_keyboard': [[{'text': TG_TEXT['open'][lang], 'web_app': {'url': url}}]]}
    return out


def tg_send(uid, msg):
    """Повідомлення від бота гри. Працює в окремому потоці; збій нічого не ламає, адреси з токеном не друкуємо."""
    if not BOT_TOKEN or not re.fullmatch(r'tg\d{1,18}', uid):
        return
    try:
        body = json.dumps({'chat_id': int(uid[2:]), **msg}).encode()
        urllib.request.urlopen(urllib.request.Request(f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage', body, {'Content-Type': 'application/json'}), timeout=10).close()
    except Exception as e:
        print('telegram error:', type(e).__name__, flush=True)


def realm_battles(uid):
    """[(облога, кімната)] розпочатих боїв гравця. Обірвані перезапуском скасовує."""
    with db() as con:
        rows = realm.open_battles(con, uid)
    out = []
    for sid, gid in rows:
        g, live = _live(gid)
        if live:
            out.append((sid, live))
        elif g:
            with db() as con:
                realm.void(con, g)
    return out


def realm_calls(uid):
    """Скільки викликів чекає на гравця: число на кнопці «Війна за землі»."""
    if not REALM:
        return 0
    with db() as con:
        return con.execute("SELECT COUNT(*) FROM r_siege WHERE defender=? AND state='on' AND answer_by>?", (uid, time.time())).fetchone()[0]


def realm_room(sid):
    """Кімната, де за цю облогу вже чекає людина."""
    return next((r for r in ROOMS.values() if r.realm == sid and not is_bot_room(r) and any(r.socks.values())), None)


def _waits(m, seat):
    """Чи чекає партія саме на цього гравця."""
    return not m.mull_done[seat] if m.phase == 'mulligan' else m.active_seat() == seat


def _idle(room, uid):
    """Суперник-людина давно не ходить: перемогу можна забрати."""
    return not is_bot_room(room) and time.time() - room.acted >= STALL and not _waits(room.match, room.seat_of(uid))


def realm_view(uid, **extra):
    fights = realm_battles(uid)
    with db() as con:
        st = realm.state(con, uid, list(G.C.GODS), quests.today())
        if st:
            for pid, u in realm.who(con, st['players']).items():
                row = con.execute('SELECT name FROM players WHERE uid=?', (u,)).fetchone()
                st['players'][pid]['name'] = st['players'][pid]['patron'] if realm.is_god(u) else row[0] if row and row[0] else 'Гравець'
            for s in st['sieges']:
                r = realm_room(s['id'])
                s['code'] = r.code if r else None
    return {'t': 'realm', 'state': st, 'battles': [{'id': i, 'code': r.code, 'claim': _idle(r, uid)} for i, r in fights], 'now': time.time(),
            'games_left': max(0, MARCH_GAMES - games_played(uid)), **extra}


async def realm_call(foe, name, sid, q, r, code=None, mine=False, god=False):
    """Показати суперникові, що його кличуть на бій, якщо він зараз у грі. Повертає, чи він у грі."""
    here = False
    for x in list(ROOMS.values()):
        for w in list(x.socks.get(foe, ())):
            here = True
            await send(w, {'t': 'realmcall', 'id': sid, 'name': name, 'q': q, 'r': r, 'code': code, 'mine': mine, 'god': god})
    return here


def seat_refusal(room, uid):
    """Кімната бою за землю приймає лише двох її учасників."""
    if room.realm:
        with db() as con:
            try:
                s = realm.siege(con, room.realm)
            except ValueError:
                return None
        if uid not in (s['attacker'], s['defender']):
            return 'У цій кімнаті двоє б\'ються за землю'
    return None


def realm_over(room):
    """Облогу закінчено — кімната знову звичайна."""
    if room.realm:
        with db() as con:
            try:
                realm.siege(con, room.realm)
            except ValueError:
                room.realm = None
                room.seats = [s for s in room.seats if s['uid'] != BOT_UID]


def realm_battle(room):
    """Облога, за яку зараз почнеться бій у кімнаті, або None (звичайна партія)."""
    if not room.realm:
        return None
    try:
        with db() as con:
            s = realm.siege(con, room.realm)
    except ValueError:
        room.realm = None
        return None
    if any(i == s['id'] for i, _ in realm_battles(s['attacker'])):
        raise ValueError('Спершу закінчи розпочатий бій')
    return s


async def realm_cmd(room, uid, msg, ws):
    """Команди спільного краю: {t:'realm', a: state|join|siege|leave|fight|giveup|claim|tribute}. Відповідь — оновлена карта.
    fight може відповісти join: код кімнати, де вже чекає суперник."""
    if not REALM:
        raise ValueError('«Війну за землі» ще не відкрито')
    a, gods, day, extra, sid = msg.get('a'), list(G.C.GODS), quests.today(), {}, msg.get('id')
    if a in ('leave', 'fight', 'giveup', 'claim') and type(sid) is not int:
        raise ValueError('Облоги немає')
    name = next((s['name'] for s in room.seats if s['uid'] == uid), 'Гравець')
    if a == 'join':
        if games_played(uid) < MARCH_GAMES:
            raise ValueError(f'«Війна за землі» відкриється після {MARCH_GAMES} партій')
        with db() as con:
            friend = ref_uid(msg.get('ref')) if isinstance(msg.get('ref'), str) else None
            if not friend:                 # хто кого запросив у гру
                row = con.execute('SELECT p.uid FROM referrals f JOIN r_player p ON p.uid IN (f.uid, f.ref_uid) WHERE ? IN (f.uid, f.ref_uid) AND p.uid<>? LIMIT 1', (uid, uid)).fetchone()
                friend = row and row[0]
            realm.join(con, uid, msg.get('patron'), gods, day, friend=friend)
            realm.gods_join(con, gods)
    elif a == 'siege':
        q, r = msg.get('q'), msg.get('r')
        if type(q) is not int or type(r) is not int:
            raise ValueError('Такої ділянки немає')
        with db() as con:
            new = realm.besiege(con, uid, q, r, gods, day, guest=is_guest(uid))
            foe = realm.siege(con, new)['defender']
        if foe:
            await realm_call(foe, name, new, q, r)
            asyncio.get_running_loop().run_in_executor(None, tg_send, foe, tg_message(foe, 'call', name))
    elif a == 'leave':
        realm_battles(uid)
        with db() as con:
            realm.leave(con, uid, sid)
        for r in list(ROOMS.values()):     # кімната, де чекали на цей бій, знову звичайна
            if r.realm == sid and not (r.match and r.match.phase != 'over'):
                realm_over(r)
                await push(r)
    elif a == 'tribute':
        with tx() as con:
            extra['got'] = realm.tribute(con, uid, gods, day)
            patron = con.execute('SELECT patron FROM r_player WHERE uid=?', (uid,)).fetchone()[0]
            for _ in range(extra['got']['chests']):
                draw_reward(con, uid, patron, 'Данина з володінь')
    elif a in ('giveup', 'claim'):         # тут немає await, тому хід у тій кімнаті не перерветься посередині
        live = next((r for i, r in realm_battles(uid) if i == sid), None)
        if not live:
            raise ValueError('Облоги немає')
        m, seat = live.match, live.seat_of(uid)
        if a == 'claim':
            if is_bot_room(live) or time.time() - live.acted < STALL:
                raise ValueError('Суперник ще має час на хід')
            if _waits(m, seat):
                raise ValueError('Зараз твій хід')
            seat = 1 - seat
        m.concede(seat)
        after_action(live)
        await push(live)
    elif a == 'fight':
        with db() as con:
            s = realm.siege(con, sid)
        if uid not in (s['attacker'], s['defender']):
            raise ValueError('Облоги немає')
        going = next((r for i, r in realm_battles(uid) if i == sid), None)
        # після 24 годин нападник уже не чекає, а власник може сісти лише туди, де нападник ще чекає на нього
        wait = going or (realm_room(sid) if s['phase'] == 'wait' or uid == s['defender'] else None)
        if wait:
            extra['join'] = wait.code
        else:
            if s['phase'] == 'bot' and uid == s['defender']:
                raise ValueError('Час на відповідь минув: землю боронить бот')
            if s['phase'] == 'wild' and uid != s['attacker']:
                raise ValueError('Облоги немає')
            if room.match and room.match.phase != 'over':
                raise ValueError('Партія вже йде')
            if any(x['uid'] not in (uid, BOT_UID) for x in room.seats):
                if room.realm != sid:
                    raise ValueError('У кімнаті вже двоє')
                room.realm, old = None, room       # власник сів за стіл, але не грає: бій із ботом — в окремій кімнаті
                room = Room(new_code())
                room.seats = [x for x in old.seats if x['uid'] == uid]
                ROOMS[room.code] = room
                extra['join'] = room.code
            room.realm, room.march, room.aid, room.match = sid, None, None, None
            room.seats = [{**x, 'deck': None} for x in room.seats if x['uid'] == uid]
            if s['phase'] == 'wait' and not realm.is_god(s['attacker']):
                await realm_call(s['defender'] if uid == s['attacker'] else s['attacker'], name, sid, s['q'], s['r'], room.code, mine=uid == s['defender'])
            else:
                room.seats.append({'uid': BOT_UID, 'name': BOT_NAME, 'deck': None})
            await push(room)               # далі гравець обирає колоду, як у звичайній партії
    elif a != 'state':
        raise ValueError('Невідома дія')
    await send(ws, realm_view(uid, **extra))
    if a == 'tribute' and extra['got']['chests']:
        await push(room)


def march_over(room):
    """Облогу закінчено — кімната знову звичайна, без гарнізону."""
    if room.aid:                               # підмога — лише один бій
        room.aid = None
        room.seats = [s for s in room.seats if s['uid'] != BOT_UID]
    if not room.march:
        return
    with db() as con:
        try:
            march.foe(con, room.march, list(G.C.GODS), quests.today())
        except ValueError:
            room.march = None
            room.seats = [s for s in room.seats if s['uid'] != BOT_UID]


def start_match(room):
    if room.march and march_live(room.march)[1]:       # той самий бій уже йде в іншій вкладці
        raise ValueError('Спершу закінчи розпочатий бій')
    gid, land = secrets.token_hex(8), realm_battle(room)
    if land:                           # до створення партії: якщо бій уже неможливий, кімната лишається як була
        with db() as con:
            land['level'] = realm.battle(con, room.realm, gid, not is_bot_room(room))['level']
    names = [s['name'] for s in room.seats]
    gods = [s['deck']['god'] for s in room.seats]
    decks = [s['deck']['cards'] for s in room.seats]
    room.match = G.Match(names, gods, decks, classic=[variants.is_classic(s['uid']) for s in room.seats],
                         hp_bonus=variants.hp_bonus([s['uid'] for s in room.seats]), foils=seat_foils(room))
    if is_bot_room(room):          # рівень комп'ютера за досвідом гравця: легкий → простий → сильний (BOT_LEVELS)
        room.match.BOT_LEVEL = bot_level(next((x['uid'] for x in room.seats if x['uid'] != BOT_UID), ''))
    room.match.gid = gid
    room.match.march = room.match.realm = None
    room.acted = time.time()
    if land:
        room.match.realm, room.match.attacker = {'siege': 'on', 'id': room.realm}, land['attacker']
        if is_bot_room(room):
            room.match.BOT_LEVEL = land['level']
    if room.aid:
        me = human_uid(room)
        with db() as con:
            lv = march.aid_start(con, room.match.gid, room.aid, me, list(G.C.GODS), quests.today())['level']
        room.match.BOT_LEVEL = max(0, lv - 1) if games_played(me) < MARCH_GAMES else lv       # друг-новачок б'ється зі слабшим гарнізоном
        room.match.march = {'siege': 'on', 'aid': True}
    if room.march:
        lost = march_live(room.march)[1] is None       # незакінчений бій без кімнати обірвав перезапуск: не зараховуємо
        with db() as con:
            room.match.BOT_LEVEL = march.battle(con, room.march, room.match.gid, list(G.C.GODS), quests.today(), void=lost)['level']
        room.match.march = {'siege': 'on'}
    room.ver += 1
    room.match.v0 = room.ver           # команди з номером, меншим за цей, належать попередній партії
    room.rematch = set()
    room.recorded = False
    room.qnew = {}
    room.big_seen = 0


def _gid_saved(gid):
    try:
        with db() as con:
            return gid is not None and con.execute('SELECT 1 FROM games WHERE gid=?', (gid,)).fetchone() is not None
    except Exception:
        return False


def finish_match(room, m):
    """Записати партію, перемоги, скрині, завдання й запрошення ОДНІЄЮ транзакцією.
    Позначка recorded ставиться лише після успішного запису; при збої — повтор на наступній дії в кімнаті."""
    if getattr(room, 'recorded', False):
        return True
    invs, helped, land = [], None, None
    try:
        with tx():
            record(room, m)
            award(room, m)
            quest_end(room, m)
            invs = referral_end(room, m)
            if REALM:
                with db() as con:
                    for i, x in enumerate(room.seats):      # колода останньої перемоги боронить землю, коли власник не прийшов
                        if m.winner == i and x['uid'] != BOT_UID:
                            realm.save_deck(con, x['uid'], x['deck']['god'], x['deck']['cards'])
            if getattr(m, 'realm', None):
                with db() as con:
                    land = realm.result(con, m.gid, room.seats[m.winner]['uid'] == (BOT_UID if realm.is_god(m.attacker) else m.attacker) if m.winner in (0, 1) else None)
                m.realm = {k: land[k] for k in ('siege', 'id', 'q', 'r', 'wins', 'losses', 'need')} if land else {'siege': 'over', 'id': m.realm['id']}
            if getattr(m, 'march', None):
                me = m.march_seat = 1 - room.seat_of(BOT_UID)
                won = None if m.winner not in (0, 1) else m.winner == me
                with db() as con:
                    if m.march.get('aid'):
                        helped = march.aid_result(con, m.gid, won, list(G.C.GODS))
                        m.march = {k: v for k, v in (helped or {'siege': 'over', 'aid': True}).items() if k != 'owner'}
                        if helped and won:
                            aid_reward(con, room.seats[me]['uid'], m.players[me].god)
                    else:
                        m.march = march.result(con, m.gid, won, list(G.C.GODS)) or {'siege': 'over'}       # over: ділянку тим часом узяв друг
    except Exception as e:
        if isinstance(e, sqlite3.IntegrityError) and _gid_saved(getattr(m, 'gid', None)):
            room.recorded = True                  # цей gid уже записано — партію не дублюємо
            return True
        print('finish error:', type(e).__name__, e, flush=True)
        room.qnew = {}
        return False
    room.recorded = True
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return True
    if invs:
        loop.create_task(notify_referral(invs))
    if land and land['defender'] and land['defender'] not in {x['uid'] for x in room.seats} and land['siege'] in ('won', 'lost'):
        loop.run_in_executor(None, tg_send, land['defender'], tg_message(land['defender'], 'lost' if land['siege'] == 'won' else 'held'))
    if helped and m.winner in (0, 1):
        loop.create_task(notify_aid(helped, room.seats[m.march_seat]['name'], m.winner == m.march_seat))
    return True


def after_action(room):
    m = room.match
    room.acted = time.time()
    room.ver += 1
    if m and m.phase == 'over' and not getattr(room, 'recorded', False):
        if finish_match(room, m) and is_bot_room(room) and random.random() < 0.6:
            bot_say(room, 4)                      # «Дякую за гру!»
    elif m and m.phase == 'play' and is_bot_room(room):
        bs = room.seat_of(BOT_UID)
        big = m.qs[bs]['lost_big'] if getattr(m, 'qs', None) else 0
        if big > getattr(room, 'big_seen', 0):    # гравець знищив велику істоту комп'ютера
            room.big_seen = big
            if random.random() < 0.35:
                bot_say(room, 1)                  # «Гарний хід!»


EMOTES = ['Привіт!', 'Гарний хід!', 'Ой!', 'Подумаю…', 'Дякую за гру!']
EMOTE_GAP = 3.0


def bot_say(room, k, delay=1.4):
    """Комп'ютер рідко відповідає емоцією (не частіше, ніж раз на 25 с)."""
    now = time.time()
    if now - getattr(room, 'bot_emo', 0) < 25:
        return
    room.bot_emo = now
    bs = room.seat_of(BOT_UID)

    async def go():
        await asyncio.sleep(delay)
        for s in room.seats:
            for ws in list(room.socks.get(s['uid'], ())):
                await send(ws, {'t': 'emote', 'seat': bs, 'k': k})
    asyncio.create_task(go())


def bot_drive(room):
    """Якщо в кімнаті комп'ютер і зараз його черга — запустити його хід (окремою задачею, з паузами)."""
    if not is_bot_room(room) or not room.match or room.match.phase == 'over':
        return
    t = getattr(room, 'bot_task', None)
    if t and not t.done() and getattr(room, 'bot_for', None) is room.match:
        return                     # для цієї партії бот уже працює; завдання старої партії зупиниться само (room.match is not m)
    room.bot_for = room.match
    room.bot_task = asyncio.create_task(_bot_loop(room, room.match))


async def _bot_loop(room, m):
    bs = room.seat_of(BOT_UID)
    try:
        if m.phase == 'mulligan':
            await asyncio.sleep(0.8)
            async with room.lock:
                if room.match is m and m.phase == 'mulligan' and not m.mull_done[bs]:
                    m.bot_mulligan(bs)
                    room.ver += 1
                    await push(room)
        while m.BOT_SMART and room.match is m and m.phase == 'play' and m.active_seat() == bs:
            await asyncio.sleep(1.4)                       # даємо людині побачити початок ходу
            while True:                                    # сильний ШІ: по одній дії, з паузою, щоб людина бачила
                async with room.lock:
                    if room.match is not m or m.phase != 'play' or m.active_seat() != bs:
                        break
                    k = m.bot_smart_step(bs)
                    after_action(room)
                    await push(room)
                if k == 'end':
                    break
                await asyncio.sleep(1.5 if k in ('atk', 'hero') else 1.1)
        while not m.BOT_SMART and room.match is m and m.phase == 'play' and m.active_seat() == bs:
            await asyncio.sleep(1.4)                       # даємо людині побачити початок ходу
            for st in range(m.BOT_STAGES):
                async with room.lock:
                    if room.match is not m or m.phase != 'play' or m.active_seat() != bs:
                        break
                    n0 = m.fx_n + len(m.g.lines)
                    m.bot_step(bs, st)
                    after_action(room)
                    changed = m.fx_n + len(m.g.lines) != n0
                    await push(room)
                if changed:
                    await asyncio.sleep(1.8 if st in (2, 5) else 1.2)
    except Exception as e:
        print('bot error:', type(e).__name__, e, flush=True)
        try:
            async with room.lock:
                if room.match is m and m.phase == 'play' and m.active_seat() == bs:   # лише в своїй партії
                    m.end_turn(bs)
                    after_action(room)
                    await push(room)
        except Exception:
            pass


async def handle(room, uid, msg, ws):
    t = msg.get('t')
    seat = room.seat_of(uid)
    room.touched = time.time()
    if room.match and room.match.phase == 'over' and not getattr(room, 'recorded', False):
        finish_match(room, room.match)       # попередня спроба запису не вдалась — повторюємо до реваншу/нових колод
    if t == 'deck':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
        if (msg.get('mode') or 'znamena') != room.mode:
            raise ValueError('Режим кімнати змінився — оберіть колоду ще раз')
        if room.march and not room.match:      # облога могла минути чи закінчитись, поки гравець обирав колоду
            march_over(room)
            if not room.march:
                await push(room)
                raise ValueError('Облоги немає')
        if room.mode == 'forge':
            god, cards = msg.get('god'), msg.get('cards')
            with db() as con:
                have = owned(con, uid)
            forge.validate(god, cards, have, G.DECK)
            room.seats[seat]['deck'] = {'god': god, 'packs': [], 'cards': list(cards)}
            room.match = None
            bseat = room.seat_of(BOT_UID)
            if bseat is not None:
                room.seats[bseat]['deck'] = bot_deck(room)
            if len(room.seats) == 2 and all(s.get('deck') for s in room.seats):
                start_match(room)
            await push(room)
            bot_drive(room)
            return
        god, packs = msg.get('god'), list(msg.get('packs') or [])
        if not G.deck_ok(god, packs):
            raise ValueError('Колода: 3 знамена свого бога або 2 свого + 1 нейтральне' if G.DECK['packs'] == 3 else 'Колода: 2 знамена свого бога або 1 свого + 1 нейтральне')
        other = [s for i, s in enumerate(room.seats) if i != seat and s.get('deck')]
        if any(s['deck']['god'] == god for s in other):
            raise ValueError('Цього бога вже взяв суперник')
        if any(p in s['deck']['packs'] for s in other for p in packs):
            raise ValueError('Одне зі знамен уже взяв суперник')
        base = G.deck_cards(packs)
        rew = [str(x) for x in (msg.get('rewards') or [])]
        if rew:
            with db() as con:
                have = owned(con, uid)
            if len(set(rew)) != len(rew) or any(r not in have or G.BYID[r]['god'] not in (god, G.NEU) for r in rew):
                raise ValueError('Цих нагород немає у вашій колекції')
            leg = sum(G.BYID[r]['rarity'] == 'Л' for r in rew)
            if leg > DECK_LIMIT['Л'] or len(rew) - leg > DECK_MAX_OTHER:
                raise ValueError(f"У колоді: до {G.DECK['other']} нагород і {G.DECK['leg']} легендарн{'і' if G.DECK['leg'] > 1 else 'а'} (★★)")
        need = len(base) + len(rew) - G.DECK_SIZE
        aside = list(dict.fromkeys(i for i in (int(x) for x in (msg.get('aside') or [])) if 0 <= i < len(base)))[:max(0, need)]
        if len(aside) < need:              # вибрано менше, ніж треба: вибрані лишаємо, решту добираємо випадково (лише карти знамен)
            aside += random.sample([i for i in range(len(base)) if i not in set(aside)], need - len(aside))
        cards = [c for i, c in enumerate(base) if i not in set(aside)] + rew
        room.seats[seat]['deck'] = {'god': god, 'packs': packs, 'cards': cards}
        room.match = None
        bseat = room.seat_of(BOT_UID)
        if bseat is not None:
            room.seats[bseat]['deck'] = bot_deck(room)
        if len(room.seats) == 2 and all(s.get('deck') for s in room.seats):
            start_match(room)
    elif t == 'mode':
        if seat != 0:
            raise ValueError('Режим обирає той, хто створив кімнату')
        if msg.get('mode') not in forge.MODES:
            raise ValueError('Невідомий режим')
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
        if msg['mode'] != room.mode:
            room.mode = msg['mode']
            room.match = None
            for s in room.seats:
                s['deck'] = None           # колоди іншого режиму не підходять
    elif t == 'forgeauto':
        if not isinstance(msg.get('god'), str) or msg['god'] not in G.C.GODS:
            raise ValueError('Спершу оберіть бога')
        cur = msg.get('cards')
        cur = [x for x in cur if isinstance(x, str)] if isinstance(cur, list) else []
        await send(ws, {'t': 'forgeauto', 'cards': forge.autofill(msg['god'], cur)})
        return
    elif t in ('decksave', 'deckdel'):
        if t == 'decksave':
            deck_save(uid, msg.get('name'), msg.get('god'), msg.get('cards'))
        else:
            deck_del(uid, msg.get('name'))
        await send(ws, {'t': 'decks', 'decks': my_decks(uid), 'saved': t == 'decksave'})
        return
    elif t == 'emote':
        k = msg.get('k')
        if not isinstance(k, int) or isinstance(k, bool) or not 0 <= k < len(EMOTES):
            raise ValueError('Невідома фраза')
        now = time.time()
        if now - room.emo_t.get(uid, 0) < EMOTE_GAP:
            return                          # занадто часто — мовчки ігноруємо
        room.emo_t[uid] = now
        for s in room.seats:
            for w in list(room.socks.get(s['uid'], ())):
                await send(w, {'t': 'emote', 'seat': seat, 'k': k})
        if is_bot_room(room) and k == 0 and random.random() < 0.6:
            bot_say(room, 0)                # «Привіт!» у відповідь
        return
    elif t == 'undeck':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
        room.seats[seat]['deck'] = None
        room.match = None
    elif t == 'act':
        m = room.match
        if not m:
            raise ValueError('Партія ще не почалась')
        v = msg.get('v')
        if v is not None and v != room.ver and (msg.get('a') not in ('mulligan', 'concede') or v < getattr(m, 'v0', 0)):
            await push(room)                 # команда до застарілого стану (повтор, подвійний тап, стара партія) — лише оновлюємо
                                             # (обмін руки й здача незалежні від ходу суперника: їх не відхиляємо)
            return
        a = msg.get('a')
        if a == 'mulligan':
            m.mulligan(seat, msg.get('idx') or [])
        elif a == 'play':
            m.play(seat, int(msg['i']), msg.get('target'), echo=bool(msg.get('echo')), pos=msg.get('pos'))
        elif a == 'order':
            m.order(seat, int(msg['uid']), msg.get('target'))
        elif a == 'attack':
            m.attack(seat, int(msg['uid']), msg.get('target'))
        elif a == 'hero':
            m.hero_attack(seat, msg.get('target'))
        elif a == 'power':
            m.power(seat, msg.get('target'))
        elif a == 'iskra':
            m.iskra(seat)
        elif a == 'foresee':
            m.foresee_pick(seat, int(msg['i']))
        elif a == 'end':
            m.end_turn(seat)
        elif a == 'concede':
            m.concede(seat)
        else:
            raise ValueError('Невідома дія')
        after_action(room)
    elif t == 'rematch':
        if not room.match or room.match.phase != 'over':
            raise ValueError('Партія ще йде')
        room.rematch.add(uid)
        if is_bot_room(room):
            room.rematch.add(BOT_UID)
            bs = room.seat_of(BOT_UID)
            room.seats[bs]['deck'] = bot_deck(room)        # щоразу новий бог і знамена комп'ютера
        if len(room.rematch) == 2:
            start_match(room)
    elif t == 'newdecks':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія ще йде')
        room.match = None
        march_over(room)
        realm_over(room)
        for s in room.seats:
            s['deck'] = None
    elif t == 'bot':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
        if len(room.seats) != 1:
            raise ValueError('У кімнаті вже двоє')
        room.march = room.aid = room.realm = None
        room.seats.append({'uid': BOT_UID, 'name': BOT_NAME, 'deck': None})
        if room.seats[0].get('deck'):
            room.seats[1]['deck'] = bot_deck(room)
            start_match(room)
    elif t == 'nobot':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія ще йде')
        room.seats = [s for s in room.seats if s['uid'] != BOT_UID]
        room.match = room.march = room.aid = room.realm = None
    elif t == 'march':
        await march_cmd(room, uid, msg, ws)
        return
    elif t == 'realm':
        await realm_cmd(room, uid, msg, ws)
        return
    elif t == 'history':
        await send(ws, {'t': 'history', 'games': [dict(g, opp=I18R.tr_msg(wlang(ws), g['opp']) if g['bot'] or g['opp'] == 'Гравець' else g['opp']) for g in history(uid)]})
        return
    elif t == 'feedback':                   # «Ідеї та покращення»: відгук гравця бачать лише адміни
        kind = msg.get('kind') if msg.get('kind') in ('idea', 'bug', 'other') else 'other'
        text = str(msg.get('text') or '').strip()[:FB_MAX]
        if len(text) < 3:
            raise ValueError('Напишіть хоч кілька слів')
        now = time.time()
        hits = [x for x in _fb_hits.get(uid, []) if now - x < 3600]
        if len(hits) >= FB_PER_HOUR:
            raise ValueError('Дякуємо! Ви вже надіслали багато відгуків — спробуйте трохи пізніше')
        _fb_hits[uid] = hits + [now]
        m = room.match
        me = room.seats[seat] if seat is not None and seat < len(room.seats) else {}
        ctx = {'mode': getattr(room, 'mode', ''), 'god': me.get('god') if isinstance(me, dict) else None,
               'phase': m.phase if m else 'lobby', 'turn': m.g.turn if m else 0, 'bot': is_bot_room(room)}
        with db() as con:
            con.execute('INSERT INTO feedback(ts, uid, kind, text, ctx) VALUES (?,?,?,?,?)', (now, uid, kind, text, json.dumps(ctx, ensure_ascii=False)))
        await send(ws, {'t': 'fbok'})
        return
    elif t == 'ping':
        await send(ws, {'t': 'pong'})
        return
    elif t == 'lang':
        ws.state.lang = I18N.norm(msg.get('lang'))
        save_lang(uid, ws.state.lang)
        await push(room)
        return
    elif t == 'opened':
        mark_opened(uid, msg.get('ids') or [])
    await push(room)
    bot_drive(room)


async def dispatch(room, uid, raw, ws):
    """Одна команда гравця: розібрати, виконати по черзі в межах кімнати, помилку правил показати лише йому."""
    try:
        msg = json.loads(raw)
        async with room.lock:
            await handle(room, uid, msg, ws)
            if msg.get('t') not in ('ping', 'lang'):       # ping шле сама сторінка; решта — дія людини
                active(uid)
    except (ValueError, KeyError, TypeError) as e:
        await send(ws, {'t': 'error', 'msg': I18R.tr_msg(wlang(ws), str(e) or 'Помилка')})


# ------------------------------------------------------------------ адмін-панель
FB_MAX, FB_PER_HOUR = 1000, 5
_fb_hits = {}


ADM_COOKIE = 'vb_admin'
_links_used = {}         # використане посилання -> коли прострочиться


@app.get('/admin')
def admin_page():
    """Сторінка адмінки для комп'ютера. Даних у ній немає: вони приходять з /admin/stats після входу."""
    return FileResponse(os.path.join(HERE, 'static', 'admin.html'), headers={
        'Cache-Control': 'no-cache', 'X-Robots-Tag': 'noindex, nofollow', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer'})


@app.post('/admin/login')
async def admin_login(body: dict, request: Request):
    """Одноразове посилання від бота → сесія в cookie."""
    key, now = body.get('key'), time.time()
    uid = adminlink.check(key, 'link')
    for k in [k for k, t in _links_used.items() if t < now]:
        del _links_used[k]
    if not uid or uid not in ADMINS or key in _links_used:
        return JSONResponse({'error': 'Посилання не діє. Напиши боту /admin і відкрий нове.'}, status_code=403)
    _links_used[key] = now + adminlink.TTL['link']
    r = JSONResponse({'ok': True})
    r.set_cookie(ADM_COOKIE, adminlink.make(uid, 'session'), max_age=adminlink.TTL['session'], path='/admin', httponly=True,
                 samesite='strict', secure=request.url.hostname not in ('localhost', '127.0.0.1'))
    return r


@app.post('/admin/logout')
async def admin_logout():
    r = JSONResponse({'ok': True})
    r.delete_cookie(ADM_COOKIE, path='/admin')
    return r


@app.post('/admin/stats')
async def admin_stats(body: dict, request: Request = None):
    who = verify_init(body.get('init', ''))
    uid = adminlink.check(request.cookies.get(ADM_COOKIE), 'session') if who is None and request else None
    if uid:
        who = (uid, uid)
    if who is None and ALLOW_DEV and body.get('dev'):
        who = ('dev_' + str(body['dev']), str(body['dev']))
    if who is None or not is_admin(who[0]):
        return JSONResponse({'error': 'Немає доступу'}, status_code=403)
    now = time.time()
    day0 = now - now % 86400
    with db() as con:
        games = con.execute('SELECT ts, p0, p1, g0, g1, winner, turns FROM games ORDER BY ts').fetchall()
        names = {u: n for u, n in con.execute('SELECT uid, name FROM players')}
        pl = {u: {'first': f, 'last': l, 'visits': v} for u, f, l, v in con.execute('SELECT uid, first_seen, last_seen, visits FROM players')}
        cards = dict(con.execute('SELECT uid, COUNT(card) FROM coll WHERE card IS NOT NULL GROUP BY uid').fetchall())
        prof = {u: (w, st) for u, w, st in con.execute('SELECT uid, wins, streak FROM profile')}
        fb = con.execute('SELECT ts, uid, kind, text, ctx FROM feedback ORDER BY id DESC LIMIT 100').fetchall()
    P = {}
    def rec(u):
        return P.setdefault(u, {'uid': u, 'name': names.get(u) or ('…' + u[-4:]), 'games': 0, 'wins': 0, 'turns': 0,
                                'gods': {}, 'last_game': None})
    gods = {}
    for ts, p0, p1, g0, g1, w, turns in games:
        for i, (u, g) in enumerate(((p0, g0), (p1, g1))):
            r = rec(u); r['games'] += 1; r['turns'] += turns or 0; r['last_game'] = ts
            r['gods'][g] = r['gods'].get(g, 0) + 1
            gs = gods.setdefault(g, {'god': g, 'picks': 0, 'wins': 0})
            gs['picks'] += 1
            if w == i:
                r['wins'] += 1; gs['wins'] += 1
    for u in list(pl) + list(prof):
        rec(u)
    P.pop(BOT_UID, None)
    out = []
    for u, r in P.items():
        info = pl.get(u, {})
        out.append({'name': r['name'], 'games': r['games'], 'wins': r['wins'], 'losses': r['games'] - r['wins'],
                    'fav': max(r['gods'], key=r['gods'].get) if r['gods'] else '', 'last_game': r['last_game'],
                    'first_seen': info.get('first'), 'last_seen': info.get('last'), 'visits': info.get('visits', 0),
                    'cards': cards.get(u, 0), 'streak': prof.get(u, (0, 0))[1],
                    'online': any(s for room in ROOMS.values() for uu, s in room.socks.items() if uu == u)})
    out.sort(key=lambda r: (-r['games'], -(r['last_seen'] or 0)))
    days = [{'day': day0 - k * 86400, 'n': sum(1 for g in games if day0 - k * 86400 <= g[0] < day0 - (k - 1) * 86400)} for k in range(6, -1, -1)]
    feedback = [{'ts': ts, 'name': names.get(u) or ('…' + u[-4:]), 'kind': k, 'text': tx, 'ctx': json.loads(c or '{}')} for ts, u, k, tx, c in fb]
    with db() as con:
        mstat, met = march.stats(con), metrics.report(con)
    return {'march': mstat, 'metrics': met, 'feedback': feedback, 'players': out, 'gods': sorted(gods.values(), key=lambda g: -g['picks']), 'days': days,
            'total': {'players': len(out), 'games': len(games), 'today': days[-1]['n'],
                      'avg_turns': round(sum(g[6] or 0 for g in games) / len(games), 1) if games else 0,
                      'rooms': len(ROOMS), 'playing': sum(1 for r in ROOMS.values() if r.match and r.match.phase != 'over'),
                      'online': sum(1 for r in ROOMS.values() for s in r.socks.values() if s)}}


@app.websocket('/ws')
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    q = ws.query_params
    ws.state.lang = I18N.norm(q.get('lang'))
    L = ws.state.lang
    who = verify_init(q.get('init', ''))
    if who is None and ALLOW_DEV and q.get('dev'):
        who = ('dev_' + q['dev'], q['dev'])
    if who is None and q.get('guest'):
        who = verify_guest(q.get('guest'), q.get('name', ''))
    if who is None:
        await refuse(ws, {'t': 'fatal', 'auth': 1, 'msg': I18R.tr_msg(L, 'Відкрийте гру через бота в Telegram.')})
        return
    uid, name = who
    src = metrics.source(q.get('from'), q.get('via'), bool(q.get('ref') and known_ref(uid, q['ref'])), ws.headers.get('host', ''))
    if seen(uid, name, src, q.get('bg') != '1') and q.get('ref') and not is_guest(uid):
        note_referral(uid, q.get('ref'))
    save_lang(uid, L)
    code = (q.get('room') or '').strip().upper()
    # від пошуку кімнати до посадки немає жодного await, тому двоє не займуть одне місце
    if code and code not in ROOMS:
        await refuse(ws, {'t': 'fatal', 'noroom': 1, 'msg': I18R.tr_msg(L, f'Кімнату {code} не знайдено. Створіть нову.')})
        return
    if code:
        room = ROOMS[code]
    else:
        room = Room(new_code())
        ROOMS[room.code] = room
    if room.seat_of(uid) is None:
        no = seat_refusal(room, uid)
        if no:
            await refuse(ws, {'t': 'fatal', 'msg': I18R.tr_msg(L, no)})
            return
        if len(room.seats) >= 2:
            await refuse(ws, {'t': 'fatal', 'msg': I18R.tr_msg(L, 'У кімнаті вже двоє гравців.')})
            return
        room.seats.append({'uid': uid, 'name': name, 'deck': None})
    room.socks.setdefault(uid, set()).add(ws)
    await send(ws, {'t': 'hello', 'code': room.code, 'name': name, 'admin': is_admin(uid), 'ref': ref_token(uid), 'march': MARCH, 'realm': REALM, 'calls': realm_calls(uid)})
    await push(room)
    try:
        while True:
            await dispatch(room, uid, await ws.receive_text(), ws)
    except WebSocketDisconnect:
        pass
    finally:
        room.socks.get(uid, set()).discard(ws)
        stop_writer(ws)
        await push(room)


async def realm_gods():
    """Раз на пів години боги ходять на спільній карті."""
    while True:
        try:
            with tx() as con:
                active = [u for u, in con.execute('SELECT uid FROM players WHERE last_seen>?', (time.time() - 2 * 86400,))]
                new = realm.gods_act(con, list(G.C.GODS), active, quests.today())
            for sid, foe, god, q, r in new:
                await realm_call(foe, god, sid, q, r, god=True)
        except Exception as e:
            print('realm gods error:', type(e).__name__, e, flush=True)
        await asyncio.sleep(1800)


async def janitor():
    while True:
        await asyncio.sleep(3600)
        now = time.time()
        share_cleanup()
        for u in list(_share_hits):
            if not any(now - t < 3600 for t in _share_hits[u]):
                _share_hits.pop(u, None)
        for code in list(ROOMS):
            r = ROOMS[code]
            if now - r.touched > 3 * 86400 and not any(r.socks.values()):
                ROOMS.pop(code, None)


@app.on_event('startup')
async def _start():
    asyncio.create_task(janitor())
    if REALM:
        asyncio.create_task(realm_gods())
