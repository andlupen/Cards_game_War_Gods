# -*- coding: utf-8 -*-
"""Локалізація «Знамен Богів»: українська (uk) — першоджерело, переклади ru й en.

Правило: рушій, дані гри й БД лишаються українськими (uk — «канонічна» мова). Перекладаємо лише на межі виводу:
  * картки (design/design2/god_card/back_card): i18n.set_lang('en') перед рендером;
  * сервер: i18n.localize_view(...), i18n.tr_error(...), i18n.log_line(...) — для кожного гравця за його мовою;
  * клієнт: online/static/i18n.js + i18n/ui_<lang>.js (ключ — українська фраза; ключі збирає i18n/ui_keys.py).
Дані карт: i18n/cards_<lang>.json (id → name/text), збираються з i18n/src/*.txt скриптом build_json.py.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = ('uk', 'ru', 'en')
DEFAULT = 'uk'
_cur = DEFAULT
_cache = {}


def norm(lang):
    """Привести код мови до uk/ru/en (як у Telegram language_code: uk, ru, be, kk → ru; решта → en)."""
    l = (lang or '').lower().replace('_', '-').split('-')[0]
    if l in LANGS:
        return l
    if l in ('be', 'kk', 'ky', 'tg', 'uz', 'hy', 'az', 'tk', 'mo'):
        return 'ru'
    return 'en' if l else DEFAULT


def set_lang(lang):
    """Мова для рендеру карток у цьому процесі."""
    global _cur
    _cur = norm(lang)


def cur():
    return _cur


def data(lang):
    """Завантажений cards_<lang>.json (None для uk)."""
    lang = norm(lang)
    if lang == 'uk':
        return None
    if lang not in _cache:
        with open(os.path.join(HERE, f'cards_{lang}.json'), encoding='utf-8') as f:
            _cache[lang] = json.load(f)
    return _cache[lang]


# ---------------------------------------------------------------- картки, боги, знамена
def card_name(lang, cid, fallback=''):
    d = data(lang)
    return d['cards'][cid]['name'] if d and cid in d['cards'] else fallback


def card_text(lang, cid, fallback=''):
    d = data(lang)
    return d['cards'][cid]['text'] if d and cid in d['cards'] else fallback


def sub_name(lang, sub):
    d = data(lang)
    return d['sub'].get(sub, sub) if d and sub else (sub or '')


def type_name(lang, t, default=''):
    d = data(lang)
    return d['type'].get(t, default) if d else default


def god_name(lang, god):
    d = data(lang)
    if not d:
        return god
    if god in d['gods']:
        return d['gods'][god]['name']
    return d['neutral'] if god == 'Нейтральні' else god


def god_info(lang, god, base):
    """Словник бога (title/domain/power/power_text) мовою lang; base — український оригінал із cards.GODS."""
    d = data(lang)
    if not d or god not in d['gods']:
        return base
    out = dict(base)
    out.update({k: v for k, v in d['gods'][god].items() if k != 'name'})
    return out


def pack_info(lang, pid, base):
    """(назва, тема) знамена мовою lang."""
    d = data(lang)
    if d and pid in d['packs']:
        return d['packs'][pid]['name'], d['packs'][pid]['theme']
    return base[0], base[1] if len(base) > 1 else ''


def ui(lang, key):
    d = data(lang)
    return d['ui'][key] if d else None


def localize_card(card, lang):
    """Копія картки з перекладеними name/text/sub; id, god, type, чисельні поля — без змін. Оригінал — у _uk."""
    d = data(lang)
    if not d:
        return card
    t = d['cards'].get(card.get('id'))
    out = dict(card)
    out['_uk'] = card
    if t:
        out['name'] = t['name']
        out['text'] = t['text']
    out['sub'] = d['sub'].get(card.get('sub'), card.get('sub'))
    return out


# ---------------------------------------------------------------- підсвітка ключових слів на картках
_kw_cache = {}


def kw_re(lang):
    if lang not in _kw_cache:
        d = data(lang)
        _kw_cache[lang] = re.compile(r"(?<![\w'’])(" + '|'.join(sorted(map(re.escape, d['bold']), key=len, reverse=True)) + r")(?![\w'’])")
    return _kw_cache[lang]


def growth_re(lang):
    g = data(lang)['growth']
    return re.compile(g + r'(</b>)?\s(\d+)'), g


def remind_long(lang, uk_text, text):
    """Пояснення під текстом карти: ключі шукаємо в українському тексті, довжину міряємо за перекладеним."""
    d = data(lang)
    out = [r for k, r in d['remind_long'].items() if k in uk_text]
    lim = 2 if len(text) <= 45 else (1 if len(text) <= 75 else 0)
    if lim == 0 and 'Борг' in uk_text:
        return [d['ui']['debt_short']]
    return out[:lim]
