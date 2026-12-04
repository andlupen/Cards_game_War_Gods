"""Зразки карт доповнення «Пробудження Знамен» (без артів) → deliver/probudzhennia_znamen_zrazky.pdf."""
import render, design2
from reportlab.pdfgen import canvas
from design import CW, CH
from reportlab.lib.units import mm
NEU = 'Нейтральні'
B = lambda i, g, r, n, cost, hp, txt: dict(id=f'ПЗ-{i:02d}', god=g, rarity=r, name=n, type='banner', cost=cost, hp=hp, atk=0, text=txt, set='ПЗ')
CARDS = [
    B(1, 'Аурелія', 'Р', 'Знамено Світанку', 3, 4, 'На початку вашого ходу: дайте Щит випадковій дружній істоті без Щита.'),
    B(2, 'Мортесса', 'Р', 'Знамено Безмовних', 3, 3, 'Коли гине ваша істота: покличте Кістяка (раз за хід).'),
    B(3, 'Ферон', 'Р', 'Знамено Зграї', 2, 3, 'Ваші Звірі мають +1 до Атаки.'),
    B(4, 'Селестор', 'Р', 'Знамено Зоряної вежі', 4, 4, 'Ваші закляття коштують на 1 менше (не менше 1).'),
    B(5, NEU, 'З', 'Пошарпане знамено найманців', 2, 2, 'Ваші істоти з Наскоком мають +1 до Атаки.'),
    B(6, NEU, 'Л', 'Велике знамено Перемоги', 7, 5, 'На початку вашого ходу: якщо у вас 3 або більше істот, ворожий бог отримує 3 пошкодження.'),
    dict(id='ПЗ-07', god='Мортесса', rarity='З', name='Плакальниця склепу', type='creature', sub='Нежить', cost=2, atk=2, hp=2,
         text='Поминання: +1/+1 за кожні 3 ваші загиблі істоти (найбільше +3/+3).', set='ПЗ'),
    dict(id='ПЗ-08', god='Ферон', rarity='Л', name='Пан Сірих Пагорбів', type='creature', sub='Звір', cost=8, atk=7, hp=7,
         text='Клич: позначте всі ворожі істоти. Цього ходу ваші Звірі мають Наскок.', set='ПЗ'),
]
if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else 'deliver/probudzhennia_znamen_zrazky.pdf'
    g = 4 * mm; cols = 4
    cv = canvas.Canvas(out, pagesize=(cols * CW + (cols + 1) * g, 2 * CH + 3 * g)); cv.setTitle('Пробудження Знамен — зразки')
    for i, c in enumerate(CARDS):
        render.draw_card(cv, g + (i % cols) * (CW + g), g + (1 - i // cols) * (CH + g), c)
    cv.save(); print(out)
