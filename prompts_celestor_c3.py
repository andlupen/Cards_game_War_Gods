S=("Style: vibrant epic fantasy digital painting, Celestor's astral realm — a silver observatory tower floating above the clouds at night, "
"deep violet and silver palette with bright elemental accents (fire orange, ice blue, storm white), nebulae and constellations in the sky, "
"cinematic composition, dynamic action, highly detailed, premium card game art, horizontal 3:2. "
"Absolutely no text, letters or numbers anywhere in the image (any glowing symbols only as abstract geometric shapes), no frame.")
P=[
('С3-01 Жаринний бісик','Передсмертний хрип: 1 шкоди ворожому героєві',
 'a tiny mischievous fire imp made of glowing coal and embers, cracking apart as it dies, its last burst of sparks shooting away like a small fiery arrow toward a distant enemy commander, smoke and ash swirling, close-up on the grinning crumbling imp'),
('С3-02 Сильф вітрів','Чари +1 — підсилює закляття',
 'a graceful translucent air sylph with a body of swirling silver wind and starlight, flying around a young mage and breathing a gust of wind into the spell glowing in his hands, making the spell flare twice as big and bright'),
('С3-03 Саламандра горнила','Опік 2 тим, кого б\'є',
 'a fiery salamander with molten orange skin biting into the armored leg of a beast, flames catching and spreading over the victim\'s body, glowing embers stuck to the wound, the beast recoiling in pain'),
('С3-04 Гранітний страж','Охоронець',
 'a hulking granite elemental with violet crystals growing from its shoulders standing wide in front of a group of young apprentice mages, spreading its massive stone arms to shield them, enemy arrows and fireballs smashing against its rocky body'),
('С3-05 Дух Крижаного джерела','скуває тих, кого б\'є',
 'a water elemental of clear icy spring water and floating ice shards striking a charging wolf-beast with a watery fist, the beast instantly freezing solid in a block of blue ice mid-leap, frost spreading across the ground'),
('С3-06 Вогняний смерч','Клич: Опік 2 усім ворогам',
 'a towering fire tornado elemental with a fierce face inside the flames erupting onto a battlefield, a ring of fire spiraling outward and setting every enemy creature around it ablaze at once'),
('С3-07 Фенікс вічного полум\'я','Передсмертний хрип: 3 шкоди ворожому героєві',
 'a magnificent white-gold phoenix exploding into flames as it dies, its fiery spirit diving straight at a distant enemy warlord like a burning comet, embers falling like stars over the tower'),
('С3-08 Аватар стихій','Охоронець, Щит',
 'a colossal elemental titan whose body is fire, water, stone and wind combined, standing in front of the observatory tower to guard it, surrounded by a glowing shimmering dome of protective light, an enemy army\'s attacks bouncing off the barrier'),
('С3-09 Розпечене тавро','3 шкоди + Опік 2',
 'a mage pressing a red-hot glowing magical brand into the hide of a monster, searing light and smoke exploding from the wound, flames spreading across the creature\'s body'),
('С3-10 Ланцюг блискавиць','2 шкоди одній + 1 усім іншим',
 'a mage firing a thick white-violet lightning bolt into one enemy creature, the lightning then branching and jumping in thinner arcs to every other enemy creature in a line across a dark battlefield'),
('С3-11 Сонце в долоні','5 шкоди будь-якій цілі',
 'a powerful mage on the tower balcony hurling a small blazing sun from his open palm, the miniature sun streaking across the night sky toward a huge monster and about to explode on impact, everything lit in white-gold light'),
('С3-12 Кристал ефіру','підсилює закляття, тріскає з кожним',
 'a large floating violet crystal on a silver pedestal in the observatory, beams of energy flowing from it into a mage\'s spell, the crystal visibly cracking with glowing fractures as it gives its power'),
('С3-13 Неприборкана магія','кубик: або вдарить по своєму, або по ворогу',
 'a young mage losing control of a spell, wild multicoloured arcs of energy exploding in all directions — one arc striking a monster, another snapping back and burning the mage himself, a carved ivory die tumbling in the air between them'),
]
if __name__=='__main__':
    s='ВІЙНА БОГІВ — Селестор С3 Вогняні Елементалі (детальні промти, арт показує дію карти)\n'
    for t,e,p in P: s+=f'\n=== {t} ({e}) ===\n{p}. {S}\n'
    open('prompts_celestor_c3.txt','w').write(s); open('deliver/prompts_celestor_c3.txt','w').write(s)
