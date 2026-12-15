"""Перевірка трьох правил спільного краю (TERRITORY.md): друзі поруч, запас новачка, Далекий похід.
Край існує з першого дня сезону, новачки приходять посеред місяця. Гравці умовні, як у land.py.
python tests/territory_exp/rules3.py"""
import os, random, statistics as st, sys
D = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]
nb = lambda h: [(h[0] + a, h[1] + b) for a, b in D]
def dist(a, b=(0, 0)): x, y = a[0] - b[0], a[1] - b[1]; return max(abs(x), abs(y), abs(x + y))
def disk(r, c=(0, 0)): return [(c[0] + q, c[1] + s) for q in range(-r, r + 1) for s in range(-r, r + 1) if abs(q + s) <= r]
win = lambda a, b: 1 / (1 + 10 ** ((b - a) / 400))


def season(seed, N=20, new=8, reserve=7, far=True, equal='land', days=28, rcells=12):
    R = random.Random(seed); r = 2
    while len(disk(r)) < max(127, 14 * N): r += 1
    S = set(disk(r)); own = {}; home = set(); res = {}; caps = []; sk = []; act = []; born = []; orders = []; post = []; grown = 0; noroom = 0
    friend_d = []; games = []

    def eq(i, o):                      # «рівний за силою»: land — чесна ознака без рейтингу; skill — ідеальна, для порівняння
        if equal == 'skill': return sk[o] >= sk[i] - 200
        return games[o] >= 10 and cnt[o] * 2 >= cnt[i]

    def seat(day, friend=None, newbie=False):
        nonlocal r, grown, S, noroom
        i = len(caps); s = R.gauss(-80 if newbie else 0, 150)
        for _ in range(4):
            ok = [h for h in S if dist(h) < r and all(x in S and x not in own and not (x in res and res[x][1] > day) for x in disk(1, h))
                  and all(dist(h, c) >= 4 for c in caps)]
            full = [h for h in ok if all(x not in own for x in disk(2, h) if x in S)]
            pool = full if newbie and reserve else ok                        # із запасом новачкові потрібне вільне друге кільце
            if pool: break
            r += 1; grown += 1; S = set(disk(r))                             # місця немає: відкривається кільце з туману
        ok = pool
        if not ok: noroom += 1; return None
        if friend is not None:                                               # якомога ближче до друга, але не впритул
            h = min(ok, key=lambda h: (abs(dist(h, caps[friend]) - 5), R.random()))
        elif newbie: h = min(R.sample(ok, min(8, len(ok))), key=lambda h: st.mean(abs(cnt[j] - 7) for j in sorted(range(i), key=lambda j: dist(caps[j], h))[:3]))
        else: h = R.choice(ok)
        caps.append(h); sk.append(s); act.append(R.choices([0, 1, 2], [.4, .4, .2])[0]); born.append(day); orders.append(2); post.append(None)
        games.append(0 if newbie else 10)
        for x in disk(1, h): own[x] = i; home.add(x); res.pop(x, None)
        if newbie and reserve:
            for x in [x for x in disk(2, h) if x in S and x not in own][:rcells]: res[x] = (i, day + reserve)
        return i
    cnt = []
    for _ in range(N): seat(0) is not None and cnt.append(7)
    newb, fr = [], {}
    when = sorted(R.randrange(2, 15) for _ in range(new))
    bat = tiles = raids = rwin = stuck = chances = weak = pvp = linked = plost = 0
    at7, at14, near7, rec = {}, {}, {}, []
    for d in range(days):
        while when and when[0] == d:
            when.pop(0); f = R.randrange(len(caps)) if R.random() < .4 else None
            i = seat(d, f, True)
            if i is not None:
                cnt.append(7); newb.append(i)
                if f is not None: fr[i] = f; friend_d.append(dist(caps[i], caps[f]))
        lost = [0] * len(caps); order = list(range(len(caps))); R.shuffle(order)
        for i in order:
            orders[i] = min(4, orders[i] + 2)
            if R.random() > [.33, .8, 1][act[i]]: continue
            left = [2, 4, 9][act[i]]; hit = {}; raided = False; chances += 1; first = True
            while left > 0 and orders[i] > 0:
                c = {x for h, o in own.items() if o == i for x in nb(h) if x in S and own.get(x) != i}
                ok = [x for x in c if not (x in res and res[x][1] > d and res[x][0] != i) and
                      (x not in own or not (x in home or lost[own[x]] >= 2 or hit.get(own[x], 0) >= 3 or not eq(i, own[x])))]
                if first and not ok: stuck += 1
                first = False; price = 1
                if far and not raided and post[i] is None and orders[i] >= 2 and (not ok or R.random() < .25):
                    t = [x for x, o in own.items() if o != i and x not in home and x not in c and lost[o] < 2 and eq(i, o)]
                    if t: ok = [R.choice(t)]; raided = True; price = 2; raids += 1
                if not ok: break
                x = R.choice(ok); o = own.get(x); orders[i] -= price; w = l = 0
                while w < (1 if o is None else 2) and l < 2:          # почату облогу дограють: на неї є 24 години
                    left -= 1; bat += 1; games[i] += 1
                    if R.random() < win(sk[i], -150 + 300 * (1 - dist(x) / r) if o is None else 0): w += 1
                    else: l += 1
                if o is not None: hit[o] = hit.get(o, 0) + 1
                if w >= (1 if o is None else 2):
                    tiles += 1; own[x] = i; res.pop(x, None)
                    if o is not None:
                        pvp += 1; lost[o] += 1; weak += sk[o] < sk[i] - 200
                        if post[o] == x: post[o] = None; plost += 1
                    if price == 2: rwin += 1; post[i] = x
                    if post[i]:                                             # форпост з'єднався з рідними землями — місце для нового вільне
                        seen, q = {caps[i]}, [caps[i]]
                        while q:
                            for y in nb(q.pop()):
                                if own.get(y) == i and y not in seen: seen.add(y); q.append(y)
                        if post[i] in seen: post[i] = None; linked += 1
        cnt = [0] * len(caps)
        for o in own.values(): cnt[o] += 1
        for i in newb:
            if d == born[i] + 7: at7[i] = cnt[i]
            if d == born[i] + 13: at14[i] = cnt[i]
    s = sorted(cnt, reverse=True); old = [cnt[i] for i in range(len(caps)) if i not in newb]
    g = lambda a: st.mean(a) if a else 0
    return {'новачок 7 дн': g(list(at7.values())), 'новачок 14 дн': g(list(at14.values())), 'нікого облягати %': 100 * stuck / max(chances, 1),
            'найбільша': s[0], 'звичайна': st.median(s), 'боїв/ділянку': bat / max(tiles, 1), 'походів на гравця': raids / len(caps),
            'успіх походу %': 100 * rwin / max(raids, 1), "форпост з'єднано %": 100 * linked / max(rwin, 1), 'проти слабких %': 100 * weak / max(pvp, 1),
            'кілець додано': grown, 'ділянок/гравця': len(S) / len(caps), 'друг поруч %': 100 * g([x <= 6 for x in friend_d]), 'до друга': g(friend_d), 'не сіли': noroom}


V = [('без нових правил', dict(reserve=0, far=False)), ('лише запас 7 дн', dict(far=False)), ('лише похід', dict(reserve=0)), ('усі три', {}),
     ('запас 4 дні', dict(reserve=4)), ('запас 6 ділянок', dict(rcells=6)), ('усі три, ідеальний рейтинг', dict(equal='skill'))]
for N, new in ((10, 4), (40, 10), (25, 25)):
    print(f'\n== {N} на старті, {new} новачків упродовж двох тижнів')
    for name, kw in V:
        rs = [season(k, N, new, **kw) for k in range(40)]
        print(f'{name:28}', ' | '.join(f'{k} {st.mean(x[k] for x in rs):.1f}' for k in rs[0]))
