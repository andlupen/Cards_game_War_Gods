"""Автоматична перевірка інтерфейсу «Знамена Богів» (Playwright + OpenCV).

    PYTHONUTF8=1 python tests/ui/ui_check.py            повна: 4 розміри x 3 мови x усі екрани
    PYTHONUTF8=1 python tests/ui/ui_check.py --quick    швидка: 375x812 uk + 360x640 ru
    ... --only lobby_packs,guide   --sizes 375x812x1.25   --langs uk,ru

Піднімає власний сервер (порт 8319) з тимчасовою базою: гра користувача й viyna.sqlite не зачіпаються.
Звіт: ../ui_reports/latest/ (report.md, report.json, знімки з позначками, sheet_*.jpg). Код виходу 1 = є помилки.
"""
import argparse, hashlib, json, os, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.request
import cv2
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
STATIC = os.path.join(ROOT, 'online', 'static')
OUT = os.path.abspath(os.path.join(ROOT, '..', 'ui_reports', 'latest'))
PORT = int(os.environ.get('VB_UI_PORT') or 8319)        # інший порт — коли 8319 зайнятий паралельною перевіркою
SIZES = ['375x812x1.25', '360x640x3', '412x915x2.625', '1280x800x1']      # дробовий масштаб (Windows 125%, Pixel 2.625) — лише там видно шви 9-slice
QUICK = ['375x812x1.25:uk', '360x640x3:ru']

def ui_hash(root=STATIC):
    """Відбиток усього, що впливає на вигляд: звіт дійсний лише для тієї самої версії файлів."""
    h = hashlib.sha256()
    files = [os.path.join(root, 'index.html')]
    for d in ('i18n', 'ui', 'march', 'fonts', 'cards'):
        for b, _, fs in os.walk(os.path.join(root, d)):
            files += [os.path.join(b, f) for f in fs]
    for f in sorted(files):
        with open(f, 'rb') as fh:
            h.update(os.path.relpath(f, root).replace(os.sep, '/').encode() + hashlib.sha256(fh.read().replace(b'\r\n', b'\n')).digest())
    return h.hexdigest()[:20]

# ---------- екрани: (назва, JS, що відкриває екран). Порядок важливий: бій іде останнім
PICK = "if(L.mode!=='znamena'){setMode('znamena');await W(500)} pickGod(%r);deck.packs=[];renderLobby();await W(120);const ks=Object.keys(CAT.packs).filter(k=>CAT.packs[k].god===%r).slice(0,%d);for(const k of ks)pickPack(k);await W(150);"
SCROLL = "const q=document.querySelector(%r);if(q)$('lobbybody').scrollTop+=q.getBoundingClientRect().top-$('lobbybody').getBoundingClientRect().top-8;"
BOARD = "const ids=Object.entries(CAT.cards).filter(([k,c])=>c.type==='creature').slice(0,7).map(q=>q[0]);const mk=(u,i)=>({uid:u,id:ids[i],atk:2+i,hp:3+i,maxhp:4+i,base_atk:2,base_hp:4+i,status:i%2?['Охоронець']:['Щит'],kw:i%2?['Вампіризм']:['Ривок'],targets:[],can_attack:false});S.me.board=[0,1,2,3].map(i=>mk(9001+i,i));S.opp.board=[0,1,2].map(i=>mk(9101+i,i+3));"
# адмінка: вигадані числа через підміну fetch (справжня база тут порожня)
ADMIN = """closeOv();window.__f=window.__f||window.fetch;const day=i=>new Date(Date.UTC(2026,11,15-i)).toISOString().slice(0,10),now=Date.now()/1000;
const st={start:'2026-12-01',total:{gw:1284,tg:97},sum:{1:{n:128,of:1034,gn:3,gof:11},7:{n:41,of:870,gn:0,gof:4},30:{n:0,of:0,gn:0,gof:0}},
days:[...Array(40).keys()].map(i=>({day:day(i),gw:i%6==3?0:120-i,tg:i%6==3?0:i%9,ret:i%6==3?{}:{1:i<2?null:{n:12,of:128,games:i>13},7:i<8?null:{n:3,of:128,games:i>20},30:i<31?null:{n:1,of:89,games:true}}})),
sources:[['c:tiktok',900,700,90,800],['c:youtube_shorts_winter_1',80,9,1,70],['room',60,55,20,50],['friend',40,38,12,33],['w:android-apps.reddit.com',12,3,0,0],['other',4,1,0,2],['',200,90,5,79],['old',15,12,0,0]].map(([src,gw,played,n,of])=>({src,gw,tg:0,played,n,of}))};
const D={metrics:st,total:{players:1381,games:8640,today:214,online:17,playing:6,avg_turns:9.4,rooms:21},days:[...Array(7).keys()].map(i=>({day:now-86400*(6-i),n:30+i*9})),
players:['Максиміліан Довгопрізвищенко','Tester'].map((name,i)=>({name,games:40-i,wins:20,fav:'Каліксар',cards:12,last_game:now-999,last_seen:now-9999,online:!i})),gods:GODS.map(god=>({god,picks:50,wins:26})),
feedback:['idea','bug','other'].map(kind=>({ts:now-5e4,name:'Tester',kind,text:'Зробіть більше карт для Ферона',ctx:{god:'Ферон',phase:'play',turn:4}}))};
window.fetch=(u,o)=>u==='/admin/stats'?Promise.resolve(new Response(JSON.stringify(D),{headers:{'Content-Type':'application/json'}})):window.__f(u,o);await adminPanel();"""
# сусід на карті спільного краю: найближча доступна ділянка стає чужою, поруч — його столиця
REALM_FAKE = ("window.F=window.F||MP.can()[0];window.fake=(sg,bt=[])=>{const m=structuredClone(MP.M),s=m.state,now=m.now;"
              "s.players[999]={patron:'Каліксар',lands:14,name:'Максиміліан-Олександр'};const h=s.hexes.find(x=>x.q===F.q&&x.r===F.r);"
              "Object.assign(h,{owner:sg.length&&!sg[0].mine?s.me:999,level:null,need:2,kind:'wild',siege:sg.length>0,can:!sg.length});"
              "const far=s.hexes.filter(x=>!x.owner&&x.kind==='wild'&&x!==h);const c=far.sort((a,b)=>Math.hypot(b.q,b.r)-Math.hypot(a.q,a.r))[8];if(!s.hexes.some(x=>x.owner===999&&x.kind==='capital'))Object.assign(c,{owner:999,kind:'capital',level:null,can:false});"
              "s.sieges=sg.map(x=>({id:7,q:F.q,r:F.r,wins:0,losses:0,need:2,code:null,answer_by:now+80000,ends:now+160000,...x}));m.battles=bt;MP.msg(m)};")
SCREENS = [
    ('load', "closeOv();mmClose();window.__s=document.querySelector('.screen.on').id;loadMsg();show('s-load');document.querySelectorAll('.ld-med i').forEach((e,i)=>e.style.opacity=i<2?1:0)"),
    ('load_lost', "loadMsg(t('Зв\\'язок втрачено. Перепідключення…'))"),
    ('load_guest', "guestScreen()"),
    ('load_fatal', "loadMsg('',`<div class=\"guest\"><div>${t('Немає зв’язку з сервером. Спробуй ще раз.')}</div><button>${t('Створити нову кімнату')}</button></div>`,true)"),
    ('load_back', "loadMsg();show(window.__s)"),
    ('menu', "closeOv();mmOpen();await W(500)"),
    ('lobby_top', "closeOv();mmClose();await W(300);$('lobbybody').scrollTop=0"),
    *[(f'lobby_packs_{i}', PICK % (g, g, n) + SCROLL % '.lb-h2') for i, (g, n) in enumerate(
        [('Аурелія', 1), ('Мортесса', 3), ('Ферон', 0), ('Селестор', 2), ('Каліксар', 3)])],
    ('lobby_packs_end', "$('lobbybody').scrollTop=99999"),
    ('forge_top', "setMode('forge');await W(700);$('lobbybody').scrollTop=0"),
    ('forge_mid', "fgPickGod('Мортесса');await W(400);fgAuto();await W(1200);$('lobbybody').scrollTop=0;" + SCROLL % '.fgsum' + ""),
    ('forge_end', "$('lobbybody').scrollTop=99999"),
    ('ov_more', "lobbyMore()"),
    ('ov_settings', "closeOv();settingsOv()"),
    ('ov_lang', "closeOv();langOv()"),
    ('ov_news', "closeOv();newsOv()"),
    ('ov_quests', "closeOv();questsOv()"),
    ('ov_friends', "closeOv();friendsOv()"),
    ('ov_history', "closeOv();showHistory([{res:'win',ts:1765000000,opp:'Tester',god:'Мортесса',opp_god:'Ферон',turns:9,bot:1},{res:'loss',ts:1765100000,opp:'Максиміліан',god:'Каліксар',opp_god:'Селестор',turns:14}])"),
    ('ov_treasury', "closeOv();collection();await W(700)"),
    ('ov_feedback', "closeOv();feedbackOv('idea')"),
    ('ov_admin', ADMIN + "await W(300)"), ('ov_admin_days', "document.querySelector('#ov .adm-more').open=true;document.querySelectorAll('#ov h3')[1].scrollIntoView()"),
    ('ov_admin_src', "document.querySelectorAll('#ov h3')[2].scrollIntoView()"), ('ov_admin_end', "document.querySelector('#ov .adm-fb').scrollIntoView();window.fetch=window.__f"),
    ('ov_decksave', "closeOv();fgSaveOv()"),
    *[(f'ov_guide_{i}', f"closeOv();guide(GUIDE_TABS[{i}])") for i in range(6)],
    *[(f'ov_intro_{i}', f"closeOv();intro({i});await W(150)") for i in range(8)],
    # «Похід»: справжній похід на тестовому сервері (кожен розмір і мова — новий гравець)
    ('march_locked', "closeOv();await marchLoad();MP.locked(3)"),
    ('march_choose', "closeOv();MP.choose()"),
    ('march_aid', "closeOv();MP.aidWin({name:'Максиміліан-Олександр',god:'Каліксар',kind:'wild'})"),
    ('march_rules', "closeOv();for(let i=0;i<1;i++){MP.begin('Мортесса')}for(let i=0;i<60&&!(MP.on&&MP.ready);i++)await W(200);await W(300);MP.rules()"),
    ('march_map', "MP.shut();await W(300)"),
    ('march_whole', "MP.whole();await W(700)"),
    ('march_home', "MP.pick(MP.cell('capital')[0]);await W(200)"),
    ('march_cell', "MP.pick(MP.can()[0]);await W(200)"),
    ('march_far', "MP.pick(MP.cell('treasury')[0]);await W(200)"),
    ('march_crater', "MP.pick(MP.cell('crater')[0]);await W(200)"),
    ('march_tribute', "MP.tribute();await W(200)"),
    ('march_siege', "MP.pick(MP.can()[0]);MP.siege();await W(900)"),
    ('march_siege_map', "MP.shut();await W(200)"),
    ('march_lobby', "MP.fight();await W(900);$('lobbybody').scrollTop=0"),
    ('march_end', "sendm({t:'nobot'});await W(500)"),
    # спільний край: справжнє поселення, а сусід і облоги — підставлені в стан (REALM_FAKE)
    ('realm_choose', "closeOv();MP.open();for(let i=0;i<60&&!document.querySelector('#ov.on .wn');i++)await W(200);await W(200)"),
    ('realm_rules', "MP.begin('Мортесса');for(let i=0;i<80&&!(MP.on&&MP.ready&&MP.R);i++)await W(200);await W(300);MP.rules()"),
    ('realm_map', "MP.shut();await W(300)"),
    ('realm_foe', REALM_FAKE + "fake([]);await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_whole', "MP.shut();MP.whole();await W(700)"),
    ('realm_far', "MP.shut();MP.god(0);await W(300)"),
    ('realm_capital', "MP.pick(MP.cell('capital').find(c=>c.own));await W(200)"),
    ('realm_wait', REALM_FAKE + "fake([{mine:true,foe:999,phase:'wait'}]);await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_bot', REALM_FAKE + "fake([{mine:true,foe:999,phase:'bot',losses:1}]);await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_called', REALM_FAKE + "fake([{mine:false,foe:999,phase:'wait',wins:1}]);await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_besieged', REALM_FAKE + "fake([{mine:false,foe:999,phase:'wait'}]);MP.shut();await W(400)"),      # облога видна на карті, картку закрито
    ('realm_fight', REALM_FAKE + "fake([{mine:true,foe:999,phase:'wait',wins:1,losses:1}],[{id:7,code:'ABCDE',claim:true}]);await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_god', REALM_FAKE + "fake([{mine:false,foe:999,phase:'wait'}]);{const m=structuredClone(MP.M),P=m.state.players;for(const k in P)if(k!=='999'&&P[k].patron==='Селестор')P[k].patron='Ферон';Object.assign(P[999],{bot:true,patron:'Селестор'});MP.msg(m)}await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_godland', REALM_FAKE + "fake([]);{const m=structuredClone(MP.M),P=m.state.players;for(const k in P)if(k!=='999'&&P[k].patron==='Селестор')P[k].patron='Ферон';Object.assign(P[999],{bot:true,patron:'Селестор'});MP.msg(m)}await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_godsiege', REALM_FAKE + "fake([{mine:true,foe:999,phase:'bot'}]);{const m=structuredClone(MP.M),P=m.state.players;for(const k in P)if(k!=='999'&&P[k].patron==='Селестор')P[k].patron='Ферон';Object.assign(P[999],{bot:true,patron:'Селестор'});MP.msg(m)}await W(400);MP.pick(MP.find(F.q,F.r));await W(200)"),
    ('realm_rules_end', "MP.shut();MP.rules();await W(300);document.querySelector('#mp .sc img[src*=gt_temple]').scrollIntoView({block:'center'});await W(200)"),
    ('realm_callgod', "MP.shut();MP.msg({t:'realmcall',id:7,name:'Селестор',q:0,r:0,code:null,mine:false,god:true});await W(300)"),
    ('realm_call', "MP.shut();MP.msg({t:'realmcall',id:7,name:'Максиміліан-Олександр',q:0,r:0,code:null,mine:false});await W(300)"),
    ('realm_end', "closeOv();MP.close();CALLS=1;renderLobby();$('lobbybody').scrollTop=0;await W(200)"),
    ('realm_lobby', "CALLS=0;L.march='realm';renderLobby();$('lobbybody').scrollTop=0;await W(200)"),
    ('lobby_ready', "closeOv();" + PICK % ('Мортесса', 'Мортесса', 3) + "ready();await W(900);$('lobbybody').scrollTop=0"),
    ('lobby_ready_end', "$('lobbybody').scrollTop=1e5"),
    ('mulligan', "sendm({t:'undeck'});await W(500);sendm({t:'bot'});await W(700);if(!S){" + PICK % ('Мортесса', 'Мортесса', 3) + "ready();}for(let i=0;i<40&&!S;i++)await W(200);await W(800);closeOv()"),
    ('mulligan_sel', "tgMull(0)"),
    ('battle', "tgMull(0);doMull();for(let i=0;i<60&&S.phase!=='play';i++)await W(200);await W(2200);closeOv();$('coach').classList.remove('on')"),
    # стани бою, яких не видно на першому ході: повна мана, пастки, реліквія, істоти, хід суперника, вибір цілі, підказки
    ('battle_full', BOARD + "S.me.mana=S.me.max_mana=10;S.me.deck=38;S.me.traps=2;S.me.iskra=1;S.opp.max_mana=S.opp.mana=10;S.opp.traps=2;const rl=Object.entries(CAT.cards).find(([k,c])=>c.type==='relic'||/релік/i.test(c.type_uk||c.typ||''));if(rl)S.me.relic=S.opp.relic={id:rl[0],name:rl[1].name||'',atk:3,dur:2};renderGame();await W(300);document.querySelectorAll('.turnban').forEach(e=>e.remove())"),
    ('battle_reveal', "revealQ.length=0;document.querySelectorAll('.reveal').forEach(e=>e.remove());revealBusy=false;revealQ.push({id:S.me.hand[0].id,cap:t('{name} грає',{name:S.opp.name})});nextReveal();turnBanner(true)"),
    ('battle_settrap', "revealQ.length=0;document.querySelectorAll('.reveal,.turnban').forEach(e=>e.remove());revealBusy=false;revealQ.push({id:'BACK',cap:'⚠ '+t('{name} ставить пастку',{name:S.opp.name}),sub:t('Вона спрацює сама, коли ви виконаєте її умову.'),setTrap:1});nextReveal();await W(150);{const d=document.querySelector('.reveal'),c=d.cloneNode(true);c.style.animation='none';c.style.opacity=1;d.remove();document.body.appendChild(c)}await W(200)"),
    ('battle_trap', "revealQ.length=0;document.querySelectorAll('.reveal,.turnban').forEach(e=>e.remove());revealBusy=false;revealQ.push({id:S.me.hand[0].id,cap:'⚠ '+t('Спрацювала пастка!'),sub:t('Торкніться, щоб роздивитися'),trap:1});nextReveal();await W(150);{const d=document.querySelector('.reveal'),c=d.cloneNode(true);c.style.animation='none';c.style.opacity=1;d.remove();document.body.appendChild(c)}await W(200)"),
    ('battle_dice', "revealQ.length=0;document.querySelectorAll('.reveal,.turnban').forEach(e=>e.remove());revealBusy=false;revealQ.push({id:S.me.hand[0].id,dice:4,cap:'🎲 '+t('Випало {n}',{n:4}),sub:''});nextReveal();await W(150);{const d=document.querySelector('.reveal'),c=d.cloneNode(true);c.style.animation='none';c.style.opacity=1;d.remove();document.body.appendChild(c)}await W(200)"),
    ('battle_turn', "document.querySelectorAll('.reveal').forEach(e=>e.remove());turnBanner(true)"),
    ('battle_opp', "document.querySelectorAll('.turnban').forEach(e=>e.remove());window.__a=S.active;S.active=1-S.you;renderGame();turnBanner(false)"),
    ('battle_target', "document.querySelectorAll('.turnban').forEach(e=>e.remove());S.active=window.__a;renderGame();document.querySelectorAll('.turnban').forEach(e=>e.remove());startTarget({kind:'power',targets:[{kind:'hero',seat:S.opp.seat}]},t('Куди 1 пошкодження?'))"),
    ('battle_coach', "cancelTarget();$('coachtx').textContent=t('Я вже вмію грати')+'. '+t('Куди 1 пошкодження?');$('coach').classList.add('on')"),
    ('battle_emotes', "$('coach').classList.remove('on');emoPop()"),
    ('battle_minion', "const q=$('emopop');if(q)q.remove();minionInfo(9001)"),
    ('battle_reward', "closeOv();const rw=Object.keys(CAT.cards).find(k=>CAT.cards[k].rarity);zoom(rw,`<button>${t('Прибрати з колоди')}</button>`)"),
    ('battle_foresee', "closeOv();S.me.foresee=S.me.hand.slice(0,3).map((c,i)=>({i,id:c.id}));foreseeOv()"),
    ('battle_missed', "closeOv();S.me.foresee=null;wn('missed',{ic:ICN('hourglass2'),ttl:t('Поки вас не було'),body:'<div class=\"missed\">'+S.log.slice(-25).map(l=>'<div>'+esc(l)+'</div>').join('')+'</div>',foot:'<button onclick=\"closeOv()\">'+t('Зрозуміло')+'</button>'})"),
    ('battle_menu', "closeOv();menu()"),
    ('battle_log', "closeOv();toggleLog()"),
    ('battle_card', "toggleLog();zoom(S.me.hand[0].id)"),
    ('battle_over', "closeOv();S.phase='over';S.winner=S.you;S.score=S.score||[1,0];overOverlay()"),
    ('battle_march_won', "closeOv();S.march={siege:'won'};overOverlay()"),
    ('battle_march_on', "closeOv();S.march={siege:'on',wins:1,losses:1,need:2};S.winner=1-S.you;overOverlay()"),
    ('battle_march_aid', "closeOv();S.march={siege:'won',aid:true};S.winner=S.you;overOverlay()"),
    ('battle_realm_on', "closeOv();S.march={realm:1,siege:'on',mine:true,wins:1,losses:1,need:2};S.winner=S.you;overOverlay()"),
    ('battle_realm_lost', "closeOv();S.march={realm:1,siege:'won',mine:false};S.winner=1-S.you;overOverlay()"),
    ('battle_lose', "S.march=null;closeOv();S.winner=1-S.you;overOverlay()"),
]

INIT = """
localStorage.setItem('vb_lang', %r); localStorage.setItem('vb_coach','0'); localStorage.setItem('vb_mute','1');
localStorage.removeItem('vb_room');
window.W = ms => new Promise(r => setTimeout(r, ms));
"""
STILL = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important} .toast{display:none!important}"
BLANK = "*{color:transparent!important;-webkit-text-fill-color:transparent!important;-webkit-text-stroke-color:transparent!important;text-shadow:none!important} button img,button svg,button .pi{visibility:hidden!important}"

# ---------- збір даних зі сторінки
COLLECT = r"""
() => {
  const vw = innerWidth, vh = innerHeight, out = {plates: [], issues: [], texts: [], old: [], whole: []};
  const name = e => (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && e.className.split ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '')) + ' «' + (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 28) + '»';
  const R = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(x => +x.toFixed(2)); };
  const ov = document.getElementById('ov'), mm = document.getElementById('mm'), lg = document.getElementById('log'), mp = document.getElementById('mp');
  const root = document.querySelector('.reveal,.turnban,#coach.on,#emopop') ? document.body : lg.classList.contains('on') ? lg : ov.classList.contains('on') ? ov : mp && !mp.hidden ? mp : !mm.hidden ? mm : document.querySelector('.screen.on');
  const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    if (r.width < 3 || r.height < 3 || c.visibility === 'hidden' || +c.opacity < .05 || r.bottom <= 0 || r.top >= vh || r.right <= 0 || r.left >= vw) return false;
    for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const s = getComputedStyle(p); if (s.overflowY !== 'visible' || s.overflowX !== 'visible') { const q = p.getBoundingClientRect(); if (r.bottom <= q.top + 2 || r.top >= q.bottom - 2 || r.right <= q.left + 2 || r.left >= q.right - 2) return false; } }
    return true; };
  // повністю в зоні видимості (не прокручено за край списку)
  const full = e => { const r = e.getBoundingClientRect(); if (r.top < 0 || r.bottom > vh + 1) return false;
    for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { if (getComputedStyle(p).overflowY !== 'visible') { const q = p.getBoundingClientRect(); if (r.top < q.top - 1 || r.bottom > q.bottom + 1) return false; } }
    return true; };
  // прямокутник вмісту кнопки: літери та іконки
  const content = e => { const q = []; const w = document.createTreeWalker(e, 4); while (w.nextNode()) if (w.currentNode.nodeValue.trim()) { const g = document.createRange(); g.selectNodeContents(w.currentNode); q.push(...g.getClientRects()); }
    e.querySelectorAll('img,svg').forEach(i => i.closest('.lm-med,.wr-m') || !i.getBoundingClientRect().width || q.push(i.getBoundingClientRect())); if (!q.length) return null;
    return [Math.min(...q.map(a => a.left)), Math.min(...q.map(a => a.top)), Math.max(...q.map(a => a.right)), Math.max(...q.map(a => a.bottom))]; };
  const add = (sev, kind, e, msg) => out.issues.push({sev, kind, el: name(e), rect: R(e), msg});
  const emo = /\p{Extended_Pictographic}/u, OKEMO = /[✓✔✕✖★☆⚑♥©®™↔]/gu;
  for (const e of root.querySelectorAll('*')) {
    if (!vis(e) || e.closest('svg') && e.tagName !== 'svg') continue;
    const c = getComputedStyle(e), r = e.getBoundingClientRect();
    if (e.matches('img.ic') && e.naturalWidth && !/contain|scale-down/.test(c.objectFit) && Math.abs(Math.log(r.width / r.height * e.naturalHeight / e.naturalWidth)) > .12) add('error', 'розтягнута іконка', e, `${Math.round(r.width)}×${Math.round(r.height)} замість пропорцій ${e.naturalWidth}×${e.naturalHeight}`);
    if (e.tagName === 'IMG' && e.complete && !e.naturalWidth) add('error', 'картинка', e, 'не завантажилась: ' + e.src.split('/').pop());
    const bi = c.borderImageSource, bg = c.backgroundImage;
    const plate = bi && bi !== 'none';
    const src = plate ? bi : bg;
    if (/\/ui\/(btn_gold|btn_dark|panel)\.webp/.test(src)) out.old.push({el: name(e), rect: R(e), why: src.match(/ui\/(\w+)\.webp/)[1]});
    else if (/rgba?\(11, 14, 28/.test(c.backgroundColor) && r.width > 120) out.old.push({el: name(e), rect: R(e), why: 'синє тло'});
    const isBtn = e.tagName === 'BUTTON' || e.getAttribute('role') === 'button';
    if (plate || isBtn) out.plates.push({el: name(e), rect: R(e), full: full(e), btn: isBtn, cr: isBtn ? content(e) : null, dis: !!e.disabled, src: plate ? (bi.match(/url\("?([^"]+?)"?\)/) || [])[1] : '',
        slice: c.borderImageSlice, width: c.borderImageWidth, bw: [c.borderTopWidth, c.borderRightWidth, c.borderBottomWidth, c.borderLeftWidth].map(parseFloat),
        plateLike: plate || /url\(/.test(bg), caps: (bg.match(/url\(/g) || []).length === 3 ? parseFloat(c.backgroundSize) : 0, icon: isBtn && e.textContent.trim().length < 3});
    // вміст ширший за блок
    if (e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0 && c.display !== 'inline') {
      if (c.overflowX === 'hidden' && e.textContent.trim() && !e.matches('.mm,.mm-col,.screen,.lb-col,#lobbybody')) add(c.textOverflow === 'ellipsis' ? 'warn' : 'error', 'обрізано', e, `вміст ${e.scrollWidth}px у блоці ${e.clientWidth}px`);
      else if (/auto|scroll/.test(c.overflowX) && !e.matches('.hand,.adm-tbl,.board')) add('error', 'обрізано', e, `горизонтальна прокрутка: ${e.scrollWidth}px у ${e.clientWidth}px`);
      else if (c.overflowX === 'visible' && isBtn && e.textContent.trim().length > 2) add('error', 'вилазить', e, `напис ${e.scrollWidth}px у кнопці ${e.clientWidth}px`);
    }
    if (c.webkitLineClamp !== 'none' && e.scrollHeight > e.clientHeight + 2) add('error', 'обрізано', e, `текст не вміщується у ${c.webkitLineClamp} рядки`);
    if (e.matches('.lm-list') && e.scrollHeight > e.clientHeight + 2) add('error', 'обрізано', e, 'частина пунктів меню схована');
    // ціла картинка-пластина: кути прозорі, інакше видно чужий прямокутник
    const one = (bg.match(/url\("?([^"]+?)"?\)/g) || []); if (!plate && one.length === 1 && c.backgroundSize === '100% 100%' && e.matches('.seat,.lb-god,.lb-pack,.lb-cnt b,.fgchips span')) out.whole.push({el: name(e), rect: R(e), src: one[0].replace(/^url\("?|"?\)$/g, '')});
    // кнопка чи блок виходить за картку-вікно або екран
    const box = e.parentElement && e.parentElement.closest('.wn,.intro,.guide,.lm,.dlg,.lb-col,.mm-col,#mpcard,.mp-app');
    if (isBtn || plate) {
      const b = box ? box.getBoundingClientRect() : {left: 0, right: vw}; const cs = box ? getComputedStyle(box) : null;
      const sc = e.parentElement.closest('.tabs,.hand');
      if (!sc && !e.matches('.lm-x,.dlg-x,.wn-x,#mpx') && (r.left < b.left - 1 || r.right > b.right + 1)) add('error', 'вилазить', e, `за край вікна: ліворуч ${(r.left - b.left).toFixed(0)}px, праворуч ${(b.right - r.right).toFixed(0)}px`);
      else if (!sc && box && box.matches('.intro,.guide,.dlg') && isBtn) { const L = r.left - b.left, Q = b.right - r.right; if (e.matches('.close,.intro .btns button:only-child') && Math.abs(L - Q) > 4) add('error', 'вилазить', e, `не по центру: поля ${L.toFixed(0)} і ${Q.toFixed(0)}px`); }
    }
    if (isBtn && (r.height < 30 || r.width < 30)) add('warn', 'дотик', e, `мала зона дотику ${r.width.toFixed(0)}x${r.height.toFixed(0)}`);
    // власний текст
    const tn = [...e.childNodes].filter(n => n.nodeType === 3 && n.nodeValue.trim());
    if (tn.length) {
      const rects = []; for (const n of tn) { const g = document.createRange(); g.selectNodeContents(n); rects.push(...[...g.getClientRects()].filter(q => q.width > 1)); }
      const tx = tn.map(n => n.nodeValue).join(' ').trim();
      if (emo.test(tx.replace(OKEMO, '').replace(/[0-9#*]/g, ''))) add('error', 'емодзі', e, tx.slice(0, 40));
      if (document.documentElement.lang === 'en' || localStorage.getItem('vb_lang') === 'en') if (/[а-яіїєґ]{3,}/i.test(tx) && !/^(Українська|Русский|Адмін|УКР|РУС)/i.test(tx)) add('warn', 'переклад', e, tx.slice(0, 40));
      const lines = []; for (const q of rects) { const l = lines.find(k => Math.abs(k.t - q.top) < q.height * .6); if (l) { l.l = Math.min(l.l, q.left); l.r = Math.max(l.r, q.right); } else lines.push({t: q.top, l: q.left, r: q.right}); }
      if (!isBtn && e.children.length === 0 && lines.length >= 2 && lines.length <= 3) { const la = lines[lines.length - 1], w = Math.max(...lines.map(k => k.r - k.l)); if (la.r - la.l < w * .18 && !/\s/.test(tx.slice(-9).trim().replace(/^\S*\s/, ''))) add('warn', 'висяче слово', e, 'останній рядок — одне коротке слово'); }
      if (rects.length) { const x0 = Math.min(...rects.map(q => q.left)), y0 = Math.min(...rects.map(q => q.top)), x1 = Math.max(...rects.map(q => q.right)), y1 = Math.max(...rects.map(q => q.bottom));
        if (full(e)) out.texts.push({el: name(e), rect: [x0, y0, x1 - x0, y1 - y0], color: c.webkitTextFillColor || c.color, size: parseFloat(c.fontSize), dis: !!e.closest(':disabled,.off,.mute')}); }
    }
  }
  // комірки й рядки: між вмістом і лінією-розділювачем чи рамкою має бути повітря, під сіткою — відступ до наступного блока
  const u1 = Math.min(innerWidth, 470) / 100;
  for (const e of root.querySelectorAll('.pgrid div,.wr,.lm-row,.qrow,.hrow,.seat,.adm-tiles div')) { if (!vis(e) || !full(e)) continue; const q = content(e), r = e.getBoundingClientRect(); if (!q) continue;
    const L = q[0] - r.left, Q = r.right - q[2], T = q[1] - r.top, B = r.bottom - q[3], row = !e.closest('.pgrid'), m = row ? 0 : 1.3 * u1;
    if (L < m || Q < m || T < (row ? 0 : .8 * u1) || B < (row ? 0 : .8 * u1)) add('error', 'тісно', e, `до ліній: ліворуч ${L.toFixed(1)}, праворуч ${Q.toFixed(1)}, вгорі ${T.toFixed(1)}, внизу ${B.toFixed(1)}px`); }
  for (const g of root.querySelectorAll('.pgrid')) { const n = g.nextElementSibling; if (n && vis(n) && full(g)) { const d = n.getBoundingClientRect().top - g.getBoundingClientRect().bottom; if (d < 1.4 * u1) add('error', 'тісно', g, `до наступного блока ${d.toFixed(1)}px`); } }
  // картка на карті не заходить під верхню панель (герб картки виступає вгору на 14px)
  { const c = document.querySelector('#mpcard.on'), m = document.getElementById('mpmap'); if (c && m && c.getBoundingClientRect().top - 14 < m.getBoundingClientRect().top) add('error', 'під панеллю', c, `верх вікна на ${(m.getBoundingClientRect().top - c.getBoundingClientRect().top + 14).toFixed(0)}px під верхньою панеллю`); }
  // у лобі рядок-плашка — це гравець: їх не більше двох
  { const p = [...document.querySelectorAll('#s-lobby .seat')].filter(vis); if (p.length > 2) add('error', 'зайвий рядок', p[0], `плашок гравців ${p.length}, а гравців двоє`); }
  // текст стоїть посередині намальованої плашки (у bar_player.webp рамка зсунута вниз: середина на 54% висоти), порожній підпис не лишає плями
  for (const p of document.querySelectorAll('#s-lobby .seat')) { if (!vis(p) || !full(p)) continue; const r = p.getBoundingClientRect(), n = p.querySelector('.nm').getBoundingClientRect(), d = n.top + n.height / 2 - r.top - r.height * (/bar_player/.test(getComputedStyle(p).backgroundImage) ? .539 : .49);
    if (Math.abs(d) > 1.2) add('error', 'не по центру', p, `текст на ${d.toFixed(1)}px від середини плашки`);
    const s = p.querySelector('.st'); if (s && vis(s) && !s.textContent.trim()) add('error', 'порожній підпис', p, 'видно пляму без тексту'); }
  // хвостики літер (у, р, ф, ц, g) не зрізані блоком із overflow:hidden
  for (const e of root.querySelectorAll('*')) { const c = getComputedStyle(e); if (c.overflowY !== 'hidden' || !vis(e) || !full(e)) continue;
    const n = [...e.childNodes].filter(k => k.nodeType === 3 && /[урфцщдgjpqy]/i.test(k.nodeValue)).pop(); if (!n || e.scrollHeight > e.clientHeight * 1.6) continue;
    const g = document.createRange(); g.selectNodeContents(n); const q = [...g.getClientRects()].pop(); if (!q) continue;
    const cut = q.bottom - (e.getBoundingClientRect().bottom - parseFloat(c.borderBottomWidth)); if (cut > parseFloat(c.fontSize) * .06) add('error', 'хвостики', e, `низ літер зрізано на ${cut.toFixed(1)}px`); }
  // бій: панелі, поле й середня смуга на одній осі; підказка цілі не закриває чисел істот і кнопок
  if (root.id === 'game' || root === document.body) { const ax = [...document.querySelectorAll('#game .hero,#game .board,#game .mid')].filter(vis).map(e => { const r = e.getBoundingClientRect(); return [e, r.left + r.width / 2]; });
    for (const [e, x] of ax) if (Math.abs(x - vw / 2) > 4) add('error', 'зсув', e, `середина на ${(x - vw / 2).toFixed(0)}px від середини екрана`); }
  for (const p of document.querySelectorAll('#banner.on span,#cancelbtn.on')) { const a = p.getBoundingClientRect(); for (const e of document.querySelectorAll('#game .mn,#game .hero')) { const b = e.getBoundingClientRect(); if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 3 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 8) { add('error', 'закриває', p, 'лежить поверх ' + name(e)); break; } } }
  { const i = ov.querySelector(':scope>.minfo'), b = ov.querySelector(':scope>.btns'); if (root === ov && i && b && i.getBoundingClientRect().bottom > b.getBoundingClientRect().top + 1) add('error', 'накладання', b, 'кнопки лежать на описі істоти'); }
  // велика карта й кнопки під нею повністю на екрані
  if (root === ov) for (const e of ov.querySelectorAll(':scope>img.big,:scope>.foilc,:scope>.btns,:scope>.minfo')) { const r = e.getBoundingClientRect(); if (r.top < -1 || r.bottom > vh + 1 || r.left < -1 || r.right > vw + 1) add('error', 'за екраном', e, `вгорі ${r.top.toFixed(0)}, внизу ${(vh - r.bottom).toFixed(0)}`); }
  // сусідні кнопки не перекриваються
  const bs = [...root.querySelectorAll('button,.mull .hc')].filter(vis);
  for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) { if (bs[i].contains(bs[j]) || bs[j].contains(bs[i]) || !!bs[i].closest('#emopop,#coach') !== !!bs[j].closest('#emopop,#coach')) continue;   // спливні панелі навмисно лежать поверх поля
    const a = bs[i].getBoundingClientRect(), b = bs[j].getBoundingClientRect();
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); if (w > 3 && h > 3 && full(bs[i]) && full(bs[j])) add('error', 'накладання', bs[j], 'перекриває ' + name(bs[i])); }
  return out;
}
"""

def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return float(c @ [.2126, .7152, .0722])

_asset = {}
def asset(url):
    p = os.path.join(STATIC, re.sub(r'^.*?/static/', '', url.split('?')[0]))
    if p not in _asset:
        _asset[p] = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED) if os.path.exists(p) else None
    return _asset[p]

def four(s):
    v = [float(x) for x in re.findall(r'[\d.]+', s.replace('fill', ''))]
    return [v[0], v[1 % len(v)], v[2 % len(v)] if len(v) > 2 else v[0], v[3] if len(v) > 3 else v[1 % len(v)]] if v else [0] * 4

def widths(p):
    """видимі товщини border-image у css-px: top,right,bottom,left"""
    v = four(p['width'])
    return v if 'px' in p['width'] else [a * b for a, b in zip(v, p['bw'])]

def line_at(prof_img, pos, axis, dpr):
    """Чи є біля pos рівна лінія через усю середину (щілина між частинами 9-slice)?"""
    g = prof_img if axis == 0 else prof_img.T
    n = g.shape[0]; best = 0
    for y in range(max(2, int(pos) - 2), min(n - 2, int(pos) + 3)):
        for k in (1, 2):
            if y - k < 0 or y + k >= n: continue
            d = g[y] - (g[y - k] + g[y + k]) / 2
            s = np.sign(np.median(d)); frac = np.mean(d * s > 2.5)
            # злам має бути саме лінією: сусідні рядки схожі між собою
            side = np.median(np.abs(g[y - k] - g[y + k]))
            if frac > .8 and abs(np.median(d)) > max(4, side * 1.2): best = max(best, abs(float(np.median(d))))
    return best

def cv_checks(d, shown, blank, dpr):
    iss = []
    gs, gb = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32) for x in (shown, blank))
    diff = cv2.absdiff(shown, blank).max(2) > 28
    H, Wd = gs.shape
    def crop(a, r, inset=0):
        x, y, w, h = [v * dpr for v in r]
        return a[max(0, round(y + inset)):min(H, round(y + h - inset)), max(0, round(x + inset)):min(Wd, round(x + w - inset))]
    add = lambda sev, kind, p, msg: iss.append(dict(sev=sev, kind=kind, el=p['el'], rect=p['rect'], msg=msg))
    for p in d['whole']:
        z = asset(p['src'])
        if z is not None and (z.shape[2] < 4 or z[[0, 0, -1, -1], [0, -1, 0, -1], 3].max() > 40): add('error', 'тло рамки', p, 'у картинки непрозорі кути: видно прямокутник навколо рамки')
    for p in d['plates']:
        x, y, w, h = p['rect']
        if not p['full'] or w < 40 or h < 22: continue
        a = crop(gb, p['rect'])
        if a.size == 0: continue
        if p['src']:
            wt, wr, wb, wl = widths(p)
            A = asset(p['src'])
            # 1. шви 9-slice
            if h < 400:
                mid = a[:, round((wl + 4) * dpr):max(round((w - wr - 4) * dpr), round((wl + 4) * dpr) + 1)]
                if mid.shape[1] > 20:
                    s = max(line_at(mid, wt * dpr, 0, dpr), line_at(mid, (h - wb) * dpr, 0, dpr))
                    if s: add('error', 'шов', p, f'горизонтальна лінія на стику частин пластини (сила {s:.0f})')
                midv = a[round((wt + 2) * dpr):round((h - wb - 2) * dpr)]
                if midv.shape[0] > 8:
                    s = max(line_at(midv, wl * dpr, 1, dpr), line_at(midv, (w - wr) * dpr, 1, dpr))
                    if s: add('error', 'шов', p, f'вертикальна лінія на стику частин пластини (сила {s:.0f})')
            if A is not None:
                ah, aw = A.shape[:2]; st, sr, sb, sl = four(p['slice'])
                # 2. навколо рамки в картинці лишилось непрозоре тло
                if A.ndim == 2 or A.shape[2] == 3 or min(A[1, 1, 3], A[1, -2, 3], A[-2, 1, 3], A[-2, -2, 3]) > 250:
                    add('error', 'тло рамки', p, 'у картинки пластини непрозорі кути: видно прямокутник навколо рамки')
                # 3. середина розтягнута вшир
                sx = (w - wl - wr) / max(1, aw - sl - sr); sy = h / ah
                if sx / sy > 3.2 and w > 120: add('warn', 'розтяг', p, f'середина пластини розтягнута в {sx / sy:.1f} раза ширше, ніж увись')
        elif p['caps']:       # пластина з трьох картинок: перевіряємо стики країв із серединою
            midv = a[round(h * .2 * dpr):round(h * .8 * dpr)]; s = max(line_at(midv, p['caps'] * dpr, 1, dpr), line_at(midv, (w - p['caps']) * dpr, 1, dpr))
            if s: add('error', 'шов', p, f'вертикальна лінія на стику краю й середини (сила {s:.0f})')
        # 4. напис занадто близько до рамки: межі літер беремо з різниці знімків, лінію рамки шукаємо на порожній пластині
        if p['btn'] and p['plateLike'] and not p['icon']:
            m = crop(diff, p['rect']).copy()
            if not p['cr']: continue
            c0, c1, c2, c3 = [int(round(v * dpr)) for v in (p['cr'][0] - x - 1, p['cr'][1] - y - 1, p['cr'][2] - x + 1, p['cr'][3] - y + 1)]
            keep = np.zeros_like(m); keep[max(0, c1):max(0, c3), max(0, c0):max(0, c2)] = True; m &= keep      # лише літери й іконки, не тремтіння самої пластини
            ys, xs = np.where(m)
            if len(xs) < 12: continue
            l, r_, t, b = np.percentile(xs, .3) / dpr, (m.shape[1] - 1 - np.percentile(xs, 99.7)) / dpr, np.percentile(ys, .3) / dpr, (m.shape[0] - 1 - np.percentile(ys, 99.7)) / dpr
            # орнамент під літерами: на порожній пластині в межах напису не має бути золотих гілочок
            if p['caps']:
                o = round(2 * dpr); z = crop(blank, p['rect'])[max(0, c1):c3, max(0, c0 - o):c2 + o].astype(int)
                if z.size and np.median(z.max(2)) < 110:
                    g = (z[..., 2] - z[..., 0] > 45) & (z[..., 1] - z[..., 0] > 22) & (z[..., 2] > 105); e = max(4, g.shape[1] // 4); k = int(g[:, :e].sum() + g[:, -e:].sum()) / dpr ** 2
                    if k > 5: add('error', 'орнамент', p, f'напис лягає на гілочки пластини ({k:.0f}px²)')
            band = a[int(a.shape[0] * .3):int(a.shape[0] * .7)]
            gx = np.median(np.abs(np.diff(cv2.GaussianBlur(band, (3, 3), 0), axis=1)), axis=0); lim = int(min(34 * dpr, gx.size * .3))
            fl = max([i for i in range(lim) if gx[i] > 12 / max(1, dpr * .7)] or [0]) / dpr
            fr = max([i for i in range(lim) if gx[-1 - i] > 12 / max(1, dpr * .7)] or [0]) / dpr
            need = 4
            if l < fl + need or r_ < fr + need:
                add('error', 'відступ', p, f'до рамки: ліворуч {l - fl:.0f}px, праворуч {r_ - fr:.0f}px (треба ≥{need})')
            elif min(l, r_) < 8: add('error', 'відступ', p, f'до краю кнопки {min(l, r_):.0f}px')
            if min(t, b) < 3: add('error', 'відступ', p, f'до верху/низу {min(t, b):.0f}px')
    # 5. контраст тексту з реальним тлом
    for q in d['texts']:
        c = [float(v) for v in re.findall(r'[\d.]+', q['color'])]
        if len(c) < 3 or (len(c) > 3 and c[3] < .3): continue
        z = crop(blank, q['rect'])
        if z.size < 30: continue
        bgc = np.median(z.reshape(-1, 3), 0)[::-1]
        A, B = lum(c[:3]), lum(bgc); k = (max(A, B) + .05) / (min(A, B) + .05)
        if k < (2 if q['dis'] else 3): iss.append(dict(sev='warn', kind='контраст', el=q['el'], rect=q['rect'], msg=f'контраст {k:.1f}:1'))
    return iss

def mark(img, issues, dpr):
    o = img.copy(); col = dict(error=(40, 40, 255), known=(40, 40, 255), warn=(0, 190, 255), old=(255, 140, 0))
    for i in issues:
        x, y, w, h = [int(v * dpr) for v in i['rect']]
        cv2.rectangle(o, (x, y), (x + w, y + h), col[i['sev']], max(1, int(dpr * 1.5)))
    return o

def sheet(items, path, hh=620):
    if not items: return
    ims = []
    for nm, p in items:
        i = cv2.imdecode(np.fromfile(p, np.uint8), 1); i = cv2.resize(i, (int(i.shape[1] * hh / i.shape[0]), hh), interpolation=cv2.INTER_AREA)
        i = cv2.copyMakeBorder(i, 24, 4, 4, 4, cv2.BORDER_CONSTANT, value=(60, 60, 60)); cv2.putText(i, nm, (6, 17), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); ims.append(i)
    n = max(1, 2200 // ims[0].shape[1]); rows = []
    for k in range(0, len(ims), n):
        r = np.hstack(ims[k:k + n]); rows.append(cv2.copyMakeBorder(r, 0, 0, 0, max(0, ims[0].shape[1] * min(n, len(ims)) - r.shape[1]), cv2.BORDER_CONSTANT))
    cv2.imencode('.jpg', np.vstack(rows), [1, 82])[1].tofile(path)

def veteran(db, uid):
    """П'ять зіграних партій: «Похід» відкрито."""
    con = sqlite3.connect(db, timeout=10)
    cols = [r[1] for r in con.execute('PRAGMA table_info(games)')]
    for i in range(5):
        v = {'p0': uid, 'p1': 'bot', 'ts': 1765000000 + i}
        v = {k: x for k, x in v.items() if k in cols}
        con.execute(f"INSERT INTO games({','.join(v)}) VALUES ({','.join('?' * len(v))})", list(v.values()))
    con.commit(); con.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quick', action='store_true'); ap.add_argument('--only', default=''); ap.add_argument('--sizes', default=''); ap.add_argument('--langs', default='')
    ap.add_argument('--out', default=OUT); ap.add_argument('--hash', action='store_true')
    a = ap.parse_args()
    if a.hash: print(ui_hash()); return 0
    combos = [tuple(c.split(':')) for c in QUICK] if a.quick else [(s, l) for s in (a.sizes.split(',') if a.sizes else SIZES) for l in (a.langs.split(',') if a.langs else ['uk', 'en', 'ru'])]
    only = [x for x in a.only.split(',') if x]
    full_run = not (a.quick or a.only or a.sizes or a.langs)
    with socket.socket() as k:         # чужий сервер на цьому порту: перевірили б не ту гру
        if k.connect_ex(('127.0.0.1', PORT)) == 0: raise SystemExit(f'порт {PORT} зайнятий: дочекайся або задай VB_UI_PORT')
    h0 = ui_hash()
    shutil.rmtree(a.out, ignore_errors=True); os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='vb_ui_')
    env = dict(os.environ, VB_MARCH='1', VB_REALM='1', ALLOW_DEV='1', VB_GUESTS='1', PYTHONUTF8='1', VB_DB=os.path.join(tmp, 'ui.sqlite'))
    srv = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'server:app', '--host', '127.0.0.1', '--port', str(PORT), '--log-level', 'warning'], cwd=os.path.join(ROOT, 'online'), env=env)
    allr, cons, shots, skipped = [], [], {}, []
    try:
        for _ in range(60):
            try: urllib.request.urlopen(f'http://127.0.0.1:{PORT}/config.json', timeout=1); break
            except Exception: time.sleep(.5)
        else: raise SystemExit('тестовий сервер не піднявся')
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for n, (size, lang) in enumerate(combos):
                w, h, dpr = size.split('x'); w, h, dpr = int(w), int(h), float(dpr); tag = f'{w}x{h}_{lang}'
                cx = br.new_context(viewport=dict(width=w, height=h), device_scale_factor=dpr, has_touch=w < 700); cx.add_init_script(INIT % lang)
                pg = cx.new_page()
                pg.on('pageerror', lambda e, tag=tag: cons.append(f'{tag}: {e}'))
                pg.on('response', lambda r, tag=tag: r.status >= 400 and cons.append(f'{tag}: {r.status} {r.url.split("?")[0]}'))
                pg.on('dialog', lambda dl: dl.accept())
                pg.goto(f'http://127.0.0.1:{PORT}/?dev=UiTest{n}', wait_until='load')
                pg.wait_for_function('typeof L !== "undefined" && L && CAT && PROF', timeout=20000)
                veteran(os.path.join(tmp, 'ui.sqlite'), f'dev_UiTest{n}')
                pg.evaluate('document.fonts.ready'); pg.evaluate("HTMLMediaElement.prototype.play=function(){this.pause();return Promise.resolve()};document.querySelectorAll('video').forEach(v=>{v.autoplay=false;v.pause()})"); pg.add_style_tag(content=STILL)
                for nm, js in SCREENS:
                    try: pg.evaluate('async()=>{' + js + '}')
                    except Exception as e:
                        skipped.append(f'{tag}/{nm}: {str(e).splitlines()[0][:160]}'); continue
                    if only and not any(nm.startswith(o) for o in only): continue
                    try: pg.evaluate("async()=>{await W(120);await Promise.race([Promise.all([...document.images].filter(i=>{const r=i.getBoundingClientRect();return !i.complete&&(i.loading!=='lazy'||r.bottom>0&&r.top<innerHeight)}).map(i=>new Promise(r=>i.onload=i.onerror=r))),W(2500)]);if(typeof lbFit==='function'){lbFit();if($('ov').classList.contains('on'))wnFit();heroFit()}await W(60)}")
                    except Exception: pass
                    sh = cv2.imdecode(np.frombuffer(pg.screenshot(), np.uint8), 1)
                    d = pg.evaluate(COLLECT)
                    st = pg.add_style_tag(content=BLANK); bl = cv2.imdecode(np.frombuffer(pg.screenshot(), np.uint8), 1); st.evaluate('e=>e.remove()')
                    iss = d['issues'] + cv_checks(d, sh, bl, dpr)
                    if d['old']:
                        iss.append(dict(sev='error', kind='старий стиль', el=f"{len(d['old'])} ел.: " + ', '.join(sorted({o['why'] for o in d['old']})), rect=d['old'][0]['rect'], msg=d['old'][0]['el']))
                    for i in iss: i.update(screen=nm, at=tag)
                    allr += iss
                    p = os.path.join(a.out, f'{nm}__{tag}.jpg'); cv2.imencode('.jpg', mark(sh, iss, dpr), [1, 88])[1].tofile(p)
                    raw = os.path.join(a.out, 'raw'); os.makedirs(raw, exist_ok=True); q = os.path.join(raw, f'{nm}__{tag}.png'); cv2.imencode('.png', sh)[1].tofile(q)
                    shots.setdefault(tag, []).append((nm, q))
                cx.close()
                print(f'[{n + 1}/{len(combos)}] {tag}: помилок {sum(i["sev"] == "error" and i["at"] == tag for i in allr)}', flush=True)
            br.close()
    finally:
        srv.terminate(); srv.wait(10); shutil.rmtree(tmp, ignore_errors=True)
    for tag, it in shots.items(): sheet(it, os.path.join(a.out, f'sheet_{tag}.jpg'))
    known = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'known_issues.json'), encoding='utf-8'))['screens']
    for i in allr:
        if i['sev'] == 'error' and any(i['screen'].startswith(k) for k in known): i['sev'] = 'known'
    # однакова вада в різних мовах і розмірах — один рядок
    grp = {}
    for i in allr:
        g = re.sub(r'«.*', '', i['el']) if i['sev'] != 'old' else ''
        x = grp.setdefault((i['sev'], i['kind'], i['screen'], g), dict(i, n=0, ats=set())); x['n'] += 1; x['ats'].add(i['at'])
    cnt = {s: sum(i['sev'] == s for i in allr) for s in ('error', 'warn', 'old', 'known')}
    cnt['error'] += len(cons) + len(skipped)
    rep = dict(hash=h0, full=full_run, time=time.strftime('%Y-%m-%d %H:%M'), counts=cnt, console=cons, skipped=skipped, issues=allr)
    json.dump(rep, open(os.path.join(a.out, 'report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L = [f"# Перевірка інтерфейсу {rep['time']}", f"Версія `{h0}` · {'повна' if full_run else 'часткова'} · помилок **{cnt['error']}**, зауважень {cnt['warn']}, екранів зі старим стилем {len({i['screen'] for i in allr if i['sev'] == 'old'})}", '']
    for s, ttl in (('error', 'Помилки (блокують)'), ('known', 'Відомі: вікна, що чекають нового дизайну (не блокують)'), ('warn', 'Зауваження'), ('old', 'Старий стиль')):
        L += [f'## {ttl}', '| Екран | Вада | Елемент | Деталі | Де |', '|---|---|---|---|---|'] + [f"| {x['screen']} | {x['kind']} | {x['el'].replace('|', '/')} | {x['msg'].replace('|', '/')} | {x['n']}× {', '.join(sorted(x['ats'])[:3])} |" for k, x in sorted(grp.items(), key=lambda z: (z[0][2], z[0][1])) if k[0] == s] + ['']
    if cons: L += ['## Консоль і мережа'] + [f'- {c}' for c in sorted(set(cons))]
    if skipped: L += ['## Не вдалося відкрити'] + [f'- {c}' for c in skipped]
    open(os.path.join(a.out, 'report.md'), 'w', encoding='utf-8').write('\n'.join(L))
    print(f"помилок {cnt['error']}, зауважень {cnt['warn']}, відомих {cnt['known']}, старий стиль {cnt['old']} → {a.out}")
    return 1 if cnt['error'] else 0

if __name__ == '__main__': sys.exit(main())
