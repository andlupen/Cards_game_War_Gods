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

TOKEN = os.environ['BOT_TOKEN']
FIXED_URL = os.environ.get('WEBAPP_URL', '').strip()
METRICS = os.environ.get('TUNNEL_METRICS', '127.0.0.1:8301')
API = f'https://api.telegram.org/bot{TOKEN}/'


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


def set_menu(url):
    call('setChatMenuButton', menu_button={'type': 'web_app', 'text': 'Грати', 'web_app': {'url': url}})
    print('menu button ->', url, flush=True)


def parse_start(arg):
    """/start-параметр: «КОД» (старі посилання), «КОД_rXXXX» (кімната + хто запросив) або «rXXXX» (лише запрошення в гру).
    Повертає (код кімнати або '', код запрошувача або '')."""
    m = re.fullmatch(r'(?:([A-Za-z0-9]{4,8})_)?(r(?:[0-9a-z]{1,16}|d_[0-9a-f]{1,80}))', arg)
    if m:
        return (m.group(1) or '').upper(), m.group(2)
    return (arg.upper(), '') if re.fullmatch(r'[A-Za-z0-9]{4,8}', arg) else ('', '')


def main():
    call('setMyCommands', commands=[{'command': 'start', 'description': 'Почати гру'}])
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
                if not text.startswith('/start'):
                    continue
                if not url:
                    call('sendMessage', chat_id=msg['chat']['id'], text='Гра зараз перезапускається, спробуйте за хвилину.')
                    continue
                code, ref = parse_start(text[6:].strip())
                q = '&ref=' + ref if ref else ''
                if code:
                    call('sendMessage', chat_id=msg['chat']['id'],
                         text=f'⚔️ Вас запрошено у «Знамена Богів»!\nКімната {code}. Натисніть «Приєднатися».',
                         reply_markup={'inline_keyboard': [[{'text': '▶️ Приєднатися', 'web_app': {'url': f'{url}?room={code}{q}'}}]]})
                else:
                    call('sendMessage', chat_id=msg['chat']['id'],
                         text='⚔️ Знамена Богів\n\nНатисни «Грати», створи кімнату і надішли запрошення суперникові.',
                         reply_markup={'inline_keyboard': [[{'text': '▶️ Грати', 'web_app': {'url': url + ('?' + q[1:] if q else '')}}]]})
        except Exception as e:
            print('bot error:', type(e).__name__, flush=True)   # без тексту: у ньому може бути адреса з токеном
            time.sleep(5)


if __name__ == '__main__':
    main()
