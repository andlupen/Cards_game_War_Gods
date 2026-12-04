# -*- coding: utf-8 -*-
"""Промти для Скарбниці 3 (2026-12-04): 48 карт богів + 20 нейтральних (Скарбниця Мандрівників).
Результат: deliver/prompts_nahorody_3_<бог>.txt"""
from prompts_action import SM, SA
from prompts_rewards import SF
from prompts_celestor_c3 import S as SC
from prompts_neutral_action import S as SNEU
import rares

LEAD = "Fantasy trading card illustration. "
SN = SNEU['Н3'].replace('wandering mages on ancient roads', 'wanderers, mercenaries and wonders of the crossroads between the realms')

P = {
# ---------------- АУРЕЛІЯ ----------------
'Ранкова послушниця': "A young novice priestess in white at dawn laying her glowing hands on a wounded soldier, golden light closing his wounds. Soft sunrays, temple steps.",
'Вартова портику': "A sturdy female guard in polished plate standing in a marble temple portico with a tall tower shield, arrows bouncing off her armor. Unshakable, sunrise.",
'Ангел-посланець': "A small messenger angel with golden wings flying through the sky carrying a glowing sealed scroll, a translucent shield of light around her. Clouds, morning.",
'Світлий мечник': "A young swordsman in white and gold, a cut on his cheek, his blade blazing brighter with anger as he faces several enemies, a golden shield bubble around him.",
'Монах-цілитель': "A calm bald monk in saffron robes at the end of a battle walking among wounded knights, golden healing light flowing from his prayer beads into them. Sunset.",
'Світло зорі': "A ray of the morning star falling from the sky onto a kneeling warrior, filling him with golden strength, his muscles and armor glowing. Dawn sky.",
'Святе слово': "A high priestess speaking a single word of power; golden letters of light fly from her lips and strip the dark magic off an enemy monster, which becomes dull and ordinary.",
'Світлий вирок': "A huge golden hammer of light descending from heaven onto an enemy beast and destroying it, while a single glowing card floats toward the enemy commander as a sign of mercy.",
'Освячення': "A priestess anointing a kneeling knight with holy oil, a radiant shield already on his arm; golden light makes him grow taller and stronger. Cathedral interior.",
'Небесний суддя': "A colossal winged judge in golden armor with a blindfold and scales, pointing down; pillars of light strike all the biggest enemy monsters on the battlefield at once.",
'Божественний щит': "A dome of golden shields of light appearing over an entire army of knights at once as a goddess raises her hand above them. Epic wide shot, sunrise.",
'Перша Паладинка': "The first paladin, a legendary woman in shining sun-gold plate charging into battle; with every swing a wave of light places glowing shields on all her allies behind her.",
# ---------------- МОРТЕССА ----------------
'Склепний сторож': "An old skeletal crypt keeper with a lantern and a ring of keys guarding a frozen tomb door; behind him another skeleton is already rising. Snow, moonlight.",
'Тіньовий кіт': "A black shadow cat with glowing green eyes slinking between snowy tombstones, half dissolved into darkness. Moonlit necropolis.",
'Кістяний лучник': "A skeleton archer on a crypt roof drawing a bow of bone and loosing a glowing green arrow at an enemy below. Falling snow, gothic spires.",
'Упир-трупоїд': "A gaunt ghoul crouching on a battlefield among the fallen, growing larger and more terrifying with every corpse around it. Cold fog, crimson moon.",
'Зимова кобра': "A pale ice-blue cobra rising from the snow, frost-white scales, dripping venom that freezes as it falls. Dark crypt background.",
'Мерзлий велетень': "A frozen undead giant swinging a club of ice at an enemy warrior, the victim instantly encased in ice after the blow. Blizzard, ruined fortress.",
'Похоронний дzвін': "A huge black funeral bell tolling in a gothic tower; its ghostly sound wave strikes a weakened enemy soldier, who collapses. Snow, moon.",
'Банші-плакальниця': "A wailing banshee in tattered white veils dissolving into mist, her final scream blasting outward as a ghostly wave hitting all enemies around her.",
'Тіньова вбивця': "A female assassin in black leathers emerging from shadow behind an enemy lord, a poisoned green dagger in her hand. Candle-lit crypt.",
'Чумний бочонок': "A rotten wooden barrel bound with iron, leaking sickly green plague fog; skeleton guards standing in front of it. When it bursts, the fog spreads over enemies.",
'Вічний спокій': "A dark priestess bleeding from a cut on her palm, her blood forming a black rose that blooms over an enemy knight and lays him into eternal sleep.",
'Вершник Чуми': "The Rider of Plague, a skeletal knight on a rotting black horse galloping across a field, green plague mist trailing behind and withering every enemy it touches.",
# ---------------- ФЕРОН ----------------
'Лисиця-хитрунка': "A clever red fox half hidden in ferns and morning mist, only its sly amber eyes and tail visible. Ancient forest.",
'Дикий кіт': "A wild forest cat leaping from a branch onto its prey, another wild cat right behind it. Dappled sunlight.",
'Яструб': "A hawk diving from the sky at full speed, talons first, straight at an enemy. Motion blur, golden canopy light.",
'Дріада': "A gentle dryad with bark skin and leaf hair healing a wounded wolf with glowing green sap from her hands. Mossy grove.",
'Вовк-одинак': "A lone scarred grey wolf snarling on a cliff edge, more dangerous the more wounds it has. Storm clouds over the forest.",
'Заплутати': "Thick forest vines and roots erupting from the ground, binding an enemy warrior; a friendly bear nearby grows stronger from the same magic.",
'Бурий ведмідь': "A massive brown bear standing tall among giant pines, roaring. Sunrays through morning mist.",
'Зубр-тараноголов': "A huge wild bison with a scarred battering-ram head charging into a group of enemies, furious and bleeding. Dust and leaves.",
'Сова-нічниця': "A great grey owl gliding silently through the night forest, almost invisible; a glowing card in its talons. Moonlight.",
'Вітер у кронах': "A gust of wind rushing through the treetops and sweeping a small enemy creature off its feet, blowing it away. Leaves swirling.",
'Древній мамонт': "An ancient woolly mammoth stomping into battle, its stomp sending a shockwave that knocks down everyone around it. Snowy forest edge.",
'Лісовий Змій': "A colossal green serpent hidden in the ancient forest, its body coiled among giant trees, venom dripping from its fangs as it strikes. Mist.",
# ---------------- СЕЛЕСТОР ----------------
'Чарівна сова': "A magical owl with starry feathers perched on a stack of spellbooks, half invisible, glowing runes in its eyes. Observatory at night.",
'Учень вежі': "A young apprentice casting a sleep spell, blue sparkles closing the eyes of a small enemy creature. Tower library.",
'Вітряний дух': "A spirit of wind made of swirling air and silver light rushing forward to strike. Clouds, violet sky.",
'Арканний голем': "A tall golem of carved stone with glowing arcane runes, guarding a magical tower. Starlight, violet glow.",
'Магічна ракета': "A mage firing a small glowing missile of arcane energy from his fingertip, a glowing card appearing in his other hand. Starry night.",
"Чародійний бар'єр": "A shimmering violet barrier of magic forming around an ally warrior, absorbing an incoming strike. Sparks, observatory courtyard.",
'Ясновидіння': "A seer gazing into a crystal ball that shows several glowing future cards. Night sky, nebulae.",
'Морозний маг': "A frost mage in silver robes striking with an ice staff, his target freezing solid. Snowflakes, violet sky.",
'Палаюча сфера': "A huge blazing fireball hurled by a fire mage, engulfing an enemy monster. Orange and violet light.",
'Шторм-титан': "A giant titan of storm clouds and lightning striking the whole enemy army at once with chain lightning. Epic, violet sky.",
'Кристальна вежа': "A tower of living crystal on a cliff, glowing with arcane power, a mage's shield guarding it. Starry night.",
'Повелитель льоду': "The Lord of Ice, a towering elemental of blue crystal raising his arms; the entire enemy army freezes in place. Blizzard, violet sky.",
# ---------------- НЕЙТРАЛЬНІ ----------------
'Мандрівна найманка': "A young female mercenary with a short sword dashing into a fight at a crossroads tavern. Dusk, torchlight.",
'Шукач скарбів': "A treasure hunter with a lantern in an ancient ruin, holding up a glowing card he has just found. Dust, golden light.",
'Ярмарковий жонглер': "A fairground juggler throwing knives and torches in all directions, hitting random targets in the chaos. Colorful market at night.",
'Найманий арбалетник': "A mercenary crossbowman on a palisade firing a heavy bolt at an enemy creature below. Dusk, smoke.",
"Кам'яний троль": "A massive stone troll under a bridge, its cracked stone skin regrowing as you watch. Mountain pass, mist.",
'Таранний голем': "A bronze ram-headed golem smashing through a gate and an enemy, the force carrying into the walls behind. Steam, sparks.",
'Мандрівний бард': "A wandering bard playing a lute by a roadside fire, glowing notes turning into cards. Golden hour, mountain road.",
'Пустельний скорпіон': "A giant desert scorpion with a glowing venomous stinger raised high. Sand dunes, sunset.",
'Болотяний велет': "A huge swamp giant covered in moss and mud lashing out blindly in all directions. Fog, glowing marsh lights.",
'Зілля сили': "A glowing red potion of strength being drunk by a warrior who visibly grows stronger. Alchemist shop, candles.",
'Сітка ловця': "A hunter's net springing up from the ground and trapping a charging enemy beast mid-attack. Forest road.",
'Зачарований перстень': "A golden ring with a glowing gem on a velvet cushion, arcane runes circling it. Close-up, mysterious light.",
'Найманий капітан': "A grizzled mercenary captain raising his sword and rallying a soldier, who charges with burning fury. Dusk, banners.",
'Алхімік-перетворювач': "An eccentric alchemist splashing a potion on a small enemy creature, which turns into a frog in a puff of green smoke. Laboratory.",
'Залізний голем': "A huge iron golem with thick armor plates standing guard at a fortress gate, arrows bouncing off. Sparks, steel-grey sky.",
'Дракончик': "A small young dragon with bronze scales leaping into the air for the first time, breathing a little flame. Mountain cliffs.",
'Шалений мінотавр': "A raging minotaur with a giant axe charging blindly through a labyrinth, smashing walls and enemies alike.",
'Чарівна скринька': "A magical music box opening, swirling light transforming a small creature into a bigger one. Wonder, golden sparkles.",
'Дракон-мандрівник': "A great wandering dragon with ancient scales soaring over mountains and a crossroads town, breathing a stream of fire at an enemy. Epic.",
'Чародійка Перехресть': "The Sorceress of the Crossroads standing where many roads meet, one hand turning an enemy into a frog, the other transforming an ally into a magnificent beast. Epic.",
}
P['Похоронний дзвін'] = P.pop('Похоронний дzвін')

STYLE = {'Аурелія': SA, 'Мортесса': SM, 'Ферон': SF, 'Селестор': SC, 'Нейтральні': SN}
FN = {'Аурелія': 'aurelia', 'Мортесса': 'mortessa', 'Ферон': 'feron', 'Селестор': 'selestor', 'Нейтральні': 'neutral'}
GODUA = {'Аурелія': 'Аурелії', 'Мортесса': 'Мортесси', 'Ферон': 'Ферона', 'Селестор': 'Селестора', 'Нейтральні': 'нейтральні (Скарбниця Мандрівників)'}

if __name__ == '__main__':
    w3 = [c for c in rares.RARES if c.get('wave') == 3]
    miss = [c['name'] for c in w3 if c['name'] not in P]
    assert not miss, miss
    for god in FN:
        cs = [c for c in w3 if c['god'] == god]
        s = (f'ВІЙНА БОГІВ — Скарбниця 3, нагороди {GODUA[god]}: {len(cs)} зображень\n'
             'Один промт = одне зображення. Формат горизонтальний 3:2. Назву карти в промт не вставляй.\n'
             'Збережи картинку з номером карти в назві (наприклад, ' + cs[0]['id'] + '.png) і надішли мені.\n')
        for c in cs:
            s += f"\n=== {c['id']} · {c['name']} — {c.get('text') or 'без вміння'} ===\n{LEAD}{P[c['name']]} {STYLE[god]}\n"
        open(f'deliver/prompts_nahorody_3_{FN[god]}.txt', 'w', encoding='utf-8').write(s)
        print(god, len(cs))
