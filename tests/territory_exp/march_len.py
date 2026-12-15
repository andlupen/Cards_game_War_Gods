"""Скільки днів триває «Похід»: умовний гравець із заданими шансами проти легкого, простого й сильного бота.
python tests/territory_exp/march_len.py"""
import os, random, sqlite3, statistics as st, sys, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'online'))
import march as M
GODS = ['А', 'М', 'Ф', 'С', 'К']


def run(seed, p, play):
    R = random.Random(seed); con = sqlite3.connect(':memory:'); M.init_db(con); d = dt.date(2027, 1, 1); n = fights = 0
    M.begin(con, 'u', 'А', GODS, str(d), 0); con.execute('UPDATE march SET seed=?', (f's{seed}',))
    for day in range(120):
        if R.random() < play:
            while 1:
                s = M.state(con, 'u', GODS, str(d), day * 86400)
                can = [x for x in s['hexes'] if x['can']]
                if s['won']:
                    return day + 1, fights, s['lands']
                if not can or not s['orders']:
                    break
                goal = [(x['q'], x['r']) for x in s['hexes'] if x['kind'] == 'shrine' and not x['own']] if s['shrines'] < 3 else [(0, 0)]
                x = min(can, key=lambda x: min(M.dist((x['q'], x['r']), g) for g in goal))
                M.besiege(con, 'u', x['q'], x['r'], GODS, str(d), day * 86400)
                while 1:
                    n += 1; fights += 1
                    b = M.battle(con, 'u', f'g{n}', GODS, str(d), day * 86400)
                    if M.result(con, f'g{n}', R.random() < p[b['level']], GODS, day * 86400)['siege'] != 'on':
                        break
        d += dt.timedelta(1)
    return 121, fights, s['lands']


for name, p in (('новачок', (.65, .5, .35)), ('середній', (.8, .65, .5)), ('сильний', (.9, .8, .65))):
    for play in (1, .4):
        r = [run(k, p, play) for k in range(200)]
        print(f'{name}, грає {play:.0%} днів: {st.median(x[0] for x in r):.0f} днів, {st.median(x[1] for x in r):.0f} боїв, {st.median(x[2] for x in r):.0f} земель, не завершили за 120 днів {sum(x[0] > 120 for x in r) / len(r):.0%}')
