import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import json
from cards import CARDS, PACKS, GODS
D = {
# Аурелія
'Послушниця Солмару':'a young novice priestess in white robes holding a small round shield with a sun emblem, standing guard in morning light',
'Щитоносець Зорі':'a shield-bearer warrior raising a large glowing golden shield, light bursting from its surface',
'Вартовий Сяйної брами':'a stoic gatekeeper in gilded armor with a huge tower shield before a massive fortress gate',
'Лучник Ранкової вежі':'an archer in white and gold armor drawing a bow, the arrow glowing with sunlight',
'Грифон золотого пера':'a majestic golden griffin with spread wings diving over hills at sunrise, radiant aura',
'Паладин Сяйного щита':'a winged paladin in white enamel armor with a sun shield, standing firm against the wind',
'Архангел Першого променя':'a towering archangel with six golden wings spreading light over a line of shield-bearing warriors',
'Благословення Солмару':'a priestess placing a glowing golden aura shield around a kneeling warrior',
'Стіна сяйва':'two young guards standing behind a shimmering wall of golden light, sunrays behind them',
'Вирок Зорі':'a pillar of searing sunlight striking down a huge dark monster',
'Булава присяжного':'an ornate golden mace with a sun-shaped head resting on a white altar cloth, glowing softly',
'Ревна неофітка':'a zealous young acolyte holding a lit candle and a small radiant shield',
'Жриця Священного вогню':'a young priestess with a burning lantern, holy fire swirling around her hands, sparks of healing light',
'Клинок Ранкової зорі':'a swordsman in gold-trimmed armor lifting a sword that glows like the rising sun',
'Сонцегривий скакун':'a radiant white horse with a mane of sunlight galloping across a golden field',
'Лицар Палаючого кола':'a knight whose sword absorbs light, a golden halo-shaped shield on his arm',
'Верховна жриця Солмару':'a high priestess in white and gold robes raising a staff, waves of healing light washing over wounded soldiers',
'Серафим відплати':'a wrathful seraph diving from the sky with a flaming sword, trail of sunfire',
'Карний промінь':'a beam of holy light lancing down from parted clouds onto a shadowy creature',
'Ранкова літанія':'monks kneeling in prayer in a sunlit chapel, golden light pouring through tall windows',
'Спалах полудня':'an explosion of blinding sunlight radiating from a raised amulet, dark enemies thrown back',
'Меч сонцестояння':'an ornate longsword with a sunburst crossguard thrust into stone, glowing at dawn',
'Зброєносець Ордену':'an eager young squire carrying a knight\'s shield and helmet across a sunny courtyard',
'Вершниця Золотої гриви':'a female knight riding a white horse with a golden lance, sunrise behind her',
'Присяжний лицар':'a knight of a sun order in heavy plate armor with a tabard bearing a golden sun',
'Капітан Сяйної варти':'a veteran guard captain blowing a war horn, a sun banner waving behind him',
'Глашатай небес':'an angelic singer with luminous wings, notes of golden light forming shields around allies',
'Великий магістр Ордену':'an elderly knight-commander with a white beard, glowing shield and a banner with a golden sun',
'Обряд посвяти':'a knight kneeling as a priestess touches a sword to his shoulder, golden light around them',
'Коло щитів':'a circle of knights raising shields as a dome of golden light forms above them',
'Присуд світла':'a giant radiant sword of judgment descending from the sky onto a battlefield',
'Свята обітниця':'a hand placing a glowing sun pendant on an open book of vows, candlelight',
'Спис присяги':'a golden spear with a sun banner tied to it, planted on a hilltop at dawn',
# Мортесса
'Падальний щур':'a giant grey rat with glowing blue eyes crawling over bones in the snow',
'Копач безіменних могил':'a hunched gravedigger with a shovel and lantern among snowy grave mounds at night',
'Страж Кістяної брами':'a skeleton warrior with a rusted round shield and spear guarding a frozen tomb',
'Плакальниця Морвену':'a wailing ghostly woman in torn white robes floating over a frozen lake',
'Некромант Морвену':'a hunched necromancer with a bone staff calling skeletons out of the frozen earth at night',
'Голем із надгробків':'a hulking golem of frozen earth, bones and stones rising from a burial mound',
'Кістяний вирм':'a skeletal dragon rising from a snowy burial mound, ghostly blue fire glowing in its ribs',
'Дотик мерзлоти':'a pale ghostly hand touching a warrior\'s armor, frost spreading across the metal',
'Поклик із могили':'ghostly souls whispering as they drift up from an open tomb under the moon',
'Легіон безіменних':'a marching column of skeleton warriors emerging from snowy fog',
'Коса Останньої зими':'a scythe of black iron and ice leaning against a gravestone, ravens perched nearby',
'Павук чорної роси':'a large black spider with glowing green venom dripping, frosty web among dead branches',
'Нічний кровопивця':'a gaunt vampire creature with red eyes and long claws crouched on a snowy branch',
'Відьма Багряної книги':'a dark witch reading a grimoire, her own blood glowing in the runes on the pages',
'Гадюка мертвих боліт':'a venomous viper rising from a misty frozen swamp, green venom glistening',
'Голодний граф':'a pale vampire in a tattered coat under a full moon, blood on his lips',
'Багряний князь':'an aristocratic vampire prince in dark red robes on a throne of black wood, crimson mist swirling',
'Угода на крові':'a dagger cutting a palm over a glowing runic contract, drops of blood falling',
'Сльоза гадюки':'a vial of black venom being poured over a blade, wisps of dark smoke',
'Колискова Мортесси':'a warrior lying asleep forever in the snow, black roses around him and a pale goddess\'s shadow above',
'Поцілунок вампіра':'red ribbons of life essence drained from a victim into a dark sorcerer\'s hand',
'Кинджал отруйника':'a carved bone dagger with green poison on its edge, lying on a dark stone altar',
'Покірний мрець':'a mindless undead thrall in chains shuffling through the snow',
'Вівтарний жрець':'a masked cult priest in grey robes holding a ritual sickle before a blood-stained snowy altar',
'Заблукана душа':'a faint wandering spirit of pale light drifting through dead trees',
'Гуль-ненажера':'a ravenous ghoul hunched in a crypt, glowing hungry eyes',
'Демон тисячі душ':'a horned shadow demon devouring a glowing soul above a stone altar with candles in the snow',
'Кістяний колос':'a giant made of countless bones holding a tombstone as a shield',
'Чорна пожертва':'a dark ritual circle in the snow, a skeletal hand offering a glowing heart',
'Пітьма Морвену':'a wave of black mist swallowing a battlefield, only red eyes visible inside',
'Обряд повстання':'a necromancer ritual with candles in a circle, a dead warrior rising in blue light',
'Серп вівтаря':'a curved black sickle dripping crimson, resting on a stone altar',
# Ферон
'Вивідач Сірої зграї':'a young grey wolf scouting from a moss-covered rock in a pine forest',
'Мисливиця з Вовчого яру':'a huntress in a fur cloak with a bow, a wolf companion at her side',
'Шрамований ватажок':'a scarred grey alpha wolf howling on a rock, pack silhouettes behind',
'Буйний тур':'an enraged wild aurochs charging through the forest, dust and broken branches flying',
'Чорний вожак зграї':'a massive pack-leader wolf with glowing amber eyes leading a pack through the fog',
'Ведмідь зимової люті':'a huge angry brown bear rising on its hind legs in a winter forest',
'Перевертень повні':'a ferocious werewolf leaping out of the fog between pines under a full moon',
'Виття повні':'a pack of wolves howling at a huge full moon on a hilltop',
'Загінне полювання':'a wolf pack chasing a stag through a dark pine forest',
'Скликання ікол':'a hunter blowing a horn as wolves pour out of the forest',
'Рукавиці перевертня':'a pair of wolf-claw gauntlets lying on a mossy tree stump',
'Паросток праліса':'a tiny glowing oak sprout breaking through moss, magical motes of light',
'Друїд Рогатого кола':'an old druid with an antler crown and a wooden staff, leaves swirling around him',
'Мохостраж':'a hulking creature of moss and stones guarding a forest path',
'Дух Старого гаю':'an ancient forest spirit with a face of bark and a beard of moss, half-hidden among trees',
'Зубр праліса':'a mighty bison standing in a misty ancient forest',
'Старійшина гаю':'a living ancient oak giant with a bark face, roots like legs, birds nesting in its crown',
'Праматір ведмедів':'a colossal ancient she-bear with a forest growing on her back, glowing amber eyes',
'Живиця праліса':'glowing amber sap dripping from an ancient tree into a carved wooden bowl',
'Терновий полон':'thorny vines bursting from the ground and entangling a warrior',
'Хода праліса':'a forest clearing bursting into life with glowing sprouts and flowers',
'Посох Живого кореня':'a druid staff of twisted living wood with sprouting leaves and an amber stone',
'Грозовий метелик':'a sparking firefly spirit with an electric glow in a dark forest',
'Рись листопаду':'a lynx made of swirling wind and leaves leaping between branches',
'Олень грозових рогів':'a majestic stag with antlers crackling with lightning on a stormy hill',
'Шаман Грозового бубна':'a storm shaman beating a drum, lightning arcing from his hands',
'Тотем семи вітрів':'a carved wooden totem pole with spinning wind spirits and fluttering ribbons',
'Грозовий сокіл':'a falcon diving through storm clouds with trails of lightning',
'Хмарний орел':'a giant eagle of storm clouds with lightning in its wings above a stormy forest',
'Шквал':'a raging whirlwind tearing through pines, leaves and branches flying',
'Гнів неба':'a massive lightning bolt striking a monster in a forest clearing',
'Око буревію':'a colossal storm with a funnel cloud over a dark forest',
'Ріг Дикого гону':'a carved aurochs horn bound with leather and bronze resting on a mossy stone',
# Селестор
'Учень Астральної вежі':'a young apprentice stargazer with a brass telescope on a tower balcony at night',
'Змій ефіру':'a serpent made of flowing violet light and tiny stars coiling around an open spellbook',
'Голем Вартової вежі':'a stone golem with glowing violet runes guarding a library door',
'Маг Срібних сфер':'a mage reading a floating star chart, constellations glowing around him',
'Архімаг небосхилу':'an archmage casting a spiral of star magic from the top of a crystal observatory tower',
'Іскрова стріла':'a bolt of violet-white fire streaking through the night sky',
'Срібна блискавка':'a violet lightning bolt from a mage\'s hand striking a beast',
'Таємне знання':'an ancient open book with constellations rising from its pages',
'Дощ падучих зір':'a rain of falling stars striking a battlefield at night',
"Гнів сузір'я":'a huge falling star crashing into the earth, a shockwave of light',
'Жезл звіздаря':'a silver wand topped with an eight-pointed crystal star, floating and glowing',
'Дзеркальний вартовий':'an armored construct with mirror plates reflecting moonlight',
'Ткаля снів':'a mysterious woman weaving threads of dreams on a silver loom, stars caught in the threads',
'Рунописець':'a rune keeper inscribing glowing runes on floating stone tablets',
'Сестра мовчання':'a silent ghostly woman with a finger on her lips, sound waves fading around her',
'Провидиця Срібного ока':'a blindfolded seer with a crystal ball showing swirling visions',
'Дзеркальний змій':'a crystalline dragon with mirror scales reflecting frozen enemies, icy violet light',
'Вигнання за межу':'a portal of violet light pulling a monster away into the void',
'Спис інею':'a spear of violet ice freezing a charging warrior mid-step',
'Руна варти':'a glowing rune circle on a stone floor, waiting, faint violet mist',
'Руна розриву':'a rune on the floor exploding with violet fire beneath an enemy',
'Пастка дзеркал':'an ornate floating mirror swallowing an attacking warrior into its glowing surface',
'Відлуння душі':'a fallen warrior\'s ghostly echo rising back to life in violet light',
'Посох дзеркал':'a staff topped with a round mirror reflecting starlight',
'Жаринний бісик':'a small mischievous fire imp juggling flames',
'Сильф вітрів':'a translucent air elemental of swirling clouds and violet sparks',
'Саламандра горнила':'a small fiery salamander on a glowing ember rock',
'Гранітний страж':'a stone elemental guardian with crystals growing from its shoulders',
'Дух Крижаного джерела':'an elemental of swirling water with icy edges, freezing whatever it touches',
'Вогняний смерч':'a roaring whirlwind of fire with a fierce face inside the flames',
"Фенікс вічного полум'я":'a blazing phoenix with a long flowing flame tail rising over a dark forest',
'Аватар стихій':'a titan elemental of stone, water, wind and fire swirling together, crowned with lightning',
'Розпечене тавро':'a stream of molten fire melting through a knight\'s armor',
'Ланцюг блискавиць':'chain lightning arcing between several enemies at night',
'Сонце в долоні':'a giant fireball hurtling through the night sky toward an enemy camp',
'Кристал ефіру':'a glowing violet power crystal floating above a stone pedestal, arcs of energy',
}
GODP = {
 'Аурелія':'a majestic sun goddess in white and gold robes, a radiant halo of sunrays behind her head, holding a round shield with a sun emblem, standing on a hill above a sea of morning fog',
 'Мортесса':'a pale goddess of winter and death with long black hair braided with frost, a crown of icicles and antlers, dark fur cloak, holding a scythe of ice, snowy tombs and ravens behind her',
 'Ферон':'a giant grey wolf spirit with glowing amber eyes, moss and pine branches growing from its fur, standing on an ancient stone among towering pines, a pack of wolves in the mist',
 'Селестор':'an ancient hooded sorcerer weaving glowing threads of constellations on a cosmic loom, violet robes embroidered with stars, atop a lonely stone tower under a starry sky',
}
PAL = {
 'Аурелія':'warm dawn palette of gold, white and soft amber, glowing sunlight',
 'Мортесса':'cold winter palette of frost blue, bone white and deep shadow, pale moonlight, falling snow',
 'Ферон':'deep forest palette of pine green, earthy brown and warm amber, misty light between tall trees',
 'Селестор':'night palette of deep violet, indigo and starlight silver, glowing arcane light',
}
missing=[c['name'] for c in CARDS if c['name'] not in D]
assert not missing, missing
def start(god):
    return ("I am making illustrations for a fantasy card game. For every message in this chat, generate ONE image with these rules:\n"
            "- Wide horizontal format, aspect ratio 3:2.\n"
            "- Premium fantasy trading card illustration, painterly digital art, rich dramatic lighting, cinematic composition, highly detailed.\n"
            f"- Color palette: {PAL[god]}.\n"
            "- Main subject centered, with some empty background around the edges (the corners will be covered by an ornate frame).\n"
            "- No text, no letters, no numbers, no frame, no border, no watermark.\n"
            "- Keep exactly the same art style, lighting and color treatment for every image in this chat.\n"
            "Do not generate anything yet. Reply \"Ready\" and wait for my first subject.")
out={}
for god in GODS:
    lines=[f"## {god}", "", "**1. Відкрийте новий чат у Gemini і надішліть це першим повідомленням:**", "", "```", start(god), "```", "",
           "**2. Потім надсилайте по одному промту на повідомлення.** Заголовок над промтом — ID і назва карти: збережіть картинку під цим ID.", ""]
    lines += [f"**БОГ-{god} · {god}** (карта бога)", "", "```", f"Next image: {GODP[god]}.", "```", ""]
    for c in CARDS:
        if c['god']==god:
            lines += [f"**{c['id']} · {c['name']}**", "", "```", f"Next image: {D[c['name']]}.", "```", ""]
    out[god]='\n'.join(lines)
tok=["## Жетони та Іскра", "", "Можна згенерувати в будь-якому з чатів бога, до якого належить жетон (стиль збережеться).", ""]
for tid,god,desc in [('Т1','Аурелія','a young militia guard kneeling behind a wooden shield painted with a sun, defensive stance'),
                     ('Т2','Мортесса','a simple skeleton warrior with a rusty axe crawling out of the snow'),
                     ('Т3','Ферон','a small fierce wolf cub snarling in the moss')]:
    name={'Т1':'Вартовий','Т2':'Кістяк','Т3':'Вовченя'}[tid]
    tok += [f"**{tid} · {name}** (у чаті {god})", "", "```", f"Next image: {desc}.", "```", ""]
tok += ["**Іскра** (у чаті Селестор)", "", "```", "Next image: a single golden spark of creation glowing in deep darkness, tiny stars swirling around it.", "```"]
out['tok']='\n'.join(tok)
json.dump(out, open('_tmp/art_prompts.json','w'), ensure_ascii=False)
print({k:len(v) for k,v in out.items()}, sum(1 for c in CARDS))
