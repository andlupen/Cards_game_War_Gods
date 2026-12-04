# -*- coding: utf-8 -*-
"""Промти артів для бога Каліксара, Пана Угод (К1–К3, КЛ, бог, жетон). Без ланцюгів і полонених — угоди, золото, печатки."""
L = "Fantasy trading card illustration, horizontal 3:2. "
S = ("Style: vibrant epic fantasy digital painting, a decadent merchant city of black marble and gold — candlelight, crimson wax seals, "
     "coins and contracts, rich crimson, black and gold palette, cinematic composition, highly detailed, premium card game art, "
     "horizontal 3:2. Absolutely no text, letters or numbers anywhere in the image, no frame.")
P = {
'БОГ-Каліксар': "A majestic cunning god of deals and gold, tall regal figure in black and crimson robes embroidered with gold, a golden half-mask, holding golden scales in one hand and a glowing scroll contract in the other, coins floating around him, throne hall of black marble.",
'Т5': "A cheerful hired sellsword with a short sword and a small coin pouch on his belt, running into battle, light leather armor, gold trim.",
'К1-01': "A young scribe at a candlelit desk writing a glowing golden promissory note and pressing a crimson wax seal, stacks of scrolls around.",
'К1-02': "A plump interest collector in rich robes counting coins at night while small golden sparks fly from his ledger towards distant figures.",
'К1-03': "A sly moneylender behind a copper-lined market counter handing a bag of gold to a nervous knight, a glowing contract between them.",
'К1-04': "A stern debt collector in a black coat with a heavy golden ledger and a cudgel, walking through a rainy merchant street lit by lanterns.",
'К1-05': "A treasurer guardian in heavy gold-plated armor standing before a giant vault door full of treasure, holding a tower shield with a scales emblem.",
'К1-06': "A grand creditor seated on a throne of gold coins, many glowing contracts orbiting him like moons, a hall of black marble.",
'К1-07': "A single parchment promissory note glowing with golden light floating above a table, crimson seal, quill and ink pot, candlelight.",
'К1-08': "A desperate noble signing a glowing contract with his own blood-red ink while a smiling masked lender watches, dim candlelit room.",
'К1-09': "A ruined merchant house with its banners being replaced by golden scales banners, workers carrying away chests of gold, dusk.",
'К1-10': "A warrior frozen in place by glowing golden runes of a contract wrapped around him like ribbons, a lender's seal glowing above.",
'К1-11': "A trap of glowing golden contract scrolls hidden on a road, springing open as a monster steps on it, scrolls wrapping around its legs.",
'К1-12': "A great mint workshop with a huge coin press stamping golden coins, sparks, furnace glow, workers in leather aprons.",
'К2-01': "A mercenary crossbowman in a gold-trimmed leather jacket aiming from behind a barrel, coins on his belt, battlefield at sunset.",
'К2-02': "A stout mercenary shield-bearer with a round golden shield bearing a coin emblem, standing firm at a city gate.",
'К2-03': "A charming recruiter in a busy tavern slapping a bag of gold on the table in front of a burly enemy soldier, warm firelight.",
'К2-04': "A mercenary warlord with a golden pauldron raising a purse of coins high, a band of mixed warriors cheering behind him.",
'К2-05': "A sly dealer in a hooded cloak whispering to an enemy giant warrior and slipping him a golden coin, night camp fires.",
'К2-06': "A bold mercenary captain charging forward on foot with a sword, gold-trimmed red cape flowing, soldiers behind him.",
'К2-07': "A commander of the Golden Company in ornate gold armor on horseback before rows of mercenaries with golden banners.",
'К2-08': "A large crimson wax seal with a golden scales emblem being pressed onto a glowing contract, sparks of gold light.",
'К2-09': "A paymaster closing a ledger with a heavy thump, golden coins pouring out of it onto the table, candlelight, satisfied smile.",
'К2-10': "Two heavy bags of gold coins on a war table between a smiling paymaster and an enemy soldier reaching for them.",
'К2-11': "A column of mercenaries with gold coin emblems marching out of a fortress gate, golden banners, dawn light.",
'К3-01': "A spy in a black venetian mask hiding in shadows of a palace corridor, holding a small glowing golden note.",
'К3-02': "A poisoner court advisor in dark green and gold robes pouring a glowing green drop into a golden goblet.",
'К3-03': "A double agent wearing a cloak half crimson and half black, holding two different masks, standing between two banners.",
'К3-04': "A beautiful court intriguer with a golden fan whispering to a guard who falls asleep, glowing golden runes in the air, palace ballroom.",
'К3-05': "A shadowy treasurer in a dark hooded robe slipping golden coins into the pockets of passing soldiers, moonlit alley.",
'К3-06': "A puppeteer in a gold mask controlling a huge enemy warrior with glowing golden threads from his fingers, dark theater stage.",
'К3-07': "A masked noble lady giving a gentle kiss on the cheek of a small goblin warrior who drops his weapon, golden sparkles, palace garden at night.",
'К3-08': "A broken golden oath medallion cracking apart, two warriors of the same army turning their swords against each other, dramatic light.",
'К3-09': "A golden goblet with dark glowing liquid on a banquet table, a hand in a black glove sliding it towards a guest, candlelight.",
'К3-10': "Two groups of soldiers exchanging prisoners on a stone bridge at dusk, golden lanterns, a masked mediator in the middle.",
'К3-11': "A false contract scroll glowing as a charging beast stops in front of it, golden letters of light forming a barrier, crimson seal.",
'К3-12': "An ornate golden villain's mask with crimson jewels lying on velvet, glowing faintly, a dagger beside it.",
'КЛ-01': "The god of deals in black and crimson robes and a golden mask, raising golden scales as many enemy warriors kneel and turn to his side, coins raining, epic scale.",
'КЛ-02': "A mysterious ambassador in a white and gold mask presenting a glowing treaty to an enemy king, two armies watching, grand throne hall.",
}

if __name__ == '__main__':
    import json
    q = {k: L + v + ' ' + S for k, v in P.items()}
    json.dump(q, open('art_bing/queue_kal.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(len(q), max(len(v) for v in q.values()))
