# -*- coding: utf-8 -*-
"""Детальні промти для 63 нагород Мортесси, Ферона, Селестора (29.11). Арт показує дію карти."""
from prompts_action import SM
from prompts_celestor_c3 import S as SC
from prompts_rewards import SF
import rares

LEAD = "Fantasy trading card illustration. "

R2 = {
# ---------------- МОРТЕССА ----------------
'МЗ-01': "A lone skeleton wanderer in a tattered grey hooded cloak trudging through deep snow between leaning tombstones, a rusty notched sword on its shoulder and a small lantern with a cold green flame swinging in its bony hand. Wind tugs the cloak, footprints trail behind into the blizzard. Medium shot, low angle, moonlit.",
'МЗ-02': "An old hunched gravedigger with a shovel collapsing dead into the open grave he was digging, and in the same moment a skeleton warrior bursting up out of that grave through the frozen earth, ghostly green light spilling from the hole. Snow and dirt flying, crooked crosses around.",
'МЗ-03': "A wailing female phantom of the blizzard, her body made of swirling snow and torn white veils, sweeping past an enemy swordsman and touching his armor with a clawed hand — sickly green rot and frost spreading over his armor and skin from the touch. Dynamic diagonal motion, storm of snowflakes.",
'МЗ-04': "A huge black raven with glowing pale-blue eyes falling lifeless from the roof of a gothic crypt, feathers scattering in the moonlight, and as it falls a glowing silver scroll slips from its beak and floats down into the waiting hand of a hooded necromancer below.",
'МЗ-05': "A beautiful pale vampire countess in a black and crimson gown at midnight in a candlelit snowy crypt, sinking her fangs into the neck of an armored enemy soldier, a glowing crimson stream of life flowing from him into her, her wounds closing. Elegant and menacing, full moon in a stained-glass window.",
'МЗ-06': "A towering undead knight in frost-covered black plate armor with blue ghost-fire in his eye slits, standing immovable in front of a crypt gate, greatsword planted in the snow, a tower shield raised to block a charging enemy whose blade shatters against it. Heroic low angle, he guards the gate.",
'МЗ-07': "A gigantic patchwork undead brute stitched from corpses of dug-up graves, falling to its knees and collapsing in a cemetery, its chest bursting open and two skeleton warriors crawling out of its body with swords. Snow, broken coffins, dramatic green underlight.",
'МЗ-08': "A spectral ghostly face in the night sky exhaling a freezing breath of frost onto an enemy warrior mid-swing; ice crystals racing over his body, freezing him solid into a blue ice statue, a thin cut of frost on his armor. Strong cold blue light, sparkling ice shards.",
'МЗ-09': "A giant ghostly scythe of pale green soul-fire sweeping across a battlefield and cutting down an enemy soldier, and from his fallen body a skeleton immediately rising with the soldier's own sword, loyal to Mortessa. Motion arc of the scythe, drifting souls.",
'МЗ-10': "A hooded necromancer in a dark crypt sealing a pact of silence: he presses a bleeding finger to his lips, a thin crimson cut opening on his own chest as payment, while two glowing pages of forbidden knowledge float out of a black book into his hand. Candles, whispering shadows.",
'МЗ-11': "A huge spectral wraith of a snowy crypt, half transparent, with long icy chains, draining a red stream of life from one enemy warrior while its chains wrap another enemy and freeze him into ice. The wraith grows brighter as it feeds. Eerie blue and crimson light.",
'МЗ-12': "A colossal skeletal frost dragon with tattered ice wings perched on a gothic cathedral, breathing a roaring blizzard down over an entire enemy army; all enemy soldiers are hit at once, covered in ice and frost, shields cracking. Epic wide shot, full moon behind the dragon.",
'МР-01': "An eerie undead spinner woman with long bony fingers at a spinning wheel made of bones in a dark crypt; ghostly souls of fallen warriors drift into the wheel, and the thread she spins becomes new skeleton warriors stepping out beside her. Candlelight, cobwebs, green soul glow.",
'МР-02': "An elegant vampire lord of frosty nights crumbling into black ash and snowflakes after being slain, and with his last breath he points a clawed hand at an enemy knight — a blast of frost freezing the knight solid in place. Moonlit castle balcony, dramatic swirl of ash and snow.",
'МР-03': "A grim dark warrior slicing his own palm with a dagger, his blood flying up and forming a huge crimson spear of blood that pierces and destroys a large charging monster. Blood for blood. Dark snowy battlefield, intense crimson glow against blue night.",
'МР-04': "A crooked crypt witch at a bubbling cauldron in a snowy crypt; she cuts her own arm and lets drops of blood fall into the cauldron, and from the green smoke a glowing scroll of knowledge rises into her hand. She pays in blood for every secret. Hanging bones, candles, frost on stone.",
'МР-05': "A black iron crown of the dead kings set with bones and pale gems resting on a frozen throne in a vast crypt hall, ghostly light pouring from it; beside the throne a skeleton warrior is rising from the floor, summoned by the crown. Majestic and sinister, frost-covered pillars.",
'МР-06': "A white plague mist rolling across a battlefield like a wave; every creature it touches, friend and foe, withers and falls to its knees, and thin streams of pale life energy flow out of the dying enemies back into a dark robed priestess standing calmly in the fog. Desolate, ghostly.",
'МЛ-01': "Mortessa the Undying, majestic winter death goddess with an icicle crown, long white hair and a great ice scythe, descending onto a battlefield; behind her two fallen warriors rise again from their graves in ghostly green light, crimson life flowing into her. Epic heroic composition, full moon, storm of snow. Legendary, awe-inspiring.",
'МЛ-02': "A giant undead king with a crown of ice smashing up through the frozen surface of a dark lake, shards of ice flying, and around him three skeleton warriors rising out of the cracks with swords raised. Epic low angle, ghostly blue light from beneath the ice.",
'МЛ-03': "A monstrous shadow of eternal hunger — a vast black maw of smoke and teeth — devouring a horde of small enemy creatures and soldiers at once, while the dark priest who summoned it bleeds from his eyes and hands from the effort. Apocalyptic, terrifying, green and crimson light.",
# ---------------- ФЕРОН ----------------
'ФЗ-01': "A grey wolf of the ancient primeval forest standing on a mossy boulder, ears up, teeth slightly bared, ready to hunt; giant pines behind, golden sunrays through morning mist. Simple, strong, noble animal portrait.",
'ФЗ-02': "A shadow lynx with smoky dark fur and glowing amber eyes leaping from a high pine branch straight onto an enemy creature below, claws out, in one silent lightning-fast strike; motion blur, scattered pine needles.",
'ФЗ-03': "A huge wild boar with long curved tusks and bristling dark fur bursting out of the ferns at full charge, mud and leaves flying, eyes furious. Low dramatic angle, forest clearing.",
'ФЗ-04': "A big brown mother bear rearing up on her hind legs in front of her two cubs and roaring at an approaching enemy, protecting them like a living wall; sunlit grove, flowers and moss. She is a guardian.",
'ФЗ-05': "A wild huntsman of the Wild Hunt in furs and an antler mask kneeling and placing his glowing hand on a wolf's head; green forest magic flows into the wolf and it visibly grows bigger and stronger, muscles swelling. Ancient forest, golden light.",
'ФЗ-06': "A black wolf of the night pack howling on a rock under the moon in the forest, and two playful wolf cubs bounding out of the ferns to join it, answering the call. Silver moonlight mixed with green forest glow.",
'ФЗ-07': "A gigantic elk with massive antlers charging through misty swamp water straight at an enemy creature, water exploding around its legs, fog swirling. Powerful, fast, dramatic side angle.",
'ФЗ-08': "A forest hunter blowing a carved horn of the pack, the sound shown as rings of golden-green light, and two wolf cubs racing out of the ferns toward him, answering the call. Sunrays, flying leaves.",
'ФЗ-09': "A wolf bathed in bright green forest energy, its fangs, claws and muscles visibly growing larger, glowing runes of nature swirling around it, roots and leaves rising from the ground. Power-up moment.",
'ФЗ-10': "A wolf tearing into a monstrous creature with its claws and fangs, leaving deep glowing red wounds that keep bleeding; the monster recoils in pain. Fierce close-up action, forest battle.",
'ФЗ-11': "A massive cave bear emerging from the mouth of a deep cave and standing guard at the entrance, huge and immovable, enemy arrows bouncing off its thick fur; glowing crystals in the cave behind. Guardian pose, low angle.",
'ФЗ-12': "A great alpha wolf, larger than a horse, leaping into battle at full speed straight at the enemy hero, with a small wolf cub running at its side; dust, leaves and sunrays, raw power and speed.",
'ФР-01': "A mother she-wolf lying in a cozy den under the roots of a giant oak at sunset, new wolf cubs tumbling out of the den one after another to join the pack. Warm golden light, gentle but strong.",
'ФР-02': "A grey-maned old wolf leading the charge of his pack across a forest clearing, first into battle, scars on his muzzle, pack of wolves running behind him. Dynamic, fast, heroic.",
'ФР-03': "Blood of the Forest: glowing green-gold sap flowing from a cut in an ancient sacred tree into a wolf drinking from it, the wolf growing larger and stronger, a glowing leaf-shaped card-like spirit page floating nearby. Mystical grove, sunbeams.",
'ФР-04': "A hero in a wolf-skin cloak striking an enemy with his sword; the wolf head on his cloak comes alive with glowing eyes and sends green energy into a wolf fighting beside him, making it grow. Battle in the forest.",
'ФР-05': "A giant aurochs bull with huge horns charging together with a wolf pack, horns lowered, growing even more powerful among the wolves, dust and leaves flying. Epic charge, low angle.",
'ФР-06': "The Wild Hunt: a stampede of wolf cubs, wolves and beasts charging through the night forest led by ghostly antlered hunters on spectral horses, all of them glowing with green battle fury. Epic motion, moonlight and mist.",
'ФЛ-01': "Feron, Lord of Beasts — a towering wild god with elk antlers, wolf-pelt mantle and glowing green eyes — charging into battle while all the beasts of the forest around him (wolves, bears, boars) grow larger and stronger in a wave of green light. Legendary, epic, awe-inspiring.",
'ФЛ-02': "An ancient forefather oak with a wise bearded face in its bark, roots spreading over the battlefield like a shield, glowing life energy flowing from its roots into every creature around it, making them grow. Majestic guardian of the forest, golden sunlight.",
'ФЛ-03': "The fang of the First Wolf on a leather cord glowing with primal power, held up by a hunter's hand; behind it the spectral silhouette of a giant ancient wolf, and a young wolf beside the hunter grows stronger and leaps forward. Mystical, green and gold.",
# ---------------- СЕЛЕСТОР ----------------
'СЗ-01': "A young apprentice stargazer in a too-big violet robe in the silver observatory, holding a small spell orb that suddenly blazes brighter than expected, startled but proud; a brass telescope and star maps around him.",
'СЗ-02': "An astrologer of the Silver Tower looking through a brass astrolabe at the night sky; a constellation lights up and a glowing page of knowledge descends from the stars into his hands. Silver and violet light, calm wonder.",
'СЗ-03': "A small sturdy stone golem covered with glowing violet geometric runes standing guard in a tower hall, arms crossed in front of a mage, an enemy spell bouncing off its body. Guardian pose.",
'СЗ-04': "An arrow made of a constellation of stars streaking down from the night sky and striking a monster, a burst of starlight at impact, the stars of the constellation still connected by lines of light. Dynamic diagonal.",
'СЗ-05': "A storm sorceress standing on the tower top with lightning crackling around her body; every spell she casts makes her glow brighter and stronger, her hair lifting in the storm wind. Violet sky, white lightning.",
'СЗ-06': "A mage of the Moon Sickle raising a glowing crescent-shaped staff and releasing a wide wave of silver moonlight that hits all enemy creatures at once, each one stumbling back. Night battlefield, full moon.",
'СЗ-07': "A swirling vortex of violet ether opening in the observatory, pulling two glowing pages of knowledge out of the cosmos into a mage's outstretched hands. Nebula colors, spiralling stars.",
'СЗ-08': "A beam of white-hot starfire falling from the sky onto a large monster, engulfing it in blazing white-blue flames that keep burning on its body. Intense light, night sky with stars.",
'СЗ-09': "A shower of meteors falling at night onto an enemy army, explosions of fire and starlight across the whole battlefield, every enemy hit at once. Epic wide shot from above the clouds.",
'СЗ-10': "A large golem of the sky made of dark stone with living constellations glowing on its body, guarding the observatory entrance, shielding a mage; spells flow around it, amplified by its runes.",
'СЗ-11': "The Archmage of Midnight in a dark violet robe embroidered with stars, two powerful spell orbs floating above his palms, a great glowing book opening by itself in front of him. Majestic, mysterious.",
'СЗ-12': "A dragon made of constellations and starlight soaring above the clouds and breathing a concentrated beam of stars at a single target far below. Epic, cosmic, glowing lines between its stars.",
'СР-01': "A white owl with star-patterned feathers perched on a brass telescope, its eyes glowing, a soft aura of magic around it strengthening a mage's spell nearby. Night observatory, calm and magical.",
'СР-02': "A time trap triggering: a giant hourglass of light shatters in the middle of a battlefield and all charging enemy creatures freeze in mid-motion, covered in glowing clock-like rings. Frozen dust and sparks in the air.",
'СР-03': "An arcane explosion of violet energy bursting outward from a mage's hands, blasting all enemy creatures around him backwards, shockwave ring of light. Dynamic, bright.",
'СР-04': "A huge astral colossus of silver metal and starlight standing guard in front of the tower; spells of the mages flow easily through its glowing core, coming out stronger and cheaper. Monumental, low angle.",
'СР-05': "A cloak of living constellations floating in the observatory, its starry fabric flowing around a mage and empowering his spell, while a few stars on the cloak slowly fade with each spell. Elegant, magical.",
'СР-06': "An archer on the tower balcony firing an arrow made of a falling star into an enemy creature below, a bright trail across the night sky. Dynamic action, starlight.",
'СЛ-01': "Celestor the All-Seeing, the star god with a silver nebula beard and eyes of pure starlight, floating among orbiting planets; three glowing pages of knowledge fly into his hands from the cosmos. Legendary, majestic, awe-inspiring.",
'СЛ-02': "The Comet of the End — a gigantic blazing comet crashing into an enemy fortress and army, a huge shockwave of fire and starlight wiping out all enemies, the enemy hero thrown back. Apocalyptic epic wide shot.",
'СЛ-03': "An astral tower of silver crystal on a cliff firing a powerful beam of starlight from its top at an enemy far away, each shot making a crystal on the tower crack and dim. Night, violet sky, dramatic.",
}

STYLE = {'М': SM, 'Ф': SF, 'С': SC}
GODN = {'М': 'mortessa', 'Ф': 'feron', 'С': 'selestor'}
GODUA = {'М': 'Мортесси', 'Ф': 'Ферона', 'С': 'Селестора'}

if __name__ == '__main__':
    nm = {c['id']: c for c in rares.R}
    for g in 'МФС':
        ids = [c['id'] for c in rares.R if c['id'][0] == g]
        s = (f'ВІЙНА БОГІВ — нагороди {GODUA[g]}: {len(ids)} карта\n'
             'Один промт = одне зображення. Формат горизонтальний 3:2. Назву карти в промт не вставляй.\n'
             'Збережи картинку з номером карти в назві (наприклад, ' + ids[0] + '.png) і надішли мені.\n')
        for i in ids:
            c = nm[i]
            s += f"\n=== {i} · {c['name']} — {c['text'] or 'без вміння'} ===\n{LEAD}{R2[i]} {STYLE[g]}\n"
        for path in (f'prompts_nahorody_{GODN[g]}.txt', f'deliver/prompts_nahorody_{GODN[g]}.txt'):
            open(path, 'w').write(s)
        print(g, len(ids))
