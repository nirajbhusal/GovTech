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
      count = doc.getElementById('count'), empty = doc.getElementById('empty'), emptyServices = doc.getElementById('empty-services');
  var chips = [].slice.call(doc.querySelectorAll('.chip'));
  var vbtns = [].slice.call(doc.querySelectorAll('.vbtn'));
  var cards = [].slice.call(doc.querySelectorAll('#cards .card'));
  var serviceCards = [].slice.call(doc.querySelectorAll('#services .card'));
  var rows = [].slice.call(doc.querySelectorAll('#phones tbody tr'));
  var groups = [].slice.call(doc.querySelectorAll('#cards .group'));
  var cats = [].slice.call(doc.querySelectorAll('#cards .cat'));
  var state = { cat: 'all', view: 'cards' };
  function isNe() { return root.getAttribute('data-lang') === 'ne'; }

  function matches(el, terms, p, onlyLive) {
    if (!el.classList.contains('service')) {
      if (state.cat !== 'all' && el.getAttribute('data-cat') !== state.cat) return false;
      if (p && el.getAttribute('data-prov') !== p) return false;
      if (onlyLive && el.getAttribute('data-status') !== 'live') return false;
    }
    var t = el._t || (el._t = norm(el.textContent + ' ' + (el.getAttribute('data-k') || '')));
    for (var i = 0; i < terms.length; i++) if (t.indexOf(terms[i]) === -1) return false;
    return true;
  }

  function apply() {
    var terms = norm(q.value).split(' ').filter(Boolean), p = prov.value, onlyLive = live.checked;
    var shown = 0, shownRows = 0, shownServices = 0, i;
    if (emptyServices) emptyServices.hidden = true;
    for (i = 0; i < cards.length; i++) { var ok = matches(cards[i], terms, p, onlyLive); cards[i].hidden = !ok; if (ok) shown++; }
    for (i = 0; i < serviceCards.length; i++) { var ok3 = matches(serviceCards[i], terms, p, onlyLive); serviceCards[i].hidden = !ok3; if (ok3) shownServices++; }
    for (i = 0; i < rows.length; i++) { var ok2 = matches(rows[i], terms, p, onlyLive); rows[i].hidden = !ok2; if (ok2) shownRows++; }
    for (i = 0; i < groups.length; i++) groups[i].hidden = !groups[i].querySelector('.card:not([hidden])');
    for (i = 0; i < cats.length; i++) cats[i].hidden = !cats[i].querySelector('.card:not([hidden])');
    if (state.view === 'services') {
      if (empty) empty.hidden = true;
      if (emptyServices) emptyServices.hidden = shownServices !== 0;
      count.textContent = isNe()
        ? shownServices + ' / ' + serviceCards.length + ' सेवा'
        : shownServices + (shownServices === 1 ? ' service' : ' services') + ' of ' + serviceCards.length;
    } else if (state.view === 'phones') {
      empty.hidden = shownRows !== 0;
      count.textContent = isNe()
        ? shownRows + ' / ' + (shownRows === 1 ? ' फोन लाइन' : ' फोन लाइन')
        : shownRows + (shownRows === 1 ? ' phone line' : ' phone lines');
    } else {
      empty.hidden = shown !== 0;
      count.textContent = isNe()
        ? shown + ' / ' + cards.length + ' कार्यालय'
        : shown + (shown === 1 ? ' office' : ' offices') + ' of ' + cards.length;
    }
    try {
      var params = [];
      if (q.value) params.push('q=' + encodeURIComponent(q.value));
      if (state.cat !== 'all') params.push('level=' + state.cat);
      if (p) params.push('province=' + encodeURIComponent(p));
      if (onlyLive) params.push('live=1');
      if (state.view === 'phones') params.push('view=phones');
      if (state.view === 'services') params.push('view=services');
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
    root.classList.toggle('v-services', v === 'services');
    if (v === 'services') setCat('all');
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

  // mobile menu toggle
  var mb = doc.querySelector('.menu-btn');
  var tools = doc.querySelector('.tools');
  if (mb && tools) {
    mb.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = tools.classList.toggle('open');
      mb.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    doc.addEventListener('click', function (e) {
      if (!tools.contains(e.target)) { tools.classList.remove('open'); mb.setAttribute('aria-expanded', 'false'); }
    });
  }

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

  // service card links: switch to the Offices view and show the office
  doc.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('.services-view a') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (href.charAt(0) === '#') {
      var target = null;
      try { target = doc.querySelector(href); } catch (err) { target = null; }
      if (target) {
        e.preventDefault();
        q.value = ''; prov.value = ''; live.checked = false; setCat('all'); setView('cards'); apply();
        setTimeout(function () { target.scrollIntoView({ block: 'start', behavior: 'smooth' }); }, 50);
      }
      return;
    }
    if (href.indexOf('?') === 0) {
      e.preventDefault();
      try {
        var sp = new URLSearchParams(href.slice(1));
        if (sp.get('q')) q.value = sp.get('q'); else q.value = '';
        if (sp.get('level')) setCat(sp.get('level')); else setCat('all');
        if (sp.get('province')) prov.value = sp.get('province'); else prov.value = '';
        live.checked = sp.get('live') === '1';
        setView('cards');
      } catch (err) {}
      apply();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  });

  function updatePlaceholder() {
    if (!q) return;
    var ne = isNe();
    var ph = ne ? (q.getAttribute('data-ph-ne') || q.placeholder) : (q.getAttribute('data-ph-en') || q.placeholder);
    q.placeholder = ph;
  }
  updatePlaceholder();

  var lb = doc.querySelector('.lang-btn');
  if (lb) {
    lb.setAttribute('aria-pressed', isNe() ? 'true' : 'false');
    lb.addEventListener('click', function () {
      var next = isNe() ? 'en' : 'ne';
      if (next === 'ne') root.setAttribute('data-lang', 'ne'); else root.removeAttribute('data-lang');
      lb.setAttribute('aria-pressed', next === 'ne' ? 'true' : 'false');
      try { localStorage.setItem('gtn-lang', next); } catch (e) {}
      updatePlaceholder();
      apply();
    });
  }

  // back-to-top control on very long pages
  var topBtn = doc.createElement('button');
  topBtn.type = 'button';
  topBtn.className = 'back-to-top';
  topBtn.setAttribute('aria-label', 'Back to top');
  topBtn.textContent = '\u2191';
  doc.body.appendChild(topBtn);
  function updateTop() { topBtn.classList.toggle('show', window.scrollY > 600); }
  window.addEventListener('scroll', updateTop, { passive: true });
  updateTop();
  topBtn.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });

  // start from the address, so a filtered view can be shared
  try {
    var sp = new URLSearchParams(location.search);
    if (sp.get('q')) q.value = sp.get('q');
    if (sp.get('level')) setCat(sp.get('level'));
    if (sp.get('province')) prov.value = sp.get('province');
    if (sp.get('live') === '1') live.checked = true;
    if (sp.get('view') === 'phones') setView('phones');
    if (sp.get('view') === 'services') setView('services');
  } catch (e) {}
  apply();
})();
