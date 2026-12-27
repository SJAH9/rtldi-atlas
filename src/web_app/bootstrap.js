(() => {
  if (!/^https?:$/.test(location.protocol)) return;
  const current = new URL(location.href);
  const translated = current.hostname.endsWith('.translate.goog') ||
    current.searchParams.has('_x_tr_tl');
  if (translated || current.searchParams.get('plain') === '1') {
    // Preserve the direct reading path when a translation service follows
    // links. The app frame would otherwise introduce another document.
    document.addEventListener('click', event => {
      const link = event.target.closest('a[href]');
      if (!link || link.hasAttribute('download')) return;
      const target = new URL(link.href, current);
      if (target.origin === current.origin && /\.html$/.test(target.pathname)) {
        target.searchParams.set('plain', '1');
        link.href = target.href;
      }
    }, true);
    return;
  }
  if (window.self !== window.top) {
    document.documentElement.classList.add('atlas-embedded');
    return;
  }
  const view = (current.pathname.split('/').pop() || 'index.html') + current.search + current.hash;
  const app = new URL('app.html', current);
  app.searchParams.set('view', view);
  location.replace(app.href);
})();
