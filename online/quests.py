# -*- coding: utf-8 -*-
"""Щоденні завдання «Знамен Богів»: по 3 на день (за київською датою), лічильники з партій.

Лічильники ведемо збоку, не чіпаючи рушій: install(Match) обгортає play/power/_guard класу Match
і після кожної дії порівнює «було/стало» (шкода богу, загиблі істоти).
"""
import re
import random
import datetime as dt
from collections import Counter

PER_DAY = 3
_TOKEN = re.compile(r'^Т\d+$')

# id: (назва з {x} для бога, мета, лічильник у партії)
POOL = {
    'win':    ('Виграй партію', 1, 'wins'),
    'play2':  ('Зіграй 2 партії', 2, 'games'),
    'spells': ('Зіграй 5 заклять', 5, 'spells'),
    'kill':   ('Знищ 6 ворожих істот', 6, 'kills'),
    'god':    ('Зіграй партію за {x}', 1, 'games'),
    'dmg':    ('Завдай 15 пошкоджень ворожому богу', 15, 'dmg'),
    'minion': ('Зіграй 8 істот', 8, 'minions'),
    'power':  ('Використай силу бога 4 рази', 4, 'power'),
    'hp10':   ("Виграй, маючи 10+ здоров'я", 1, 'win_hp10'),
    'cards':  ('Зіграй 12 карт', 12, 'cards'),
}


# ---------------------------------------------------------------- київська дата
def kyiv(ts):
    """Київський час для моменту ts (секунди UTC)."""
    for name in ('Europe/Kyiv', 'Europe/Kiev'):
        try:
            from zoneinfo import ZoneInfo
            return dt.datetime.fromtimestamp(ts, ZoneInfo(name))
        except Exception:
            pass
    # без бази часових поясів: UTC+2 взимку, UTC+3 з останньої неділі березня до останньої неділі жовтня (01:00 UTC)
    u = dt.datetime.fromtimestamp(ts, dt.timezone.utc)

    def last_sun(y, m):
        d = dt.datetime(y, m, 31, 1, tzinfo=dt.timezone.utc)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    summer = last_sun(u.year, 3) <= u < last_sun(u.year, 10)
    return u.astimezone(dt.timezone(dt.timedelta(hours=3 if summer else 2)))


def kyiv_now():
    return kyiv(dt.datetime.now(dt.timezone.utc).timestamp())


def today():
    return kyiv_now().strftime('%Y-%m-%d')


# ---------------------------------------------------------------- БД
def init_db(con):
    con.execute('CREATE TABLE IF NOT EXISTS quests(uid TEXT, day TEXT, slot INTEGER, qid TEXT, arg TEXT, '
                'prog INTEGER NOT NULL DEFAULT 0, done INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(uid, day, slot))')


def _title(qid, arg):
    acc = {'Аурелія': 'Аурелію', 'Мортесса': 'Мортессу', 'Ферон': 'Ферона', 'Селестор': 'Селестора', 'Каліксар': 'Каліксара'}   # «за кого?»
    return POOL[qid][0].replace('{x}', acc.get(arg, arg or ''))


def _row(r, lang='uk'):
    qid, arg, prog, done = r
    goal = POOL[qid][1]
    return {'id': qid, 'title': _title(qid, arg) if lang == 'uk' else _tr_title(lang, qid, arg), 'goal': goal, 'prog': min(prog, goal), 'done': bool(done)}


def _tr_title(lang, qid, arg):
    from i18n import runtime
    return runtime.quest_title(lang, qid, arg)


def todays(con, uid, gods, lang='uk'):
    """Три завдання гравця на сьогодні (створює, якщо ще немає)."""
    init_db(con)
    day = today()
    rows = con.execute('SELECT qid, arg, prog, done FROM quests WHERE uid=? AND day=? ORDER BY slot', (uid, day)).fetchall()
    if len(rows) < PER_DAY:
        rng = random.Random(f'{uid}|{day}')
        ids = rng.sample(list(POOL), PER_DAY)
        for slot, qid in enumerate(ids):
            con.execute('INSERT OR IGNORE INTO quests(uid, day, slot, qid, arg) VALUES (?,?,?,?,?)',
                        (uid, day, slot, qid, rng.choice(list(gods)) if qid == 'god' else ''))
        rows = con.execute('SELECT qid, arg, prog, done FROM quests WHERE uid=? AND day=? ORDER BY slot', (uid, day)).fetchall()
    return [_row(r, lang) for r in rows]


def apply(con, uid, god, stats, gods):
    """Додати підсумок партії до завдань. Повертає назви щойно виконаних."""
    todays(con, uid, gods)
    day = today()
    finished = []
    for slot, qid, arg, prog, done in con.execute('SELECT slot, qid, arg, prog, done FROM quests WHERE uid=? AND day=? ORDER BY slot',
                                                  (uid, day)).fetchall():
        if done:
            continue
        _, goal, key = POOL[qid]
        add = stats.get(key, 0)
        if qid == 'god' and god != arg:
            add = 0
        if add <= 0:
            continue
        prog = min(goal, prog + add)
        fin = prog >= goal
        con.execute('UPDATE quests SET prog=?, done=? WHERE uid=? AND day=? AND slot=?', (prog, int(fin), uid, day, slot))
        if fin:
            finished.append(_title(qid, arg))
    return finished


# ---------------------------------------------------------------- лічильники партії
def install(Match):
    """Обгорнути Match (один раз): m.qs[seat] — Counter зі spells/minions/cards/power/kills/dmg/lost_big."""
    if getattr(Match, '_quests_on', False):
        return
    Match._quests_on = True
    o_init, o_guard, o_play, o_power = Match.__init__, Match._guard, Match.play, Match.power

    def init(self, *a, **k):
        o_init(self, *a, **k)
        self.qs = [Counter(), Counter()]

    def snap(self):
        return {'act': self.g.active.seat if self.phase == 'play' else None,
                'hp': [p.hp for p in self.players], 'grave': [len(p.grave) for p in self.players]}

    def guard(self, fn):
        pre = snap(self)
        try:
            o_guard(self, fn)
        finally:
            try:
                for x, p in enumerate(self.players):
                    if pre['act'] == x:                     # власні втрати у свій хід (жертви, віддача) — не заслуга суперника
                        continue
                    drop = min(pre['hp'][x], pre['hp'][x] - p.hp)
                    if drop > 0:
                        self.qs[1 - x]['dmg'] += drop
                    for c in p.grave[pre['grave'][x]:]:
                        if c.get('type') == 'creature' and not _TOKEN.match(str(c.get('id', ''))):
                            self.qs[1 - x]['kills'] += 1
                            if c.get('cost', 0) >= 5:
                                self.qs[x]['lost_big'] += 1
            except Exception:
                pass

    def play(self, seat, idx, *a, **k):
        echo = k.get('echo', a[1] if len(a) > 1 else False)
        p = self.P(seat)
        lst = p.echo_zone if echo else p.hand
        c = lst[idx] if isinstance(idx, int) and 0 <= idx < len(lst) else None
        r = o_play(self, seat, idx, *a, **k)
        if c is not None:
            q = self.qs[seat]
            q['cards'] += 1
            t = c.get('type')
            if t == 'creature':
                q['minions'] += 1
            elif t in ('spell', 'trap'):
                q['spells'] += 1
        return r

    def power(self, seat, *a, **k):
        r = o_power(self, seat, *a, **k)
        self.qs[seat]['power'] += 1
        return r

    Match.__init__, Match._guard, Match.play, Match.power = init, guard, play, power


def match_stats(m, seat):
    """Підсумок партії для гравця (seat) — у форматі лічильників завдань."""
    q = dict(getattr(m, 'qs', [Counter(), Counter()])[seat])
    won = m.winner == seat
    q['games'] = 1
    q['wins'] = int(won)
    q['win_hp10'] = int(won and m.players[seat].hp >= 10)
    return q
