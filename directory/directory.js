/* Nepal Government Directory: search, filters and the phone list switch.
   The page works without this file; it only hides what does not match. */
(function () {
  'use strict';
  var doc = document, root = doc.documentElement;
  root.classList.add('js');
  var DEV = { '०': '0', '१': '1', '२': '2', '३': '3', '४': '4', '५': '5', '६': '6', '७': '7', '८': '8', '९': '9' };
  function norm(s) {
    return (s || '').toLowerCase().replace(/[०-९]/g, function (c) { return DEV[c]; }).replace(/\s+/g, ' ').trim();
  }

  // Compare whole words in office names when literal search misses. These keys
  // are for matching only, never for displaying or translating a name.
  var roman = {
    अ:'a', आ:'a', इ:'i', ई:'i', उ:'u', ऊ:'u', ऋ:'ri', ए:'e', ऐ:'ai', ओ:'o', औ:'au',
    क:'k', ख:'kh', ग:'g', घ:'gh', ङ:'ng', च:'ch', छ:'chh', ज:'j', झ:'jh', ञ:'n',
    ट:'t', ठ:'th', ड:'d', ढ:'dh', ण:'n', त:'t', थ:'th', द:'d', ध:'dh', न:'n',
    प:'p', फ:'ph', ब:'b', भ:'bh', म:'m', य:'y', र:'r', ल:'l', व:'v',
    श:'sh', ष:'sh', स:'s', ह:'h',
    'ा':'a', 'ि':'i', 'ी':'i', 'ु':'u', 'ू':'u', 'ृ':'ri', 'े':'e', 'ै':'ai',
    'ो':'o', 'ौ':'au', 'ं':'n', 'ँ':'n'
  };
  function romanKey(s) {
    // Speakers vary in how they write vowels (karyalaya/karyalay), v/b/w and sh/s.
    return s.replace(/aa+/g, 'a').replace(/ee+/g, 'i').replace(/oo+/g, 'u')
      .replace(/sh/g, 's').replace(/chh/g, 'ch').replace(/swor/g, 'swar')
      .replace(/[vw]/g, 'b').replace(/^bidhyut$/, 'bidyut').replace(/^gaun/, 'gau')
      .replace(/ll/g, 'l').replace(/(.)a/g, '$1');
  }
  function nameKeys(el) {
    var heading = el.querySelector('h4, th a');
    var name = heading ? heading.textContent.replace(/[\u200c\u200d]/g, '').replace(/ाे/g, 'ो') : '';
    // Some compounds are also typed as separate words, or vice versa.
    name = name.replace(/(गाउँ|नगर|महानगर|उपमहानगर)पालिका/g, '$& $1 पालिका')
      .replace(/लोक\s+सेवा/g, '$& लोकसेवा').replace(/परिचयपत्र/g, '$& परिचय पत्र');
    var words = name.match(/[\u0900-\u094f]+/g) || [];
    return words.map(function (word) {
      return romanKey(word.replace(/./g, function (c) { return roman[c] || ''; }));
    });
  }
  // Only words not matched by the Nepali heading still need a literal match.
  function literalTerms(value) {
    var words = norm(value).split(' ').filter(Boolean);
    var keys = words.map(function (word) {
      var key = /^[a-z]{3,}$/.test(word) ? romanKey(word) : '';
      return key.length >= 2 ? key : '';
    });
    if (!keys.some(Boolean)) return function () { return words; };
    return function (el) {
      if (!el._nameKeys) el._nameKeys = nameKeys(el);
      return words.filter(function (word, i) {
        return !keys[i] || el._nameKeys.indexOf(keys[i]) === -1;
      });
    };
  }

  var q = doc.getElementById('q'), prov = doc.getElementById('prov'), live = doc.getElementById('live'),
      count = doc.getElementById('count'), empty = doc.getElementById('empty');
  var chips = [].slice.call(doc.querySelectorAll('.chip'));
  var vbtns = [].slice.call(doc.querySelectorAll('.vbtn'));
  var cards = [].slice.call(doc.querySelectorAll('#cards .card'));
  var rows = [].slice.call(doc.querySelectorAll('#phones tbody tr'));
  var groups = [].slice.call(doc.querySelectorAll('#cards .group'));
  var cats = [].slice.call(doc.querySelectorAll('#cards .cat'));
  var state = { cat: 'all', view: 'cards' };

  function matches(el, terms, p, onlyLive) {
    if (state.cat !== 'all' && el.getAttribute('data-cat') !== state.cat) return false;
    if (p && el.getAttribute('data-prov') !== p) return false;
    if (onlyLive && el.getAttribute('data-status') !== 'live') return false;
    var t = el._t || (el._t = norm(el.textContent + ' ' + (el.getAttribute('data-k') || '')));
    for (var i = 0; i < terms.length; i++) if (t.indexOf(terms[i]) === -1) return false;
    return true;
  }

  function apply() {
    var termsFor = literalTerms(q.value), p = prov.value, onlyLive = live.checked;
    var shown = 0, shownRows = 0, i;
    for (i = 0; i < cards.length; i++) { var ok = matches(cards[i], termsFor(cards[i]), p, onlyLive); cards[i].hidden = !ok; if (ok) shown++; }
    for (i = 0; i < rows.length; i++) { var ok2 = matches(rows[i], termsFor(rows[i]), p, onlyLive); rows[i].hidden = !ok2; if (ok2) shownRows++; }
    for (i = 0; i < groups.length; i++) groups[i].hidden = !groups[i].querySelector('.card:not([hidden])');
    for (i = 0; i < cats.length; i++) cats[i].hidden = !cats[i].querySelector('.card:not([hidden])');
    empty.hidden = shown !== 0;
    count.textContent = state.view === 'phones'
      ? shownRows + (shownRows === 1 ? ' phone line' : ' phone lines')
      : shown + (shown === 1 ? ' office' : ' offices') + ' of ' + cards.length;
    try {
      var params = [];
      if (q.value) params.push('q=' + encodeURIComponent(q.value));
      if (state.cat !== 'all') params.push('level=' + state.cat);
      if (p) params.push('province=' + encodeURIComponent(p));
      if (onlyLive) params.push('live=1');
      if (state.view === 'phones') params.push('view=phones');
      history.replaceState(null, '', location.pathname + (params.length ? '?' + params.join('&') : '') + location.hash);
    } catch (e) {}
  }

  function setCat(c) {
    state.cat = c;
    chips.forEach(function (b) { var on = b.getAttribute('data-cat') === c; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  }
  function setView(v) {
    state.view = v;
    root.classList.toggle('v-phones', v === 'phones');
    vbtns.forEach(function (b) { var on = b.getAttribute('data-view') === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  }

  chips.forEach(function (b) { b.addEventListener('click', function () { setCat(b.getAttribute('data-cat')); apply(); }); });
  vbtns.forEach(function (b) { b.addEventListener('click', function () { setView(b.getAttribute('data-view')); apply(); }); });
  var timer;
  q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(apply, 90); });
  prov.addEventListener('change', apply);
  live.addEventListener('change', apply);

  // a link from the phone list to an office card: show the cards again, clear filters that would hide it
  doc.addEventListener('click', function (e) {
    var a = e.target.closest ? e.target.closest('#phones tbody th a') : null;
    if (!a) return;
    q.value = ''; prov.value = ''; live.checked = false; setCat('all'); setView('cards'); apply();
  });

  // theme button, same storage key as the rest of the site
  var tb = doc.querySelector('.theme-btn');
  if (tb) {
    var dark = function () {
      var t = root.getAttribute('data-theme');
      return t ? t === 'dark' : (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    };
    tb.setAttribute('aria-pressed', dark() ? 'true' : 'false');
    tb.addEventListener('click', function () {
      var next = dark() ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      tb.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
      try { localStorage.setItem('gtn-theme', next); } catch (e) {}
    });
  }

  // start from the address, so a filtered view can be shared
  try {
    var sp = new URLSearchParams(location.search);
    if (sp.get('q')) q.value = sp.get('q');
    if (sp.get('level')) setCat(sp.get('level'));
    if (sp.get('province')) prov.value = sp.get('province');
    if (sp.get('live') === '1') live.checked = true;
    if (sp.get('view') === 'phones') setView('phones');
  } catch (e) {}
  apply();
})();
