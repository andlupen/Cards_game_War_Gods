# -*- coding: utf-8 -*-
"""Тести локалізації (uk/ru/en): переклади всіх карт, повнота словників інтерфейсу, повідомлення сервера, журнал партії.
Запуск: PYTHONUTF8=1 python tests/test_i18n.py <шлях до viyna_bohiv>"""
import sys, os, re, random, json, glob, collections
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(ROOT)
import cards as C
import game_core as GC
import i18n
from i18n import runtime as R, ui_keys as K

RES = []
CYR = re.compile('[А-Яа-яІіЇїЄєҐґ]')
UKR = re.compile('[іїєґІЇЄҐ]')                 # українські літери, яких не має бути в російському тексті


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


def all_cards():
    import rares
    out = list(C.CARDS) + list(rares.RARES) + list(C.TOKENS.values())
    seen, res = set(), []
    for c in out:
        if c['id'] not in seen:
            seen.add(c['id']); res.append(c)
    return res


def digits(s):
    return sorted(re.findall(r'\d+', s))


def t_cards_complete():
    cs = all_cards()
    for lang in ('en', 'ru'):
        d = i18n.data(lang)['cards']
        miss = [c['id'] for c in cs if c['id'] not in d]
        check(f'карти {lang}: переклад є для всіх {len(cs)} id', not miss, str(miss[:8]))
        bad = [c['id'] for c in cs if c['id'] in d and (not d[c['id']]['name'].strip() or (c.get('text') and not d[c['id']]['text'].strip()))]
        check(f'карти {lang}: непорожні name і text', not bad, str(bad[:8]))
        extra = [i for i in d if i not in {c['id'] for c in cs}]
        check(f'карти {lang}: немає зайвих id', not extra, str(extra[:8]))


def t_cards_numbers():
    for lang in ('en', 'ru'):
        d = i18n.data(lang)['cards']
        bad = [(c['id'], digits(c.get('text', '')), digits(d[c['id']]['text'])) for c in all_cards()
               if c['id'] in d and digits(c.get('text', '')) != digits(d[c['id']]['text'])]
        check(f'карти {lang}: числа в тексті збігаються з оригіналом', not bad, str(bad[:5]))


def t_cards_script():
    d = i18n.data('en')['cards']
    bad = [i for i, v in d.items() if CYR.search(v['name'] + v['text'])]
    check('карти en: без кирилиці', not bad, str(bad[:8]))
    d = i18n.data('ru')['cards']
    bad = [i for i, v in d.items() if UKR.search(v['name'] + v['text'])]
    check('карти ru: без українських літер (і ї є ґ)', not bad, str(bad[:8]))


def t_cards_dice():
    for lang in ('en', 'ru'):
        d = i18n.data(lang)['cards']
        bad = []
        for c in all_cards():
            u = c.get('text', '')
            if c['id'] in d and 'кубик' in u.lower() and re.search(r'\d(?:–\d)? — ', u):
                a = re.findall(r'\d(?:–\d)? — ', u); b = re.findall(r'\d(?:–\d)? — ', d[c['id']]['text'])
                if a != b:
                    bad.append(c['id'])
        check(f'карти {lang}: таблиця кубика збережена («2–3 — …»)', not bad, str(bad[:8]))


def t_same_names():
    for lang in ('en', 'ru'):
        d = i18n.data(lang)['cards']
        by = collections.defaultdict(set)
        for c in all_cards():
            if c['id'] in d:
                by[c['name']].add(d[c['id']]['name'])
        bad = {k: v for k, v in by.items() if len(v) > 1}
        check(f'карти {lang}: однакові українські назви перекладені однаково', not bad, str(list(bad.items())[:4]))


def t_gods_packs():
    for lang in ('en', 'ru'):
        d = i18n.data(lang)
        ok = all(g in d['gods'] and d['gods'][g].get('name') and d['gods'][g].get('power') and d['gods'][g].get('power_text') for g in C.GODS)
        check(f'боги {lang}: ім\'я, сила, опис', ok)
        pk = {c['id'].split('-')[0] for c in C.CARDS}
        ok = all(p in d['packs'] for p in pk if p in d['packs'] or True) and all(d['packs'].get(p) for p in pk)
        check(f'знамена {lang}: назви й теми', ok, str([p for p in pk if p not in d['packs']]))


def ui_dict(lang):
    s = open(os.path.join('online', 'static', 'i18n', f'ui_{lang}.js'), encoding='utf-8').read()
    body = s[s.index('window.UI = ') + len('window.UI = '):].rstrip().rstrip(';')
    return json.loads(body)


def ph(s):
    return sorted(re.findall(r'\{\w+\}', s))


def tags(s):
    return sorted(re.findall(r'</?\w+[^>]*>', s))


def t_ui_keys():
    simple, plural = K.extract()
    check('інтерфейс: ключів у index.html знайдено', len(simple) > 300, str(len(simple)))
    for lang in ('en', 'ru'):
        d = ui_dict(lang)
        miss = [k for k in simple if k not in d]
        check(f'інтерфейс {lang}: усі {len(simple)} ключів перекладено', not miss, str(miss[:5]))
        miss = [p[2] for p in plural if p[2] not in d or not isinstance(d[p[2]], list)]
        check(f'інтерфейс {lang}: форми множини ({len(plural)})', not miss, str(miss))
        need = 2 if lang == 'en' else 3
        bad = [p[2] for p in plural if p[2] in d and len(d[p[2]]) != need]
        check(f'інтерфейс {lang}: кількість форм множини = {need}', not bad, str(bad))
        bad = [k for k in simple if k in d and ph(k) != ph(d[k])]
        check(f'інтерфейс {lang}: підстановки {{…}} збігаються', not bad, str(bad[:4]))
        bad = [k for k in simple if k in d and tags(k) != tags(d[k])]
        check(f'інтерфейс {lang}: HTML-теги збігаються', not bad, str(bad[:4]))
        empty = [k for k in d if (d[k] == '' or d[k] == [])]
        check(f'інтерфейс {lang}: немає порожніх значень', not empty, str(empty[:4]))
        extra = [k for k in d if k not in simple and k not in {p[2] for p in plural}]
        check(f'інтерфейс {lang}: немає зайвих ключів', not extra, str(extra[:4]))
    bad = [k for k, v in ui_dict('en').items() if CYR.search(json.dumps(v, ensure_ascii=False))]
    check('інтерфейс en: без кирилиці', not bad, str(bad[:4]))
    bad = [k for k, v in ui_dict('ru').items() if UKR.search(json.dumps(v, ensure_ascii=False))]
    check('інтерфейс ru: без українських літер', not bad, str(bad[:4]))


def t_ui_no_literals():
    """У index.html не лишилось українських рядків, показаних гравцеві, поза t()/data-i18n (грубий пошук у шаблонах)."""
    s = open(K.HTML, encoding='utf-8').read()
    a = s.index('<script>', s.index('id="coachtx"'))
    js = s[a:] + '\n' + open(K.MARCH, encoding='utf-8').read()
    bad, adm = [], False
    # канонічні українські ідентифікатори (рарність, бог, вміння) і навмисно українська адмін-панель — не показуються як є
    CANON = set(K.EXTRA) | {'Л', 'Р', 'Гість', 'Основи', 'Хід', 'Бій', 'Вміння', 'Боги', 'Керування'}
    canon = re.compile(r"rarity === '[ЛР]'|'Нейтральні'|adminPanel\(\)|TERMS\.forEach|dev=Гість|\"Сум'яття\"|\['[^']+', ,|'Реліквія'|LEGS = |\['Клич'|М2-02|EMOTES = |kwIcon\('|includes\(\"Сум'яття\"\)|HELP\['|\[k, rx, h\]|GUIDE_TABS|тощо")
    for n, line in enumerate(js.split('\n'), 1):
        if 'async function adminPanel' in line:
            adm = True
        elif line.startswith('function guide('):
            adm = False
        if adm or line.lstrip().startswith('//'):
            continue
        # вирізати t('…'), t("…"), tn([…]), коментарі
        l = re.sub(r"(?<![\w$.])t\(\s*('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")", '', line)
        l = re.sub(r"(?<![\w$.])tn\(\s*\[[^\]]*\]", '', l)
        l = re.sub(r'\s//.*$', '', l)
        l = re.sub(r"""(['"])([^'"\n]*)\1""", lambda m: '' if m.group(2).rstrip(':') in CANON else m.group(0), l)   # 'Охоронець', 'Л', …
        l = re.sub(r"/[^/\n *][^/\n]*[А-Яа-яІіЇїЄє][^/\n]*/[gimsu]*", '', l)                                          # регулярні вирази з кирилицею
        if CYR.search(l) and not canon.search(l):
            bad.append((n, l.strip()[:90]))
    check('index.html: немає непереданих через t() українських рядків', not bad, str(bad[:6]))


def t_server_messages():
    """Усі тексти ValueError (літерали й f-рядки; engine.py, game_core.py, server.py, forge.py…) мають переклад без кирилиці."""
    lits = set()
    for f in glob.glob('online/*.py') + ['engine.py']:
        for line in open(f, encoding='utf-8').read().split('\n'):
            if 'raise ValueError(' not in line:
                continue
            for m in re.finditer(r"""(f?)(?:'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)")""", line.split('raise ValueError(', 1)[1]):
                txt = m.group(2) if m.group(2) is not None else m.group(3)
                if not CYR.search(txt):
                    continue
                if m.group(1):
                    txt = re.sub(r"\{'і' if[^}]*\}", 'і', txt)
                    txt = re.sub(r'\{[^}]*\}', '2', txt)
                lits.add(txt.replace("\\'", "'"))
    check('сервер: тексти ValueError знайдено', len(lits) > 35, str(len(lits)))
    for lang in ('en', 'ru'):
        bad = []
        for x in sorted(lits):
            tl = R.tr_msg(lang, x)
            if tl == x or (CYR.search(tl) if lang == 'en' else UKR.search(tl)):
                bad.append((x, tl))
        check(f'сервер {lang}: усі помилки рушія/сервера/Кузні перекладаються ({len(lits)})', not bad, str(bad[:5]))


def t_quests():
    import quests as Q
    for lang in ('en', 'ru'):
        bad, n = [], 0
        for qid in Q.POOL:
            for arg in (list(C.GODS) if qid == 'god' else ['']):
                n += 1
                t = R.quest_title(lang, qid, arg)
                if not t or (CYR.search(t) if lang == 'en' else UKR.search(t)):
                    bad.append((qid, arg, t))
        check(f'завдання {lang}: усі назви з пулу ({len(Q.POOL)}) перекладені', not bad and n >= len(Q.POOL), str(bad[:3]))


LABELS = set()      # усі стани й вміння, що траплялись на полі (для перевірки словників)


def play_games(n, names=('Alice', 'Bob')):
    """Випадкові партії → усі рядки журналу й тексти відхилених дій."""
    import itertools
    decks = []
    for god in C.GODS:
        pool = GC.packs_of(god) + GC.neutral_packs()
        for comb in itertools.combinations(pool, GC.DECK['packs']):
            if GC.deck_ok(god, list(comb)):
                decks.append((god, list(comb)))
    logs, errs = [], collections.Counter()
    for k in range(n):
        rng = random.Random(k)
        while True:
            (g1, p1), (g2, p2) = rng.sample(decks, 2)
            if g1 != g2 and not set(p1) & set(p2):
                break
        d1 = rng.sample(GC.deck_cards(p1), GC.DECK_SIZE); d2 = rng.sample(GC.deck_cards(p2), GC.DECK_SIZE)
        m = GC.Match(list(names), [g1, g2], [d1, d2], seed=k)
        m.mulligan(0, []); m.mulligan(1, [])
        steps = 0
        while m.phase == 'play' and steps < 1500:
            steps += 1
            s = m.active_seat(); v = m.view(s); me = v['me']
            for side in ('me', 'opp'):
                for mn in v[side]['board']:
                    LABELS.update(mn['status']); LABELS.update(mn.get('kw', []))
            acts = [('play', c) for c in me['hand'] if c['playable']] + [('attack', x) for x in me['board'] if x['can_attack'] and x['targets']]
            if m.power_info(m.P(s))['ok']:
                acts.append(('power', None))
            if not acts or rng.random() < .15:
                acts = [('end', None)]
            kind, x = rng.choice(acts)
            try:
                if kind == 'play':
                    m.play(s, x['i'], rng.choice(x['targets']) if x['targets'] else None, echo=x['echo'])
                elif kind == 'attack':
                    m.attack(s, x['uid'], rng.choice(x['targets']))
                elif kind == 'power':
                    m.power(s, None)
                else:
                    m.end_turn(s)
            except ValueError as e:
                errs[str(e)] += 1
            except Exception:
                pass
        logs += m.view(0)['log']
    return logs, errs


def bot_games(n):
    """Партії, де обидва боки грає ШІ комп'ютера (sim.py): його рядки журналу відрізняються від рушія."""
    import itertools
    decks = [(g, list(c)) for g in C.GODS for c in itertools.combinations(GC.packs_of(g) + GC.neutral_packs(), GC.DECK['packs']) if GC.deck_ok(g, list(c))]
    logs = []
    for k in range(n):
        rng = random.Random(100 + k)
        while True:
            (g1, p1), (g2, p2) = rng.sample(decks, 2)
            if g1 != g2 and not set(p1) & set(p2):
                break
        m = GC.Match(["Комп'ютер", 'Bob'], [g1, g2], [rng.sample(GC.deck_cards(p1), GC.DECK_SIZE), rng.sample(GC.deck_cards(p2), GC.DECK_SIZE)], seed=k)
        m.bot_mulligan(0); m.bot_mulligan(1)
        steps = 0
        while m.phase == 'play' and steps < 400:
            steps += 1
            s = m.active_seat()
            for st in range(m.BOT_STAGES):
                if m.phase != 'play':
                    break
                try:
                    m.bot_step(s, st)
                except Exception:
                    break
        logs += m.view(0)['log']
    return logs


def t_log_lines():
    logs, errs = play_games(25)
    logs += bot_games(12)
    uniq = sorted(set(re.sub(r'\d+', '#', l) for l in logs))
    check('журнал: зібрано рядків', len(logs) > 500, str(len(logs)))
    for lang in ('en', 'ru'):
        bad = []
        for l in sorted(set(logs)):
            tl = R.log_line(lang, l)
            if lang == 'en' and CYR.search(tl):
                bad.append((l, tl))
            elif lang == 'ru' and tl == l and CYR.search(l) and UKR.search(l):
                bad.append((l, tl))
            elif lang == 'ru' and UKR.search(tl):
                bad.append((l, tl))
        check(f'журнал {lang}: рядки партій перекладаються ({len(set(logs))} різних)', not bad, str(bad[:4]))
    for lang in ('en', 'ru'):
        miss = [e for e in errs if R.tr_msg(lang, e) == e]
        check(f'відхилені дії {lang}: тексти перекладаються ({len(errs)})', not miss, str(miss[:4]))


def t_status_labels():
    play_games(25)
    bases = {re.sub(r'\s+[\d+/\-]+$', '', x) for x in LABELS if not x.startswith('+')}
    check('стани/вміння: знайдено в партіях', len(bases) >= 15, str(sorted(bases)))
    for lang in ('en', 'ru'):
        d = ui_dict(lang)
        miss = sorted(b for b in bases if b not in d)
        check(f'стани/вміння {lang}: усі {len(bases)} назв є у словнику', not miss, str(miss))


def t_view_localized():
    g1, g2 = list(C.GODS)[:2]
    d1 = GC.deck_cards(GC.packs_of(g1)[:GC.DECK['packs']])[:GC.DECK_SIZE]; d2 = GC.deck_cards(GC.packs_of(g2)[:GC.DECK['packs']])[:GC.DECK_SIZE]
    m = GC.Match(['Alice', "Комп'ютер"], [g1, g2], [d1, d2], seed=1)
    v = m.view(0)
    for lang in ('en', 'ru'):
        lv = R.localize_view(v, lang)
        bad = [c['id'] for c in lv['me']['hand'] if c['name'] == next(x['name'] for x in v['me']['hand'] if x['id'] == c['id'])]
        check(f'view {lang}: імена карт у руці перекладено', not bad, str(bad[:4]))
        check(f'view {lang}: canonical god/id лишились', lv['me']['god'] == v['me']['god'] and [c['id'] for c in lv['me']['hand']] == [c['id'] for c in v['me']['hand']])
        check(f'view {lang}: бот локалізований, name_raw збережено', lv['opp']['name'] != "Комп'ютер" and lv['opp']['name_raw'] == "Комп'ютер")
    cat = R.localize_catalog(GC.CATALOG if hasattr(GC, 'CATALOG') else {'cards': {}, 'packs': {}, 'gods': {}}, 'en')
    check('каталог en: localize_catalog відпрацював', isinstance(cat, dict))


def t_rendered_images():
    ids = [c['id'] for c in all_cards()] + ['GOD_' + g for g in C.GODS] + ['BACK']
    for lang in ('en', 'ru'):
        d = os.path.join('online', 'static', 'cards', lang)
        if not os.path.isdir(d):
            check(f'картинки {lang}: каталог є', False, d); continue
        have = {os.path.splitext(f)[0] for f in os.listdir(d)}
        miss = [i for i in ids if i not in have]
        check(f'картинки {lang}: webp для всіх карт, богів і сорочки ({len(ids)})', not miss, str(miss[:6]))


def t_fonts():
    try:
        from fontTools.ttLib import TTFont
    except Exception:
        check('шрифти: fontTools недоступний (пропущено)', True); return
    fdir = os.path.join(ROOT, 'fonts')
    cm = {}
    for f in glob.glob(os.path.join(fdir, '*.ttf')):
        if any(x in os.path.basename(f) for x in ('Philosopher', 'Cormorant', 'Yeseva')):
            cm[os.path.basename(f)] = set(TTFont(f).getBestCmap())
    if not cm:
        check('шрифти: Philosopher/Cormorant/Yeseva знайдено', False, fdir); return
    for lang in ('en', 'ru'):
        d = i18n.data(lang)['cards']
        chars = set(''.join(v['name'] for v in d.values()))
        for fn, c in cm.items():
            miss = sorted(ch for ch in chars if ord(ch) not in c and not ch.isspace())
            check(f'шрифт {fn}: покриває назви карт {lang}', not miss, ''.join(miss))


def t_cache_version():
    """i18n.js підключається з ?v=N; N має дорівнювати V у самому i18n.js — інакше телефони беруть старий файл з кешу."""
    import re
    js = open(os.path.join(ROOT, 'online/static/i18n.js'), encoding='utf-8').read()
    html = open(os.path.join(ROOT, 'online/static/index.html'), encoding='utf-8').read()
    v = re.search(r', V = (\d+)', js).group(1)
    q = re.search(r'i18n\.js\?v=(\d+)', html).group(1)
    check('кеш: i18n.js?v= в index.html дорівнює V в i18n.js', v == q, f'V={v}, ?v={q}')


def t_icons_unique():
    """У кожного символу свій значок: карти суперника колись показували вовка, бо картинку взяли чужу (16.12.2026)."""
    import re, collections
    html = open(os.path.join(ROOT, 'online/static/index.html'), encoding='utf-8').read()
    d = html[html.index('const EMO_IC'):html.index('const EMO_RE')]
    prs = re.findall(r"'([^']+)': '([^']+)'", d)
    cnt = collections.Counter(v for _, v in prs)
    check('значки: жодна картинка не стоїть за двома символами', prs and max(cnt.values()) == 1, str([x for x in prs if cnt[x[1]] > 1]))
    lost = [v for _, v in prs if not v.startswith('em_') and not os.path.exists(os.path.join(ROOT, 'online/static/ui/icons', v + '.webp'))]
    check('значки: усі файли на місці', not lost, str(lost))


for n, f in list(globals().items()):
    if n.startswith('t_') and callable(f):
        try:
            f()
        except Exception as e:
            import traceback
            check(n + ' (виняток)', False, traceback.format_exc()[-500:])

ok = sum(1 for r in RES if r[1])
for name, good, d in RES:
    print(('OK   ' if good else 'FAIL ') + name + (('  — ' + d) if (d and not good) else ''))
print(f'\nПройдено {ok} з {len(RES)}')
sys.exit(0 if ok == len(RES) else 1)
