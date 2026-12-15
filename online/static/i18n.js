window.LANG_NAMES = {uk: 'Українська', en: 'English', ru: 'Русский'};   // назви мов не перекладаємо
// Локалізація інтерфейсу «Знамен Богів». Українська — першоджерело: ключ t('…') — це українська фраза (без словника uk).
// Словники ru/en лежать у /static/i18n/ui_<lang>.js (window.UI = {ключ: переклад}); завантажуються синхронно до основного скрипта.
// Множина: tn(['…карту','…карти','…карт'], n) — три українські форми; у словнику ключ — третя форма, значення — масив форм мови.
(function () {
  const LANGS = ['uk', 'ru', 'en'], V = 23;     // V — збільшуйте після зміни словників або цього файлу (обхід кешу); те саме число — в index.html у i18n.js?v=
  const tg = window.Telegram && Telegram.WebApp;
  // uk → uk; ru, be, kk → ru; решта → en (Telegram language_code; поза Telegram — мова браузера)
  function norm(l) {
    l = String(l || '').toLowerCase().split(/[-_]/)[0];
    if (LANGS.includes(l)) return l;
    if (['be', 'kk'].includes(l)) return 'ru';
    return l ? 'en' : 'uk';
  }
  function detect() {
    let s = null; try { s = localStorage.getItem('vb_lang'); } catch (e) {}
    if (LANGS.includes(s)) return s;
    const u = tg && tg.initDataUnsafe && tg.initDataUnsafe.user;
    return norm((u && u.language_code) || navigator.language || 'uk');
  }
  const LANG = detect();
  window.LANG = LANG; window.UI = {};
  document.documentElement.lang = LANG;
  window.LOC = {uk: 'uk-UA', ru: 'ru-RU', en: 'en-US'}[LANG];
  if (LANG !== 'uk') document.write('<script src="/static/i18n/ui_' + LANG + '.js?v=' + V + '"><\/script>');

  const fill = (s, v) => v ? s.replace(/\{(\w+)\}/g, (m, n) => v[n] ?? m) : s;
  window.t = (k, v) => fill((LANG !== 'uk' && window.UI[k]) || k, v);
  // множина: forms = [одна, кілька, багато] українською
  window.tn = (forms, n, v) => {
    v = Object.assign({n}, v || {});
    if (LANG === 'uk') {
      const a = Math.abs(n), f = a % 10 === 1 && a % 100 !== 11 ? 0 : a % 10 >= 2 && a % 10 <= 4 && (a % 100 < 12 || a % 100 > 14) ? 1 : 2;
      return fill(forms[f], v);
    }
    const tr = window.UI[forms[2]];
    if (!tr) return fill(forms[2], v);
    const a = Math.abs(n);
    const f = LANG === 'en' ? (a === 1 ? 0 : 1) : (a % 10 === 1 && a % 100 !== 11 ? 0 : a % 10 >= 2 && a % 10 <= 4 && (a % 100 < 12 || a % 100 > 14) ? 1 : 2);
    return fill(tr[Math.min(f, tr.length - 1)], v);
  };
  window.gn = g => t(g);                                   // назва бога (ключ — українське ім'я, id лишається українським)
  // стан/вміння з числом: «Броня 2» → «Armor 2», «Опік 1», «+1/+1», «Борг 1»
  window.kt = s => { const m = /^(.*?)(\s+[\d+\/\-]+)?$/.exec(String(s)); return m && m[2] ? t(m[1]) + m[2] : t(String(s)); };
  window.applyStatic = (root) => {
    (root || document).querySelectorAll('[data-i18n]').forEach(e => { e.textContent = t(e.dataset.i18n); });
    (root || document).querySelectorAll('[data-i18n-title]').forEach(e => { e.title = t(e.dataset.i18nTitle); });
    (root || document).querySelectorAll('[data-i18n-aria]').forEach(e => { e.setAttribute('aria-label', t(e.dataset.i18nAria)); });
    document.title = t('Знамена Богів');
  };
  window.setLang = l => {
    if (!LANGS.includes(l) || l === LANG) return;
    try { localStorage.setItem('vb_lang', l); } catch (e) {}
    location.reload();
  };
  // перемикач мови (лобі й меню ☰)
  window.langBar = () => '<div class="langbar">' + LANGS.map(l => `<button class="${l === LANG ? '' : 'ghost'}" onclick="setLang('${l}')">${{uk: 'Українська', ru: 'Русский', en: 'English'}[l]}</button>`).join('') + '</div>';
  window.LANG_SHORT = {uk: 'УКР', ru: 'РУС', en: 'ENG'}[LANG];     // підпис кнопки мови в лобі
  window.i18nQuery = () => 'lang=' + LANG;
  // рядок для JS у HTML-атрибуті onclick="…": в одинарних лапках, зі зведеними символами
  window.jsq = s => "'" + String(s).replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;') + "'";
})();
