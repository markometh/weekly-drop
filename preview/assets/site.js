/* The Weekly Drop — light/dark switch, mobile issue menu, brand filter, search. */
(function () {
  var root = document.documentElement;

  // Light / dark: follows the device until the reader picks one; the choice is remembered.
  function markTheme() {
    var t = root.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    document.querySelectorAll('[data-theme-set]').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.themeSet === t); });
  }
  document.querySelectorAll('[data-theme-set]').forEach(function (b) {
    b.addEventListener('click', function () {
      root.dataset.theme = b.dataset.themeSet;
      try { localStorage.setItem('wd-theme', b.dataset.themeSet); } catch (e) {}
      markTheme();
    });
  });
  markTheme();

  // Mobile issue menu: bring the open issue into view.
  var cur = document.querySelector('.mnav a.on');
  if (cur && cur.parentNode.offsetLeft > innerWidth / 2) cur.parentNode.parentNode.scrollLeft = cur.parentNode.offsetLeft - 14;

  // Issue pages: sort by brand.
  var brandSel = document.getElementById('brandsel');
  if (brandSel) brandSel.addEventListener('change', function () {
    var v = brandSel.value;
    document.querySelectorAll('.area article').forEach(function (a) { a.hidden = !!v && a.dataset.brand !== v; });
    document.querySelectorAll('.area .brand').forEach(function (b) {
      var n = b.querySelectorAll('article:not([hidden])').length;
      b.hidden = n === 0;
      b.querySelector('.n').textContent = n;
    });
    document.querySelectorAll('.area').forEach(function (s) {
      var n = s.querySelectorAll('article:not([hidden])').length;
      s.classList.toggle('empty', !!v && n === 0);
      s.classList.toggle('filtered', !!v);
    });
    var first = v && document.querySelector('.area article:not([hidden])');
    if (first) first.closest('.area').scrollIntoView({ behavior: 'smooth' });
  });

  // Search page: sidebar field (desktop) and page field + brand select (mobile) stay in sync.
  var res = document.getElementById('res');
  if (!res) return;
  var q = document.getElementById('q'), qm = document.getElementById('qm'), bm = document.getElementById('bm'),
      info = document.getElementById('info'), data = [];
  function esc(s) { return String(s || '').replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function show() {
    var t = q.value.trim().toLowerCase(), br = bm.value;
    if (t.length < 2 && !br) { res.innerHTML = ''; info.textContent = data.length + ' releases across all issues. Type at least 2 letters or pick a brand.'; return; }
    var words = t.length < 2 ? [] : t.split(/\s+/);
    var hits = data.filter(function (r) {
      var hay = [r.n, r.b, r.c, r.w, r.s, r.a].join(' ').toLowerCase();
      return (!br || String(r.b).toUpperCase() === br) && words.every(function (w) { return hay.indexOf(w) > -1; });
    });
    info.textContent = hits.length + ' result' + (hits.length === 1 ? '' : 's');
    res.innerHTML = hits.slice(0, 90).map(function (r) {
      return '<article><a class="pic" href="' + esc(r.u) + '" target="_blank" rel="noopener"><span>' + esc(r.b) + '</span>' +
        (r.m ? '<img src="' + esc(r.m) + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</a>' +
        '<p class="cap"><b>' + esc(r.n) + '</b><br>' + esc(r.c) + '<br>' + esc(r.p) + ' — ' + esc(r.d) + '<br>' + esc(r.w) + (r.s ? '<br><b>' + esc(r.s) + '</b>' : '') + '</p>' +
        '<p class="why"><a href="issues/' + esc(r.i) + '.html">Issue ' + esc(r.l) + '</a> · ' + esc(r.a) + '</p>' +
        '<a class="shop" href="' + esc(r.u) + '" target="_blank" rel="noopener">SHOP</a></article>';
    }).join('');
  }
  q.form.addEventListener('submit', function (e) { e.preventDefault(); });
  q.addEventListener('input', function () { qm.value = q.value; show(); });
  qm.addEventListener('input', function () { q.value = qm.value; show(); });
  bm.addEventListener('change', show);
  fetch('search.json').then(function (r) { return r.json(); }).then(function (d) {
    data = d;
    var u = new URLSearchParams(location.search).get('q');
    if (u) q.value = qm.value = u;
    show();
  }).catch(function () { info.textContent = 'Search index could not be loaded.'; });
  (innerWidth > 800 ? q : qm).focus();
})();
