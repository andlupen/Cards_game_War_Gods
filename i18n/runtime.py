# -*- coding: utf-8 -*-
"""Серверні переклади: помилки, рядки хроніки партії, назви завдань, причини скринь, локалізація «подання стану».

Усі функції приймають lang ('uk' → без змін) і повертають рядок мовою гравця. Рушій і БД лишаються українськими.
"""
import copy
import re

from . import norm, data, card_name, card_text, god_name

# ---------------------------------------------------------------- множина (uk/ru мають 3 форми, en — 2)
def plural(lang, n, one, few, many):
    n = abs(int(n))
    if lang == 'en':
        return one if n == 1 else many
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


# ---------------------------------------------------------------- прості повідомлення (помилки, fatal)
MSG = {
    'en': {
        'Напишіть хоч кілька слів': 'Write at least a few words',
        'Дякуємо! Ви вже надіслали багато відгуків — спробуйте трохи пізніше': "Thanks! You've sent a lot of feedback already — please try again a bit later",
        'Перездачу вже зроблено': 'Mulligan already done',
        'Зараз не фаза гри': 'It is not the play phase',
        'Зараз хід суперника': "It is the opponent's turn",
        'Іскри немає': 'You have no Spark',
        'Немає такої карти': 'No such card',
        'Немає вибору Передбачення': 'No Foresight choice pending',
        'Спершу оберіть карту Передбачення': 'Pick a Foresight card first',
        'Введіть назву колоди': 'Enter a deck name',
        'Можна зберегти не більше 3 колод — видаліть зайву': 'You can save up to 3 decks — delete one first',
        'Колода порожня або має зайві карти': 'The deck is empty or has invalid cards',
        'Цю карту зараз не можна зіграти': 'This card cannot be played now',
        'Невірна ціль': 'Invalid target',
        'Немає такої істоти': 'No such creature',
        'Наказ зараз недоступний': 'Command is not available now',
        'Оберіть ціль наказу': 'Choose a target for the Command',
        'Ця істота зараз не може атакувати': 'This creature cannot attack now',
        'Цю ціль зараз не можна атакувати': 'This target cannot be attacked now',
        'Бог зараз не може атакувати': 'Your god cannot attack now',
        'Силу бога зараз не можна використати': 'The god power cannot be used now',
        'Невідомий бог': 'Unknown god',
        'Спершу почни похід': 'Start a campaign first',
        'Похід уже триває': 'The campaign is already under way',
        'Похід завершено. Почни новий': 'The campaign is over. Start a new one',
        'Спершу закінчи поточну облогу': 'Finish the current siege first',
        'Спершу закінчи розпочатий бій': 'Finish the battle you started first',
        'Накази скінчилися. Нові будуть завтра': 'No orders left. New ones arrive tomorrow',
        'Ти вже маєш землю в цьому краї': 'You already have land in this realm',
        'Спершу обери покровителя й отримай землю': 'Choose a patron and get your land first',
        'Кратер ще зачинено': 'The Crater is still closed',
        'Рідну землю гравця захопити не можна': "A player's home land cannot be taken",
        'Це запас новачка: перші 7 днів його бере лише він': "This is a newcomer's reserve: for the first 7 days only they can take it",
        'Цю ділянку вже облягають': 'This land is already under siege',
        "Щоб нападати на гравців, прив'яжи Telegram": 'Link Telegram to attack other players',
        'Цей гравець має вдвічі менше землі, ніж ти. Обери рівного': 'This player has less than half of your land. Choose an equal',
        'Сьогодні на цього гравця вже досить нападали': 'This player has been attacked enough today',
        'Ти вже тричі за добу нападав на цього гравця': 'You have already attacked this player three times in 24 hours',
        "Дику землю боронить комп'ютер": 'Wild land is defended by the computer',
        'Час на відповідь минув: землю боронить бот': 'Time to answer is over: a bot defends the land',
        'Ще чекаємо: власник має 24 години, щоб прийти на бій': 'Still waiting: the owner has 24 hours to come to battle',
        '«Війну за землі» ще не відкрито': 'War for Land is not open yet',
        "У цій кімнаті двоє б'ються за землю": 'Two players are fighting for land in this room',
        'Суперник ще має час на хід': 'Your opponent still has time to move',
        'Зараз твій хід': 'It is your turn now',
        'Облоги немає': 'There is no siege',
        'Цей заклик уже не діє': 'This call for aid is no longer active',
        'Підмогу має надати друг': 'Aid must come from a friend',
        'Сьогодні ти вже допомагав другові': 'You have already helped a friend today',
        'Сьогодні цьому гравцеві вже допомогли': 'This player has already been helped today',
        'Нагорода за допомогу другові': 'Reward for helping a friend',
        '«Похід» ще не відкрито': 'The Campaign is not open yet',
        'Данина з володінь': 'Tribute from your lands',
        'Сьогоднішню данину вже зібрано': "Today's tribute is already collected",
        'Такої ділянки немає': 'There is no such land',
        'Ця ділянка вже твоя': 'This land is already yours',
        'Облягати можна лише ділянку поруч зі своєю землею': 'You can only besiege land next to your own',
        'Гарнізон відбився. Спробуй цю ділянку завтра': 'The garrison held out. Try this land tomorrow',
        'Колода: невірний список карт': 'Deck: invalid card list',
        'У колоді є карта, якої не можна брати цьому богу': 'The deck has a card this god cannot take',
        'Цих нагород немає у вашій колекції': 'You do not own these rewards',
        'Нагороду можна взяти лише один раз': 'A reward can be taken only once',
        'Партія вже йде': 'A match is already in progress',
        'Режим кімнати змінився — оберіть колоду ще раз': 'The room mode changed — choose your deck again',
        'Колода: 3 знамена свого бога або 2 свого + 1 нейтральне': 'Deck: 3 banners of your god, or 2 of yours + 1 neutral',
        'Колода: 2 знамена свого бога або 1 свого + 1 нейтральне': 'Deck: 2 banners of your god, or 1 of yours + 1 neutral',
        'Цього бога вже взяв суперник': 'The opponent has already taken this god',
        'Одне зі знамен уже взяв суперник': 'The opponent has already taken one of these banners',
        'Режим обирає той, хто створив кімнату': 'The room creator chooses the mode',
        'Невідомий режим': 'Unknown mode',
        'Спершу оберіть бога': 'Choose a god first',
        'Невідома фраза': 'Unknown phrase',
        'Партія ще не почалась': 'The match has not started yet',
        'Невідома дія': 'Unknown action',
        'Партія ще йде': 'The match is still in progress',
        'У кімнаті вже двоє': 'The room already has two players',
        'Помилка': 'Error',
        'Відкрийте гру через бота в Telegram.': 'Open the game through the bot in Telegram.',
        'У кімнаті вже двоє гравців.': 'The room already has two players.',
        'Твій друг зіграв першу партію — ось скриня!': 'Your friend played their first match — here is a chest!',
        'Твій друг зіграв першу партію': 'Your friend played their first match',
        'Скриня за перемоги й завдання': 'Chest for wins and quests',
        'Нагорода за щоденні завдання': 'Reward for daily quests',
        "Комп'ютер": 'Computer',
        'Гравець': 'Player',
    },
    'ru': {
        'Напишіть хоч кілька слів': 'Напишите хотя бы несколько слов',
        'Дякуємо! Ви вже надіслали багато відгуків — спробуйте трохи пізніше': 'Спасибо! Вы уже отправили много отзывов — попробуйте чуть позже',
        'Перездачу вже зроблено': 'Пересдача уже сделана',
        'Зараз не фаза гри': 'Сейчас не фаза игры',
        'Зараз хід суперника': 'Сейчас ход соперника',
        'Іскри немає': 'Искры нет',
        'Немає такої карти': 'Нет такой карты',
        'Немає вибору Передбачення': 'Нет выбора Предвидения',
        'Спершу оберіть карту Передбачення': 'Сначала выберите карту Предвидения',
        'Введіть назву колоди': 'Введите название колоды',
        'Можна зберегти не більше 3 колод — видаліть зайву': 'Можно сохранить не больше 3 колод — удалите лишнюю',
        'Колода порожня або має зайві карти': 'Колода пуста или содержит лишние карты',
        'Цю карту зараз не можна зіграти': 'Эту карту сейчас нельзя сыграть',
        'Невірна ціль': 'Неверная цель',
        'Немає такої істоти': 'Нет такого существа',
        'Наказ зараз недоступний': 'Приказ сейчас недоступен',
        'Оберіть ціль наказу': 'Выберите цель приказа',
        'Ця істота зараз не може атакувати': 'Это существо сейчас не может атаковать',
        'Цю ціль зараз не можна атакувати': 'Эту цель сейчас нельзя атаковать',
        'Бог зараз не може атакувати': 'Бог сейчас не может атаковать',
        'Силу бога зараз не можна використати': 'Силу бога сейчас нельзя использовать',
        'Невідомий бог': 'Неизвестный бог',
        'Спершу почни похід': 'Сначала начни поход',
        'Похід уже триває': 'Поход уже идёт',
        'Похід завершено. Почни новий': 'Поход завершён. Начни новый',
        'Спершу закінчи поточну облогу': 'Сначала закончи текущую осаду',
        'Спершу закінчи розпочатий бій': 'Сначала закончи начатый бой',
        'Накази скінчилися. Нові будуть завтра': 'Приказы закончились. Новые будут завтра',
        'Ти вже маєш землю в цьому краї': 'У тебя уже есть земля в этом краю',
        'Спершу обери покровителя й отримай землю': 'Сначала выбери покровителя и получи землю',
        'Кратер ще зачинено': 'Кратер ещё закрыт',
        'Рідну землю гравця захопити не можна': 'Родную землю игрока захватить нельзя',
        'Це запас новачка: перші 7 днів його бере лише він': 'Это запас новичка: первые 7 дней его берёт только он',
        'Цю ділянку вже облягають': 'Этот участок уже осаждают',
        "Щоб нападати на гравців, прив'яжи Telegram": 'Чтобы нападать на игроков, привяжи Telegram',
        'Цей гравець має вдвічі менше землі, ніж ти. Обери рівного': 'У этого игрока вдвое меньше земли, чем у тебя. Выбери равного',
        'Сьогодні на цього гравця вже досить нападали': 'Сегодня на этого игрока уже достаточно нападали',
        'Ти вже тричі за добу нападав на цього гравця': 'Ты уже трижды за сутки нападал на этого игрока',
        "Дику землю боронить комп'ютер": 'Дикую землю защищает компьютер',
        'Час на відповідь минув: землю боронить бот': 'Время на ответ истекло: землю защищает бот',
        'Ще чекаємо: власник має 24 години, щоб прийти на бій': 'Ещё ждём: у владельца 24 часа, чтобы прийти на бой',
        '«Війну за землі» ще не відкрито': '«Война за земли» ещё не открыта',
        "У цій кімнаті двоє б'ються за землю": 'В этой комнате двое сражаются за землю',
        'Суперник ще має час на хід': 'У соперника ещё есть время на ход',
        'Зараз твій хід': 'Сейчас твой ход',
        'Облоги немає': 'Осады нет',
        'Цей заклик уже не діє': 'Этот призыв уже не действует',
        'Підмогу має надати друг': 'Помощь должен оказать друг',
        'Сьогодні ти вже допомагав другові': 'Сегодня ты уже помогал другу',
        'Сьогодні цьому гравцеві вже допомогли': 'Сегодня этому игроку уже помогли',
        'Нагорода за допомогу другові': 'Награда за помощь другу',
        '«Похід» ще не відкрито': '«Поход» ещё не открыт',
        'Данина з володінь': 'Дань с владений',
        'Сьогоднішню данину вже зібрано': 'Сегодняшняя дань уже собрана',
        'Такої ділянки немає': 'Такой земли нет',
        'Ця ділянка вже твоя': 'Эта земля уже твоя',
        'Облягати можна лише ділянку поруч зі своєю землею': 'Осаждать можно только землю рядом со своей',
        'Гарнізон відбився. Спробуй цю ділянку завтра': 'Гарнизон отбился. Попробуй эту землю завтра',
        'Колода: невірний список карт': 'Колода: неверный список карт',
        'У колоді є карта, якої не можна брати цьому богу': 'В колоде есть карта, которую этому богу брать нельзя',
        'Цих нагород немає у вашій колекції': 'Этих наград нет в вашей коллекции',
        'Нагороду можна взяти лише один раз': 'Награду можно взять только один раз',
        'Партія вже йде': 'Партия уже идёт',
        'Режим кімнати змінився — оберіть колоду ще раз': 'Режим комнаты изменился — выберите колоду ещё раз',
        'Колода: 3 знамена свого бога або 2 свого + 1 нейтральне': 'Колода: 3 знамени своего бога или 2 своего + 1 нейтральное',
        'Колода: 2 знамена свого бога або 1 свого + 1 нейтральне': 'Колода: 2 знамени своего бога или 1 своего + 1 нейтральное',
        'Цього бога вже взяв суперник': 'Этого бога уже взял соперник',
        'Одне зі знамен уже взяв суперник': 'Одно из знамён уже взял соперник',
        'Режим обирає той, хто створив кімнату': 'Режим выбирает тот, кто создал комнату',
        'Невідомий режим': 'Неизвестный режим',
        'Спершу оберіть бога': 'Сначала выберите бога',
        'Невідома фраза': 'Неизвестная фраза',
        'Партія ще не почалась': 'Партия ещё не началась',
        'Невідома дія': 'Неизвестное действие',
        'Партія ще йде': 'Партия ещё идёт',
        'У кімнаті вже двоє': 'В комнате уже двое',
        'Помилка': 'Ошибка',
        'Відкрийте гру через бота в Telegram.': 'Откройте игру через бота в Telegram.',
        'У кімнаті вже двоє гравців.': 'В комнате уже двое игроков.',
        'Твій друг зіграв першу партію — ось скриня!': 'Твой друг сыграл первую партию — вот сундук!',
        'Твій друг зіграв першу партію': 'Твой друг сыграл первую партию',
        'Скриня за перемоги й завдання': 'Сундук за победы и задания',
        'Нагорода за щоденні завдання': 'Награда за ежедневные задания',
        "Комп'ютер": 'Компьютер',
        'Гравець': 'Игрок',
    },
}

# повідомлення з підстановками: (regex на українському тексті, шаблон; {n} — числа/назви з регексу)
PAT = [
    (r'^У колоді має бути рівно (?P<n>\d+) карт$',
     {'en': 'The deck must have exactly {n} cards', 'ru': 'В колоде должно быть ровно {n} карт'}),
    (r'^Забагато копій карти «(?P<c>.+)»$',
     {'en': 'Too many copies of «{c}»', 'ru': 'Слишком много копий карты «{c}»'}),
    (r'^У колоді: до (?P<o>\d+) нагород і (?P<l>\d+) легендарн[іа] \(★★\)$',
     {'en': 'In the deck: up to {o} rewards and {l} legendary (★★)', 'ru': 'В колоде: до {o} наград и {l} легендарных (★★)'}),
    (r'^Нейтральних карт — не більше (?P<n>\d+)$',
     {'en': 'No more than {n} neutral cards', 'ru': 'Нейтральных карт — не более {n}'}),
    (r'^Кратер відкриють (?P<n>\d+) святилища$',
     {'en': 'Hold {n} shrines to open the Crater', 'ru': 'Кратер откроют {n} святилища'}),
    (r'^«Війна за землі» відкриється після (?P<n>\d+) партій$',
     {'en': 'War for Land opens after {n} games', 'ru': '«Война за земли» откроется после {n} партий'}),
    (r'^«Похід» відкриється після (?P<n>\d+) партій$',
     {'en': 'The Campaign opens after {n} games', 'ru': '«Поход» откроется после {n} партий'}),
    (r'^Данина йде від (?P<n>\d+) ділянок$',
     {'en': 'Tribute starts at {n} lands', 'ru': 'Дань идёт от {n} земель'}),
    (r'^Кімнату (?P<code>\S+) не знайдено\. Створіть нову\.$',
     {'en': 'Room {code} not found. Create a new one.', 'ru': 'Комната {code} не найдена. Создайте новую.'}),
    (r'^(?P<n>\d+)-та перемога$',
     {'en': 'Win #{n}', 'ru': '{n}-я победа'}),
    (r'^(?P<n>\d+)-та перемога — сяйлива карта$',
     {'en': 'Win #{n}: a shining card', 'ru': '{n}-я победа — сияющая карта'}),
    (r"^(?P<n>\d+)-та перемога над комп'ютером$",
     {'en': 'Win #{n} against the computer', 'ru': '{n}-я победа над компьютером'}),
    (r'^(?P<n>\d+) перемог[иі]? поспіль$', None),          # множина — окремо нижче
    (r'^(?P<n>\d+) поразки поспіль — утішна скриня$', None),
]


def _pat_special(lang, s):
    m = re.match(r'^(\d+) перемог[иі]? поспіль$', s)
    if m:
        n = int(m.group(1))
        return f'{n} wins in a row' if lang == 'en' else f"{n} {plural('ru', n, 'победа', 'победы', 'побед')} подряд"
    m = re.match(r'^(\d+) поразки поспіль — утішна скриня$', s)
    if m:
        n = int(m.group(1))
        return (f'{n} losses in a row — consolation chest' if lang == 'en'
                else f"{n} {plural('ru', n, 'поражение', 'поражения', 'поражений')} подряд — утешительный сундук")
    return None


def tr_msg(lang, s):
    """Переклад службового повідомлення (помилка, fatal, причина скрині). Невідоме — без змін."""
    lang = norm(lang)
    if lang == 'uk' or not isinstance(s, str):
        return s
    t = MSG[lang].get(s)
    if t:
        return t
    sp = _pat_special(lang, s)
    if sp:
        return sp
    for rx, tpl in PAT:
        if tpl is None:
            continue
        m = re.match(rx, s)
        if m:
            d = m.groupdict()
            if 'c' in d:
                d['c'] = card_name_by_uk(lang, d['c'])
            return tpl[lang].format(**d)
    return s


# ---------------------------------------------------------------- назви карт: українська → мова
_names = {}


def names_map(lang):
    """{українська назва картки/жетона/сили/бога: переклад}."""
    if lang not in _names:
        import cards, rares
        d = data(lang)
        mp = {}
        for c in list(cards.CARDS) + list(rares.RARES) + list(cards.TOKENS.values()):
            t = d['cards'].get(c['id'])
            if t:
                mp.setdefault(c['name'], t['name'])
        for g, info in d['gods'].items():
            mp[g] = info['name']
            mp.setdefault(cards.GODS[g]['power'], info['power'])
        mp["Комп'ютер"] = MSG[lang]["Комп'ютер"]
        _names[lang] = mp
    return _names[lang]


def card_name_by_uk(lang, name):
    return names_map(lang).get(name, name)


# ---------------------------------------------------------------- хроніка партії
# група c, c2… — назви істот/карт/богів (перекладаються за словником); решта — як є
LOG = [
    (r'^  (?P<p>.+?): колода порожня — Виснаження (?P<d>\d+)$',
     {'en': '  {p}: deck is empty — Fatigue {d}', 'ru': '  {p}: колода пуста — Истощение {d}'}),
    (r'^  (?P<p>.+?): ПРОБУДЖЕННЯ$', {'en': '  {p}: AWAKENING', 'ru': '  {p}: ПРОБУЖДЕНИЕ'}),
    (r'^  Оберіг (?P<c>.+?) відбив закляття$',
     {'en': '  Ward on {c} repelled the spell', 'ru': '  Оберег {c} отразил заклинание'}),
    (r'^  Щит (?P<c>.+?) поглинув (?P<n>\d+)$',
     {'en': '  Shield on {c} absorbed {n}', 'ru': '  Щит {c} поглотил {n}'}),
    (r'^  ☣ (?P<c>.+?) поглинає (?P<c2>.+?): (?P<s>\+\d+/\+\d+)$',
     {'en': '  ☣ {c} absorbs {c2}: {s}', 'ru': '  ☣ {c} поглощает {c2}: {s}'}),
    (r'^  ⚑ Наказ: (?P<c>.+)$', {'en': '  ⚑ Command: {c}', 'ru': '  ⚑ Приказ: {c}'}),
    (r'^  ✧ (?P<c>.+?) перетворюється на «(?P<c2>.+?)»$',
     {'en': '  ✧ {c} transforms into «{c2}»', 'ru': '  ✧ {c} превращается в «{c2}»'}),
    (r'^  ⚖ (?P<c>.+?) переходить до (?P<p>.+?)(?P<h> \(Найм\))?$',
     {'en': '  ⚖ {c} switches to {p}{h}', 'ru': '  ⚖ {c} переходит к {pd}{h}'}),
    (r'^  ⚖ (?P<c>.+?): Борг (?P<n>\d+)$', {'en': '  ⚖ {c}: Debt {n}', 'ru': '  ⚖ {c}: Долг {n}'}),
    (r"^  ✦ (?P<c>.+?) відроджується з 1 здоров'ям$",
     {'en': '  ✦ {c} is reborn with 1 health', 'ru': '  ✦ {c} возрождается с 1 здоровьем'}),
    (r'^  † (?P<p>.+?): (?P<c>.+?) гине$', {'en': '  † {p}: {c} dies', 'ru': '  † {p}: {c} гибнет'}),
    (r'^  ⚑ Пастка (?P<p>.+?): (?P<c>.+)$',
     {'en': "  ⚑ {p}'s Trap: {c}", 'ru': '  ⚑ Ловушка {p}: {c}'}),
    (r'^  ✦ Посилення (?P<n>\d+): «(?P<c>.+)»$',
     {'en': '  ✦ Empower {n}: «{c}»', 'ru': '  ✦ Усиление {n}: «{c}»'}),
    (r'^  (?P<p>.+?) ставить пастку \((?P<n>-?\d+)\)$',
     {'en': '  {p} sets a trap ({n})', 'ru': '  {p} ставит ловушку ({n})'}),
    (r'^  (?P<p>.+?) грає «(?P<c>.+)» \((?P<n>-?\d+)\)$',
     {'en': '  {p} plays «{c}» ({n})', 'ru': '  {p} играет «{c}» ({n})'}),
    (r'^  ⚭ Пара: (?P<c>.+?) \+ (?P<c2>.+?) отримують Зростання 1$',
     {'en': '  ⚭ Pair: {c} + {c2} gain Growth 1', 'ru': '  ⚭ Пара: {c} + {c2} получают Рост 1'}),
    (r"^  🌀 Сум'яття: (?P<c>.+?) б'є навмання$",
     {'en': '  🌀 Confusion: {c} strikes at random', 'ru': '  🌀 Смятение: {c} бьёт наугад'}),
    (r'^  ⚔ Герой (?P<p>.+?) \((?P<a>-?\d+)\) → (?P<t>.+)$',
     {'en': '  ⚔ God {p} ({a}) → {t}', 'ru': '  ⚔ Бог {p} ({a}) → {t}'}),
    (r'^  ⚔ (?P<c>.+?) \((?P<a>-?\d+)/(?P<h>-?\d+)\) → (?P<t>.+)$',
     {'en': '  ⚔ {c} ({a}/{h}) → {t}', 'ru': '  ⚔ {c} ({a}/{h}) → {t}'}),
    (r'^  ➹ Надмір (?P<c>.+?): (?P<n>\d+) у ворожого бога$',
     {'en': '  ➹ Overkill {c}: {n} to the enemy god', 'ru': '  ➹ Избыток {c}: {n} во вражеского бога'}),
    (r'^  Шипи (?P<c>.+?): (?P<c2>.+?) отримує (?P<n>\d+)$',
     {'en': '  Thorns on {c}: {c2} takes {n}', 'ru': '  Шипы {c}: {c2} получает {n}'}),
    (r'^  (?P<c>.+?): Очищення — стани знято$', {'en': '  {c}: Purified — states removed', 'ru': '  {c}: Очищение — состояния сняты'}),
    (r'^  Броня (?P<c>.+?): удар (?P<n>\d+) → (?P<m>\d+)$', {'en': '  Armor on {c}: hit {n} → {m}', 'ru': '  Броня {c}: удар {n} → {m}'}),
    (r'^  Броня (?P<c>.+?) відбила удар (?P<n>\d+)$',
     {'en': '  Armor on {c} blocked a hit of {n}', 'ru': '  Броня {c} отразила удар {n}'}),
    (r'^— Хід (?P<t>\d+): (?P<p>.+?) \[(?P<g>.+?)\] ♥(?P<h>-?\d+) мана (?P<m>\d+) \| суперник ♥(?P<o>-?\d+)$',
     {'en': '— Turn {t}: {p} [{g}] ♥{h} mana {m} | opponent ♥{o}', 'ru': '— Ход {t}: {p} [{g}] ♥{h} мана {m} | соперник ♥{o}'}),
    (r'^Першим ходить (?P<p>.+?) \((?P<g>.+?)\)\. (?P<p2>.+?) отримує Іскру\.$',
     {'en': '{p} ({g}) goes first. {p2} gets the Spark.', 'ru': '{p} ({g}) ходит первым. {p2} получает Искру.'}),
    (r'^Партію завершено: перемога (?P<p>.+)!$',
     {'en': 'Match over: {p} wins!', 'ru': 'Партия завершена: победа {p}!'}),
    (r'^Партію завершено: нічия$', {'en': 'Match over: a draw', 'ru': 'Партия завершена: ничья'}),
    (r'^(?P<p>.+?) обирає карту Передбачення\.$',
     {'en': '{p} picks a Foresight card.', 'ru': '{p} выбирает карту Предвидения.'}),
    (r'^(?P<p>.+?) перездає (?P<n>\d+) карт\.$',
     {'en': '{p} mulligans {n} cards.', 'ru': '{p} пересдаёт карты: {n}.'}),
    (r'^(?P<p>.+?) використовує Іскру \(\+1 мана\)$',
     {'en': '{p} uses the Spark (+1 mana)', 'ru': '{p} использует Искру (+1 мана)'}),
    (r'^  (?P<p>.+?): сила «(?P<c>[^»]+)»$',
     {'en': '  {p}: power «{c}»', 'ru': '  {p}: сила «{c}»'}),
    (r'^  (?P<p>.+?): сила «(?P<c>[^»]+)» → (?P<t>.+)$',
     {'en': '  {p}: power «{c}» → {t}', 'ru': '  {p}: сила «{c}» → {t}'}),
    (r'^  (?P<p>.+?) використовує Іскру$',
     {'en': '  {p} uses the Spark', 'ru': '  {p} использует Искру'}),
    (r'^(?P<p>.+?) здається\.$', {'en': '{p} concedes.', 'ru': '{p} сдаётся.'}),
    (r'^  жертва: (?P<c>.+)$', {'en': '  sacrificed: {c}', 'ru': '  жертва: {c}'}),
    (r'^  🎲 (?P<c>.+?): випало (?P<n>\d+)$',
     {'en': '  🎲 {c}: rolled {n}', 'ru': '  🎲 {c}: выпало {n}'}),
    (r'^  ⚖ (?P<c>.+?) лишається назавжди$',
     {'en': '  ⚖ {c} stays permanently', 'ru': '  ⚖ {c} остаётся навсегда'}),
]
_LOG_RX = [(re.compile(rx), tpl) for rx, tpl in LOG]
_HERO = {'en': 'GOD', 'ru': 'БОГ'}


def log_line(lang, line):
    """Рядок хроніки мовою lang. Назви істот і богів міняємо за словником; імена гравців лишаються."""
    lang = norm(lang)
    if lang == 'uk' or not line:
        return line
    nm = names_map(lang)
    for rx, tpl in _LOG_RX:
        m = rx.match(line)
        if not m:
            continue
        d = m.groupdict()
        for k, v in list(d.items()):
            if v is None:
                d[k] = ''
            elif k == 'c' or k == 'c2':
                d[k] = nm.get(v, v)
            elif k == 'g':
                d[k] = nm.get(v, v)
            elif k == 't' and not v.isdigit():
                d[k] = _HERO[lang] if v == 'ГЕРОЙ' else nm.get(v, v)
            elif k == 'p' or k == 'p2':
                d[k] = nm.get(v, v) if v == "Комп'ютер" else v
            elif k == 'h' and v.startswith(' ('):
                d[k] = ' (Hire)' if lang == 'en' else ' (Наём)'
        d['pd'] = 'Компьютеру' if (lang == 'ru' and m.groupdict().get('p') == "Комп'ютер") else d.get('p', '')
        return tpl[lang].format(**d)
    return line


# ---------------------------------------------------------------- завдання
QUEST = {
    'win': ('Виграй партію', {'en': 'Win a match', 'ru': 'Выиграй партию'}),
    'play2': ('Зіграй 2 партії', {'en': 'Play 2 matches', 'ru': 'Сыграй 2 партии'}),
    'spells': ('Зіграй 5 заклять', {'en': 'Play 5 spells', 'ru': 'Сыграй 5 заклинаний'}),
    'kill': ('Знищ 6 ворожих істот', {'en': 'Destroy 6 enemy creatures', 'ru': 'Уничтожь 6 вражеских существ'}),
    'god': ('Зіграй партію за {x}', {'en': 'Play a match as {x}', 'ru': 'Сыграй партию за {x}'}),
    'dmg': ('Завдай 15 пошкоджень ворожому богові', {'en': 'Deal 15 damage to the enemy god', 'ru': 'Нанеси 15 урона вражескому богу'}),
    'minion': ('Зіграй 8 істот', {'en': 'Play 8 creatures', 'ru': 'Сыграй 8 существ'}),
    'power': ('Використай силу бога 4 рази', {'en': 'Use your god power 4 times', 'ru': 'Используй силу бога 4 раза'}),
    'hp10': ("Виграй, маючи 10+ здоров'я", {'en': 'Win with 10+ health', 'ru': 'Выиграй, имея 10+ здоровья'}),
    'cards': ('Зіграй 12 карт', {'en': 'Play 12 cards', 'ru': 'Сыграй 12 карт'}),
}
_GOD_ACC_RU = {'Аурелія': 'Аурелию', 'Мортесса': 'Мортессу', 'Ферон': 'Ферона', 'Селестор': 'Селестора', 'Каліксар': 'Каликсара'}
_GOD_ACC_UK = {'Аурелія': 'Аурелію', 'Мортесса': 'Мортессу', 'Ферон': 'Ферона', 'Селестор': 'Селестора', 'Каліксар': 'Каліксара'}


def quest_title(lang, qid, arg=''):
    """Назва завдання мовою lang (qid — ключ POOL, arg — бог для «Зіграй партію за …»)."""
    lang = norm(lang)
    uk, tr = QUEST[qid]
    if lang == 'uk':
        return uk.replace('{x}', _GOD_ACC_UK.get(arg, arg or ''))
    x = _GOD_ACC_RU.get(arg, arg or '') if lang == 'ru' else god_name('en', arg) if arg else ''
    return tr[lang].replace('{x}', x)


_rev = {}


def quest_tr(lang, uk_title):
    """Переклад уже готової української назви завдання (з room.qnew)."""
    lang = norm(lang)
    if lang == 'uk':
        return uk_title
    if not _rev:
        for qid in QUEST:
            for arg in (list(_GOD_ACC_UK) if qid == 'god' else ['']):
                _rev[quest_title('uk', qid, arg)] = (qid, arg)
    k = _rev.get(uk_title)
    return quest_title(lang, *k) if k else uk_title


# ---------------------------------------------------------------- подання стану для клієнта
CLASSIC_TEXT = {}      # класичні тексти карт окремих гравців; заповнює online/variants.py


def _loc_card_fields(lang, d):
    """Підмінити name/text у словнику картки за її id (тільки відображення; id лишається)."""
    cid = d.get('id')
    if not cid:
        return
    n = card_name(lang, cid)
    if n:
        d['name'] = n
    if 'text' in d:
        t = CLASSIC_TEXT.get(lang, {}).get(cid) if d.get('classic') else card_text(lang, cid, None)
        if t is not None:
            d['text'] = t


def localize_view(v, lang):
    """Локалізований дубль подання стану гри (Match.view). Канонічні поля (god, status, kw, id) не чіпаємо.

    Додаємо log_raw (оригінал для розбору клієнтом: хто що зіграв), name_raw гравців, а log/name/text — мовою гравця."""
    lang = norm(lang)
    if lang == 'uk':
        return v
    v = copy.deepcopy(v)
    nm = names_map(lang)
    v['log_raw'] = v.get('log', [])
    v['log'] = [log_line(lang, l) for l in v.get('log', [])]
    for side in ('me', 'opp'):
        s = v.get(side)
        if not s:
            continue
        s['name_raw'] = s['name']
        if s['name'] == "Комп'ютер":
            s['name'] = nm["Комп'ютер"]
        for m in s.get('board', []):
            _loc_card_fields(lang, m)
        for c in s.get('hand', []) + s.get('echo', []):
            _loc_card_fields(lang, c)
        if s.get('relic'):
            _loc_card_fields(lang, s['relic'])
        pw = s.get('power')
        if pw:
            pw['name'] = nm.get(pw['name'], pw['name'])
            g = s['god']
            if g in data(lang)['gods']:
                pw['text'] = data(lang)['gods'][g]['power_text']
    if v.get('qnew'):
        v['qnew'] = [quest_tr(lang, q) for q in v['qnew']]
    return v


def localize_lobby(v, lang):
    lang = norm(lang)
    if lang == 'uk':
        return v
    v = copy.deepcopy(v)
    for s in v.get('seats', []):
        s['name_raw'] = s['name']
        if s.get('bot'):
            s['name'] = MSG[lang]["Комп'ютер"]
    return v


def localize_catalog(cat, lang):
    """Каталог карт для клієнта мовою lang: name/text/theme перекладені, канонічні ключі (id, бог) і name_uk/text_uk збережені."""
    lang = norm(lang)
    if lang == 'uk':
        return cat
    cat = copy.deepcopy(cat)
    d = data(lang)
    for cid, c in cat['cards'].items():
        c['name_uk'], c['text_uk'] = c['name'], c.get('text', '')
        t = d['cards'].get(cid)
        if t:
            c['name'], c['text'] = t['name'], t['text']
    import cards as C
    for k, p in cat['packs'].items():
        p['name_uk'] = p['name']
        p['god_name'] = god_name(lang, p['god'])
        if k in d['packs']:
            p['name'], p['theme'] = d['packs'][k]['name'], d['packs'][k]['theme']
    for g, info in cat['gods'].items():
        info.update(d['gods'][g])
    cat['neutral_name'] = d['neutral']
    return cat
