# -*- coding: utf-8 -*-
"""Промти артів для доповнення «Пробудження Знамен» (ПЗ-01…28). Стиль — як в основних картах богів."""
from prompts_action import SA, SM
from prompts_celestor_c3 import S as SC
from prompts_rewards import SF
import prompts_neutral_action as PN
L = "Fantasy trading card illustration, horizontal 3:2. "
N1, N2, N3, N4 = (PN.S[k] for k in ('Н1', 'Н2', 'Н3', 'Н4'))
P = {
# --- Знамена ---
'ПЗ-01': ("Знамено Світанку", L + "A tall crimson and gold war banner with a radiant sun emblem raised on a golden pole above a line of white-armored knights at dawn; the first rays of sunrise pass through the cloth and form glowing golden shields over the soldiers. Majestic, hopeful. " + SA),
'ПЗ-02': ("Знамено Безмовних", L + "A tattered icy-blue banner with a white snowflake emblem planted in a snowy old cemetery at night; beneath it pale ghostly knights made of frost and moonlight silently rise from the snow to stand guard. Full moon, drifting snow, quiet and mysterious. " + SM),
'ПЗ-03': ("Знамено Зграї", L + "A green hide banner with a howling wolf head emblem planted on a mossy rock in an ancient forest; a pack of wolves and a bear run past it, their eyes glowing brighter as they pass the banner. Dynamic, wild, golden forest light. " + SF),
'ПЗ-04': ("Знамено Зоряної вежі", L + "A deep violet banner embroidered with silver constellations hanging from the balcony of a star observatory tower; spell runes flow from the banner into the hands of young mages, their spells shining faster and brighter. Night sky full of stars. " + SC),
'ПЗ-05': ("Пошарпане знамено найманців", L + "A worn and patched brown mercenary banner with a crossed swords emblem stuck in the ground at a roadside camp; rough mercenaries charge past it into battle, cheering. Dusty road, evening sun. " + N1),
'ПЗ-06': ("Велике знамено Перемоги", L + "A gigantic golden victory banner on a towering pole above a vast army on a hilltop; a beam of light from the banner strikes a distant enemy fortress. Epic scale, dramatic clouds, glory and triumph. " + N4),
# --- істоти й закляття ---
'ПЗ-07': ("Плакальниця склепу", L + "A pale mourning woman in a long black veil kneeling among frozen tombs and lighting small candles; with each candle a ghostly soul-light flows into her and she grows stronger. Melancholic, moonlit crypt. " + SM),
'ПЗ-08': ("Пан Сірих Пагорбів", L + "A colossal ancient grey wolf-lord standing on a misty hill and howling; glowing hunter marks appear above every enemy in the valley below, and a whole pack of beasts rushes down the slope. Epic, wild, storm clouds. " + SF),
'ПЗ-09': ("Присягла варти", L + "A young female guard of the sun temple kneeling and swearing an oath on her sword before an altar; golden light wraps her and forms a large shining shield on her arm. Solemn, warm temple light. " + SA),
'ПЗ-10': ("Літописець Ордену", L + "An old monk-chronicler of the sun order writing in a huge golden book in a bright library; each time he writes, a golden shield appears around a knight on the illuminated page and a healing glow rises from the book. Calm, warm light. " + SA),
'ПЗ-11': ("Сяйна відповідь", L + "A wounded female paladin rising from her knees and raising her hand; a massive column of holy light falls from the sky onto a huge enemy warlord who towers over her. Dramatic comeback, golden sunbeams. " + SA),
'ПЗ-12': ("Хранителька Вічного полудня", L + "A tall angel guardian with wide golden wings standing before a sunlit city like a living wall, a giant radiant shield in her hands deflecting a rain of fire and arrows; behind her the city is untouched. Majestic, noon sun. " + SA),
'ПЗ-13': ("Ціна пам'яті", L + "A dark sorceress in a black gown kneeling at a frozen tomb and pressing her glowing crimson palm to the ice; a ghostly hand of pale light reaches up through the ice towards her, a memory returning. Melancholic, cold blue and crimson light. " + SM),
'ПЗ-14': ("Збирач останніх слів", L + "A hooded pale scribe with a lantern collecting tiny glowing green wisps of fading spirits into glass bottles on a quiet snowy field after a battle; the captured whispers swirl as soft green light. Mysterious, foggy night. " + SM),
'ПЗ-15': ("Пані Тихого Перевалу", L + "A regal pale queen in a crown of ice standing on a silent snowy mountain pass, raising her arms; three ghostly frost-shrouded knights of pale light rise from the snow around her. Grand, cold, moonlit. " + SM),
'ПЗ-16': ("Слідопит туманів", L + "A forest tracker in a green hooded cloak crouching in thick fog, pointing at an enemy soldier far away; a glowing green hunter mark appears above the enemy. Mysterious misty forest, morning light. " + SF),
'ПЗ-17': ("Мітка ікла", L + "A glowing green fang-shaped rune burning on the shield of an enemy warrior in the forest, while wolves' eyes shine from the dark bushes all around him. Tense, hunting atmosphere. " + SF),
'ПЗ-18': ("Перевертень корінь-кори", L + "A small creature of roots and bark transforming into a huge powerful beast of wood and moss mid-leap, bark cracking and growing, glowing green sap in the cracks. Ancient forest, dynamic. " + SF),
'ПЗ-19': ("Вожак, що чує кров", L + "A massive scarred wolf leader leaping over a line of enemy shield-bearers straight towards a marked enemy glowing with a green hunter rune. Fierce, fast action, forest battle. " + SF),
'ПЗ-20': ("Учень сузір'їв", L + "A young apprentice mage on an observatory roof connecting stars with lines of light into a constellation, the constellation shining and filling the apprentice with violet energy. Wonder, night sky. " + SC),
'ПЗ-21': ("Картограф неба", L + "A star cartographer at a huge table unrolling a glowing star chart; three floating glowing cards appear above the chart and he chooses one while the others sink away. Observatory, violet and silver light. " + SC),
'ПЗ-22': ("Зворотний промінь", L + "An enemy beast attacking a mage; the mage's open spellbook releases a blinding violet beam that strikes the attacker back in mid-leap. Dramatic, magical burst of light. " + SC),
'ПЗ-23': ("Відлуння Трьох Зірок", L + "Three bright stars aligning above a mountain observatory and an archmage below repeating three different spells at once — fire, ice and lightning arcs echoing across the sky. Epic, cosmic. " + SC),
'ПЗ-24': ("Гравець у кості", L + "A charming rogue gambler at a tavern table throwing glowing magical dice into the air, a lucky number shining on one die, coins and cards scattered around. Warm tavern light. " + N1),
'ПЗ-25': ("Механічний переписувач", L + "A brass clockwork construct with a glass head scanning a huge enemy monster with a beam of light, its own metal body reshaping and growing to copy the monster's size. Steam, gears, workshop glow. " + N2),
'ПЗ-26': ("Перебіжчик", L + "A cunning soldier in a reversible half-red half-blue cloak stepping across a battle line between two armies, smiling, while a confused enemy soldier is pushed to the other side. Battlefield at dusk. " + N1),
'ПЗ-27': ("Лихвар Порожньої гавані", L + "A greedy moneylender in a harbor counting house handing out bags of gold and contracts to two rival captains, a glowing magic contract seal binding one of them. Candlelight, ships in the night harbor. " + N3),
'ПЗ-28': ("Хранитель двох знамен", L + "A veteran standard-bearer tearing down an enemy banner with one hand while raising his own shining banner with the other on a hilltop after battle. Heroic, golden sunset. " + N4),
}

if __name__ == '__main__':
    import json
    print(json.dumps({k: v[1] for k, v in P.items()}, ensure_ascii=False)[:500])
    print(len(P), 'промтів; найдовший', max(len(v[1]) for v in P.values()))
