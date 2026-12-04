from cards import CARDS, PACKS, TOKENS
TYPE={'creature':'Істота','spell':'Закляття','trap':'Пастка','relic':'Реліквія'}
def stats(c):
    if c['type']=='creature': return f"{c['atk']}/{c['hp']}"
    if c['type']=='relic': return ('—' if c.get('no_attack') else str(c['atk']))+f" / М{c['hp']}"
    return '—'
def typ(c):
    t=TYPE[c['type']]
    return f"{t} — {c['sub']}" if c['type']=='creature' and c['sub'] else t
out=[]
for k,(god,name,desc) in PACKS.items():
    out.append(f"### {k} · {name} ({god}) — {desc}\n")
    out.append("| Назва | Фракція | Тип | Мана | А/З | Текст ефекту | Копій |\n|---|---|---|---|---|---|---|")
    for c in CARDS:
        if c['pack']==k:
            out.append(f"| {c['name']} | {god} | {typ(c)} | {c['cost']} | {stats(c)} | {c['text'] or '—'} | {c['n']} |")
    out.append("")
open('cards_tables.md','w').write('\n'.join(out))
import csv
with open('viyna_bohiv_karty.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['ID','Знамено','Назва','Фракція','Тип','Мана','Атака','Здоров\'я/Міцність','Текст','Копій'])
    for c in CARDS:
        w.writerow([c['id'],PACKS[c['pack']][1],c['name'],c['god'],typ(c),c['cost'],c['atk'] if c['type'] in('creature','relic') else '',c['hp'] if c['type'] in('creature','relic') else '',c['text'],c['n']])
print(len(out))
