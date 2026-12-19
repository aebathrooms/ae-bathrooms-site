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

/* Google supplies the rating and count. Connect only when a visitor asks to see them. */
(() => {
  'use strict';
  const badge = document.querySelector('[data-google-rating]');
  if (!badge || typeof HTMLDialogElement === 'undefined'
      || typeof HTMLDialogElement.prototype.showModal !== 'function') return;
  const card = document.createElement('dialog');
  card.className = 'review-card';
  card.id = 'google-rating-card';
  card.setAttribute('aria-labelledby', 'google-rating-title');
  card.innerHTML = `
    <div class="review-heading">
      <h2 id="google-rating-title">Google reviews</h2>
      <button type="button" aria-label="Close Google reviews" autofocus>×</button>
    </div>
    <div class="review-map"></div>
    <div class="review-actions">
      <a class="button" target="_blank" rel="noopener">Read reviews on Google <span aria-hidden="true">↗</span></a>
    </div>`;
  card.querySelector('a').href = badge.href;
  document.body.appendChild(card);
  const slot = card.querySelector('.review-map');
  badge.setAttribute('aria-haspopup', 'dialog');
  badge.setAttribute('aria-controls', card.id);
  card.querySelector('button').addEventListener('click', () => card.close());
  card.addEventListener('click', e => {
    if (e.target === card) card.close();
  });
  card.addEventListener('close', () => {
    if (!card.open) slot.replaceChildren();
  });
  badge.addEventListener('click', e => {
    if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    // Keep the ordinary Google link usable if the browser cannot open the dialog.
    try { card.showModal(); } catch { return; }
    e.preventDefault();
    const frame = document.createElement('iframe');
    frame.title = 'AE Bathrooms and Kitchens Fitters Ltd rating and review count on Google Maps';
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.allowFullscreen = true;
    frame.src = 'https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d225110.6245120584!2d-2.4547585499999998!3d53.56516605!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x2e278196ef3ee8fb%3A0xca3e3ce1944b9922!2sAE%20Bathrooms%20and%20Kitchens%20Fitters%20Ltd!5e1!3m2!1sen!2sbg!4v1797662652495!5m2!1sen!2sbg';
    slot.replaceChildren(frame);
  });
})();
