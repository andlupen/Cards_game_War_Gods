# -*- coding: utf-8 -*-
"""Бот «Знамен Богів»: кнопка меню «Грати», /start і запрошення /start КОД.

Адреса гри:
  WEBAPP_URL=https://...        — постійна адреса (якщо є свій домен);
  інакше бот сам питає тунель Cloudflare (cloudflared --metrics TUNNEL_METRICS)
  і щоразу, коли адреса тунелю змінилась, оновлює кнопку меню.
Запуск: BOT_TOKEN=... python3 bot.py
"""
import os
import re
import json
import time
import urllib.request
import urllib.parse

import adminlink

TOKEN = os.environ['BOT_TOKEN']
FIXED_URL = os.environ.get('WEBAPP_URL', '').strip()
METRICS = os.environ.get('TUNNEL_METRICS', '127.0.0.1:8301')
API = f'https://api.telegram.org/bot{TOKEN}/'


T = {
    'uk': {'aid': '⚔️ Друг тримає облогу й кличе тебе на підмогу! Переможи гарнізон своєю колодою.', 'aidb': '▶️ На підмогу', 'play': 'Грати', 'join': '▶️ Приєднатися', 'playb': '▶️ Грати', 'cmd': 'Почати гру',
           'restart': 'Гра зараз перезапускається, спробуйте за хвилину.',
           'invite': '⚔️ Вас запрошено у «Знамена Богів»!\nКімната {code}. Натисніть «Приєднатися».',
           'hello': '⚔️ Знамена Богів\n\nНатисни «Грати», створи кімнату і надішли запрошення суперникові.'},
    'ru': {'aid': '⚔️ Друг ведёт осаду и зовёт тебя на помощь! Победи гарнизон своей колодой.', 'aidb': '▶️ На помощь', 'play': 'Играть', 'join': '▶️ Присоединиться', 'playb': '▶️ Играть', 'cmd': 'Начать игру',
           'restart': 'Игра сейчас перезапускается, попробуйте через минуту.',
           'invite': '⚔️ Вас пригласили в «Знамёна Богов»!\nКомната {code}. Нажмите «Присоединиться».',
           'hello': '⚔️ Знамёна Богов\n\nНажми «Играть», создай комнату и отправь приглашение сопернику.'},
    'en': {'aid': '⚔️ A friend is leading a siege and needs your help! Defeat the garrison with your own deck.', 'aidb': '▶️ Help', 'play': 'Play', 'join': '▶️ Join', 'playb': '▶️ Play', 'cmd': 'Start the game',
           'restart': 'The game is restarting, please try again in a minute.',
           'invite': '⚔️ You are invited to Banners of the Gods!\nRoom {code}. Tap "Join".',
           'hello': '⚔️ Banners of the Gods\n\nTap "Play" to battle the AI, or create a room and send the invite to a friend.'},
}


def lang_of(user):
    """Мова з Telegram language_code: uk; ru/be/kk → ru; решта → en."""
    l = ((user or {}).get('language_code') or '').lower().split('-')[0]
    return 'uk' if l == 'uk' else 'ru' if l in ('ru', 'be', 'kk') else 'en'


def call(method, **params):
    data = urllib.parse.urlencode({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                                   for k, v in params.items()}).encode()
    with urllib.request.urlopen(API + method, data=data, timeout=70) as r:
        return json.loads(r.read().decode())


def game_url():
    """Поточна адреса гри: WEBAPP_URL або адреса швидкого тунелю Cloudflare."""
    if FIXED_URL:
        return FIXED_URL.rstrip('/') + '/'
    try:
        with urllib.request.urlopen(f'http://{METRICS}/quicktunnel', timeout=5) as r:
            host = json.loads(r.read().decode()).get('hostname', '')
        return f'https://{host}/' if host else ''
    except Exception:
        return ''


def set_menu(url, chat_id=None, lang='uk'):
    """Без chat_id — кнопка за замовчуванням; з chat_id — підписана мовою цього користувача."""
    extra = {'chat_id': chat_id} if chat_id else {}
    call('setChatMenuButton', menu_button={'type': 'web_app', 'text': T[lang]['play'], 'web_app': {'url': url}}, **extra)
    if chat_id:
        return
    print('menu button ->', url, flush=True)


def parse_start(arg):
    """/start-параметр: «КОД» (старі посилання), «КОД_rXXXX» (кімната + хто запросив) або «rXXXX» (лише запрошення в гру).
    Повертає (код кімнати або '', код запрошувача або '')."""
    m = re.fullmatch(r'(?:([A-Za-z0-9]{4,8})_)?(r(?:[0-9a-z]{1,16}|d_[0-9a-f]{1,80}))', arg)
    if m:
        return (m.group(1) or '').upper(), m.group(2)
    return (arg.upper(), '') if re.fullmatch(r'[A-Za-z0-9]{4,8}', arg) else ('', '')


def parse_src(arg):
    """«s-МІТКА» — посилання з реклами чи поста (t.me/бот?start=s-tiktok). Повертає мітку або ''."""
    m = re.fullmatch(r's-([A-Za-z0-9_-]{1,24})', arg)
    return m.group(1).lower() if m else ''


def parse_aid(arg):
    """«a-КОД[_rXXXX]» — друг кличе на підмогу в «Поході». Повертає (код заклику або '', код запрошувача або '')."""
    m = re.fullmatch(r'a-([A-Za-z0-9_-]{12})(?:_(r(?:[0-9a-z]{1,16}|d_[0-9a-f]{1,80})))?', arg)
    return (m.group(1), m.group(2) or '') if m else ('', '')


def main():
    call('setMyCommands', commands=[{'command': 'start', 'description': T['uk']['cmd']}])
    for lc in ('ru', 'en'):
        call('setMyCommands', commands=[{'command': 'start', 'description': T[lc]['cmd']}], language_code=lc)
    offset, url = 0, ''
    while True:
        try:
            new = game_url()
            if new and new != url:
                url = new
                set_menu(url)
            r = call('getUpdates', offset=offset, timeout=25)
            for u in r.get('result', []):
                offset = u['update_id'] + 1
                msg = u.get('message') or {}
                text = (msg.get('text') or '').strip()
                if text == '/admin':       # посилання на адмінку: лише адмінам і лише в особистому чаті; іншим мовчимо
                    uid = 'tg' + str((msg.get('from') or {}).get('id', ''))
                    if url and uid in adminlink.admins() and msg['chat'].get('type') == 'private':
                        call('sendMessage', chat_id=msg['chat']['id'], text='Адмінка «Знамена Богів». Посилання діє 10 хвилин і лише один раз. Нікому його не пересилай.',
                             reply_markup={'inline_keyboard': [[{'text': 'Відкрити адмінку', 'url': url + 'admin#k=' + adminlink.make(uid, 'link')}]]})
                    continue
                if not text.startswith('/start'):
                    continue
                tr = T[lang_of(msg.get('from'))]
                if not url:
                    call('sendMessage', chat_id=msg['chat']['id'], text=tr['restart'])
                    continue
                src = parse_src(text[6:].strip())
                if (src or tr is not T['uk']) and msg['chat'].get('type') == 'private':
                    try:       # мітка й у кнопці меню: новачок може натиснути її замість кнопки в повідомленні
                        set_menu(url + ('?src=' + src if src else ''), msg['chat']['id'], lang_of(msg.get('from')))
                    except Exception:
                        pass
                arg = text[6:].strip()
                aid, aref = parse_aid(arg)
                code, ref = ('', aref) if aid else parse_start(arg)
                q = '&ref=' + ref if ref else '&src=' + src if src else ''
                if aid:
                    call('sendMessage', chat_id=msg['chat']['id'], text=tr['aid'],
                         reply_markup={'inline_keyboard': [[{'text': tr['aidb'], 'web_app': {'url': f'{url}?aid={aid}{q}'}}]]})
                elif code:
                    call('sendMessage', chat_id=msg['chat']['id'],
                         text=tr['invite'].format(code=code),
                         reply_markup={'inline_keyboard': [[{'text': tr['join'], 'web_app': {'url': f'{url}?room={code}{q}'}}]]})
                else:
                    call('sendMessage', chat_id=msg['chat']['id'],
                         text=tr['hello'],
                         reply_markup={'inline_keyboard': [[{'text': tr['playb'], 'web_app': {'url': url + ('?' + q[1:] if q else '')}}]]})
        except Exception as e:
            print('bot error:', type(e).__name__, flush=True)   # без тексту: у ньому може бути адреса з токеном
            time.sleep(5)


if __name__ == '__main__':
    main()
