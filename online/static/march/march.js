// «Війна за землі»: карта поверх гри. Вигляд — схвалений прототип assets/territory_map, правила й дані — сервер.
// Дві карти: «Похід» (своя, online/march.py) і спільний край (R = true: інші гравці, карта росте, online/realm.py).
// Завантажується лише тоді, коли гравець відкриває карту або приходить на заклик друга (marchLoad в index.html).
// Назовні видно тільки MP; решта всередині, щоб не перекрити функцій гри (act, zoom, S, L…).
window.MP = (() => {
'use strict';
const V = '?v=' + ASSET_V, IMG = n => `/static/march/img/${n}.webp${V}`, el = i => document.getElementById(i);
const SWORDS = LBI('i_swords'), EM = g => LBI('em_' + GOD_SLUG[g]);
// тло медальйона під емблемою бога
const GC = {'Аурелія': '#f4ead2', 'Мортесса': '#2c4a68', 'Ферон': '#e2d9ba', 'Селестор': '#eae2ec', 'Каліксар': '#efe0c4'};
const KIND = {capital: () => t('Столиця'), home: () => t('Рідна земля'), wild: () => t('Дика земля'), land: () => t('Твоя ділянка'), treasury: () => t('Скарбниця володінь'), shrine: () => t('Святилище'), crater: () => t('Кратер шостої іскри')};
const BOT = [() => t('легкий бот'), () => t('простий бот'), () => t('сильний бот')];
const lands = n => tn(['{n} ділянка', '{n} ділянки', '{n} ділянок'], n);
const wins = n => tn(['{n} перемога', '{n} перемоги', '{n} перемог'], n);

// ---------- розмітка й вигляд
const CSS = `
#mp{position:fixed;inset:0;z-index:16;background:#101b19;color:#F1E5CA;font:16px/1.3 var(--f-text);display:flex;justify-content:center;user-select:none;-webkit-user-select:none}
#mp[hidden]{display:none}#mp *{box-sizing:border-box}
#mp .mp-app{height:100%;width:100%;max-width:1100px;display:flex;flex-direction:column;position:relative}
#mp button{font:inherit;color:inherit;background:none;border:0;border-radius:0;box-shadow:none;text-shadow:none;margin:0;padding:0;min-height:0;min-width:0;cursor:pointer;letter-spacing:normal}
#mp button:focus-visible{outline:2px solid #F1E5CA;outline-offset:2px}
#mp .pl{position:relative;isolation:isolate;display:flex;align-items:center}
#mp .pl>i:not(.mp-em){position:absolute;inset:0;z-index:-1;--cw:calc(var(--h)*var(--cr,.335));background:var(--l) 0 0/var(--cw) 100% no-repeat,var(--r) 100% 0/var(--cw) 100% no-repeat,var(--m) 50% 0/calc(100% - 2*var(--cw) + var(--h)*.31) 100% no-repeat}
#mp .off{--l:url(${PLT('tab_off_l')});--m:url(${PLT('tab_off_m')});--r:url(${PLT('tab_off_r')})}
#mp .mp-top,#mp .mp-bot{position:relative;z-index:3;flex:none;background:#0e1b1a url(${LBI('foot_stone')}) center/auto 100%}
#mp .mp-top{padding:calc(10px + env(safe-area-inset-top)) 8px 12px;box-shadow:0 4px 12px #0009;border-bottom:1px solid #B08A4E}
#mp .mp-bot{padding:20px 8px calc(14px + env(safe-area-inset-bottom))}
#mp .mp-bot:before{content:"";position:absolute;left:0;right:0;top:-3px;height:18px;background:url(${LBI('foot_orn')}) center/100% 100%}
#mp .mp-row{display:flex;gap:5px;max-width:720px;margin:auto}
#mp .mp-row>*{flex:1 1 auto;--h:42px;height:42px;padding:0 10px;gap:5px;justify-content:center}
#mp .mp-bot .mp-row>*{--h:48px;height:48px;padding:0 12px}
#mp .mp-row img,#mp .mp-row svg{height:21px;width:auto;flex:none}#mp .mp-row span{white-space:nowrap;font-weight:700;font-size:15px}
#mp .mp-em{position:relative;flex:none;width:27px;height:27px;border-radius:50%;background:var(--gc);border:1.5px solid #B08A4E;display:grid;place-items:center}#mp .mp-row .mp-em img{height:18px;max-width:18px;object-fit:contain}
#mp .mp-dot{position:absolute;right:4px;top:-3px;width:13px;height:13px;transform:rotate(45deg);background:#d9a441;border:2px solid #30231C}
#mp .mp-map{flex:1;position:relative;min-height:0;background:#f8d8b6 url(${PLT('parchment')});background-blend-mode:multiply;overflow:hidden}
#mp canvas{position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:grab}#mp canvas:active{cursor:grabbing}
#mp .mp-rb{position:absolute;right:12px;bottom:14px;width:58px;height:58px;background:url(${PLT('med_0')}) center/100%;display:grid;place-items:center;z-index:2}#mp .mp-rb img{height:38px;margin-bottom:5px}#mp #mpwhole{bottom:80px}
#mp #mpfar{display:flex;gap:5px;max-width:720px;margin:6px auto -6px}#mp #mpfar[hidden]{display:none}
#mp .mp-god{flex:1 1 0;min-width:0;height:44px;padding:0;background:none;border:0;display:flex;align-items:center;justify-content:center;gap:5px;color:#F1E5CA;font-size:15px}#mp .mp-god b{font-weight:700}
#mp .mp-god i{flex:none;width:30px;height:30px;border-radius:50%;background:var(--gc);border:1.5px solid #B08A4E;display:grid;place-items:center}#mp .mp-god img{width:20px;height:20px;object-fit:contain}
#mp .mp-god svg{flex:none;width:17px;height:17px}#mp .mp-god path{fill:#e3bf7c}
#mp #mpsiege{position:absolute;left:10px;bottom:14px;z-index:2;--h:44px;height:44px;padding:0 13px;gap:7px;font-weight:700;font-size:15px;white-space:nowrap}#mp #mpsiege img{height:24px}#mp #mpsiege[hidden]{display:none}
#mp #mpcard{display:flex;flex-direction:column;max-height:calc(100% - 26px);position:absolute;left:8px;right:8px;bottom:8px;max-width:520px;margin:auto;z-index:4;color:#30231C;transform:translateY(115%);transition:transform .28s ease-out,visibility .28s;visibility:hidden}
#mp #mpcard.on{transform:none;visibility:visible}@media(max-width:1000px){#mp .mp-map:has(#mpcard.on)>:is(.mp-rb,#mpsiege){visibility:hidden}}@media(prefers-reduced-motion:reduce){#mp #mpcard{transition:none}}
#mp .mp-bg{position:absolute;inset:10px;background:url(${IMG('c_paper')}) center/100% 100%;box-shadow:0 8px 26px #000b}
#mp .mp-fr{isolation:isolate;--k:40px;--e:17.5px;position:absolute;inset:0;pointer-events:none;background:url(${IMG('c_tl')}) 0 0/var(--k) var(--k) no-repeat,url(${IMG('c_tr')}) 100% 0/var(--k) var(--k) no-repeat,url(${IMG('c_bl')}) 0 100%/var(--k) var(--k) no-repeat,url(${IMG('c_br')}) 100% 100%/var(--k) var(--k) no-repeat}
#mp .mp-fr:before{content:"";position:absolute;inset:0;z-index:-1;background:url(${IMG('c_t')}) 50% 0/calc(100% - 70px) var(--e) no-repeat,url(${IMG('c_b')}) 50% 100%/calc(100% - 70px) var(--e) no-repeat,url(${IMG('c_l')}) 0 50%/var(--e) calc(100% - 70px) no-repeat,url(${IMG('c_r')}) 100% 50%/var(--e) calc(100% - 70px) no-repeat}
#mp #mpcrest{position:absolute;left:50%;top:-14px;width:154px;height:56px;margin-left:-77px;background:url(${IMG('c_crest')}) center/100% 100%;display:grid;place-items:center}
#mp #mpcrest:before{content:"";grid-area:1/1;width:31px;height:35px;background:var(--gc,#1b2a26);clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%)}#mp #mpcrest img{position:relative;grid-area:1/1;height:23px;max-width:24px;object-fit:contain}
#mp .mp-stud{position:absolute;left:50%;bottom:-4px;width:28px;height:28px;margin-left:-14px;background:url(${IMG('c_stud')}) center/100% 100%}
#mp #mpin{position:relative;padding:44px 27px 29px;text-align:center}
#mp h2{font:700 25px/1.1 var(--f-title,'Cormorant SC'),serif;color:#300201;padding:0 36px;margin:0;text-shadow:none;letter-spacing:normal;text-transform:none}
#mp .sub{margin-top:3px;font-size:16px;text-wrap:balance}
#mp .rule{height:22px;margin:7px 0 8px;background:url(${IMG('c_rule')}) center/100% auto no-repeat}
#mp dl{display:grid;grid-template-columns:1fr 1fr;gap:9px 10px;margin:0 0 13px;text-align:left}#mp dl>div{display:grid;grid-template-columns:38px 1fr;column-gap:8px;align-items:center;min-width:0}#mp dl>.w{grid-column:1/-1}
#mp dl img{grid-row:1/3;width:38px}#mp dt{color:#6b5138;font-size:14px;line-height:1.15;align-self:end}#mp dd{font-weight:700;margin:0;line-height:1.15;align-self:start}
#mp #mpx{position:absolute;right:16px;top:16px;width:44px;height:44px;background:url(${IMG('c_x')}) center/36px no-repeat;z-index:2}
#mp .bt{--cr:.5;--l:url(${IMG('c_go_l')});--m:url(${IMG('c_go_m')});--r:url(${IMG('c_go_r')});--h:54px;height:54px;width:100%;justify-content:center;font-weight:700;font-size:19px;color:#101716;padding:0 22px;line-height:1.1}
#mp .bt.gray{--l:url(${IMG('c_no_l')});--m:url(${IMG('c_no_m')});--r:url(${IMG('c_no_r')});--h:48px;height:48px;color:#f1e5ca;font-size:16px}#mp .bt:disabled{cursor:default;color:#e4e0d7;opacity:1;filter:none}
#mp .two{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}#mp .two .bt{padding:0 12px}#mp .bt+.bt{margin-top:8px}#mp .two .bt+.bt{margin:0}
#mp .sc{max-height:min(52vh,420px);min-height:80px;overflow:auto;text-align:left;margin:0 -6px 10px;padding:0 6px 20px;-webkit-mask-image:linear-gradient(#000 calc(100% - 24px),#0000);mask-image:linear-gradient(#000 calc(100% - 24px),#0000)}#mp #mpin:has(.sc){min-height:0;display:flex;flex-direction:column}#mp #mpin:has(.sc)>:not(.sc){flex:none}#mp .sc p{margin:0 0 9px;line-height:1.35}#mp .sc b{color:#300201}
#mp .it{display:grid;grid-template-columns:40px 1fr;gap:10px;align-items:start;margin-bottom:10px}#mp .it img{width:40px;max-height:44px;object-fit:contain}#mp .it p{margin:0}
#mp .pips{display:flex;justify-content:center;gap:9px;margin:2px 0 12px}#mp .pips i{width:16px;height:16px;transform:rotate(45deg);border:2px solid #6b4a20}#mp .pips .w{background:#d9a441}#mp .pips .l{background:#1b2322}#mp .pips s{width:10px}
#mp .mp-load{position:absolute;inset:0;display:grid;place-items:center;text-align:center;padding:30px;color:#30231C;font-size:18px;font-weight:700;z-index:1}#mp .mp-load[hidden]{display:none}`;
const HTML = `<div class="mp-app"><div class="mp-top"><div class="mp-row" id="mptop"></div><div id="mpfar" hidden></div></div>
<div class="mp-map" id="mpmap"><canvas id="mpc"></canvas><div class="mp-load" id="mpload"></div><button id="mpsiege" class="pl off" hidden></button>
<button class="mp-rb" id="mpwhole"><svg width="28" height="28" viewBox="0 0 28 28" fill="none" stroke="#e3bf7c" stroke-width="2.4"><path d="M3 10V3h7M18 3h7v7M25 18v7h-7M10 25H3v-7"/><path d="M14 9l4.500 2.600v5.200L14 19.400l-4.500-2.600v-5.200z" fill="#B08A4E55"/></svg></button><button class="mp-rb" id="mphome"><img src="${IMG('cap_white_1')}" alt=""></button>
<section id="mpcard" aria-live="polite"><div class="mp-bg"></div><div class="mp-fr"></div><div id="mpcrest"></div><i class="mp-stud"></i><button id="mpx"></button><div id="mpin"></div></section></div>
<div class="mp-bot"><div class="mp-row" id="mpbot"></div></div></div>`;

// ---------- дані
let R = false, M = null, on = false, wait = '', view = null, sel = null, ready = false, shown = false, C = new Map(), all = [], own = [], cap = null, tier = 1, first = true, siegeWas = '';
const CW = 118, SZ = CW / Math.sqrt(3), SQ = .8, RY = 1.5 * SZ * SQ, CX = 800, CY = 580, TW = 1600, TH = 1160, MINE = '#0f9c92';
const DECO = {'5,-4': 'volcano', '2,-5': 'crystal', '-3,-1': 'mushroom', '4,0': 'swamp', '-4,3': 'dragon', '1,3': 'dragon', '-2,4': 'volcano'};
const ED = [[1, 0], [0, 1], [-1, 1], [-1, 0], [0, -1], [1, -1]], key = (q, r) => q + ',' + r;
const nb = c => ED.map(d => C.get(key(c.q + d[0], c.r + d[1]))).filter(Boolean), isHome = c => c && (c.kind === 'capital' || c.kind === 'home');
const st = () => M && M.state, sieges = () => R ? st().sieges : st().siege ? [st().siege] : [], siegeAt = c => sieges().find(s => c.q === s.q && c.r === s.r) || null;
const foeOf = id => st().players[id] || {}, COL = ['#a8323a', '#7148ad', '#c06a14', '#2f62b5', '#a23478', '#6d7419', '#7d5230', '#45536b'], paintOf = c => !R || c.own ? MINE : COL[c.owner % COL.length];
const BND = {x0: 0, x1: 0, y0: 0, y1: 0};      // межі видимого поля
const tierOf = n => n >= 20 ? 3 : n >= 12 ? 2 : 1;
function take(m) {
  M = m; R = m.t === 'realm';
  if (!m.state) return;
  if (R) { for (const h of m.state.hexes) h.own = h.owner === m.state.me; for (const p of Object.values(m.state.players)) if (p.bot) p.name = gn(p.patron); }      // боги: імена мовою гравця
  const was = sel && key(sel.q, sel.r); C = new Map();
  for (const h of m.state.hexes) C.set(key(h.q, h.r), {...h, x: CX + CW * (h.q + h.r / 2), y: CY + RY * h.r, deco: R ? '' : DECO[key(h.q, h.r)]});
  all = [...C.values()]; own = all.filter(c => c.own); cap = all.find(c => c.kind === 'capital' && c.own);
  const xs = all.map(c => c.x), ys = all.map(c => c.y);
  Object.assign(BND, R ? {x0: Math.min(...xs) - CW * .8, x1: Math.max(...xs) + CW * .8, y0: Math.min(...ys) - RY * 1.2, y1: Math.max(...ys) + RY} : {x0: CX - CW * 5.8, x1: CX + CW * 5.8, y0: CY - RY * 6.2, y1: CY + RY * 6});
  tier = tierOf(own.length); sel = was ? C.get(was) : null;
}

// ---------- малювання
const I = {}; let cv, g, W = 0, H = 0, dpr = 1, z = .5, ox = 0, oy = 0, raf = 0, pulse = 0;
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const corner = (c, i, k = 1) => { const a = Math.PI / 180 * (60 * i - 30); return [c.x + k * SZ * Math.cos(a), c.y + k * SZ * SQ * Math.sin(a)]; };
const hex = (c, k = 1) => { g.beginPath(); for (let i = 0; i < 6; i++) g[i ? 'lineTo' : 'moveTo'](...corner(c, i, k)); g.closePath(); };
function ticks(c, k) {        // ділянку, яку можна взяти, позначають золоті кутики
  g.beginPath(); for (let i = 0; i < 6; i++) { const a = corner(c, i, k); for (const j of [i + 5, i + 1]) { const b = corner(c, j % 6, k); g.moveTo(...a); g.lineTo(a[0] + (b[0] - a[0]) * .2, a[1] + (b[1] - a[1]) * .2); } }
  g.lineCap = 'round'; g.lineWidth = 6; g.strokeStyle = '#2a1c0aa0'; g.stroke(); g.lineWidth = 3.4; g.strokeStyle = '#ffdc80'; g.stroke();
}
function line(list, test, w, s, ins) {
  g.lineWidth = w; g.strokeStyle = s; g.lineCap = 'round'; g.beginPath();
  for (const c of list) for (let i = 0; i < 6; i++) if (test(C.get(key(c.q + ED[i][0], c.r + ED[i][1])))) { g.moveTo(...corner(c, i, ins)); g.lineTo(...corner(c, i + 1, ins)); }
  g.stroke();
}
function wall(c) {            // зубчастий мур навколо семи рідних ділянок (у сусіда на краю видимого — лише те, що видно)
  const k = .925, m = ([x, y]) => [c.x + (x - c.x) * k, c.y + (y - c.y) * k], seg = [];
  if (nb(c).length < 6) return;
  for (const n of [c, ...nb(c).filter(isHome)]) for (let e = 0; e < 6; e++) if (!isHome(C.get(key(n.q + ED[e][0], n.r + ED[e][1])))) seg.push([m(corner(n, e)), m(corner(n, e + 1))]);
  const same = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 2, path = [...seg.shift()];
  while (seg.length) { const j = seg.findIndex(s => same(s[0], path[path.length - 1])); if (j < 0) break; path.push(seg.splice(j, 1)[0][1]); }
  const go = (w, s, d, dy) => { g.lineWidth = w; g.strokeStyle = s; g.setLineDash(d); g.beginPath(); path.forEach((q, j) => g[j ? 'lineTo' : 'moveTo'](q[0], q[1] + dy)); g.closePath(); g.stroke(); };
  g.lineCap = 'butt'; g.lineJoin = 'round'; go(7, '#1d150cb0', [], 2.5); go(4.5, '#a99a80', [], .5); go(4.5, '#efe5cf', [6, 5], -1.5); g.setLineDash([]);
}
const lite = (h, k) => '#' + [1, 3, 5].map(i => { const v = parseInt(h.slice(i, i + 2), 16); return Math.round(v + (255 - v) * k).toString(16).padStart(2, '0'); }).join('');
const BN = {};
function cloth(img, col) {    // білу тканину фарбуємо в колір гравця, держак лишається латунним
  if (BN[img + col]) return BN[img + col];
  const s = I[img], w = s.width, h = s.height, mk = () => { const k = document.createElement('canvas'); k.width = w; k.height = h; return [k, k.getContext('2d')]; }, [k, x] = mk(), [b, y] = mk(), big = img === 'banner';
  const r = big ? [.135, .165, .735, .82] : [.13, .15, .87, .32];
  y.beginPath(); y.rect(w * r[0], h * r[1], w * r[2], h * r[3]); y.clip(); y.fillStyle = lite(col, big ? .12 : 0); y.fillRect(0, 0, w, h);
  if (big) { y.strokeStyle = '#f5ead0'; y.lineWidth = w * .13; y.beginPath(); y.moveTo(0, h * .56); y.lineTo(w * .5, h * .38); y.lineTo(w, h * .56); y.stroke(); }
  x.drawImage(s, 0, 0); x.globalCompositeOperation = 'multiply'; x.drawImage(b, 0, 0); x.globalCompositeOperation = 'destination-in'; x.drawImage(s, 0, 0);
  return BN[img + col] = k;
}
function put(s, x, y, w, h) { g.drawImage(s, x, y, w, h); }       // без темного контуру (рішення користувача, 15.12.2026)
function spr(n, x, y, w) { const s = I[n], h = w * s.height / s.width; put(s, x - w / 2, y - h, w, h); return y - h; }
function shadow(x, y, w) {
  const r = g.createRadialGradient(0, 0, 0, 0, 0, w); r.addColorStop(0, '#1a140a88'); r.addColorStop(1, '#1a140a00');
  g.save(); g.translate(x, y); g.scale(1, .38); g.fillStyle = r; g.beginPath(); g.arc(0, 0, w, 0, 7); g.fill(); g.restore();
}
const flag = (img, x, foot, h, col = MINE) => { const b = cloth(img, col), w = h * b.width / b.height; put(b, img === 'banner' ? x - w / 2 : x - h * .1, foot - h, w, h); };
// місцевість спільного краю: плитка без швів, край тане в пергамент
function ground() {
  g.save(); g.beginPath(); for (const c of all) { for (let i = 0; i < 6; i++) g[i ? 'lineTo' : 'moveTo'](...corner(c, i, 1.012)); g.closePath(); } g.clip();
  g.fillStyle = I.tile ||= g.createPattern(I.land, 'repeat'); g.fillRect(BND.x0 - CW, BND.y0 - RY, BND.x1 - BND.x0 + 2 * CW, BND.y1 - BND.y0 + 2 * RY);
  if (C.has('0,0')) g.drawImage(I.crater, CX - CW * 1.2, CY - CW * .6, CW * 2.4, CW * 1.2);
  for (const c of all) if (c.owner) { hex(c, 1.01); g.fillStyle = '#f3e3c447'; g.fill(); }
  g.restore();
}
function haze() {             // край карти тане в пергамент разом із чужими землями
  g.save(); g.beginPath(); for (const c of all) { for (let i = 0; i < 6; i++) g[i ? 'lineTo' : 'moveTo'](...corner(c, i, 1.03)); g.closePath(); } g.clip();
  for (let w = 120; w > 4; w -= 8) line(all, n => !n, w, '#f1d7b0' + (w > 60 ? '14' : '26'), 1.02);
  g.restore();
}
const people = () => R ? [...new Set(all.map(c => c.owner).filter(Boolean))].map(id => all.filter(c => c.owner === id)) : [own];
let capY = 0, tops = [];
function draw() {
  raf = 0; if (!on || !ready || !st()) return;
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); g.setTransform(dpr * z, 0, 0, dpr * z, dpr * ox, dpr * oy);
  g.imageSmoothingQuality = 'high'; if (R) ground(); else g.drawImage(I.terrain, 0, 0, TW, TH);
  const far = z < .3, wd = v => Math.max(v, v / 5 / z), s = !R && st().siege; tops = [];
  if (!R) { g.save(); g.beginPath(); for (const c of own) { for (let i = 0; i < 6; i++) g[i ? 'lineTo' : 'moveTo'](...corner(c, i, 1.01)); g.closePath(); } g.clip(); g.drawImage(I.terrain_calm, 0, 0, TW, TH); g.restore(); }
  for (const c of all) if (c.own || c.owner) { hex(c, 1.01); g.fillStyle = paintOf(c) + (far ? (isHome(c) ? 'b0' : '62') : isHome(c) ? '6e' : '3c'); g.fill(); }
  if (!far) for (const c of all) if (c.kind !== 'crater') { hex(c); g.lineWidth = 1 / z; g.strokeStyle = c.own || c.owner ? '#fff6dc70' : '#fff3d038'; g.stroke(); }
  if (!R) line(all, n => !n, wd(3), '#5a3f1f80', 1);                                    // межа поля
  for (const P of people().sort((a, b) => a[0].own - b[0].own)) {                 // своє — поверх чужого
    const me = P[0].own, k = P.find(c => c.kind === 'capital'), out = n => n ? (R ? n.owner !== P[0].owner : !n.own) : me;
    line(P, out, far ? wd(12) : 9, '#17100ae6', .975); if (!far && k) wall(k); line(P, out, far ? wd(10) : 8, me ? '#fff1c9' : '#e9d3a8', .965); line(P, out, far ? wd(4) : 3.5, paintOf(P[0]), .965);
  }
  if (R) haze();
  if (!far) for (const c of all) if (c.can || siegeAt(c)) ticks(c, .86);
  if (sel) { hex(sel, .9); g.save(); g.shadowColor = '#ffcf6a'; g.shadowBlur = 26 * dpr * z; g.lineWidth = 7; g.strokeStyle = '#ffe3a6'; g.stroke(); g.stroke(); g.restore(); g.fillStyle = '#ffd06a3a'; g.fill(); }
  for (const c of all) {
    const held = c.own || c.owner, col = paintOf(c), cs = siegeAt(c) || R && c.siege;
    if (cs && c.kind === 'wild') { shadow(c.x, c.y + RY * .2, CW * .5); spr('siege', c.x, c.y + RY * .44, CW * .9); continue; }
    if (c.deco && c.kind === 'wild') { const i = I['n_' + c.deco], w = CW * .98, h = w * i.height / i.width; g.drawImage(i, c.x - w / 2, c.y + RY * .5 - h, w, h); }
    if (c.kind === 'capital') { const T = c.own ? tier : tierOf(foeOf(c.owner).lands), w = CW * [0, 1.25, 1.55, 1.95][T], by = c.y + RY * [0, .42, .52, .66][T]; shadow(c.x - 8, by - w * .16, w * .6);
      const top = spr('cap_white_' + T, c.x, by, w), h = CW * [0, .95, 1.05, 1.2][T]; flag('banner', c.x, top + CW * .2, h, col); if (c.own) capY = by + 4; else tops.push([c, by + 4]); }
    else if (c.kind === 'treasury' || c.kind === 'shrine') { const n = c.kind === 'shrine' ? 'shrine' : 'vault', w = CW * (n === 'shrine' ? .8 : .86); shadow(c.x - 6, c.y + RY * .2, w * .6);
      const top = spr(n, c.x, c.y + RY * .46, w); if (held) flag('pennant', c.x, top + CW * .12, CW * .5, col); if (!c.own && cs) spr('siege', c.x + CW * .24, c.y + RY * .56, CW * .5); }
    else if (c.kind === 'crater') { if (c.own) flag('banner', c.x, c.y + RY * .3, CW * 1.05); else if (cs) spr('siege', c.x, c.y + RY * .44, CW * .9); }
    else if (c.kind === 'wild' && held && z >= .45) flag('pennant', c.x, c.y + RY * .24, CW * .72, col);
  }
  // написи й значки: однаковий розмір на екрані за будь-якого наближення
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (sel && sel.can && !s) { const x = sel.x * z + ox, y = sel.y * z + oy, w = 38, i = I.swords; g.save(); g.shadowColor = '#000b'; g.shadowBlur = 8; g.drawImage(i, x - w / 2, y - w * .62 - (calm ? 0 : 6 * Math.abs(Math.sin(performance.now() / 420))), w, w * i.height / i.width); g.restore(); }
  for (const s of sieges()) { const c = C.get(key(s.q, s.r)); if (!c) continue; const n = s.need + 2, y = (c.y + RY * .46) * z + oy;       // ромбики: скільки перемог треба й скільки поразок ще можна
    for (let i = 0; i < n; i++) { const win = i < s.need, full = win ? i < s.wins : i - s.need < s.losses, X = c.x * z + ox + (i - (n - 1) / 2) * 15; g.fillStyle = full ? (win ? '#ffc94f' : '#a8202f') : win ? '#6b5224' : '#1b2322'; g.strokeStyle = '#F1E5CA'; g.lineWidth = 1.2; g.beginPath(); g.moveTo(X, y - 6); g.lineTo(X + 6, y); g.lineTo(X, y + 6); g.lineTo(X - 6, y); g.closePath(); g.fill(); g.stroke(); } }
  for (const [c, y] of tops) { const p = foeOf(c.owner); plate(c.x, y, p.name || '', p.patron, '#2b2a30'); }
  plate(cap.x, capY, t('Ти'), st().patron, '#642B2F');
}
// боги за краєм карти: смужка гербів над картою, стрілка показує бік їхньої столиці, число — скільки до неї ділянок
let BC = '';
function beacons() {
  const F = R && st() && st().far || [], box = el('mpfar'), k = LANG + JSON.stringify(F); if (BC === k) return; BC = k;
  box.hidden = !F.length;
  box.innerHTML = F.map((f, i) => { const a = Math.atan2(RY * (f.r - cap.r), CW * (f.q - cap.q + (f.r - cap.r) / 2)) * 180 / Math.PI, l = gn(f.god) + '. ' + t('Ділянок до столиці: {n}', {n: f.n});
    return `<button class="mp-god" style="--gc:${GC[f.god]}" onclick="MP.god(${i})" title="${esc(l)}" aria-label="${esc(l)}"><i><img src="${EM(f.god)}" alt=""></i><svg viewBox="0 0 24 24" aria-hidden="true"><path transform="rotate(${a.toFixed(1)} 12 12)" d="M3 10h9V5l9 7-9 7v-5H3z"/></svg><b>${f.n}</b></button>`; }).join('');
  size();
}
function god(i) {
  const f = st().far[i]; if (!f) return;
  sheet(() => paint(`<h2>${esc(gn(f.god))}</h2><div class="sub">${t('Ділянок до столиці: {n}', {n: f.n})}</div><div class="rule"></div><p class="sub" style="margin:0 0 14px">${t('Землі цього бога за краєм твоєї карти. Захоплюй ділянки в його бік, і карта відкриється далі.')}</p>${btn(t('Зрозуміло'), 'shut()')}`, f.god));
}
function coin(x, y, r, p) {
  const disc = (d, s, k = 0) => { g.fillStyle = s; g.beginPath(); g.arc(x, y + k, d, 0, 7); g.fill(); }; disc(r + 2, '#0008', 1.5); disc(r + 1.5, '#B08A4E'); disc(r - .8, GC[p]);
  const i = I['em_' + p], k = 1.62 * r / Math.max(i.width, i.height); g.drawImage(i, x - i.width * k / 2, y - i.height * k / 2, i.width * k, i.height * k);
}
function plate(cx, cy, n, p, back) {
  const x = cx * z + ox, y = cy * z + oy + 9; if (z < (R ? .26 : .2)) return coin(x, y, 10, p);
  if ([...n].length > 12) n = [...n].slice(0, 11).join('').trim() + '…';
  g.font = '700 15px Philosopher'; const tw = g.measureText(n).width, w = 28 + tw, h = 24, X0 = x - w / 2 + 4, X = x > 0 && x < W ? Math.max(18, Math.min(W - w - 6, X0)) : X0, Y = y - h / 2, k = 6;
  g.save(); g.shadowColor = '#000a'; g.shadowBlur = 6; g.shadowOffsetY = 2; g.beginPath(); g.moveTo(X, Y); g.lineTo(X + w - k, Y); g.lineTo(X + w, Y + k); g.lineTo(X + w, Y + h - k); g.lineTo(X + w - k, Y + h); g.lineTo(X, Y + h); g.closePath(); g.fillStyle = back; g.fill(); g.restore();
  g.lineWidth = 1.3; g.strokeStyle = '#B08A4E'; g.stroke(); g.fillStyle = '#F9EDD9'; g.textBaseline = 'middle'; g.fillText(n, X + 18, y + .5); coin(X, y, 14, p);
}

// ---------- камера
const ZMAX = 1.1, ask = () => { if (!raf) raf = requestAnimationFrame(draw); }, minZ = () => R ? Math.max(.1, Math.min(.6, W / (BND.x1 - BND.x0), H / (BND.y1 - BND.y0))) : Math.min(.6, W / (CW * 11.6), H / (RY * 12.2));
function clamp() {
  const cardH = el('mpcard').classList.contains('on') ? el('mpcard').offsetHeight : 0, m = 30; z = Math.min(ZMAX, Math.max(minZ(), z));
  const {x0, x1, y0, y1} = BND, fit = (o, a, b, v, low) => (b - a) * z <= v - low ? Math.min(v - low - b * z + m, Math.max(-a * z - m, low ? o : (v - (a + b) * z) / 2)) : Math.min(m - a * z, Math.max(v - low - m - b * z, o));
  ox = fit(ox, x0, x1, W, 0); oy = fit(oy, y0, y1, H, cardH);
}
function center(c, Z = z, dy = .5) { z = Z; clamp(); ox = W / 2 - c.x * z; oy = H * dy - c.y * z; clamp(); ask(); }
let flyId = 0; const pt = new Map();
function fly(c, Z, dy = .5) {
  if (calm) return center(c, Z, dy); const a = z, x0 = (W / 2 - ox) / z, y0 = (H * dy - oy) / z, t0 = performance.now(), id = ++flyId; pt.clear();
  const step = () => { if (id !== flyId || !on) return; const k = Math.min(1, (performance.now() - t0) / 450), e = k * k * (3 - 2 * k); center({x: x0 + (c.x - x0) * e, y: y0 + (c.y - y0) * e}, a * (Z / a) ** e, dy); if (k < 1) requestAnimationFrame(step); }; step();
}
const whole = (go = fly) => go({x: (BND.x0 + BND.x1) / 2, y: (BND.y0 + BND.y1) / 2}, minZ());
const homeZ = () => W < 700 ? .56 : .72;
function size() { if (!on) return; const r = el('mpmap').getBoundingClientRect(); if (!r.width) return; W = r.width; H = r.height; dpr = Math.min(3, devicePixelRatio || 1); cv.width = W * dpr; cv.height = H * dpr; clamp(); ask(); fitText(); }
function zoomAt(x, y, k) { const a = z; z = Math.min(ZMAX, Math.max(minZ(), z * k)); ox = x - (x - ox) * z / a; oy = y - (y - oy) * z / a; clamp(); ask(); }
function at(x, y) {
  const r = (y - CY) / RY, q = (x - CX) / CW - r / 2, s = -q - r; let R = Math.round(r), Q = Math.round(q); const Z = Math.round(s), dq = Math.abs(Q - q), dr = Math.abs(R - r), ds = Math.abs(Z - s);
  if (dq > dr && dq > ds) Q = -R - Z; else if (dr > ds) R = -Q - Z; return C.get(key(Q, R));
}
function hands() {
  let moved = 0, pd = 0; const XY = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  cv.onpointerdown = e => { flyId++; cv.setPointerCapture(e.pointerId); pt.set(e.pointerId, XY(e)); if (pt.size === 1) moved = 0; pd = 0; };
  cv.onpointermove = e => { if (!pt.has(e.pointerId)) return; const a = pt.get(e.pointerId), b = XY(e); pt.set(e.pointerId, b);
    if (pt.size === 1) { moved += Math.hypot(b[0] - a[0], b[1] - a[1]); ox += b[0] - a[0]; oy += b[1] - a[1]; clamp(); ask(); }
    else { const [u, v] = [...pt.values()], d = Math.hypot(u[0] - v[0], u[1] - v[1]); if (pd) zoomAt((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, d / pd); pd = d; moved = 99; } };
  cv.onpointerup = e => { const b = XY(e), had = pt.delete(e.pointerId); pd = 0; if (had && moved < 8 && !pt.size && st()) { const X = (b[0] - ox) / z, Y = (b[1] - oy) / z; z < .24 ? fly({x: X, y: Y}, .5) : pick(at(X, Y)); } };
  cv.onpointercancel = e => { pt.delete(e.pointerId); pd = 0; };
  cv.addEventListener('wheel', e => { e.preventDefault(); zoomAt(...XY(e), Math.exp(-e.deltaY * .0013)); }, {passive: false});
}

// ---------- картка ділянки
const btn = (txt, f, gray, off) => `<button class="pl bt ${gray ? 'gray' : ''}" ${off ? 'disabled' : `onclick="MP.${f}"`}><i></i><span>${txt}</span></button>`;
const two = (...b) => `<div class="two">${b.join('')}</div>`;
function left(s) { const m = Math.max(1, Math.ceil((s.ends - (R ? M.now + performance.now() / 1000 - M.at : Date.now() / 1000)) / 60)); return m >= 60 ? t('ще {n} год', {n: Math.floor(m / 60)}) : t('ще {n} хв', {n: m}); }
function paint(html, god) {
  el('mpcard').classList.add('on'); el('mpcrest').style.setProperty('--gc', god ? GC[god] : '#1b2a26'); el('mpcrest').innerHTML = `<img src="${god ? EM(god) : PLT('gt_swords')}" alt="">`;
  const y = el('mpin').querySelector('.sc')?.scrollTop || 0; el('mpin').innerHTML = html; const s = el('mpin').querySelector('.sc'); if (s) s.scrollTop = y; fitText();
}
const rows = R => `<dl>${R.map((r, i) => `<div class="${r[2].length > 15 || i === R.length - 1 && R.slice(0, i).filter(q => q[2].length <= 15).length % 2 === 0 ? 'w' : ''}"><img src="${IMG('c_i_' + r[0])}" alt=""><dt>${r[1]}</dt><dd>${r[2]}</dd></div>`).join('')}</dl>`;
function gives(c) { return c.kind === 'treasury' ? t('подвійна данина') : c.kind === 'shrine' ? t('ключ до Кратера') : c.kind === 'crater' ? t('перемога в поході') : t('+1 ділянка'); }
function why(c) {             // чому ділянку зараз не взяти
  const s = st(); if (s.won) return t('Похід завершено'); if (s.siege) return t('Спершу закінчи облогу');
  if (!nb(c).some(n => n.own)) return t('Спільної межі немає'); if (c.kind === 'crater' && s.shrines < s.shrines_need) return t('Бракує святилищ'); return t('Гарнізон відбився, спробуй завтра');
}
function card() {
  if (!on || !ready) return; if (view) return view(); const c = sel, s = st(); if (!c || !s) return el('mpcard').classList.remove('on'); if (R) return rcard(c, s);
  const q = siegeAt(c), info = [], ttl = q ? t('Облога') : KIND[c.own && c.kind === 'wild' ? 'land' : c.kind](); let b = '', sub = q ? KIND[c.kind]() + ' · ' + left(q) : '';
  if (c.own) { if (c.kind === 'capital') info.push(['fort', t('Володіння'), lands(s.lands)]); else if (c.kind !== 'home') info.push(['gift', t('Дає'), gives(c)]);
    b = btn(isHome(c) ? t('Цю землю не забрати') : t('Ця земля твоя'), '', 1, 1); }
  else {
    info.push(['guard', t('Охорона'), gn(c.god) + ', ' + BOT[c.level]()]);
    if (!q) info.push(['win', t('Для перемоги'), wins(c.need)]); info.push(['gift', t('Дає'), gives(c)]);
    if (c.kind === 'crater' && !q) info.push(['state', t('Святилища'), t('{n} з {m}', {n: s.shrines, m: s.shrines_need})]);
    if (q) b = M.battle ? btn(t('Повернутись до бою'), 'back()') + btn(t('Здатися'), 'giveup()', 1)
      : btn(t('До бою'), 'fight()') + (s.aid_used ? btn(t('Сьогодні тобі вже допомогли'), '', 1, 1) : btn(t('Покликати друга'), 'call()', 1)) + btn(t('Зняти облогу'), 'leave()', 1);
    else b = !c.can || s.siege ? btn(why(c), '', 1, 1) : s.orders < 1 ? btn(t('Накази скінчились до завтра'), '', 1, 1) : btn(t('Облягати · 1 наказ'), 'siege()');
  }
  const pips = q ? `<div class="pips">${[...Array(q.need)].map((_, i) => `<i class="${i < q.wins ? 'w' : ''}"></i>`).join('')}</div>${q.losses ? `<p class="sub" style="margin:-4px 0 10px">${t('Ще одна поразка зніме облогу')}</p>` : ''}` : '';
  paint(`<h2>${ttl}</h2>${sub ? `<div class="sub">${sub}</div>` : ''}<div class="rule"></div>${pips}${info.length ? rows(info) : ''}${b}`, c.own ? s.patron : c.god);
}
// ---------- спільний край: сусіди, виклики, бій двох людей
const score = q => `<div class="pips">${[...Array(q.need)].map((_, i) => `<i class="${i < q.wins ? 'w' : ''}"></i>`).join('')}<s></s>${[0, 1].map(i => `<i class="${i < q.losses ? 'l' : ''}"></i>`).join('')}</div>`;
const until = e => left({ends: e});
function rwhy(c, s) {
  if (!nb(c).some(n => n.own)) return t('Спільної межі немає'); if (c.kind === 'crater') return t('Кратер ще зачинено');
  if (isHome(c)) return t('Рідну землю не забрати'); if (c.siege) return t('Цю ділянку вже облягають');
  return c.lock === 'lost' ? t('Гарнізон відбився, спробуй завтра') : c.lock === 'reserve' ? t('Запас новачка: 7 днів') : t('Зараз не можна');
}
function rcard(c, s) {
  const q = siegeAt(c), rows_ = [], p = c.owner && !c.own ? foeOf(c.owner) : null, fight = q && M.battles.find(b => b.id === q.id), foe = q && q.foe ? esc(foeOf(q.foe).name || '') : '';
  const god = c.own ? s.patron : p ? p.patron : c.god, kind = c.own && c.kind === 'wild' ? t('Твоя ділянка') : p && c.kind === 'wild' ? p.bot ? t('Земля бога') : t('Чужа ділянка') : KIND[c.kind]();
  let ttl = kind, bot = q && q.foe && foeOf(q.foe).bot, ready = t('За бога грає комп’ютер. Він завжди готовий до бою.'), b = '', note = '';
  let sub = p ? t('Володар: {name}', {name: esc(p.name || '')}) : '';
  if (q) {
    ttl = q.mine ? t('Облога') : t('Твою землю облягають'); sub = foe ? (q.mine ? t('Проти: {name}', {name: foe}) : t('Нападник: {name}', {name: foe})) : kind;
    if (fight) b = btn(t('Повернутись до бою'), `goRoom('${fight.code}')`) + (fight.claim ? btn(t('Суперник не ходить'), `claim(${q.id})`, 1) : '') + btn(t('Здатися'), `giveup(0,${q.id})`, 1);
    else if (q.phase === 'wild') { note = t('Гарнізон: {god}, {bot}.', {god: gn(c.god), bot: BOT[c.level]()}) + ' ' + left(q) + '.'; b = btn(t('До бою'), `fight(${q.id})`); }
    else if (q.mine && bot) { note = ready; b = btn(t('До бою'), `fight(${q.id})`); }
    else if (q.mine) { const w = q.phase === 'wait';
      note = w ? (q.code ? t('{name} уже чекає на тебе за столом!', {name: foe}) : t('Це справжня партія вдвох. Чекаємо володаря: {left}. Потім за нього битиметься бот.', {left: until(q.answer_by)})) : t('Володар не прийшов. Його колодою грає бот.');
      b = btn(w ? (q.code ? t('Сісти за стіл') : t('Відкрити стіл і чекати')) : t('Битися з ботом'), `fight(${q.id})`); }
    else if (q.phase === 'wait' || q.code) { note = q.code ? t('{name} уже чекає на тебе за столом!', {name: foe}) : bot ? t('Прийди на бій: {left}. Без бою бог землі не забере.', {left: until(q.answer_by)}) : t('Прийди на бій: {left}. Не прийдеш — за тебе битиметься бот твоєю колодою.', {left: until(q.answer_by)});
      b = btn(t('Прийняти бій'), `fight(${q.id})`); }
    else { note = t('Час минув: землю боронить бот твоєю колодою.'); b = btn(t('Бот боронить твою землю'), '', 1, 1); }
    if (q.mine && !fight) b += btn(t('Зняти облогу'), `leave(${q.id})`, 1);
  } else if (c.own) {
    if (c.kind === 'capital') rows_.push(['fort', t('Володіння'), lands(s.lands)]); else if (c.kind !== 'home') rows_.push(['gift', t('Дає'), gives(c)]);
    b = c.kind === 'capital' ? btn(t('Покликати друга в сусіди'), 'friend()') : btn(c.kind === 'home' ? t('Цю землю не забрати') : t('Ця земля твоя'), '', 1, 1);
  } else {
    if (p) rows_.push(['guard', t('Покровитель'), gn(p.patron)], ['fort', t('Володіння'), lands(p.lands)]); else if (c.kind !== 'crater') rows_.push(['guard', t('Охорона'), gn(c.god) + ', ' + BOT[c.level]()]);
    if (c.kind === 'crater') note = t('Тут колись упала шоста іскра. Кратер відкриється згодом.');
    else if (!isHome(c)) { rows_.push(['win', t('Для перемоги'), wins(c.need)], ['gift', t('Дає'), gives(c)]); if (p) note = p.bot ? ready : t('Це бій із живим гравцем. Він має 24 години, щоб прийти.'); }
    const same = sieges().some(x => x.mine && !x.foe === !p);
    b = !c.can ? btn(rwhy(c, s), '', 1, 1) : same ? btn(t('Спершу закінчи облогу'), '', 1, 1) : s.orders < 1 ? btn(t('Накази скінчились до завтра'), '', 1, 1) : btn(p ? t('Викликати на бій · 1 наказ') : t('Облягати · 1 наказ'), 'siege()');
  }
  paint(`<h2>${ttl}</h2>${sub ? `<div class="sub">${sub}</div>` : ''}<div class="rule"></div>${q ? score(q) : ''}${rows_.length ? rows(rows_) : ''}${note ? `<p class="sub" style="margin:0 0 12px">${note}</p>` : ''}${b}`, god);
}
function call(m) {            // суперник кличе на бій
  if (m.god) m.name = gn(m.name);
  if (on) ask1({a: 'state'}); CALLS = m.mine ? CALLS : Math.max(1, CALLS); if (L && !S) renderLobby();
  const txt = m.mine ? t('{name} приймає бій і чекає за столом!', {name: m.name}) : m.code ? t('{name} чекає на тебе за столом. Бій за твою землю!', {name: m.name}) : t('{name} облягає твою землю!', {name: m.name});
  if (S && S.phase !== 'over' || $('ov').classList.contains('on') && $('ov').dataset.kind !== 'realm') return toast(txt);       // старе вікно виклику замінюємо новим
  wn('realm', {ic: PLT('gt_swords'), ttl: t('Війна за землі'), body: `<p><b>${esc(txt)}</b></p>${m.code ? '' : `<p>${m.god ? t('Маєш 24 години, щоб прийти на бій. Без бою бог землі не забере.') : t('Маєш 24 години, щоб прийти на бій. Не прийдеш — за тебе битиметься бот твоєю колодою.')}</p>`}`,
    foot: `<button class="wide" onclick="closeOv();MP.fight(${+m.id})">${t('До бою')}</button><button class="ghost full" onclick="closeOv()">${t('Не зараз')}</button>`});
}
function pick(c) {
  view = null; sel = c || null; card();
  if (c) { const x = c.x * z + ox, y = c.y * z + oy, top = H - el('mpcard').offsetHeight - 8; if (x < 50 || x > W - 50) ox += W / 2 - x; if (y > top - 45 || y < 40) oy += top * .6 - y; clamp(); } ask(); haptic();
}
const sheet = f => { sel = null; view = f; f(); ask(); };
const RULES = () => [
  [IMG('cap_white_1'), t('<b>Твоя столиця й 6 ділянок навколо</b> — рідні землі. Їх ніхто не забере.')],
  [IMG('c_i_win'), t('<b>Дика земля.</b> Торкнись ділянки із золотими кутиками й почни облогу. Одна перемога над ботом — і вона твоя.')],
  [IMG('siege'), t('<b>Земля іншого гравця.</b> Виклич його на бій. Це справжня партія вдвох до 2 перемог. Дві поразки знімають облогу.')],
  [PLT('gt_book'), t('<b>24 години.</b> Стільки володар має, щоб прийти. Не прийшов — його колодою грає бот.')],
  [PLT('gt_temple'), t('<b>Боги.</b> На карті живуть і п’ятеро богів. За них грає комп’ютер: вони беруть дикі землі, кличуть сусідів на бій і завжди готові битися.')],
  [SWORDS, t('<b>Накази.</b> Облога коштує 1 наказ. Щодня додається 4, накопичити можна 8. За перемогу в захисті — ще 1.')],
  [IMG('c_i_guard'), t('<b>Чесність.</b> Не можна нападати на того, хто має вдвічі менше землі. Запас новачка перші 7 днів бере лише він.')],
  [IMG('vault'), t('<b>Данина.</b> Від 12 ділянок забирай її щодня. Скарбниця подвоює данину. Три частки данини — скриня.')]];
function rules() { sheet(() => paint(`<h2>${R ? t('Правила війни') : t('Правила походу')}</h2><div class="rule"></div><div class="sc">${(R ? RULES() : [
  [IMG('cap_white_1'), t('<b>Твоя столиця й 6 ділянок навколо</b> — рідні землі. Їх ніхто не забере.')],
  [IMG('c_i_win'), t('<b>Торкнись ділянки із золотими кутиками</b> й почни облогу. Вона триває добу. Переможи гарнізон, і ділянка твоя. Дві поразки знімають облогу до завтра.')],
  [SWORDS, t('<b>Накази.</b> Облога коштує 1 наказ. Щодня додається 2, накопичити можна 4.')],
  [IMG('siege'), t('<b>Підмога.</b> Поклич друга посиланням. Його перемога зарахується тобі, а поразка не зашкодить. Друг отримає +1 до скрині.')],
  [IMG('shrine'), t('<b>Святилища.</b> Три святилища відкривають Кратер у центрі. Для нього потрібні 2 перемоги.')],
  [IMG('vault'), t('<b>Данина.</b> Від 12 ділянок забирай її щодня. Скарбниця подвоює данину. Три частки данини — скриня.')]]).map(([i, x]) => `<div class="it"><img src="${i}" alt=""><p>${x}</p></div>`).join('')}</div>${btn(t('Зрозуміло'), 'shut()')}`)); }
function tribute() { sheet(() => { const s = st(), few = s.lands < 12;
  paint(`<h2>${t('Данина')}</h2><div class="rule"></div>${rows([['fort', t('Володіння'), lands(s.lands)], ['gift', t('До скрині'), t('{n} з {m}', {n: s.tribute, m: s.tribute_chest})]])}
    <p class="sub" style="margin:0 0 12px">${few ? t('Данина йде від 12 ділянок.') : t('Забирай данину щодня. Скарбниця її подвоює.')}</p>${s.tribute_ready ? btn(t('Забрати данину'), 'collect()') : btn(few ? t('Ще замало ділянок') : t('Наступна данина завтра'), '', 1, 1)}`, s.patron); }); }
function finished() { sheet(() => paint(`<h2>${t('Кратер твій!')}</h2><div class="rule"></div><p class="sub" style="margin:0 0 14px">${t('Похід завершено. Рушай у новий: інша карта, інші землі.')}</p>${btn(t('Новий похід'), 'choose()')}`, st().patron)); }
function shut() { view = null; sel = null; el('mpcard').classList.remove('on'); clamp(); ask(); }

// ---------- шапка й низ
const ICO = {hex: '<svg width="21" height="22" viewBox="0 0 21 22"><path d="M10.5 1.5 19 6.3v9.4l-8.5 4.8L2 15.700V6.300z" fill="#B08A4E33" stroke="#e3bf7c" stroke-width="2"/></svg>', back: '<svg width="18" height="22" viewBox="0 0 18 22" fill="none" stroke="#e3bf7c" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4 5 11l7 7"/></svg>'};
const urgent = () => { const a = sieges(); return a.find(q => !q.mine && R && q.phase === 'wait') || a.find(q => R && q.code) || a[0]; };       // що показати на кнопці облоги
function ui() {
  const s = st(), im = x => `<img src="${x}" alt="">`, slot = (i, x, l) => `<div class="pl off" title="${esc(l)}" aria-label="${esc(l + ': ' + x)}"><i></i>${i}<span>${x}</span></div>`;
  el('mptop').innerHTML = s ? slot(`<i class="mp-em" style="--gc:${GC[s.patron]}">${im(EM(s.patron))}</i>`, gn(s.patron), t('Покровитель')) + slot(ICO.hex, s.lands, t('Володіння')) + slot(im(PLT('gt_swords')), s.orders + '/' + s.orders_max, t('Накази')) + (R ? slot(im(IMG('chest')), s.tribute + '/' + s.tribute_chest, t('До скрині')) : slot(im(IMG('shrine')), s.shrines + '/' + s.shrines_need, t('Святилища'))) : '';
  el('mpbot').innerHTML = `<button class="pl off" onclick="MP.close()"><i></i>${ICO.back}<span>${t('Назад')}</span></button>` + (s ? `<button class="pl off" onclick="MP.tribute()"><i></i>${im(IMG('chest'))}<span>${t('Данина')}</span>${s.tribute_ready ? '<b class="mp-dot"></b>' : ''}</button><button class="pl off" onclick="MP.rules()"><i></i>${im(PLT('gt_book'))}<span>${t('Правила')}</span></button>` : '');
  beacons();
  const b = el('mpsiege'), q = s && urgent(); b.hidden = !q; if (q) b.innerHTML = `<i></i>${im(IMG('siege'))}<span>${R && !q.mine ? t('Тебе кличуть на бій') : t('Облога') + ' · ' + (q.phase === 'wait' ? until(q.answer_by) : left(q))}</span>`;
  el('mpwhole').setAttribute('aria-label', t('Уся карта')); el('mphome').setAttribute('aria-label', t('До столиці')); el('mpx').setAttribute('aria-label', t('Закрити')); fitText();
}
function fitText() {          // напис не торкається країв пластини: зменшуємо кегль, доки не стане
  if (!on) return;
  for (const b of el('mp').querySelectorAll('.mp-row>*,.bt')) { const s = b.querySelector('span'); s.style.fontSize = ''; s.style.whiteSpace = 'nowrap'; if (!b.clientWidth) continue;
    const c = getComputedStyle(b), room = () => { const k = [...b.children].filter(e => getComputedStyle(e).position !== 'absolute'); return b.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight) - k.reduce((a, e) => a + e.getBoundingClientRect().width, 0) - (k.length - 1) * (parseFloat(c.columnGap) || 0); };
    for (let f = parseFloat(getComputedStyle(s).fontSize), i = 0; room() < -.5 && f > 10 && i < 24; i++) s.style.fontSize = (f *= .96) + 'px'; }
  const h = el('mpin').querySelector('h2'); if (h) { h.style.fontSize = ''; for (let i = 0, f = 25; h.scrollWidth > h.clientWidth + 1 && i < 14; i++) h.style.fontSize = (f *= .95) + 'px'; }
}

// ---------- завантаження й показ
const loading = {};
function load() {        // кожна карта вантажить лише свою місцевість
  const k = R ? 'realm' : 'march'; return loading[k] ||= Promise.all([...Object.entries({...(R ? {land: 0, crater: 0} : {terrain: 0, terrain_calm: 0}), cap_white_1: 0, cap_white_2: 0, cap_white_3: 0, shrine: 0, vault: 0, siege: 0, banner: 0, pennant: 0, ...(R ? {} : Object.fromEntries(Object.values(DECO).map(n => ['n_' + n, 0]))), ...Object.fromEntries(Object.keys(GOD_SLUG).map(n => ['em_' + n, EM(n)])), swords: SWORDS}).map(([n, u]) => pic(n, u || IMG(n))),
    document.fonts.load('700 15px Philosopher')]).catch(e => { loading[k] = null; throw e; });
}
const pic = (n, u) => new Promise((ok, no) => { const i = new Image(); i.onload = () => { I[n] = i; ok(); }; i.onerror = () => no(new Error(n)); i.src = u; });
function build() {
  if (el('mp')) return; const s = document.createElement('style'); s.textContent = CSS; document.head.append(s);
  const d = document.createElement('div'); d.id = 'mp'; d.hidden = true; d.innerHTML = HTML; document.body.append(d); cv = el('mpc'); g = cv.getContext('2d'); hands();
  el('mpwhole').onclick = () => { shut(); whole(); }; el('mphome').onclick = () => { shut(); if (cap) fly(cap, homeZ(), .55); }; el('mpx').onclick = shut; el('mpsiege').onclick = toSiege;
  addEventListener('resize', size); addEventListener('keydown', e => { if (on && e.key === 'Escape' && !$('ov').classList.contains('on')) el('mpcard').classList.contains('on') ? shut() : close(); });
}
const ask1 = a => sendm({t: R ? 'realm' : 'march', ...a});
function open() { closeOv(); if (on && ready && shown) shut(); if (R !== REALM_ON) { R = REALM_ON; ready = shown = false; } wait = 'open'; if (!ask1({a: 'state'})) wait = ''; }
function close() { on = shown = false; clearInterval(pulse); if (el('mp')) el('mp').hidden = true; }
function toSiege() { const s = urgent(); if (!s) return; const c = C.get(key(s.q, s.r)); fly(c, Math.max(z, homeZ()), .3); setTimeout(() => on && pick(C.get(key(s.q, s.r))), calm ? 0 : 480); }
async function reveal() {
  build(); on = true; el('mp').hidden = false; ui(); if (!shown) { closeOv(); view = null; sel = null; el('mpcard').classList.remove('on'); }
  if (!ready) { el('mpload').hidden = false; el('mpload').textContent = t('Розгортаємо карту…'); }
  try { await load(); } catch (e) { el('mpload').textContent = t('Карта не завантажилась. Перевір зв’язок і спробуй ще раз.'); return; }
  if (!on) return; const fresh = !shown; ready = shown = true; el('mpload').hidden = true; size();
  if (fresh) { clearInterval(pulse); pulse = setInterval(() => { if (sel && sel.can && !calm && !document.hidden) ask(); }, 50); const s = urgent();
    if (st().won) { center(C.get('0,0'), homeZ(), .3); finished(); } else if (s && !first) { const c = C.get(key(s.q, s.r)); center(c, homeZ(), .3); pick(c); } else { center(cap, homeZ(), .55); if (s) pick(C.get(key(s.q, s.r))); }
    const rk = R ? 'vb_realm_rules' : 'vb_march_rules'; if (first && !s && !lsGet(rk)) { lsSet(rk, '1'); rules(); } first = false; }
  else card(); ask();
}
// вікно до карти: ще зачинено або вибір покровителя
function locked(n) { wn('march', {ic: PLT('gt_swords'), ttl: t('Війна за землі'), body: `<p>${REALM_ON ? t('Одна карта на всіх. Бери дикі землі, клич друзів у сусіди й бийся з іншими гравцями за ділянки.') : t('Веди свої знамена дикими землями, бери ділянки й дійди до Кратера шостої іскри.')}</p><p><b>${t('Відкриється після 5 партій. Лишилось: {n}.', {n})}</b></p>`, foot: `<button onclick="closeOv()">${t('Зрозуміло')}</button>`}); }
function choose() { wn('march', {ic: PLT('gt_swords'), ttl: R ? t('Війна за землі') : t('Новий похід'), cls: 'medfull', body: `<p>${R ? t('Обери бога-покровителя, і отримаєш столицю та 6 ділянок. Битися можна будь-якою колодою.') : t('Обери бога-покровителя. Данина приносить скрині з його нагородами. Битися можна будь-якою колодою.')}</p>` + GODS.filter(x => GOD_SLUG[x]).map(x => WR(EM(x), gn(x), `MP.begin('${x}')`)).join(''), foot: CLOSE_B()}); }

// ---------- відповіді сервера
function msg(m) {
  if (m.t === 'realmcall') return call(m);
  if (m.t === 'marchaid') { const w = m.siege === 'won', n = {name: m.name}; (m.won ? toastOk : toast)(m.won ? (w ? t('{name} здобуває для тебе ділянку!', n) : t('{name} здобуває перемогу у твоїй облозі!', n)) : t('{name} програє бій. Твоя облога триває.', n)); if (on && !R) ask1({a: 'state'}); return; }
  const w = wait; wait = ''; if (m.t === 'realm') { m.at = performance.now() / 1000; if (m.state) CALLS = m.state.sieges.filter(q => !q.mine && q.phase === 'wait').length; } take(m);
  if (m.join) return goRoom(m.join);
  if (m.aid) return aidWin(m.aid);
  if (w === 'aidlive') { if (m.aid_battle && !here(m.aid_battle)) aidLive(m.aid_battle); return; }
  if (w === 'aid' || w === 'fight') { close(); closeOv(); MM_SHOWN = true; mmClose(); return; }
  if ((w === 'claim' || w === 'giveup') && S && S.march) return close();       // бій у цій кімнаті скінчився: видно вікно підсумку
  if (w === 'open' && !m.state) return m.games_left ? locked(m.games_left) : choose();
  if (w === 'begin' || w === 'join') { first = true; shown = false; }
  if (!m.state || !(on || w === 'open' || w === 'begin' || w === 'join')) return;
  if (m.got) { toastOk(m.got.chests ? t('Данину зібрано. На тебе чекає скриня!') : t('Данину зібрано.')); haptic('medium'); }
  if (m.call) share(m.call);
  reveal();
}
const fail = () => { const w = wait; wait = ''; if (w === 'aidinfo') { aidSeen(aidCode); wait = 'aidlive'; ask1({a: 'state'}); } };       // заклик відхилено: може, інший бій підмоги ще триває
// команди з картки
const act = (a, x) => { wait = a; if (!ask1({a, ...x})) wait = ''; haptic('medium'); };
function siege() { if (sel) act('siege', {q: sel.q, r: sel.r}); }
function friend() { shareUrl(inviteLink(''), t('Приходь у «Знамена Богів»: воюватимемо за землі поруч!')); }
const here = code => (L && L.code) === code || (S && S.code) === code;
function goRoom(code) { if (here(code)) return close(); lsSet('vb_room', code); const d = qs.get('dev'); location.href = location.pathname + (d ? '?dev=' + encodeURIComponent(d) : ''); }

// ---------- підмога
function link(code) {
  const r = myRef(), sp = 'a-' + code + (r ? '_' + r : '');
  if (!isWebGuest() && CFG.bot && CFG.app) return `https://t.me/${CFG.bot}/${CFG.app}?startapp=${sp}`;
  if (!isWebGuest() && CFG.bot && !qs.get('dev')) return `https://t.me/${CFG.bot}?start=${sp}`;
  return location.origin + location.pathname + '?aid=' + code + (r ? '&ref=' + r : '');
}
function share(code) { shareUrl(link(code), t('Я облягаю ділянку у «Знаменах Богів». Прийди на підмогу й переможи гарнізон!')); }
let aidCode = '';
function aidAsk(code) { R = false; aidCode = code; wait = 'aidinfo'; ask1({a: 'aidinfo', code}); }
function aidLive(code) {      // бій підмоги лишився в іншій кімнаті
  wn('aid', {ic: PLT('gt_swords'), ttl: t('Підмога другові'), body: `<p>${t('Твій попередній бій на підмозі ще триває.')}</p>`,
    foot: `<button class="wide" onclick="MP.goRoom('${code}')">${t('Повернутись до бою')}</button><button class="ghost full" onclick="closeOv();MP.giveup(1)">${t('Здатися')}</button>`});
}
function aidWin(a) {          // спершу дочекатися, поки новачок закриє вступ чи інше вікно
  const go = () => { if ($('ov').classList.contains('on')) return setTimeout(go, 400);
    wn('aid', {ic: EM(a.god), ttl: t('Підмога другові'), body: `<p>${t('{name} тримає облогу й кличе тебе на підмогу.', {name: esc(a.name)})}</p><p>${t('Гарнізон захищає {god}. Обери свою колоду й переможи його.', {god: gn(a.god)})}</p><p>${t('Твоя перемога зарахується другові, а ти отримаєш +1 до скрині. Поразка другові не зашкодить.')}</p>`,
      foot: `<button class="wide" onclick="MP.aidGo()">${t('Прийти на підмогу')}</button><button class="ghost full" onclick="MP.aidNo()">${t('Не зараз')}</button>`}); }; go();
}
return {msg, fail, friend, claim: id => act('claim', {id}), open, close, shut, god, rules, tribute, choose, siege, locked, pick, ui, draw, whole, aidAsk, aidWin, size,
  begin: p => { closeOv(); R ? act('join', {patron: p, ref: parseStart().ref || qs.get('ref') || ''}) : act('begin', {patron: p}); }, fight: id => { if (id) R = true; act('fight', id ? {id} : {}); }, collect: () => act('tribute'), call: () => act('call'),
  aidGo: () => { aidSeen(aidCode); act('aid', {code: aidCode}); }, aidNo: () => { aidSeen(aidCode); closeOv(); }, goRoom, leave: id => { if (confirm(t('Зняти облогу? Наказ не повернеться.'))) act('leave', id ? {id} : {}); },
  giveup: (aid, id) => { if (confirm(t('Здатися?'))) act('giveup', id ? {id} : aid ? {aid: 1} : {}); }, back: () => goRoom(M.battle),
  resume: () => { if (on) ask1({a: 'state'}); }, get on() { return on; }, get ready() { return ready; }, get M() { return M; }, get R() { return R; }, cell: k => all.filter(c => c.kind === k), can: () => all.filter(c => c.can), find: (q, r) => C.get(key(q, r))};
})();
