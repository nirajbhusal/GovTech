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
  var q = doc.getElementById('q'), prov = doc.getElementById('prov'), live = doc.getElementById('live'),
      count = doc.getElementById('count'), empty = doc.getElementById('empty');
  var chips = [].slice.call(doc.querySelectorAll('.chip'));
  var vbtns = [].slice.call(doc.querySelectorAll('.vbtn'));
  var cards = [].slice.call(doc.querySelectorAll('#cards .card'));
  var rows = [].slice.call(doc.querySelectorAll('#phones tbody tr'));
  var groups = [].slice.call(doc.querySelectorAll('#cards .group'));
  var cats = [].slice.call(doc.querySelectorAll('#cards .cat'));
  var state = { cat: 'all', view: 'cards' };

  // the text a card or phone row is searched by: what it shows, its extra words, and its numbers as plain digits
  function searchText(el) {
    var link = el.querySelector('th a'), card = link ? doc.getElementById(link.getAttribute('href').slice(1)) : el;
    var tels = [].map.call(el.querySelectorAll('a[href^="tel:"]'), function (a) { return a.getAttribute('href').slice(4); });
    return norm([el.textContent, (card && card.getAttribute('data-k')) || '', tels.join(' ')].join(' '));
  }

  function matches(el, terms, p, onlyLive) {
    if (state.cat !== 'all' && el.getAttribute('data-cat') !== state.cat) return false;
    if (p && el.getAttribute('data-prov') !== p) return false;
    if (onlyLive && el.getAttribute('data-status') !== 'live') return false;
    var t = el._t || (el._t = searchText(el));
    for (var i = 0; i < terms.length; i++) if (t.indexOf(terms[i]) === -1) return false;
    return true;
  }

  function apply() {
    var terms = norm(q.value).split(' ').filter(Boolean), p = prov.value, onlyLive = live.checked;
    var shown = 0, shownRows = 0, i;
    for (i = 0; i < cards.length; i++) { var ok = matches(cards[i], terms, p, onlyLive); cards[i].hidden = !ok; if (ok) shown++; }
    for (i = 0; i < rows.length; i++) { var ok2 = matches(rows[i], terms, p, onlyLive); rows[i].hidden = !ok2; if (ok2) shownRows++; }
    for (i = 0; i < groups.length; i++) groups[i].hidden = !groups[i].querySelector('.card:not([hidden])');
    for (i = 0; i < cats.length; i++) cats[i].hidden = !cats[i].querySelector('.card:not([hidden])');
    empty.hidden = (state.view === 'phones' ? shownRows : shown) !== 0;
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
    var level = sp.get('level');
    if (chips.some(function (b) { return b.getAttribute('data-cat') === level; })) setCat(level);
    if (sp.get('province')) prov.value = sp.get('province');
    if (sp.get('live') === '1') live.checked = true;
    if (sp.get('view') === 'phones') setView('phones');
  } catch (e) {}
  apply();
})();
