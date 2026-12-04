# Війна Богів — архів для перенесення проєкту

Тут увесь проєкт гри: код генераторів, правила, арти, шрифти, рамки й нотатки.
Головний файл з історією і станом проєкту — **PROJECT_STATE.md** (усі рішення, зміни карт, баланс, що зроблено і що лишилось).

## Як продовжити роботу в новому чаті з Claude
1. Почни новий чат і прикріпи цей архів.
2. Напиши: «Це мій проєкт настільної гри "Війна Богів" (паперова гра + Telegram Mini App). Розпакуй архів, прочитай PROJECT_STATE.md і README_PERENESENNIA.md, віднови арти (python3 restore_art.py) і продовжуй роботу.»
3. Далі проси як завжди: нові карти, промти, правки, перезбирання файлів для друку.

## Як зібрати файли для друку самому (на комп'ютері з Python 3)
```
pip install reportlab pillow pypdf
python3 restore_art.py              # art_jpg → art (PNG)
mkdir -p outR deliver out_rares
python3 render.py outR              # карти, сорочки, фішки, поле, планшети, роздільники, правила
python3 render_rares.py             # нагороди → out_rares/
python3 make_guide.py               # посібник → deliver/
python3 make_tutorial.py            # навчальна партія → deliver/
python3 make_dovidnyk.py            # довідник вмінь → deliver/
python3 make_intro2.py              # знайомство для дружини → deliver/
python3 make_second_pair.py         # комплект для другої пари → deliver/ (потрібні 6_pole, 4_zhetony у deliver/)
```
Готові PDF для друку — в окремому архіві viyna_bohiv_DRUK_komplekt.zip.

## Telegram Mini App (онлайн-гра)
- папка online/: game_core.py (партія живих гравців), server.py (FastAPI + WebSocket), bot.py, static/ (клієнт і картинки карт), build_assets.py
- інструкція розгортання на VPS — у архіві viyna_online_miniapp.zip (DEPLOY.md); локальний тест:
  `cd online && ALLOW_DEV=1 uvicorn server:app --port 8300` → http://127.0.0.1:8300/?dev=Андрій

## Що де
- cards.py — усі карти основи (206 різних, 297 з копіями й жетонами), rares.py — 84 нагороди
- engine.py, sim.py, deck_stats.py, freedeck.py — симулятор і перевірка балансу
- design2.py, god_card.py, back_card.py, placeholder_art.py, util_cards.py — вигляд карт
- make_*.py — генератори PDF; prompts_*.py / *.txt — промти для артів
- art_jpg/ — арти всіх карт (ім'я файлу = номер карти, напр. Ф1-02.jpg)
