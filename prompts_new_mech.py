# -*- coding: utf-8 -*-
"""Промти для 7 нових карт з новими механіками (29.11)."""
from prompts_action import SA, SM
from prompts_celestor_c3 import S as SC
from prompts_rewards import SF
import prompts_neutral_action as PN
L = "Fantasy trading card illustration. "
P = {
'А1-13': ("Хранителька обітниці — Оберіг", L + "A young female temple guardian of Solmar in white and gold robes, raising her hand and weaving a translucent dome of golden runes around a knight beside her; an enemy spell — a bolt of dark purple magic — shatters harmlessly against the glowing ward. Calm, determined face, sacred light. " + SA),
'М1-13': ("Лицар, що не впав — Відродження", L + "An undead knight in cracked black frost-covered armor rising again from the snow after being struck down, ghostly green soul-light pulling his shattered body back together, his broken sword reforming in his hand, enemies stepping back in fear. Graveyard at night, full moon. " + SM),
'М2-13': ("Нічна примара — Тінь, Вампіризм", L + "A translucent shadow phantom gliding between tombstones, almost invisible in the mist, only glowing red eyes and a faint outline visible; enemy soldiers swing their swords through empty fog, while the phantom drains a thin crimson stream of life from one of them from behind. Eerie, stealthy, moonlit. " + SM),
'Ф1-13': ("Вовк-підранок — Лють", L + "A wounded grey wolf with fresh bleeding scratches on its side, eyes blazing with red-orange fury, fur bristling, leaping at a much larger enemy with bared fangs — pain turned into rage, aura of burning red energy around it. Dynamic action in the ancient forest. " + SF),
'Ф2-13': ("Їжак-велет праліса — Шипи", L + "A giant forest hedgehog the size of a bear, covered in long sharp wooden thorns and moss, curled defensively while an enemy warrior strikes it with a sword — the warrior recoils, pierced and bleeding from the thorns. Mossy glade, golden sunrays. " + SF),
'С1-13': ("Зоряна мапа — Передбачення", L + "A star mage unrolling a glowing celestial map on a table in the observatory; four shining card-like visions of the future float above the map, one of them glowing brighter as the mage reaches for it, the other three fading back into the stars. Mysterious, magical, violet and silver light. " + SC),
'Н4-13': ("Двоголовий огр — Подвійний удар", L + "A huge two-headed ogre with a club in each hand swinging both weapons in a powerful double strike at an enemy knight, one blow after another, motion arcs showing two hits, debris flying. Wild rocky canyon, stormy sky. " + PN.S['Н4']),
}

P2 = {
'А2-12': ("Фенікс світанку — Відродження", L + "A majestic golden phoenix bursting into flames and dissolving into ash above a sunlit temple, and from the same glowing ashes a new radiant phoenix rising again with wings spread wide, sun rays all around. Rebirth through holy fire. " + SA),
'А3-13': ("Сонячний меченосець — Подвійний удар", L + "A knight of the Sun Order in white and gold armor striking twice in one swift motion with a radiant blade, two glowing arcs of golden light slicing through the air at an enemy warrior, sparks flying. Dynamic action in front of golden domes. " + SA),
'М3-11': ("Фанатик вівтаря — Лють", L + "A fanatical cultist with torn dark robes and battle scars, eyes glowing red with fury, charging forward with a curved dagger from a candlelit sacrificial altar in a snowy crypt; a red aura of rage grows around him as he is hit. Intense, dramatic. " + SM),
'Ф3-12': ("Блискавична куниця — Наскок, Подвійний удар", L + "A small sleek pine marten crackling with storm lightning darting through the air and striking a larger enemy creature twice in a blink, two bright lightning trails showing both strikes, leaves and raindrops frozen in motion. Fast, playful, electric. " + SF),
'С2-14': ("Відблиск у дзеркалі — Тінь, Передбачення", L + "A shimmering ghostly reflection of a mage stepping out of a tall silver mirror in a mirror tower, half transparent and hard to see, holding up two glowing visions of the future; enemies look around confused, unable to find the real one. Silver and violet light, magical illusions. " + SC),
'С3-14': ("Вогняне відлуння — Відлуння", L + "A fire mage casting a blazing fireball at an enemy creature, and right behind it a second echo fireball made of the same flame following the same path, glowing trail rings in the air like an echo. Volcanic observatory, orange and violet light. " + SC),
'Н1-13': ("Ветеран-шрамоносець — Лють", L + "A battle-hardened mercenary veteran covered in old scars, a fresh cut on his arm, roaring with fury and raising his heavy axe, a red aura of rage around him making him stronger. Mercenary camp with tents and banners, dramatic dusk light. " + PN.S['Н1']),
'Н2-13': ("Колючий голем — Броня, Шипи", L + "A heavy copper and iron golem covered in thick armor plates and long sharp metal spikes; an enemy sword bounces off its armor while another attacker is knocked back by the spikes. Steam, glowing furnace core, workshop of gears. " + PN.S['Н2']),
'Н3-13': ("Мандрівний оракул — Оберіг, Передбачення", L + "An old wandering oracle with a staff and a lantern, surrounded by a soft protective ward of glowing runes that deflects an enemy spell, while two small floating visions of the future glow above her open palm. Road through misty hills, calm magical light. " + PN.S['Н3']),
}


if __name__ == '__main__':
    s = 'ВІЙНА БОГІВ — 7 нових карт з новими вміннями\nОдин промт = одне зображення, горизонтально 3:2. Збережи з номером карти в назві.\n'
    for k, (n, p) in P.items():
        s += f'\n=== {k} · {n} ===\n{p}\n'
    open('deliver/prompts_novi_karty.txt', 'w').write(s)
    s2 = 'ВІЙНА БОГІВ — ще 9 нових карт\nОдин промт = одне зображення, горизонтально 3:2. Збережи з номером карти в назві.\n'
    for k, (n, p) in P2.items():
        s2 += f'\n=== {k} · {n} ===\n{p}\n'
    open('deliver/prompts_novi_karty_2.txt', 'w').write(s2); print(len(P), len(P2))
