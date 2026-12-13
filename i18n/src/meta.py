# -*- coding: utf-8 -*-
"""Переклади «метаданих» карт: боги, знамена, типи, підтипи, примітки-нагадування на картах.
Українська — першоджерело; тут лише en і ru. build_json.py зливає це з cards_*.txt у i18n/cards_<lang>.json."""

GLOSSARY = """
uk -> ru -> en (ключові терміни; тримати однаково в картах, інтерфейсі, логу)
Охоронець -> Страж -> Guardian
Передсмертний хрип -> Предсмертный хрип -> Last Breath
Клич -> Клич -> Rally
Щит -> Щит -> Shield
Броня -> Броня -> Armor
Оберіг -> Оберег -> Ward
Тінь -> Тень -> Shadow
Лють -> Ярость -> Fury
Подвійний удар -> Двойной удар -> Double Strike
Шипи -> Шипы -> Thorns
Регенерація -> Регенерация -> Regeneration
Відродження -> Возрождение -> Rebirth
Передбачення -> Предвидение -> Foresight
Відлуння -> Эхо -> Echo
Ривок -> Рывок -> Dash
Наскок -> Наскок -> Pounce
Смертоносність -> Смертоносность -> Lethal
Вампіризм -> Вампиризм -> Vampirism
Зграя -> Стая -> Pack
Зростання -> Рост -> Growth
Чари -> Чары -> Spellcraft
Приспати / Сон -> Усыпить / Сон -> Lull / Sleep
Прокляти / Прокляття -> Проклясть / Проклятие -> Curse
Зцілення -> Исцеление -> Heal
Склеп -> Склеп -> Crypt
Пастка -> Ловушка -> Trap
Пожертвувати -> Принести в жертву -> Sacrifice
Міцність -> Прочность -> Durability
Борг -> Долг -> Debt
Найм / Найнятий / Перекуплений -> Наём / Нанятый / Перекупленный -> Hire / Hired / Bought out
Наказ -> Приказ -> Command
Сусідство -> Соседство -> Adjacency
Поглинання -> Поглощение -> Absorb
Пара -> Пара -> Pair
Надмір -> Избыток -> Overkill
Сум'яття -> Смятение -> Confusion
Посилення -> Усиление -> Empower
Перетворення -> Превращение -> Transform
Опік / Гниль / Кровотеча -> Ожог / Гниль / Кровотечение -> Burn / Rot / Bleed
Виснаження -> Истощение -> Fatigue
Істота/Закляття/Реліквія/Знамено -> Существо/Заклинание/Реликвия/Знамя -> Creature/Spell/Relic/Banner
Скарбниця / Скриня -> Сокровищница / Сундук -> Treasury / Chest
Кузня колод -> Кузница колод -> Deck Forge
Іскра -> Искра -> Spark
Боги: Аурелія Мортесса Ферон Селестор Каліксар -> Аурелия Мортесса Ферон Селестор Каликсар -> Aurelia Mortessa Feron Celestor Kaliksar
""".strip()

_SUB = {
    'en': {'Людина': 'Human', 'Звір': 'Beast', 'Нежить': 'Undead', 'Конструкт': 'Construct', 'Дух': 'Spirit',
           'Елементаль': 'Elemental', 'Чудовисько': 'Monster', 'Небожитель': 'Celestial', 'Дракон': 'Dragon',
           'Богиня': 'Goddess', 'Бог': 'God', 'Ангел': 'Angel', 'Велетень': 'Giant', 'Демон': 'Demon',
           'Тотем': 'Totem', 'Гоблін': 'Goblin'},
    'ru': {'Людина': 'Человек', 'Звір': 'Зверь', 'Нежить': 'Нежить', 'Конструкт': 'Конструкт', 'Дух': 'Дух',
           'Елементаль': 'Элементаль', 'Чудовисько': 'Чудовище', 'Небожитель': 'Небожитель', 'Дракон': 'Дракон',
           'Богиня': 'Богиня', 'Бог': 'Бог', 'Ангел': 'Ангел', 'Велетень': 'Великан', 'Демон': 'Демон',
           'Тотем': 'Тотем', 'Гоблін': 'Гоблин'},
}

_TYPE = {
    'en': {'creature': 'Creature', 'spell': 'Spell', 'trap': 'Trap', 'relic': 'Relic', 'banner': 'Banner'},
    'ru': {'creature': 'Существо', 'spell': 'Заклинание', 'trap': 'Ловушка', 'relic': 'Реликвия', 'banner': 'Знамя'},
}

_GODS = {
    'en': {
        'Аурелія': {'name': 'Aurelia', 'title': 'Lady of Dawn', 'domain': 'Light / Protection', 'power': 'Dawn Sentinel',
                    'power_text': 'Summon a 1/3 Sentinel token with Guardian.'},
        'Мортесса': {'name': 'Mortessa', 'title': 'Queen of Winter', 'domain': 'Death / Necromancy', 'power': 'Soul Harvest',
                     'power_text': 'Your god takes 1 damage. Draw 1 card.'},
        'Ферон': {'name': 'Feron', 'title': 'Lord of Beasts', 'domain': 'Nature / Beasts', 'power': 'Wild Call',
                  'power_text': 'A friendly creature gains Growth 1.'},
        'Селестор': {'name': 'Celestor', 'title': 'Starweaver', 'domain': 'Magic / Control', 'power': 'Star Spark',
                     'power_text': 'Deal 1 damage to any target.'},
        'Каліксар': {'name': 'Kaliksar', 'title': 'Lord of Deals', 'domain': 'Gold / Deals', 'power': 'Offer',
                     'power_text': 'Give an enemy creature Debt 1.'},
    },
    'ru': {
        'Аурелія': {'name': 'Аурелия', 'title': 'Владычица Рассвета', 'domain': 'Свет / Защита', 'power': 'Часовой рассвета',
                    'power_text': 'Призовите жетон Часовой 1/3 со Стражем.'},
        'Мортесса': {'name': 'Мортесса', 'title': 'Королева Зимы', 'domain': 'Смерть / Некромантия', 'power': 'Жатва душ',
                     'power_text': 'Ваш бог получает 1 урон. Возьмите 1 карту.'},
        'Ферон': {'name': 'Ферон', 'title': 'Владыка Зверей', 'domain': 'Природа / Звери', 'power': 'Дикий зов',
                  'power_text': 'Дружественное существо получает Рост 1.'},
        'Селестор': {'name': 'Селестор', 'title': 'Ткач Звёзд', 'domain': 'Магия / Контроль', 'power': 'Звёздная искра',
                     'power_text': 'Нанесите 1 урон любой цели.'},
        'Каліксар': {'name': 'Каликсар', 'title': 'Господин Сделок', 'domain': 'Золото / Сделки', 'power': 'Предложение',
                     'power_text': 'Дайте вражескому существу Долг 1.'},
    },
}

_PACKS = {
    'en': {
        'А1': ('Heavenly Watch', 'Guardians & Shields'), 'А2': ('Sacred Flame', 'Healing that strikes back'),
        'А3': ('Order of the Sun', 'Shields & buffs'), 'М1': ('Bone Legion', 'Skeletons & Last Breaths'),
        'М2': ('Black Blood', 'Lethal, Vampirism, paying in blood'), 'М3': ('Sacrificial Altar', 'Sacrificing your own creatures'),
        'Ф1': ('Wolf Pack', 'Fast assault, Pack'), 'Ф2': ('Ancient Grove', 'Growth & big beasts'),
        'Ф3': ('Forest Storm', 'Elemental spirits & thunder'), 'С1': ('Starvault', 'Spells & Spellcraft'),
        'С2': ('Mirror Tower', 'Traps & control'), 'С3': ('Fire Elementals', 'Elementals & flame'),
        'К1': ('Golden Notes', 'Debt: enemy creatures come over to you'), 'К2': ('Mercenary Legion', 'Hire enemy creatures for one turn'),
        'К3': ('Masks & Conspiracies', 'Exchange, betrayal & traps'), 'Н1': ('Sellswords', 'Cheap fighters & assault'),
        'Н2': ('Mechanisms', 'Constructs, defense & weapons'), 'Н3': ('Wandering Mages', 'General spells & healing'),
        'Н4': ('Monsters', 'Big late-game creatures'),
    },
    'ru': {
        'А1': ('Небесная Стража', 'Стражи и Щиты'), 'А2': ('Священное Пламя', 'Исцеление, которое бьёт'),
        'А3': ('Орден Солнца', 'Щиты и усиления'), 'М1': ('Костяной Легион', 'Скелеты и Предсмертные хрипы'),
        'М2': ('Чёрная Кровь', 'Смертоносность, Вампиризм, цена кровью'), 'М3': ('Жертвенный Алтарь', 'Жертвы собственных существ'),
        'Ф1': ('Волчья Стая', 'Быстрый натиск, Стая'), 'Ф2': ('Древняя Роща', 'Рост и крупные звери'),
        'Ф3': ('Лесная Буря', 'Стихийные духи и громы'), 'С1': ('Звёздное Хранилище', 'Заклинания и Чары'),
        'С2': ('Зеркальная Башня', 'Ловушки и контроль'), 'С3': ('Огненные Элементали', 'Элементали и пламя'),
        'К1': ('Золотые Векселя', 'Долг: вражеские существа переходят к вам'), 'К2': ('Наёмный Легион', 'Наём вражеских существ на один ход'),
        'К3': ('Маски и Заговоры', 'Обмен, предательство и ловушки'), 'Н1': ('Наёмники', 'Дешёвые бойцы и натиск'),
        'Н2': ('Механизмы', 'Конструкты, защита и оружие'), 'Н3': ('Странствующие Маги', 'Общие заклинания и лечение'),
        'Н4': ('Чудовища', 'Крупные существа поздней игры'),
    },
}

_FLAVOR = {
    'en': {
        'Нічний злодюжка': '“Your purse was heavy. I helped.”',
        'Вільний клинок': 'Serves whoever pays. Today, that is you.',
        'Заводний солдат': 'Tick-tock. Step. Tick-tock. Strike.',
        'Голем горнила': 'Forged of copper and heat. Knows neither pain nor fear.',
        'Самостріл мурів': 'It needs no sleep. Only fresh bolts.',
        'Гоблін-шкуродер': 'Small, mean, and always hungry.',
        'Огр-людожер': 'Hits first. Thinks later. Sometimes.',
        'Вивідач Сірої зграї': 'First to scent the prey. First to call the pack.',
        'Саламандра горнила': 'Small, but the heat is real.',
        'Рукавиці перевертня': 'Taken from one who never returned from the full moon.',
        'Кістяк': 'The Crypt never lets go of its own.',
        'Вовченя': 'He will grow soon.',
        'Кістяк-мандрівець': 'He still remembers the road home. But home is gone.',
        'Вовк праліса': 'There are no lone wolves in the old forest — only stragglers.',
        'Кабан-іклань': 'Never turns aside. Never.',
        'Бурий ведмідь': 'The master of the forest is in no hurry. He will get there anyway.',
    },
    'ru': {
        'Нічний злодюжка': '«Твой кошелёк был тяжёл. Я помог.»',
        'Вільний клинок': 'Служит тому, кто платит. Сегодня — тебе.',
        'Заводний солдат': 'Тик-так. Шаг. Тик-так. Удар.',
        'Голем горнила': 'Выкован из меди и жара. Не знает ни боли, ни страха.',
        'Самостріл мурів': 'Ему не нужен сон. Только новые болты.',
        'Гоблін-шкуродер': 'Мелкий, злой и вечно голодный.',
        'Огр-людожер': 'Сначала бьёт. Потом думает. Иногда.',
        'Вивідач Сірої зграї': 'Первым чует добычу. Первым зовёт стаю.',
        'Саламандра горнила': 'Маленькая, но жар от неё — настоящий.',
        'Рукавиці перевертня': 'Сняты с того, кто не вернулся из полнолуния.',
        'Кістяк': 'Склеп не отпускает своих.',
        'Вовченя': 'Скоро вырастет.',
        'Кістяк-мандрівець': 'Он ещё помнит дорогу домой. Но дома больше нет.',
        'Вовк праліса': 'В пралесе не бывает волков-одиночек — только отставшие.',
        'Кабан-іклань': 'Не сворачивает. Никогда.',
        'Бурий ведмідь': 'Хозяин леса не спешит. Он и так всё успеет.',
    },
}

# статичні підписи на картах
_UI = {
    'en': {
        'trap_prefix': 'Trap. ', 'trap_note': 'Face down · triggers on the opponent\'s turn', 'durability': 'durability',
        'token': 'Token', 'game': 'Banners of the Gods', 'game_caps': 'BANNERS OF THE GODS',
        'god_power': 'Divine power · once per turn', 'mana': 'MANA', 'health': 'HEALTH',
        'debt_note': 'Debt: 3 marks (Attack 3+: 4) — it is yours.',
        'debt_short': 'Debt: at 3 marks (Attack 3+: 4) the creature is yours.',
    },
    'ru': {
        'trap_prefix': 'Ловушка. ', 'trap_note': 'Рубашкой вверх · срабатывает в ход соперника', 'durability': 'прочность',
        'token': 'Жетон', 'game': 'Знамёна Богов', 'game_caps': 'ЗНАМЁНА БОГОВ',
        'god_power': 'Божественная сила · 1 раз за ход', 'mana': 'МАНА', 'health': 'ЗДОРОВЬЕ',
        'debt_note': 'Долг: 3 метки (Атака 3+ — 4) — ваше.',
        'debt_short': 'Долг: на 3 метках (Атака 3+ — на 4) существо ваше.',
    },
}

# короткі нагадування (друк): ключ — підрядок українського тексту карти
_REMIND = {
    'en': {
        'Наказ': 'Command N: once per N turns, attack stays',
        'Сусідство': 'Adjacency: affects neighbors left and right',
        'Поглин': 'Absorb: its Attack and health become yours',
        'Пара:': 'Pair: same creature on board — both +1/+1',
        'Охоронець': 'Guardian: enemies must hit it first',
        'Брон': 'Armor N: every hit is reduced by N',
        'Щит': 'Shield: blocks the first hit',
        'Ривок': 'Dash: may hit anything right away',
        'Наскок': 'Pounce: may hit creatures right away',
        'Смертонос': 'Lethal: kills any creature it hurts',
        'Вампіризм': 'Vampirism: heals your god',
        'Клич': 'Rally: when played from hand',
        'Передсмертний хрип': 'Last Breath: when this creature dies',
        'Зграя': 'Pack: if another Beast is in play',
        'Зростання': 'Growth X: +X/+X permanently',
        'Чари': 'Spellcraft +X: spells deal X more',
        'Присп': 'Lull: skips its next attack',
        'Прокляти': 'Curse: loses all abilities',
        'Склеп': 'Crypt: your discard pile and the dead',
        'Пожертв': 'Sacrifice: destroy your own creature',
        'Міцність': 'Durability: uses left',
        'Борг': 'Debt: 3 marks — yours (Attack 3+: 4)',
        'найм': 'Hire: serves you until end of turn',
        'Найм': 'Hire: serves you until end of turn',
    },
    'ru': {
        'Наказ': 'Приказ N: раз в N ходов, без атаки',
        'Сусідство': 'Соседство: действует на соседей слева и справа',
        'Поглин': 'Поглощение: её Атака и здоровье — вам',
        'Пара:': 'Пара: такое же на поле — оба +1/+1',
        'Охоронець': 'Страж: бьют сначала его',
        'Брон': 'Броня N: каждый удар слабее на N',
        'Щит': 'Щит: гасит первый удар',
        'Ривок': 'Рывок: сразу бьёт кого угодно',
        'Наскок': 'Наскок: сразу бьёт только существ',
        'Смертонос': 'Смертоносность: убивает любое существо',
        'Вампіризм': 'Вампиризм: +здоровье вашему богу',
        'Клич': 'Клич: когда играете из руки',
        'Передсмертний хрип': 'Хрип: когда это существо гибнет',
        'Зграя': 'Стая: если есть другой Зверь',
        'Зростання': 'Рост X: +X/+X навсегда',
        'Чари': 'Чары +X: заклинания бьют на X сильнее',
        'Присп': 'Усыпить: пропускает свою атаку',
        'Прокляти': 'Проклясть: теряет все умения',
        'Склеп': 'Склеп: ваш сброс и погибшие',
        'Пожертв': 'Принести в жертву: уничтожить своё существо',
        'Міцність': 'Прочность: сколько раз ещё действует',
        'Борг': 'Долг: 3 метки — ваше (Атака 3+: 4)',
        'найм': 'Наём: служит вам до конца хода',
        'Найм': 'Наём: служит вам до конца хода',
    },
}

# довгі пояснення під текстом карти (онлайн)
_REMIND_LONG = {
    'en': {
        'Наказ': 'Command — tap the creature on your turn (not the turn it was played); then it recharges for N turns.',
        'Сусідство': 'Adjacency — affects the creatures directly to the left and right.',
        'Поглин': 'Absorb — pick your creature: it dies and this one gains its Attack and health.',
        'Пара:': 'Pair — the same creature is already on board: both gain +1/+1 permanently.',
        'Борг': 'Debt — marks on an enemy creature; at 3 marks (Attack 3+: at 4) it comes over to you.',
        'найм': 'Hire — an enemy creature serves you until end of turn and can attack at once.',
        'кубик': 'Die — roll a D6 and follow the line for the number rolled.',
        'Опік': 'Burn X — at the start of its owner\'s turn the creature takes 1 damage; for X turns.',
        'Гниль': 'Rot — at the start of its owner\'s turn the creature loses 1 Attack.',
        'Кровотеч': 'Bleed — after each of its attacks the creature takes 1 damage.',
        'Охоронець': 'Guardian — while it is on board, enemies can only hit it.',
        'Брон': 'Armor N — every hit by a creature or god is reduced by N.',
        'Щит': 'Shield — the first hit does no damage, it only removes the Shield.',
        'Шипи': 'Thorns N — whoever hits this creature takes N damage.',
        'Оберіг': 'Ward — the first enemy spell has no effect on this creature.',
        'Тінь': 'Shadow — it cannot be attacked until it strikes.',
        'Лють': 'Fury — while the creature is wounded it has +2 Attack.',
        'Подвійний удар': 'Double Strike — attacks twice per turn.',
        'Регенерація': 'Regeneration N — at the end of your turn it heals N damage.',
        'Відродження': 'Rebirth — the first time it dies, it returns with 1 health.',
        'Передбачення': 'Foresight N — look at the top N cards, take one, put the rest on the bottom.',
        'Відлуння': 'Echo — put the card sideways into the Crypt: it can be played from there once more.',
        'Ривок': 'Dash — hits at once, the same turn: a creature or a god.',
        'Наскок': 'Pounce — hits at once, the same turn, but only creatures.',
        'Смертонос': 'Lethal — a creature it wounds dies.',
        'Вампіризм': 'Vampirism — your god heals as much as the damage dealt.',
        'Клич': 'Rally — triggers when you play this card from your hand.',
        'Передсмертний хрип': 'Last Breath — triggers when this creature dies.',
        'Зграя': 'Pack — works while another Beast is on your board.',
        'Зростання': 'Growth N — gains a permanent +N/+N.',
        'Зцілення': 'Heal N — restores N health, but not above the starting amount.',
        'Чари': 'Spellcraft +X — your spells deal X more damage.',
        'Присп': 'Lull — the creature falls asleep and skips its next attack.',
        'Прокляти': 'Curse — the creature permanently loses all text and abilities.',
        'Склеп': 'Crypt — your pile of discarded and dead cards.',
        'Пожертв': 'Sacrifice — destroy your own creature.',
        'Міцність': 'Durability — how many more times it can be used.',
        "Сум'яття": 'Confusion — attacks a random valid target on its own.',
        'Надмір': 'Overkill — excess damage from a killing blow goes to the enemy god.',
        'Посилення': 'Empower N — works if you have already spent N mana this turn.',
        'Перетвор': 'Transform — the creature becomes another one, without Last Breath; Ward protects.',
    },
    'ru': {
        'Наказ': 'Приказ — коснитесь существа в свой ход (не в ход розыгрыша); затем перезарядка N ходов.',
        'Сусідство': 'Соседство — действует на существ, стоящих непосредственно слева и справа.',
        'Поглин': 'Поглощение — выберите своё существо: оно гибнет, а это получает его Атаку и здоровье.',
        'Пара:': 'Пара — такое же существо уже на поле: оба получают +1/+1 навсегда.',
        'Борг': 'Долг — метки на вражеском существе; на 3 метках (Атака 3+ — на 4) оно переходит к вам.',
        'найм': 'Наём — вражеское существо служит вам до конца хода и может сразу атаковать.',
        'кубик': 'Кубик — бросьте D6 и выполните строку для выпавшего числа.',
        'Опік': 'Ожог X — в начале хода владельца существо получает 1 урон; так X ходов.',
        'Гниль': 'Гниль — в начале хода владельца существо теряет 1 Атаки.',
        'Кровотеч': 'Кровотечение — после каждой своей атаки существо получает 1 урон.',
        'Охоронець': 'Страж — пока он на поле, враги бьют только его.',
        'Брон': 'Броня N — каждый удар существа или бога по нему слабее на N.',
        'Щит': 'Щит — первый удар не ранит, а лишь снимает Щит.',
        'Шипи': 'Шипы N — кто бьёт это существо, сам получает N урона.',
        'Оберіг': 'Оберег — первое вражеское заклинание на это существо не действует.',
        'Тінь': 'Тень — её нельзя атаковать, пока она сама не ударит.',
        'Лють': 'Ярость — пока существо ранено, у него +2 Атаки.',
        'Подвійний удар': 'Двойной удар — атакует дважды за ход.',
        'Регенерація': 'Регенерация N — в конце вашего хода снимает с себя N урона.',
        'Відродження': 'Возрождение — впервые погибнув, возвращается с 1 здоровьем.',
        'Передбачення': 'Предвидение N — посмотрите N верхних карт, одну в руку, остальные вниз.',
        'Відлуння': 'Эхо — положите карту боком в Склеп: её можно сыграть оттуда ещё раз.',
        'Ривок': 'Рывок — бьёт сразу, в этот же ход: существо или бога.',
        'Наскок': 'Наскок — бьёт сразу, в этот же ход, но только существ.',
        'Смертонос': 'Смертоносность — существо, которое он ранил, гибнет.',
        'Вампіризм': 'Вампиризм — сколько урона нанесло, столько здоровья получает ваш бог.',
        'Клич': 'Клич — срабатывает, когда вы кладёте эту карту из руки.',
        'Передсмертний хрип': 'Хрип — срабатывает, когда это существо гибнет.',
        'Зграя': 'Стая — действует, пока на вашем поле есть другой Зверь.',
        'Зростання': 'Рост N — положите фишку +N/+N, она остаётся навсегда.',
        'Зцілення': 'Исцеление N — восстанавливает N здоровья, но не выше начального.',
        'Чари': 'Чары +X — ваши заклинания наносят на X урона больше.',
        'Присп': 'Усыпить — существо засыпает и пропускает свою следующую атаку.',
        'Прокляти': 'Проклясть — существо навсегда теряет весь текст и умения.',
        'Склеп': 'Склеп — ваша стопка сброшенных и погибших карт.',
        'Пожертв': 'Принести в жертву — уничтожьте своё существо.',
        'Міцність': 'Прочность — сколько раз ещё можно использовать.',
        "Сум'яття": 'Смятение — атакует сама случайную цель, которую можно атаковать.',
        'Надмір': 'Избыток — лишний урон от убившего удара идёт во вражеского бога.',
        'Посилення': 'Усиление N — действует, если в этом ходу вы уже потратили N маны.',
        'Перетвор': 'Превращение — существо становится другим, без Хрипа; Оберег защищает.',
    },
}

# слова, що виділяються жирним у тексті карти (рівно як KW в design.py для uk)
_BOLD = {
    'en': ['Last Breath', 'Overkill', 'Confusion', 'Empower', 'Transform', 'Guardian', 'Thorns', 'Ward', 'Shadow', 'Fury',
           'Double Strike', 'Regeneration', 'Rebirth', 'Foresight', 'Echo', 'Armor', 'Shield', 'Dash', 'Pounce', 'Lethal',
           'Vampirism', 'Rally', 'Pack', 'Growth', 'Spellcraft', 'Lull', 'Curse', 'Heal', 'Trap', 'Sacrifice',
           'Cannot attack', 'Durability', 'Debt', 'Hire', 'Burn', 'Rot', 'Bleed', 'Roll a die', 'roll a die'],
    'ru': ['Предсмертный хрип', 'Избыток', 'Смятение', 'Усиление', 'Превратите', 'Страж', 'Шипы', 'Оберег', 'Тень', 'Ярость',
           'Двойной удар', 'Регенерация', 'Возрождение', 'Предвидение', 'Эхо', 'Броня', 'Брони', 'Щит', 'Рывок', 'Наскок',
           'Смертоносность', 'Вампиризм', 'Клич', 'Стая', 'Рост', 'Чары', 'Усыпить', 'Усыпите', 'Проклясть', 'Исцеление', 'Ловушка',
           'Принесите в жертву', 'Не атакует', 'Прочность', 'Долг', 'Наймите', 'наймите', 'Ожог', 'Гниль', 'Кровотечение',
           'Бросьте кубик', 'бросьте кубик'],
}
# «Зростання N» → «Зростання N (+N/+N)»
_GROWTH = {'en': 'Growth', 'ru': 'Рост'}
_DIE = {'en': 'roll a die', 'ru': 'кубик'}

META = {lang: {'sub': _SUB[lang], 'type': _TYPE[lang], 'gods': _GODS[lang], 'packs': _PACKS[lang], 'flavor': _FLAVOR[lang],
               'ui': _UI[lang], 'remind': _REMIND[lang], 'remind_long': _REMIND_LONG[lang], 'bold': _BOLD[lang],
               'growth': _GROWTH[lang], 'die': _DIE[lang],
               'neutral': {'en': 'Neutral', 'ru': 'Нейтральные'}[lang]} for lang in ('en', 'ru')}
