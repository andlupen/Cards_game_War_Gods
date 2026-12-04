# -*- coding: utf-8 -*-
"""Промти для 48 нагород «Скарбниці 2» (2026-12-04): Надмір, Посилення, Сум'яття, Перетворення + жетон Зачарована жаба.
Арт показує дію карти. Результат: deliver/prompts_nahorody_2_<бог>.txt"""
from prompts_action import SM, SA
from prompts_rewards import SF
from prompts_celestor_c3 import S as SC
import rares

LEAD = "Fantasy trading card illustration. "

P = {
# ---------------- АУРЕЛІЯ ----------------
'АЗ-13': "A young female recruit in simple white and gold armor at dawn, a translucent golden shield of light forming around her the moment her commander finishes a spell behind her; she grips a short spear, determined. Morning sunrays, banners.",
'АЗ-14': "A blinding spear of noon sunlight falling from the sky onto an enemy creature, burning straight through it; around the beam a priestess with raised hands, and a second, much larger beam forming above as more magic is poured in. White-gold glare.",
'АЗ-15': "A heavily armored knight lowering a massive lance and smashing through an enemy soldier so hard that the impact keeps going and hits the enemy commander standing far behind. Shockwave of golden light, flying debris, battlefield at sunrise.",
'АЗ-16': "A radiant knight on a white warhorse galloping through an enemy line, his lance piercing one foe and a golden comet trail of light flying on past him toward the enemy camp. Dust, banners, dynamic motion.",
'АЗ-17': "A gentle confessor priestess in white robes in a sunlit temple, one hand healing a wounded god-statue glowing gold, the other casting a shining shield bubble onto a nearby knight. Stained glass, warm light.",
'АЗ-18': "A huge enemy monster kneeling in a beam of holy light and shrinking, its form melting into a small humble stone sentry with a shield standing in its place. Repentance and transformation. Golden particles, temple courtyard.",
'АЗ-19': "A battle angel with golden wings diving from the sky and striking down an enemy giant with a flaming sword, the excess force of the blow continuing as a beam into the enemy fortress behind; a glowing shield forms on the angel's arm.",
'АР-07': "A burning crusader in sun-gold armor wreathed in holy flames, cutting through an enemy so hard the fire bursts on to the enemy god's banner, while glowing red life energy flows back into him. Embers, dark smoke, sunset.",
'АР-08': "A colossal golden sword of judgment descending from the clouds onto a monstrous enemy; a cathedral choir glowing below, the more light they pour in the bigger the sword grows. Epic scale, beams of light.",
'АР-09': "A blindfolded fanatic monk swinging a huge flail wildly in all directions in a crowded battle, hitting whatever is near, holy sparks flying, his lips moving in prayer and a soft golden glow healing his goddess's statue behind him.",
'АР-10': "A small young squire stepping into a pillar of sunlight on a temple altar and being reborn as a tall shining knight in full plate, the old silhouette dissolving into golden motes. Wonder and transformation.",
'АЛ-04': "Aurelia, the radiant sun goddess, raising a blazing sword of dawn; a dome of golden shields spreads over all her knights below, and her blade's strike pierces an enemy titan and continues as a ray into the enemy citadel. Epic, triumphant.",
# ---------------- МОРТЕССА ----------------
'МЗ-13': "A crazed ghoul with wild white eyes lunging in a random direction across a snowy graveyard, clawing at friend and foe alike, tombstones shattering. Chaotic motion, green ghost light.",
'МЗ-14': "A skeletal battering ram made of bones and an iron skull smashing through a stone crypt wall and an enemy behind it; where its bones fall apart a new skeleton is rising. Snow, debris, cold moonlight.",
'МЗ-15': "A hooded necromancer kneeling at an open grave, a thin cut on his palm, listening to whispering ghostly voices; two glowing pages of knowledge rise from the grave into his hands. Mist, moonlight.",
'МЗ-16': "A curse of bones spiraling around a mighty enemy warrior and turning him into a small rattling skeleton, his armor clattering empty to the snow. Necromantic green and blue light.",
'МЗ-17': "A huge hunched corpse-eater devouring the remains of a battle in a frozen trench, visibly swelling bigger and stronger with every bite, ice crystals on its grey skin. Dark, grim.",
'МЗ-18': "A sickly green plague fog crawling into the mind of an enemy knight; his eyes go blank, his body withers, and he swings his sword at his own allies. Rot, confusion, eerie lights.",
'МЗ-19': "A frost-mad undead giant with an ice beard laughing and lashing out with frozen fists at random, crimson life streams flowing from his victims into him. Blizzard, gothic ruins.",
'МЗ-20': "A crowd of skeleton warriors clawing up out of the frozen ground of a graveyard at the call of a raised black staff, a third skeleton rising as more dark mana is poured in. Snow, moon.",
'МР-07': "A tall skeletal reaper in tattered black robes swinging a giant scythe through an enemy so hard the blade's dark wave flies on into the enemy god's banner, and from the scythe's trail a skeleton is born.",
'МР-08': "A dark priestess on a blood altar cutting her arm; the blood swirls around a small skeleton servant and reforms it into a terrifying armored undead champion. Crimson and black, candles, crypt.",
'МР-09': "A mad lich with a crown of icicles cackling, pointing a bony finger at a charging enemy knight and turning him into a tiny skeleton mid-stride. Wild green and blue magic, swirling snow.",
'МЛ-04': "Mortessa, the winter death goddess, rising above a battlefield with a madness-crown of black ice; every enemy creature below clutches its head, eyes glowing with green rot, attacking blindly. Epic, haunting, full moon.",
# ---------------- ФЕРОН ----------------
'ФЗ-13': "A furious badger with bristling fur and bared teeth charging blindly through the undergrowth, biting at anything in its way, leaves and dirt flying. Small but fearsome.",
'ФЗ-14': "A fanged lynx pouncing on an enemy creature in a single slash so fierce that a wave of claw marks flies on past it into the enemy camp. Golden forest light, motion blur.",
'ФЗ-15': "A massive breaker boar crashing through a wooden palisade and an enemy soldier, splinters and the force of the charge rolling on through the gate behind. Mud, low dramatic angle.",
'ФЗ-16': "A hunter in furs blowing a horn; a wolf beside him grows fangs of golden light and its eyes blaze as it leaps at its prey. Forest glade, sunrays.",
'ФЗ-17': "A grey wolf pack leader howling on a rock as wolf cubs pour out of the ferns, more and more joining the call. Moonlight mixed with dawn mist.",
'ФЗ-18': "A small forest fox bathed in swirling green druid magic transforming mid-leap into a much larger wild beast, roots and leaves spiraling around. Wonder, ancient grove.",
'ФЗ-19': "An enraged giant cave bear rampaging through a forest clearing, swiping at everything at random, trees cracking. Red eyes, sunbeams cutting through dust.",
'ФР-07': "A colossal armored rhinoceros charging straight out of the forest through an enemy shield wall, the shockwave of its horn rolling on into the enemy god's tent. Explosive dust, low angle.",
'ФР-08': "A wolf pack lunging into battle with green fire in their eyes and glowing claws, druids behind them channeling wild magic into the beasts. Dramatic forest twilight.",
'ФР-09': "A werewolf in a moonlit forest mid-transformation, torn clothes, swelling muscles and fur, huge full moon behind; the more magic in the air the larger the beast grows.",
'ФР-10': "A beast-tamer shaman throwing a glowing net of vines at an enemy monster, the monster shrinking into a small confused wolf cub sitting in the grass. Golden forest light.",
'ФЛ-04': "Feron, the lord of beasts, a towering horned god with a wolf cloak, charging at the head of a stampede of wolves, boars and bears; their blows pierce through the enemy line and carry on into the enemy fortress. Epic, primal.",
# ---------------- СЕЛЕСТОР ----------------
'СЗ-13': "A young apprentice of chaos with a book of spells in shreds, wild sparks of unstable magic flying in all directions and striking randomly around him. Violet and orange light, observatory.",
'СЗ-14': "A tiny spark of starlight in a mage's fingertip that swells into a blazing bolt as more mana flows into it from glowing runes around him. Night sky, constellations.",
'СЗ-15': "A young star-seeker on an observatory balcony with a brass telescope; a falling star turns into a glowing card drifting into her hand. Violet night, nebulae.",
'СЗ-16': "A powerful enemy warlord engulfed in emerald sparkles and shrinking into a small enchanted frog with a tiny crown, sitting bewildered on a lily pad. Whimsical but epic magic, violet starlight.",
'СЗ-17': "An unstable elemental of fire, ice and lightning tearing itself apart, striking in random directions; crackling energy, cracked stone floor of a tower.",
'СЗ-18': "A chain of blue-white lightning leaping from enemy creature to enemy creature across a battlefield, growing thicker with each jump. Storm clouds, violet sky.",
'СЗ-19': "A massive golem of molten rock and flame punching through an enemy creature so hard that the fire blast keeps flying into the enemy citadel; runes of spell power glowing on its chest.",
'СЗ-20': "A swirling vortex of violet chaos magic sweeping over an enemy army, their eyes spinning with confusion as they swing weapons at each other; a mage drawing a glowing card from the storm.",
'СР-07': "A grinning transmuter wizard in starry robes pointing a wand at a charging enemy beast and turning it into a small frog mid-leap, emerald and violet sparks. Observatory courtyard.",
'СР-08': "A mage drawing a twisted glowing sigil around his own small familiar, which warps and grows into a majestic astral creature. Spirals of violet energy.",
'СР-09': "An archmage in silver and violet robes surrounded by floating spellbooks; as runes of empowerment ignite around him two glowing cards fly into his hand. Constellations, power.",
'СЛ-04': "Celestor, the weaver of stars, a tall god in a robe of night sky, raising both hands and turning an entire enemy army into a sea of enchanted frogs in a wave of emerald and violet starlight. Epic, wondrous.",
'Т4': "A small enchanted frog with a tiny golden crown sitting on a glowing lily pad, sparkles of transformation magic still fading around it. Cute but painterly, violet night.",
}

STYLE = {'А': SA, 'М': SM, 'Ф': SF, 'С': SC, 'Т': SC}
GODN = {'А': 'aurelia', 'М': 'mortessa', 'Ф': 'feron', 'С': 'selestor'}
GODUA = {'А': 'Аурелії', 'М': 'Мортесси', 'Ф': 'Ферона', 'С': 'Селестора'}

if __name__ == '__main__':
    nm = {c['id']: c for c in rares.R}
    nm['Т4'] = rares.TOKENS['Жаба']
    for g in 'АМФС':
        ids = [i for i in P if i[0] == g] + (['Т4'] if g == 'С' else [])
        s = (f'ВІЙНА БОГІВ — Скарбниця 2, нагороди {GODUA[g]}: {len(ids)} зображень\n'
             'Один промт = одне зображення. Формат горизонтальний 3:2. Назву карти в промт не вставляй.\n'
             'Збережи картинку з номером карти в назві (наприклад, ' + ids[0] + '.png) і надішли мені.\n')
        for i in ids:
            c = nm[i]
            s += f"\n=== {i} · {c['name']} — {c.get('text') or 'без вміння'} ===\n{LEAD}{P[i]} {STYLE[g]}\n"
        open(f'deliver/prompts_nahorody_2_{GODN[g]}.txt', 'w', encoding='utf-8').write(s)
        print(g, len(ids))
