(() => {
  'use strict';
  const menu = document.getElementById('menu-button');
  const nav = document.getElementById('site-nav');
  const toggle = open => {
    menu.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('open', open);
  };
  menu.addEventListener('click', () => {
    toggle(!nav.classList.contains('open'));
    if (nav.classList.contains('open')) nav.querySelector('a').focus({preventScroll: true});
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && nav.classList.contains('open')) {
      toggle(false);
      menu.focus();
    }
  });
  document.addEventListener('click', e => {
    if (!menu.contains(e.target)) toggle(false);
  });
  nav.addEventListener('focusout', e => {
    if (e.relatedTarget && !nav.contains(e.relatedTarget) && e.relatedTarget !== menu) toggle(false);
  });
  const preview = document.documentElement.hasAttribute('data-preview')
    || location.protocol === 'file:' || ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
  const banner = document.getElementById('cookie');
  const settings = document.getElementById('cookies-open');
  let choice;
  try { choice = localStorage.getItem('ck2'); } catch {}
  const measurement = 'G-4H8CX9SWMC';
  function analytics() {
    if (preview || choice !== 'a' || window._ga) return;
    window._ga = 1;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', measurement);
    const script = document.createElement('script');
    script.src = 'https://www.googletagmanager.com/gtag/js?id=' + measurement;
    script.async = true;
    document.head.appendChild(script);
  }
  banner.hidden = preview || choice === 'a' || choice === 'r';
  analytics();
  settings.addEventListener('click', () => {
    banner.hidden = false;
    banner.querySelector('button').focus({preventScroll:true});
  });
  banner.querySelectorAll('button').forEach(button => button.addEventListener('click', () => {
    choice = button.dataset.consent;
    banner.hidden = true;
    if (preview) return;
    window['ga-disable-' + measurement] = choice !== 'a';
    try { localStorage.setItem('ck2', choice); } catch { return; }
    analytics();
  }));
})();
