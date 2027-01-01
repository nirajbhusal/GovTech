/* Landing page: the dark mode button, with the same storage key as the rest of the site, and old links to the poll. */
(function () {
  'use strict';
  if (location.hash === '#poll') { location.replace('https://govtechnepal.com/poll?lang=en'); return; }
  var root = document.documentElement, tb = document.querySelector('.theme-btn');
  var mb = document.querySelector('.menu-btn');
  var tools = document.querySelector('.tools');
  if (mb && tools) {
    mb.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = tools.classList.toggle('open');
      mb.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', function (e) {
      if (!tools.contains(e.target)) { tools.classList.remove('open'); mb.setAttribute('aria-expanded', 'false'); }
    });
  }
  root.classList.add('js');
  if (!tb) return;
  function dark() {
    var t = root.getAttribute('data-theme');
    return t ? t === 'dark' : (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
  }
  tb.setAttribute('aria-pressed', dark() ? 'true' : 'false');
  tb.addEventListener('click', function () {
    var next = dark() ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    tb.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
    try { localStorage.setItem('gtn-theme', next); } catch (e) {}
  });
})();
