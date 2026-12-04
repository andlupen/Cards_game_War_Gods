# -*- coding: utf-8 -*-
"""Сервер Mini App «Війна Богів»: кімнати, вибір колод, партії онлайн через WebSocket.

Запуск:  BOT_TOKEN=... uvicorn server:app --host 127.0.0.1 --port 8300
Для тесту в браузері без Telegram:  ALLOW_DEV=1  і відкрити  /?dev=Андрій
"""
import os
import json
import hmac
import time
import random
import string
import hashlib
import asyncio
import sqlite3
from urllib.parse import parse_qsl

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import game_core as G

HERE = os.path.dirname(os.path.abspath(__file__))
BOT_TOKEN = os.environ.get('BOT_TOKEN', '')
ALLOW_DEV = os.environ.get('ALLOW_DEV', '') == '1'
DB = os.environ.get('VB_DB', os.path.join(HERE, 'viyna.sqlite'))

app = FastAPI()
app.mount('/static', StaticFiles(directory=os.path.join(HERE, 'static')), name='static')


@app.get('/')
def index():
    return FileResponse(os.path.join(HERE, 'static', 'index.html'), headers={'Cache-Control': 'no-cache'})


@app.get('/config.json')
def config():
    return {'bot': os.environ.get('BOT_USERNAME', ''), 'app': os.environ.get('APP_NAME', ''), 'dev': ALLOW_DEV}


@app.get('/health')
def health():
    return {'ok': True, 'rooms': len(ROOMS)}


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
    return {'packs': packs, 'cards': cards, 'gods': gods, 'rewards': rewards, 'deck': G.DECK}


CATALOG = catalog()


@app.get('/catalog.json')
def get_catalog():
    return JSONResponse(CATALOG, headers={'Cache-Control': 'no-cache'})


# ------------------------------------------------------------------ «Літопис» у SQLite
def db():
    con = sqlite3.connect(DB)
    con.execute('CREATE TABLE IF NOT EXISTS games(ts REAL, room TEXT, p0 TEXT, p1 TEXT, g0 TEXT, g1 TEXT, winner INTEGER, turns INTEGER)')
    con.execute('CREATE TABLE IF NOT EXISTS profile(uid TEXT PRIMARY KEY, wins INTEGER NOT NULL DEFAULT 0, streak INTEGER NOT NULL DEFAULT 0)')
    con.execute('CREATE TABLE IF NOT EXISTS coll(uid TEXT, card TEXT, why TEXT, ts REAL, opened INTEGER NOT NULL DEFAULT 0)')
    return con


# ------------------------------------------------------------------ нагороди: скрині за перемоги
CHEST_EVERY = 3          # кожна 3-тя перемога (не обов'язково поспіль)
STREAK_WIN = 3           # 3 перемоги поспіль — ще одна скриня
STREAK_LOSE = 3          # 3 поразки поспіль — утішна скриня, серія обнуляється
RARITY_W = {'З': 5, 'Р': 3, 'Л': 1}   # вага кожної карти: звичайні частіше, легендарні рідко
DECK_LIMIT = {'Л': G.DECK['leg']}    # у колоді: легендарних (★★) і інших нагород — за режимом G.DECK_MODE
DECK_MAX_OTHER = G.DECK['other']


def owned(con, uid):
    return {r[0] for r in con.execute('SELECT card FROM coll WHERE uid=? AND card IS NOT NULL', (uid,))}


def draw_reward(con, uid, god, why, rng=random):
    have = owned(con, uid)
    pool = [c for c in G.REWARDS if c['god'] in (god, G.NEU) and c['id'] not in have]      # свого бога або нейтральні
    card = rng.choices(pool, weights=[RARITY_W[c['rarity']] for c in pool])[0]['id'] if pool else None
    con.execute('INSERT INTO coll(uid, card, why, ts, opened) VALUES (?,?,?,?,0)', (uid, card, why, time.time()))


def award(room, m):
    """Після партії: оновити перемоги/серії обох гравців і видати скрині."""
    with db() as con:
        for i in range(2):
            uid, god = room.seats[i]['uid'], m.players[i].god
            row = con.execute('SELECT wins, streak FROM profile WHERE uid=?', (uid,)).fetchone() or (0, 0)
            wins, streak = row
            whys = []
            if m.winner == i:
                wins += 1
                streak = streak + 1 if streak > 0 else 1
                if wins % CHEST_EVERY == 0:
                    whys.append(f'{wins}-та перемога')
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


def profile(uid):
    try:
        with db() as con:
            wins, streak = con.execute('SELECT wins, streak FROM profile WHERE uid=?', (uid,)).fetchone() or (0, 0)
            rows = con.execute('SELECT rowid, card, why, opened FROM coll WHERE uid=? ORDER BY rowid', (uid,)).fetchall()
        return {'wins': wins, 'streak': streak, 'next': CHEST_EVERY - wins % CHEST_EVERY,
                'coll': [r[1] for r in rows if r[1]],
                'new': [{'id': r[0], 'card': r[1], 'why': r[2]} for r in rows if not r[3]]}
    except Exception as e:
        print('profile error:', type(e).__name__, e, flush=True)
        return {'wins': 0, 'streak': 0, 'next': CHEST_EVERY, 'coll': [], 'new': []}


def mark_opened(uid, ids):
    with db() as con:
        con.executemany('UPDATE coll SET opened=1 WHERE uid=? AND rowid=?', [(uid, int(i)) for i in ids])


def record(room, m):
    try:
        with db() as con:
            a, b = m.players
            con.execute('INSERT INTO games VALUES (?,?,?,?,?,?,?,?)',
                        (time.time(), room.code, room.seats[0]['uid'], room.seats[1]['uid'], a.god, b.god, m.winner, m.g.turn))
    except Exception:
        pass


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


# ------------------------------------------------------------------ кімнати
class Room:
    def __init__(self, code):
        self.code = code
        self.seats = []          # [{'uid','name','deck':None|{...},'ready':bool}]
        self.match = None
        self.socks = {}          # uid -> set(WebSocket)
        self.rematch = set()
        self.created = time.time()
        self.touched = time.time()

    def seat_of(self, uid):
        for i, s in enumerate(self.seats):
            if s['uid'] == uid:
                return i
        return None


ROOMS = {}
LOCK = asyncio.Lock()


def new_code():
    while True:
        c = ''.join(random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
        if c not in ROOMS:
            return c


def lobby_view(room, uid):
    seat = room.seat_of(uid)
    taken_gods = [s['deck']['god'] for s in room.seats if s.get('deck')]
    taken_packs = [p for s in room.seats if s.get('deck') for p in s['deck']['packs']]
    return {'t': 'lobby', 'code': room.code, 'you': seat,
            'seats': [{'name': s['name'], 'ready': bool(s.get('deck')),
                       'god': s['deck']['god'] if s.get('deck') else None,
                       'packs': s['deck']['packs'] if s.get('deck') else None,
                       'online': bool(room.socks.get(s['uid']))} for s in room.seats],
            'taken_gods': taken_gods, 'taken_packs': taken_packs,
            'score': chronicle(room) if len(room.seats) == 2 else [0, 0],
            'in_match': room.match is not None, 'prof': profile(uid)}


async def send(ws, msg):
    try:
        await ws.send_text(json.dumps(msg, ensure_ascii=False))
    except Exception:
        pass


async def push(room):
    """Розіслати кожному його подання стану."""
    for s_i, s in enumerate(room.seats):
        for ws in list(room.socks.get(s['uid'], ())):
            if room.match:
                v = room.match.view(s_i)
                v['t'] = 'state'
                v['code'] = room.code
                v['score'] = chronicle(room)
                v['rematch'] = [room.seats[i]['uid'] in room.rematch for i in range(2)]
                v['prof'] = profile(s['uid'])
                await send(ws, v)
            else:
                await send(ws, lobby_view(room, s['uid']))


def start_match(room):
    names = [s['name'] for s in room.seats]
    gods = [s['deck']['god'] for s in room.seats]
    decks = [s['deck']['cards'] for s in room.seats]
    room.match = G.Match(names, gods, decks)
    room.rematch = set()
    room.recorded = False


async def handle(room, uid, msg, ws):
    t = msg.get('t')
    seat = room.seat_of(uid)
    room.touched = time.time()
    if t == 'deck':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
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
        aside = [int(i) for i in (msg.get('aside') or [])]
        if len(set(aside)) != need or any(not 0 <= i < len(base) for i in aside):     # відкладати можна лише карти знамен
            aside = random.sample(range(len(base)), need)
        cards = [c for i, c in enumerate(base) if i not in set(aside)] + rew
        room.seats[seat]['deck'] = {'god': god, 'packs': packs, 'cards': cards}
        room.match = None
        if len(room.seats) == 2 and all(s.get('deck') for s in room.seats):
            start_match(room)
    elif t == 'undeck':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія вже йде')
        room.seats[seat]['deck'] = None
        room.match = None
    elif t == 'act':
        m = room.match
        if not m:
            raise ValueError('Партія ще не почалась')
        a = msg.get('a')
        if a == 'mulligan':
            m.mulligan(seat, msg.get('idx') or [])
        elif a == 'play':
            m.play(seat, int(msg['i']), msg.get('target'), echo=bool(msg.get('echo')))
        elif a == 'attack':
            m.attack(seat, int(msg['uid']), msg.get('target'))
        elif a == 'hero':
            m.hero_attack(seat, msg.get('target'))
        elif a == 'power':
            m.power(seat, msg.get('target'))
        elif a == 'iskra':
            m.iskra(seat)
        elif a == 'end':
            m.end_turn(seat)
        elif a == 'concede':
            m.concede(seat)
        else:
            raise ValueError('Невідома дія')
        if m.phase == 'over' and not getattr(room, 'recorded', False):
            room.recorded = True
            record(room, m)
            try:
                award(room, m)
            except Exception as e:
                print('award error:', type(e).__name__, e, flush=True)
    elif t == 'rematch':
        if not room.match or room.match.phase != 'over':
            raise ValueError('Партія ще йде')
        room.rematch.add(uid)
        if len(room.rematch) == 2:
            start_match(room)
    elif t == 'newdecks':
        if room.match and room.match.phase != 'over':
            raise ValueError('Партія ще йде')
        room.match = None
        for s in room.seats:
            s['deck'] = None
    elif t == 'ping':
        await send(ws, {'t': 'pong'})
        return
    elif t == 'opened':
        mark_opened(uid, msg.get('ids') or [])
    await push(room)


@app.websocket('/ws')
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    q = ws.query_params
    who = verify_init(q.get('init', ''))
    if who is None and ALLOW_DEV and q.get('dev'):
        who = ('dev_' + q['dev'], q['dev'])
    if who is None:
        await send(ws, {'t': 'fatal', 'msg': 'Відкрийте гру через бота в Telegram.'})
        await ws.close()
        return
    uid, name = who
    code = (q.get('room') or '').strip().upper()
    async with LOCK:
        if code and code in ROOMS:
            room = ROOMS[code]
        elif code and code not in ROOMS:
            await send(ws, {'t': 'fatal', 'msg': f'Кімнату {code} не знайдено. Створіть нову.'})
            await ws.close()
            return
        else:
            room = Room(new_code())
            ROOMS[room.code] = room
        if room.seat_of(uid) is None:
            if len(room.seats) >= 2:
                await send(ws, {'t': 'fatal', 'msg': 'У кімнаті вже двоє гравців.'})
                await ws.close()
                return
            room.seats.append({'uid': uid, 'name': name, 'deck': None})
        room.socks.setdefault(uid, set()).add(ws)
    await send(ws, {'t': 'hello', 'code': room.code, 'name': name})
    await push(room)
    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
                async with LOCK:
                    await handle(room, uid, msg, ws)
            except (ValueError, KeyError, TypeError) as e:
                await send(ws, {'t': 'error', 'msg': str(e) or 'Помилка'})
    except WebSocketDisconnect:
        pass
    finally:
        room.socks.get(uid, set()).discard(ws)
        await push(room)


async def janitor():
    while True:
        await asyncio.sleep(3600)
        now = time.time()
        for code in list(ROOMS):
            r = ROOMS[code]
            if now - r.touched > 3 * 86400 and not any(r.socks.values()):
                ROOMS.pop(code, None)


@app.on_event('startup')
async def _start():
    asyncio.create_task(janitor())
