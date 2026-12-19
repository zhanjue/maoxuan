(() => {
  const replay = new URLSearchParams(location.search).get('intro') === '1';
  const key = 'maoxuan.opened.v1';
  if (location.hash || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (!replay) {
    try {
      if (localStorage.getItem(key)) return;
      localStorage.setItem(key, '1');
    } catch { return; }
  }
  const sheet = document.createElement('div');
  sheet.className = 'scroll-intro';
  sheet.setAttribute('aria-hidden', 'true');
  sheet.innerHTML = '<div>毛选书屋<span>第一卷</span></div>';
  const controller = new AbortController();
  function finish() {
    controller.abort();
    sheet.remove();
  }
  for (const type of ['click','keydown','wheel','touchmove','pagehide']) {
    window.addEventListener(type, finish, {capture:true, passive:true, signal:controller.signal});
  }
  sheet.addEventListener('animationend', e => {
    if (e.animationName === 'unroll') finish();
  });
  document.body.append(sheet);
  setTimeout(finish, 1800);
})();
