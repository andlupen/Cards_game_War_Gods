# -*- coding: utf-8 -*-
"""Дизайн на основі рамки, згенерованої в Gemini (frames/frame.png)."""
import os
import math
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
import design as D
from design import H, THEME, rich, fit, outlined_text, emblem, text_box, scene, silhouette, CW, CH, TYPE_UA, FLAVOR
from cards import PACKS, GODS

import json
import i18n
FDIR = os.path.join(os.path.dirname(__file__), 'frames')
GOD_FRAME = {'Аурелія': 'yasna', 'Мортесса': 'morana', 'Ферон': 'vovkun', 'Селестор': 'zoryan', 'Каліксар': 'kaliksar'}
CFG = {}
for _n in set(GOD_FRAME.values()) | {'bronze'}:
    CFG[_n] = json.load(open(os.path.join(FDIR, _n + '.json')))
SW, SH = 1728.0, 2420.0
Z = CFG['bronze']
FRAME = os.path.join(FDIR, 'bronze.png')


def use(god, rarity=None, kind=None):
    global Z, FRAME, ART, GEM, BANNER, TYPEBAR, TEXT, ATK, SHIELD
    global CUR
    n = GOD_FRAME.get(god, 'bronze'); CUR = n
    if os.path.exists(os.path.join(FDIR, n + '.png')):
        Z = CFG[n]; FRAME = os.path.join(FDIR, n + '.png')
    v = '_zn' if kind == 'banner' else {'Л': '_l'}.get(rarity)   # Знамено — тканинна рамка
    if kind and kind != 'banner':   # рамки рідкостей із генерацій (13.12): frames/{бог}_r{c,u,r,l}.png; без рідкості — звичайна
        rv = '_r' + {'З': 'c', 'Н': 'u', 'Р': 'r', 'Л': 'l'}.get(rarity, 'c')
        if os.path.exists(os.path.join(FDIR, n + rv + '.png')):
            v = rv
    if v and os.path.exists(os.path.join(FDIR, n + v + '.png')):
        FRAME = os.path.join(FDIR, n + v + '.png')
        jf = os.path.join(FDIR, n + v + '.json')
        if os.path.exists(jf):
            Z = json.load(open(jf))
    ART, GEM, BANNER, TYPEBAR = Z['art'], Z['gem'], Z['banner'], Z['typebar']
    TEXT, ATK, SHIELD = Z['text'], Z['atk'], Z['shield']
INK = HexColor('#2a1d0e')
LIGHT = HexColor('#f3e6c4')


def P(x, y, px, py):
    return x + px / SW * CW, y + (SH - py) / SH * CH


def L(px):
    return px / SW * CW


use('bronze')



def _cached(path):
    from PIL import Image
    cdir = os.path.join(os.path.dirname(__file__), 'art_cache'); os.makedirs(cdir, exist_ok=True)
    out = os.path.join(cdir, os.path.splitext(os.path.basename(path))[0] + '.jpg')
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(path):
        im = Image.open(path).convert('RGB')
        if im.width > 1000:
            im = im.resize((1000, round(1000 * im.height / im.width)), Image.LANCZOS)
        im.save(out, 'JPEG', quality=90, optimize=True)
    return out


def put_art(c, x, y, god, cid, seed, kind, sub=None, name=''):
    x0, y0 = P(x, y, ART[0], ART[3])
    x1, y1 = P(x, y, ART[2], ART[1])
    w, h = x1 - x0, y1 - y0
    c.saveState()
    p = c.beginPath(); p.rect(x0, y0, w, h); c.clipPath(p, stroke=0, fill=0)
    img = None
    if cid:
        for ext in ('png', 'jpg', 'jpeg', 'webp'):
            f = os.path.join(D.ART_DIR, f'{cid}.{ext}')
            if os.path.exists(f):
                img = f; break
    if img:
        from reportlab.lib.utils import ImageReader
        img = _cached(img)
        ir = ImageReader(img); iw, ih = ir.getSize(); sc = max(w / iw, h / ih)
        c.drawImage(ir, x0 + (w - iw * sc) / 2, y0 + (h - ih * sc) / 2, iw * sc, ih * sc)
    else:
        import placeholder_art as PA
        bd = PA.backdrop(god, seed) if god in PA.PFX else None
        if bd:
            from reportlab.lib.utils import ImageReader
            ir = ImageReader(bd); iw, ih = ir.getSize(); sc = max(w / iw, h / ih)
            c.drawImage(ir, x0 + (w - iw * sc) / 2, y0 + (h - ih * sc) / 2, iw * sc, ih * sc)
            if god in THEME:
                T = THEME[god]
                from reportlab.lib.colors import Color
                a = H(T['acc']); cx, cy, r = x0 + w / 2, y0 + h * .52, h * .2
                for i in range(16, 0, -1):
                    c.setFillColor(Color(a.red, a.green, a.blue, alpha=.03))
                    c.circle(cx, cy, r * (1 + i * .12), stroke=0, fill=1)
                rim = H(T['rim'])
                c.setFillColor(Color(rim.red, rim.green, rim.blue, alpha=.55)); c.circle(cx, cy, r * 1.05, stroke=0, fill=1)
                c.setStrokeColor(a); c.setLineWidth(.8); c.circle(cx, cy, r * 1.05, stroke=1, fill=0)
                c.setLineWidth(.35); c.circle(cx, cy, r * 1.18, stroke=1, fill=0)
                emblem(c, god, cx, cy, r * .62, a)
        else:
            scene(c, god, x0, y0, w, h, seed, kind)
        if sub and god in THEME and not bd:
            T = THEME[god]
            silhouette(c, sub, name, x0 + w * .5, y0 + h * .07, h * .74,
                       H(T['near']) if god != 'Аурелія' else H('#3d230b'), H(T['acc']))
    c.restoreState()


def base(c, x, y):
    c.drawImage(FRAME, x, y, CW, CH, mask='auto')


def name_on_banner(c, x, y, s, font='Phil-B', size=10.5, color=None):
    x0, cy = P(x, y, BANNER[0], BANNER[2])
    x1, _ = P(x, y, BANNER[1], BANNER[2])
    fs = fit(c, s, font, size, x1 - x0 - 2 * mm)
    c.setFillColor(H(color) if color else INK); c.setFont(font, fs)
    c.drawCentredString((x0 + x1) / 2, cy - fs * .34, s)


def cost_on_gem(c, x, y, val):
    gx, gy = P(x, y, *GEM)
    s = str(val); fs = 17 if len(s) == 1 else 14
    outlined_text(c, gx, gy - fs * .35, s, 'Yeseva', fs, white, H('#06142e'), 2.2)


def type_line(c, x, y, left, right, god):
    x0, cy = P(x, y, TYPEBAR[0], TYPEBAR[2])
    x1, _ = P(x, y, TYPEBAR[1], TYPEBAR[2])
    T = THEME.get(god, THEME['Нейтр'])
    emblem(c, god if god in GODS else None, x0 + 1.4 * mm, cy, 1.5 * mm, H(T['acc']))
    c.setFillColor(LIGHT); c.setFont('Phil-B', 6.8)
    c.drawString(x0 + 3.6 * mm, cy - 2.3, left)
    if right:
        room = x1 - (x0 + 3.6 * mm + c.stringWidth(left, 'Phil-B', 6.8) + 2 * mm)
        fs = fit(c, right, 'Phil-I', 5.6, room, 4.4)
        if c.stringWidth(right, 'Phil-I', fs) > room and ' · ' in right:
            right = right.split(' · ')[-1]
            fs = fit(c, right, 'Phil-I', 5.6, room, 4.4)
        c.setFont('Phil-I', fs); c.setFillColor(H(T['acc']))
        c.drawRightString(x1, cy - 2.0, right)


# монета атаки й камінь здоров'я лежать на нижніх кутах пергаменту: радіус із запасом, у пікселях рамки
COIN_R, STONE_R = 196, 190
ARMOR = False                       # у карти є щит броні над монетою атаки (ставить draw_card)
MOVED = []                          # карти, де текст довелося посунути чи зменшити (для вибіркового перерендеру)


def text_clear(c, html, x0, y0, w, h, size, italic, x, y):
    """Як text_box, але рядки не заходять на монету й камінь: спершу піднімаємо текст, потім зменшуємо."""
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle
    k = CW / SW
    circles = [(*P(x, y, *ATK), COIN_R * k), (*P(x, y, *SHIELD), STONE_R * k)]
    if ARMOR:
        ax, ay = P(x, y, *ATK); circles.append((ax, ay + 11.6 * mm, 4.8 * mm))

    # вирізані верхні кути рамок Селестора й нейтральних: (ліва межа, права межа, низ вирізу) у пікселях рамки
    cut = None
    if CUR in ('zoryan', 'bronze'):
        (lx0, cy0), (rx0, _) = P(x, y, 330, 1722), P(x, y, 1398, 1722); cut = (lx0, rx0, cy0)

    def hits(p, top, lead, sz, x0, w):
        for i, ln in enumerate(p.blPara.lines):
            extra = ln[0] if isinstance(ln, tuple) else ln.extraSpace
            lw = w - extra; lx = x0 + extra / 2; base = top - i * lead - sz
            if cut and base + sz * .62 > cut[2] and (lx < cut[0] or lx + lw > cut[1]):
                return True
            for cx, cy, r in circles:
                qx = min(max(cx, lx), lx + lw); qy = min(max(cy, base - sz * .18), base + sz * .62)
                if (qx - cx) ** 2 + (qy - cy) ** 2 < r * r:
                    return True
        return False
    sz, first = size, True
    while sz >= 5.4:
        p = Paragraph(html(sz) if callable(html) else html, ParagraphStyle('t', fontName='Phil-I' if italic else 'Phil', fontSize=sz, leading=sz * 1.16, alignment=TA_CENTER, textColor=D.INK))
        for ins in ((0, 1.5 * mm, 2.6 * mm, 3.8 * mm, 5 * mm) if ARMOR else (0,)):      # біля щита броні звужуємо текст з обох боків
            _, ph = p.wrap(w - 2 * ins, h)
            if ph > h:
                continue
            for up in (0, .2, .4, .6):
                yy = y0 + (h - ph) / 2 * (1 + up)
                if not hits(p, yy + ph, sz * 1.16, sz, x0 + ins, w - 2 * ins):
                    if not first or up or ins:
                        MOVED.append(1)
                    p.drawOn(c, x0 + ins, yy); return
            first = False
        sz -= .25
    MOVED.append(2)                 # не вдалося: малюємо по-старому
    text_box(c, html, x0, y0, w, h, size, italic=italic)


def body_text(c, x, y, html, italic=False, top_pad=0, bottom_pad=0, size=9.2):
    x0, y0 = P(x, y, TEXT[0], TEXT[3])
    x1, y1 = P(x, y, TEXT[2], TEXT[1])
    text_clear(c, html, x0, y0 + bottom_pad, x1 - x0, y1 - y0 - top_pad - bottom_pad, size, italic, x, y)


def atk_num(c, x, y, val):
    ax, ay = P(x, y, *ATK)
    s = str(val); fs = 17 if len(s) == 1 else 14
    outlined_text(c, ax, ay - fs * .35, s, 'Yeseva', fs, INK, None)


def atk_emblem(c, x, y, god):
    ax, ay = P(x, y, *ATK)
    emblem(c, god if god in GODS else None, ax, ay, 2.2 * mm, H('#6b4a1c'))


def shield_num(c, x, y, val):
    sx, sy = P(x, y, *SHIELD)
    s = str(val); fs = 17 if len(s) == 1 else 14
    outlined_text(c, sx, sy - fs * .35, s, 'Yeseva', fs, white, H('#3b0805'), 2.2)


def shield_icon(c, x, y, kind):
    sx, sy = P(x, y, *SHIELD)
    col = H('#fbe3c8')
    c.saveState(); c.setFillColor(col); c.setStrokeColor(col)
    if kind == 'spell':
        emblem(c, 'Селестор', sx, sy, 2.4 * mm, col)
    else:   # пастка — око
        c.setLineWidth(1.1)
        p = c.beginPath(); p.moveTo(sx - 2.6 * mm, sy)
        p.curveTo(sx - 1.2 * mm, sy + 1.8 * mm, sx + 1.2 * mm, sy + 1.8 * mm, sx + 2.6 * mm, sy)
        p.curveTo(sx + 1.2 * mm, sy - 1.8 * mm, sx - 1.2 * mm, sy - 1.8 * mm, sx - 2.6 * mm, sy)
        c.drawPath(p, stroke=1, fill=0); c.circle(sx, sy, .8 * mm, stroke=0, fill=1)
    c.restoreState()


def type_gem(c, x, y, kind):
    """Рамки рідкостей (13.12): замість смарагду — кристал типу карти (аметист / бурштин / рубін)."""
    f = os.path.join(FDIR, 'stat_' + kind + '.png')
    if not (Z.get('gen') and Z.get('shield_d') and os.path.exists(f)):
        return
    sx, sy = P(x, y, *SHIELD)
    d = Z['shield_d'] / SW * CW * 1.02
    c.drawImage(f, sx - d / 2, sy - d / 2, d, d, mask='auto')


def foot(c, x, y, s):
    pass


# ---------------- карти ----------------
def draw_card(c, x, y, card, token=False):
    god = card['god']; t = card['type']
    lang = i18n.cur()
    ukc = card                      # український оригінал: арт, підказки-нагадування і «флейвор» шукаємо за ним
    LU = i18n.data(lang)
    if LU:
        card = i18n.localize_card(card, lang)
    use(god, card.get('rarity'), t)
    global ARMOR
    ARMOR = t == 'creature' and bool(card.get('armor'))
    c.setFillColor(H('#14110d')); c.rect(x, y, CW, CH, stroke=0, fill=1)
    put_art(c, x, y, god, ukc['id'], (ukc.get('id') or ukc['name']) + 'x',
            'creature' if token else t, ukc.get('sub') if t == 'creature' else None, ukc['name'])
    base(c, x, y)
    if token:
        gx, gy = P(x, y, *GEM)
        emblem(c, god, gx, gy, 3 * mm, white)
        tl, right = (f"{LU['ui']['token']} — {card['sub']}", LU['ui']['game']) if LU else (f"Жетон — {card['sub']}", 'Знамена Богів')
    else:
        cost_on_gem(c, x, y, card['cost'])
        tl = (LU['type'][t] if LU else TYPE_UA[t]) + (f" — {card['sub']}" if t == 'creature' and card.get('sub') else '')
        right = card['id']
    name_on_banner(c, x, y, f"{tl} · {right}", 'Phil-I', 6.0, '#7a5a2a')
    name_mid(c, x, y, card['name'], god)
    txt = card.get('text') or ''
    trap_pre = LU['ui']['trap_prefix'] if LU else 'Пастка. '
    if t == 'trap' and txt.startswith(trap_pre):
        txt = txt[len(trap_pre):]
    pad = 0
    if t == 'trap':
        owner = card.get('rarity') and not ONLINE     # під підказкою ще рядок «Власник»
        pad = 6.0 * mm if owner else 5.0 * mm
        x0, y0 = P(x, y, TEXT[0], TEXT[3]); x1, _ = P(x, y, TEXT[2], TEXT[3])
        c.setFillColor(H('#6b4a1c')); c.setFont('Phil-I', 5.4)
        note = LU['ui']['trap_note'] if LU else 'Сорочкою догори · спрацьовує в хід суперника'
        if owner:
            c.drawCentredString((x0 + x1) / 2, y0 + 3.8 * mm, note)
        else:                       # в один рядок підпис ховався під монетою й каменем
            MOVED.append(3)
            for i, ln in enumerate(note.split(' · ')):
                c.drawCentredString((x0 + x1) / 2, y0 + (2.9 - i * 2.0) * mm, ln)
    if card.get('rarity') and not ONLINE:
        pad = max(pad, 3.4 * mm)
    if t == 'creature':
        pad = max(pad, 2.4 * mm)
    if txt:
        rem = [] if card.get('rarity') and not ONLINE else (i18n.remind_long(lang, ukc.get('text') or '', txt) if LU else reminders_long(txt))
        if rem:
            main = rich(txt)
            html = lambda sz, m=main, r=rem: (m + f'<br/><font name="Phil-I" size="{sz * .74:.2f}" color="#6b4a1c">'
                                              + '<br/>'.join(r) + '</font>')
            body_text(c, x, y, html, bottom_pad=pad)
        else:
            body_text(c, x, y, rich(txt), bottom_pad=pad)
    elif ukc['name'] in FLAVOR:
        body_text(c, x, y, (LU['flavor'].get(ukc['name']) or FLAVOR[ukc['name']]) if LU else FLAVOR[ukc['name']], italic=True, size=8.4)
    if card.get('rarity'):
        rarity_mark(c, x, y, card['rarity'], god)
    if t == 'creature':
        atk_num(c, x, y, card['atk']); heart_num(c, x, y, card['hp'])
        if card.get('armor'):
            armor_badge(c, x, y, card['armor'])
    elif t == 'relic':
        type_gem(c, x, y, 'relic')
        if card.get('no_attack'):
            atk_emblem(c, x, y, god)
        else:
            atk_num(c, x, y, card['atk'])
        shield_num(c, x, y, card['hp'])
        sx, sy = P(x, y, *SHIELD)
        lbl = i18n.ui(i18n.cur(), 'durability') or 'міцність'
        if Z.get('gen'):   # на бурштині — світлий підпис з темним обводом
            outlined_text(c, sx, sy - 4.4 * mm, lbl, 'Phil-B', 4.6, white, H('#3b1d05'), .9)
        else:
            c.setFillColor(LIGHT); c.setFont('Phil-B', 4.4); c.drawCentredString(sx, sy - 4.4 * mm, lbl)
    elif t == 'banner':     # Знамено: міцність у щиті, древко з навершями вгорі
        atk_emblem(c, x, y, god)
        shield_num(c, x, y, card['hp'])
        sx, sy = P(x, y, *SHIELD)
        c.setFillColor(LIGHT); c.setFont('Phil-B', 4.4); c.drawCentredString(sx, sy - 4.4 * mm, (i18n.ui(i18n.cur(), 'durability') or 'міцність'))
        banner_pole(c, x, y)
    else:
        type_gem(c, x, y, t); atk_emblem(c, x, y, god); shield_icon(c, x, y, t)
    if card.get('set') == 'ПЗ' or t == 'banner':
        set_mark(c, x, y, god)
    foot(c, x, y, 'Знамена Богів · жетон' if token else f"{card['id']} · {god}")


def banner_pole(c, x, y):
    """Древко стяга по верхньому краю: золотий стрижень, вістря-навершя і кільця, на яких висить тканина."""
    from design import lin_grad, rrect, path_poly
    yc = y + CH - 1.35 * mm; th = 1.3 * mm; x0, x1 = x + 2.6 * mm, x + CW - 2.6 * mm
    c.saveState()
    c.setFillColor(H('#2a1a06')); c.roundRect(x0 - .25 * mm, yc - th / 2 - .25 * mm, x1 - x0 + .5 * mm, th + .5 * mm, th / 2, stroke=0, fill=1)
    lin_grad(c, rrect(c, x0, yc - th / 2, x1 - x0, th, th / 2), x0, yc + th / 2, x0, yc - th / 2, ['#fff4c0', '#e0ad3c', '#7a4c0c'])
    for sx, d in ((x0, -1), (x1, 1)):       # вістря на кінцях
        tip = [(sx + d * 2.4 * mm, yc), (sx + d * .2 * mm, yc + 1.05 * mm), (sx - d * .3 * mm, yc), (sx + d * .2 * mm, yc - 1.05 * mm)]
        c.setFillColor(H('#2a1a06')); c.drawPath(path_poly(c, [(px + d * .2 * mm, py) for px, py in tip]), stroke=0, fill=1)
        lin_grad(c, path_poly(c, tip), sx, yc + mm, sx, yc - mm, ['#fff4c0', '#d9a233', '#6b3d00'])
    for i in range(5):                      # кільця
        rx = x0 + (x1 - x0) * (i + .5) / 5
        c.setStrokeColor(H('#3a2408')); c.setLineWidth(.9); c.circle(rx, yc - .9 * mm, .75 * mm, stroke=1, fill=0)
        c.setStrokeColor(H('#f0c860')); c.setLineWidth(.45); c.circle(rx, yc - .9 * mm, .75 * mm, stroke=1, fill=0)
    c.restoreState()


def set_mark(c, x, y, god):
    """Знак доповнення «Пробудження Знамен»: золотий прапорець із роздвоєним краєм на древку (на сувої праворуч)."""
    from design import path_poly, lin_grad
    bx, by = P(x, y, BANNER[1] + 95, BANNER[2] + 8)
    s = 1.2 * mm; acc = THEME.get(god, {}).get('acc', '#f0c860')
    c.saveState()
    c.setStrokeColor(H('#3a2408')); c.setLineWidth(.9); c.line(bx - 1.6 * s, by - 2.2 * s, bx - 1.6 * s, by + 2.4 * s)
    c.setStrokeColor(H('#e8b84a')); c.setLineWidth(.45); c.line(bx - 1.6 * s, by - 2.2 * s, bx - 1.6 * s, by + 2.4 * s)
    flag = [(bx - 1.5 * s, by + 2.2 * s), (bx + 2.0 * s, by + 2.2 * s), (bx + 1.1 * s, by + 1.1 * s),
            (bx + 2.0 * s, by), (bx - 1.5 * s, by)]
    c.setFillColor(H('#3a2408')); c.drawPath(path_poly(c, [(px + .18 * s, py - .18 * s) for px, py in flag]), stroke=0, fill=1)
    lin_grad(c, path_poly(c, flag), bx, by + 2.2 * s, bx, by, ['#fff1b0', acc, '#a8701a'])
    c.setFillColor(H('#fff6c8')); c.circle(bx - 1.6 * s, by + 2.6 * s, .38 * s, stroke=0, fill=1)
    c.restoreState()


def draw_god(c, x, y, god):
    G = GODS[god]; T = THEME[god]
    use(god)
    c.setFillColor(H('#14110d')); c.rect(x, y, CW, CH, stroke=0, fill=1)
    put_art(c, x, y, god, f'БОГ-{god}', god + 'god', 'god')
    x0, y0 = P(x, y, ART[0], ART[3]); x1, y1 = P(x, y, ART[2], ART[1])
    if not any(os.path.exists(os.path.join(D.ART_DIR, f'БОГ-{god}.{e}')) for e in ('png', 'jpg', 'jpeg', 'webp')):
        emblem(c, god, (x0 + x1) / 2, (y0 + y1) / 2 + 2 * mm, 8 * mm, H(T['acc']))
    base(c, x, y)
    name_on_banner(c, x, y, f"{G['title']} · {G['domain']}", 'Phil-I', 6.4, '#7a5a2a')
    cost_on_gem(c, x, y, G['power_cost'])
    name_mid(c, x, y, god.upper(), god, 'Ruslan', 11)
    html = (f'<font name="Phil-B" size="10">{G["power"]}</font><br/>' + rich(G['power_text']) +
            '<br/><font name="Phil-I" size="6.4" color="#6b4a1c">Божественна сила (вартість — у кристалі) · 1 раз за хід</font>')
    body_text(c, x, y, html, size=9.2)
    atk_emblem(c, x, y, god)
    heart_num(c, x, y, GOD_HP)
    foot(c, x, y, f"Карта бога · здоров'я бога {GOD_HP}")


def draw_util(c, x, y, kind):
    if kind != 'iskra':
        return D.draw_util(c, x, y, kind)
    use('bronze')
    c.setFillColor(H('#14110d')); c.rect(x, y, CW, CH, stroke=0, fill=1)
    put_art(c, x, y, 'Іскра', None, 'iskra', 'spell')
    x0, y0 = P(x, y, ART[0], ART[3]); x1, y1 = P(x, y, ART[2], ART[1])
    emblem(c, 'Селестор', (x0 + x1) / 2, (y0 + y1) / 2, 9 * mm, H('#fff1b8'))
    base(c, x, y)
    name_on_banner(c, x, y, 'Іскра')
    gx, gy = P(x, y, *GEM); outlined_text(c, gx, gy - 17 * .35, '+1', 'Yeseva', 15, white, H('#06142e'), 2.2)
    type_line(c, x, y, 'Службова карта', 'Знамена Богів', None)
    body_text(c, x, y, '<b>Бере гравець, що ходить другим.</b><br/><br/>Один раз за гру, у свій хід: скиньте цю карту — '
                       'отримайте <b>+1 ману</b> цього ходу.')
    atk_emblem(c, x, y, None); shield_icon(c, x, y, 'spell')
    foot(c, x, y, 'Знамена Богів')


# Рідкість (13.12, за зразками з генерацій): рамка бога лишається; кристали в кутах вікна, ромби на боках, іскри, зірки.
RARITY = {   # колір, світлий, темний край, зірок, підпис
    'З': ('#bdbdbd', '#f2f2f2', '#3a3a3a', 1, 'Скарбниця'),
    'Н': ('#3d9bff', '#d6ecff', '#0f2f5c', 1, 'Незвичайна'),
    'Р': ('#b56cff', '#f1e2ff', '#3a1670', 2, 'Рідкісна'),
    'Л': ('#ffc93c', '#fff4c2', '#6b3d00', 3, 'Легендарна'),
}


def _shard(c, cx, cy, ang, ln, wd, col, light, edge):
    """Кристал-скалка: витягнутий ромб під кутом ang (радіани) від точки (cx, cy)."""
    from design import path_poly
    ux, uy = math.cos(ang), math.sin(ang); vx, vy = -uy, ux
    tip = (cx + ux * ln, cy + uy * ln); mid = (cx + ux * ln * .38, cy + uy * ln * .38)
    pts = [(cx, cy), (mid[0] + vx * wd, mid[1] + vy * wd), tip, (mid[0] - vx * wd, mid[1] - vy * wd)]
    c.setFillColor(H(edge)); c.drawPath(path_poly(c, [(px + ux * -.25 * mm, py + uy * -.25 * mm) for px, py in pts]), stroke=0, fill=1)
    c.setFillColor(H(col)); c.drawPath(path_poly(c, pts), stroke=0, fill=1)
    c.setFillColor(H(light)); c.setFillAlpha(.9)
    c.drawPath(path_poly(c, [(cx, cy), (mid[0] + vx * wd * .7, mid[1] + vy * wd * .7), tip]), stroke=0, fill=1)
    c.setFillAlpha(1)


def _halo(c, cx, cy, r, col, a=.12, n=5):
    for i in range(n, 0, -1):
        c.setFillColor(H(col)); c.setFillAlpha(a); c.circle(cx, cy, r * (.5 + i * .3), stroke=0, fill=1)
    c.setFillAlpha(1)


def _spark(c, px, py, r, col, light):
    from design import path_poly
    c.setFillColor(H(col)); c.setFillAlpha(.35); c.circle(px, py, r * 1.8, stroke=0, fill=1)
    c.setFillColor(H(light)); c.setFillAlpha(.95)
    c.drawPath(path_poly(c, [(px, py + r * 2), (px + r * .4, py + r * .4), (px + r * 2, py), (px + r * .4, py - r * .4),
                             (px, py - r * 2), (px - r * .4, py - r * .4), (px - r * 2, py), (px - r * .4, py + r * .4)]), stroke=0, fill=1)
    c.setFillAlpha(1)


def rarity_mark(c, x, y, rarity, god):
    """Знак рідкості поверх рамки бога + медальйон із зірками над вікном ілюстрації."""
    from design import path_poly, lin_grad, rrect
    import random
    col, light, edge, n, label = RARITY.get(rarity, RARITY['З'])
    if Z.get('gen'):            # рамка рідкості з генерації — зірки й прикраси вже намальовані
        return owner_line(c, x, y, label)
    x0, y0 = P(x, y, ART[0], ART[3]); x1, y1 = P(x, y, ART[2], ART[1])
    tx0, ty0 = P(x, y, TEXT[0], TEXT[3]); tx1, ty1 = P(x, y, TEXT[2], TEXT[1])
    c.saveState()
    if rarity in ('Н', 'Р'):
        # кристалеві грона в кутах вікна ілюстрації (три скалки назовні від кута)
        for (ax, ay, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
            ax += sx * 1.2 * mm; ay += sy * 1.2 * mm
            _halo(c, ax, ay, 2.6 * mm, col, .10)
            base_a = math.atan2(sy, sx)
            for da, ln, wd in [(0, 4.2, .9), (.55, 3.0, .7), (-.55, 3.0, .7)]:
                _shard(c, ax - math.cos(base_a + da) * .6 * mm, ay - math.sin(base_a + da) * .6 * mm,
                       base_a + da + math.pi, ln * mm, wd * mm, col, light, edge)
        # ромби-самоцвіти на боках рамки: на висоті вікна й на висоті тексту
        for yy in ((y0 + y1) / 2, (ty0 + ty1) / 2):
            for xx in (x + (x0 - x) / 2, x + CW - (x + CW - x1) / 2):
                _halo(c, xx, yy, 2.0 * mm, col, .12)
                r_ = 1.5 * mm
                c.setFillColor(H(edge)); c.drawPath(path_poly(c, [(xx, yy + r_ * 1.5), (xx + r_ * .95, yy), (xx, yy - r_ * 1.5), (xx - r_ * .95, yy)]), stroke=0, fill=1)
                c.setFillColor(H(col)); c.drawPath(path_poly(c, [(xx, yy + r_ * 1.25), (xx + r_ * .75, yy), (xx, yy - r_ * 1.25), (xx - r_ * .75, yy)]), stroke=0, fill=1)
                c.setFillColor(H(light)); c.drawPath(path_poly(c, [(xx, yy + r_ * 1.0), (xx + r_ * .35, yy + r_ * .1), (xx - r_ * .3, yy)]), stroke=0, fill=1)
    if rarity in ('Р', 'Л'):
        # іскри по краю вікна (рідкісна — фіолетові, легендарна — золотий пил)
        rnd = random.Random(7)
        for _ in range(9 if rarity == 'Р' else 16):
            if rnd.random() < .5:
                px_ = x0 + rnd.random() * (x1 - x0); py_ = rnd.choice([y0 + (.8 + rnd.random() * 2) * mm, y1 - (.8 + rnd.random() * 2) * mm])
            else:
                py_ = y0 + rnd.random() * (y1 - y0); px_ = rnd.choice([x0 + (.8 + rnd.random() * 2) * mm, x1 - (.8 + rnd.random() * 2) * mm])
            _spark(c, px_, py_, (.22 + rnd.random() * .4) * mm, col, light)
    c.restoreState()
    if rarity == 'З':          # звичайна нагорода — без зірок і медальйона, як карти знамен
        return owner_line(c, x, y, label)
    # медальйон із зірками вгорі вікна
    cx, cy = (x0 + x1) / 2, y1 - 2.6 * mm
    w = (6.2 + 3.4 * n) * mm
    c.setFillColor(H(edge)); c.roundRect(cx - w / 2 - .4 * mm, cy - 2.4 * mm, w + .8 * mm, 4.8 * mm, 2.4 * mm, stroke=0, fill=1)
    lin_grad(c, rrect(c, cx - w / 2, cy - 2.0 * mm, w, 4.0 * mm, 2.0 * mm), cx, cy + 2 * mm, cx, cy - 2 * mm, [light, col])
    for i in range(n):
        sx = cx + (i - (n - 1) / 2) * 3.4 * mm
        pts = []
        for k in range(10):
            a = k * math.pi / 5 + math.pi / 2
            r = 1.5 * mm if k % 2 == 0 else .62 * mm
            pts.append((sx + math.cos(a) * r, cy + math.sin(a) * r))
        c.setFillColor(H(edge)); c.drawPath(path_poly(c, pts), stroke=0, fill=1)
    owner_line(c, x, y, label)


def owner_line(c, x, y, label):
    if ONLINE:      # онлайн: без рядка «Власник» (він лише для друку)
        return
    tx0, ty0 = P(x, y, TEXT[0], TEXT[3]); tx1, _ = P(x, y, TEXT[2], TEXT[3])
    lab = f'{label} · Власник:'
    c.setFillColor(H('#6b4a1c')); c.setFont('Phil-I', 5.6)
    c.drawString(tx0 + 2 * mm, ty0 + 1.4 * mm, lab)
    c.setStrokeColor(H('#6b4a1c')); c.setLineWidth(.4)
    lx = tx0 + 2 * mm + c.stringWidth(lab, 'Phil-I', 5.6) + 1 * mm
    c.line(lx, ty0 + 1.2 * mm, tx1 - 2 * mm, ty0 + 1.2 * mm)


CUR = 'bronze'
# смуга внизу рамки (між атакою і щитом), пікселі рамки 1100×1541
BAND = {'yasna': (256, 1380, 861, 1470), 'morana': (245, 1405, 861, 1468), 'vovkun': (250, 1403, 855, 1488),
        'zoryan': (244, 1401, 861, 1480), 'bronze': (266, 1432, 843, 1506), 'kaliksar': (266, 1432, 843, 1506)}

REMIND = [
    ('Наказ', 'Наказ N: раз на N ходів, без атаки'),
    ('Сусідство', 'Сусідство: діє на сусідів зліва й справа'),
    ('Поглин', "Поглинання: її Атака й здоров'я — вам"),
    ('Пара:', 'Пара: така сама на полі — обидві +1/+1'),
    ('Охоронець', 'Охоронець: б\'ють спершу його'),
    ('Брон', 'Броня N: кожен удар слабшає на N'),
    ('Щит', 'Щит: гасить перший удар'),
    ('Ривок', 'Ривок: одразу б\'є будь-кого'),
    ('Наскок', 'Наскок: одразу б\'є лише істот'),
    ('Смертонос', 'Смертоносність: вбиває будь-яку істоту'),
    ('Вампіризм', 'Вампіризм: +здоров\'я вашому богу'),
    ('Клич', 'Клич: коли граєте з руки'),
    ('Передсмертний хрип', 'Хрип: коли ця істота гине'),
    ('Зграя', 'Зграя: якщо є інший Звір'),
    ('Зростання', 'Зростання X: +X/+X назавжди'),
    ('Чари', 'Чари +X: закляття б\'ють на X більше'),
    ('Присп', 'Приспати: пропускає свою атаку'),
    ('Прокляти', 'Прокляти: втрачає всі вміння'),
    ('Склеп', 'Склеп: ваш скид і загиблі'),
    ('Пожертв', 'Пожертвувати: знищити свою істоту'),
    ('Міцність', 'Міцність: скільки разів ще діє'),
    ('Борг', 'Борг: 3 мітки — ваша (Атака 3+: 4)'),
    ('найм', 'Найм: служить вам до кінця ходу'),
    ('Найм', 'Найм: служить вам до кінця ходу'),
]


def reminders(txt):
    return [r for k, r in REMIND if k in (txt or '')][:2]


def reminder_band(c, x, y, lines):
    b = BAND.get(CUR)
    if not b:
        return
    sx, sy = SW / 1100, SH / 1541
    top, bot = b[1], b[3]
    if bot - top < 90:
        mid = (top + bot) / 2; top, bot = mid - 45, mid + 45
    x0, y0 = P(x, y, b[0] * sx, bot * sy); x1, y1 = P(x, y, b[2] * sx, top * sy)
    c.saveState()
    c.setFillColor(H('#efe3c6')); c.setStrokeColor(H('#8a6a2a')); c.setLineWidth(.5)
    c.roundRect(x0, y0, x1 - x0, y1 - y0, 1.0 * mm, stroke=1, fill=1)
    if lines:
        w = x1 - x0 - 2 * mm; fs = 5.8
        while fs > 4.0 and max(c.stringWidth(t, 'Phil-I', fs) for t in lines) > w:
            fs -= .2
        fs = min(fs, (y1 - y0) / (len(lines) * 1.15 + .3))
        c.setFillColor(H('#3a2a10')); c.setFont('Phil-I', fs)
        lead = fs * 1.12; top = (y0 + y1) / 2 + lead * (len(lines) - 1) / 2 - fs * .34
        for k, t in enumerate(lines):
            c.drawCentredString((x0 + x1) / 2, top - k * lead, t)
    c.restoreState()


GOD_HP = 25         # здоров'я на карті бога; build_assets ставить значення режиму колоди
ONLINE = False      # True — рендер для Mini App (build_assets): без «Власник», з поясненнями вмінь

REMIND_LONG = [
    ('Наказ', 'Наказ — торкніться істоти у свій хід (не в хід розіграшу); потім перезарядка N ходів.'),
    ('Сусідство', 'Сусідство — діє на істот, що стоять безпосередньо ліворуч і праворуч.'),
    ('Поглин', "Поглинання — оберіть свою істоту: вона гине, а ця отримує її Атаку й здоров'я."),
    ('Пара:', 'Пара — така сама істота вже на полі: обидві отримують +1/+1 назавжди.'),
    ('Борг', 'Борг — мітки на ворожій істоті; на 3 мітках (Атака 3+ — на 4) вона переходить до вас.'),
    ('найм', 'Найм — ворожа істота служить вам до кінця ходу й одразу може атакувати.'),
    ('кубик', 'Кубик — киньте D6 і виконайте рядок для числа, що випало.'),
    ('Опік', 'Опік X — на початку ходу власника істота отримує 1 пошкодження; так X ходів.'),
    ('Гниль', 'Гниль — на початку ходу власника істота втрачає 1 Атаки.'),
    ('Кровотеч', 'Кровотеча — після кожної своєї атаки істота отримує 1 пошкодження.'),
    ('Охоронець', "Охоронець — поки він на полі, вороги б'ють тільки його."),
    ('Брон', 'Броня N — кожен удар істоти чи бога по ній слабшає на N.'),
    ('Щит', 'Щит — перший удар не ранить, а лише знімає Щит.'),
    ('Шипи', 'Шипи N — хто б\'є цю істоту, сам отримує N пошкоджень.'),
    ('Оберіг', 'Оберіг — перше вороже закляття на цю істоту не діє.'),
    ('Тінь', 'Тінь — її не можна атакувати, доки вона сама не вдарить.'),
    ('Лють', 'Лють — поки істота поранена, у неї +2 Атаки.'),
    ('Подвійний удар', 'Подвійний удар — атакує двічі за хід.'),
    ('Регенерація', 'Регенерація N — наприкінці вашого ходу знімає з себе N пошкоджень.'),
    ('Відродження', 'Відродження — уперше загинувши, повертається з 1 здоров\'ям.'),
    ('Передбачення', 'Передбачення N — подивіться N верхніх карт, одну в руку, решту під низ.'),
    ('Відлуння', 'Відлуння — покладіть карту боком у Склеп: її можна зіграти звідти ще раз.'),
    ('Ривок', "Ривок — б'є одразу, в цей самий хід: істоту або бога."),
    ('Наскок', "Наскок — б'є одразу, в цей самий хід, але лише істот."),
    ('Смертонос', 'Смертоносність — істота, яку вона поранила, гине.'),
    ('Вампіризм', "Вампіризм — скільки пошкоджень завдала, стільки здоров'я отримує ваш бог."),
    ('Клич', 'Клич — спрацьовує, коли кладете цю карту з руки.'),
    ('Передсмертний хрип', 'Хрип — спрацьовує, коли ця істота гине.'),
    ('Зграя', 'Зграя — діє, поки на вашому полі є інший Звір.'),
    ('Зростання', 'Зростання N — покладіть фішку +N/+N, вона лишається назавжди.'),
    ('Зцілення', 'Зцілення N — відновлює N здоров\'я, але не вище початкового.'),
    ('Чари', 'Чари +X — ваші закляття завдають на X пошкоджень більше.'),
    ('Присп', 'Приспати — істота засинає і пропускає свою наступну атаку.'),
    ('Прокляти', 'Прокляти — істота назавжди втрачає весь текст і вміння.'),
    ('Склеп', 'Склеп — ваш стос скинутих і загиблих карт.'),
    ('Пожертв', 'Пожертвувати — знищте свою істоту.'),
    ('Міцність', 'Міцність — скільки разів ще можна використати.'),
    ("Сум'яття", "Сум'яття — атакує сама випадкову ціль, яку можна атакувати."),
    ('Надмір', 'Надмір — зайва шкода від удару, що вбив істоту, йде у ворожого бога.'),
    ('Посилення', 'Посилення N — діє, якщо цього ходу ви вже витратили N мани.'),
    ('Перетвор', 'Перетворення — істота стає іншою, без Хрипу; Оберіг захищає.'),
]


def reminders_long(txt):
    out = [r for k, r in REMIND_LONG if k in txt]
    lim = 2 if len(txt) <= 45 else (1 if len(txt) <= 75 else 0)
    if lim == 0 and 'Борг' in txt:      # Борг — нове слово, пояснюємо завжди, хай і коротко
        return ['Борг: на 3 мітках (Атака 3+ — на 4) істота ваша.']
    return out[:lim]


def heart_path(c, cx, cy, w, h):
    p = c.beginPath()
    top = cy + h * .30; bot = cy - h * .52
    p.moveTo(cx, bot)
    p.curveTo(cx - w * .18, bot + h * .22, cx - w * .52, cy - h * .02, cx - w * .50, top - h * .02)
    p.curveTo(cx - w * .48, cy + h * .56, cx - w * .06, cy + h * .58, cx, top - h * .06)
    p.curveTo(cx + w * .06, cy + h * .58, cx + w * .48, cy + h * .56, cx + w * .50, top - h * .02)
    p.curveTo(cx + w * .52, cy - h * .02, cx + w * .18, bot + h * .22, cx, bot)
    p.close()
    return p


def heart_num(c, x, y, val):
    """Здоров'я — серце поверх щита рамки."""
    from design import rad_grad
    sx, sy = P(x, y, *SHIELD)
    r = 5.0 * mm
    c.saveState()
    c.setFillColor(H('#1d1a14')); c.circle(sx, sy, r + 1.1 * mm, stroke=0, fill=1)
    lin = c.beginPath(); lin.circle(sx, sy, r + .75 * mm)
    from design import lin_grad
    lin_grad(c, lin, sx, sy + r, sx, sy - r, ['#f4e2a6', '#b8913e', '#6d5320'])
    p = c.beginPath(); p.circle(sx, sy, r)
    rad_grad(c, p, sx - r * .3, sy + r * .35, r * 1.35, ['#9df27f', '#33a53a', '#0f5a18', '#06300b'], [0, .35, .75, 1])
    c.setStrokeColor(H('#0a2a0c')); c.setLineWidth(.5); c.circle(sx, sy, r, stroke=1, fill=0)
    c.setFillColor(H('#ffffff')); c.setFillAlpha(.28)
    c.ellipse(sx - r * .62, sy + r * .18, sx + r * .1, sy + r * .7, stroke=0, fill=1)
    c.restoreState()
    s = str(val); fs = 16 if len(s) == 1 else 13
    outlined_text(c, sx, sy - fs * .34, s, 'Yeseva', fs, white, H('#0b2e0e'), 2.2)


def armor_badge(c, x, y, val):
    """Броня — маленький сталевий щит з числом над атакою."""
    from design import lin_grad
    ax, ay = P(x, y, *ATK)
    cx, cy = ax, ay + 11.6 * mm
    w, h = 6.6 * mm, 7.6 * mm

    def shape(k):
        ww, hh = w / 2 * k, h / 2 * k
        p = c.beginPath()
        p.moveTo(cx - ww, cy + hh * .78)
        p.curveTo(cx - ww * .45, cy + hh * .82, cx - ww * .2, cy + hh * .95, cx, cy + hh)
        p.curveTo(cx + ww * .2, cy + hh * .95, cx + ww * .45, cy + hh * .82, cx + ww, cy + hh * .78)
        p.curveTo(cx + ww, cy - hh * .05, cx + ww * .6, cy - hh * .62, cx, cy - hh)
        p.curveTo(cx - ww * .6, cy - hh * .62, cx - ww, cy - hh * .05, cx - ww, cy + hh * .78)
        p.close()
        return p
    c.saveState()
    c.setFillColor(H('#1d1a14')); c.drawPath(shape(1.16), stroke=0, fill=1)
    lin_grad(c, shape(1.08), cx, cy + h / 2, cx, cy - h / 2, ['#f4e2a6', '#b8913e', '#6d5320'])
    lin_grad(c, shape(.94), cx - w / 2, cy + h / 2, cx + w / 2, cy - h / 2, ['#eef2f6', '#9aa6b2', '#56616d', '#2b333c'])
    c.setStrokeColor(H('#1b2229')); c.setLineWidth(.4); c.drawPath(shape(.94), stroke=1, fill=0)
    c.setFillColor(H('#ffffff')); c.setFillAlpha(.25)
    c.ellipse(cx - w * .32, cy + h * .08, cx + w * .02, cy + h * .4, stroke=0, fill=1)
    c.restoreState()
    s = str(val)
    outlined_text(c, cx, cy - 12 * .34 + .4 * mm, s, 'Yeseva', 12, white, H('#1b2229'), 2.0)


def name_mid(c, x, y, name, god, font='Phil-B', size=9.0):
    """Назва карти в центральній смузі."""
    x0, cy = P(x, y, TYPEBAR[0], TYPEBAR[2])
    x1, _ = P(x, y, TYPEBAR[1], TYPEBAR[2])
    T = THEME.get(god, THEME['Нейтр'])
    if not (Z.get('gen') and CUR == 'kaliksar'):   # у рамках Каліксара ваги вже намальовані на планці
        emblem(c, god if god in GODS else None, x0 + 1.4 * mm, cy, 1.5 * mm, H(T['acc']))
    w = x1 - x0 - 6.4 * mm
    fs = fit(c, name, font, size, w, 5.5)
    # світла мармурова/крижана планка в рамках рідкостей Аурелії й Мортесси — темне чорнило
    c.setFillColor(INK if Z.get('gen') and CUR in ('yasna', 'morana') else LIGHT); c.setFont(font, fs)
    c.drawCentredString((x0 + 3.2 * mm + x1 - 3.2 * mm) / 2, cy - fs * .34, name)


# 23.11: нова карта бога (портрет на всю карту)
from god_card import draw_god  # noqa: E402,F811
