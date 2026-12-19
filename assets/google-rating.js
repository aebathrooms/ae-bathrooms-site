/* One standard Places UI Kit component per page. Never store ratings or review totals. */
(() => {
  'use strict';
  const host = document.querySelector('[data-ae-reviews]');
  if (!host || document.documentElement.hasAttribute('data-preview')
      || location.protocol !== 'https:'
      || location.hostname !== 'aebathroomsandkitchensfittersltd.co.uk') return;

  // Public Maps JavaScript browser key. Restrict in Cloud to this HTTPS site and required APIs.
  const key = 'RESTRICTED_BROWSER_KEY';
  if (!key.startsWith('AIza')) return;
  const fallback = host.querySelector('a');
  const widget = document.createElement('gmp-place-details-compact');
  widget.setAttribute('orientation', 'horizontal');
  widget.innerHTML = `
    <gmp-place-details-place-request place="ChIJ--g-75aBJy4RIplLlOE8Pso"></gmp-place-details-place-request>
    <gmp-place-name></gmp-place-name>
    <gmp-place-rating></gmp-place-rating>
    <gmp-place-attribution></gmp-place-attribution>`;

  let failed = false;
  function fallbackOnly() {
    failed = true;
    clearTimeout(deadline);
    widget.remove();
    fallback.hidden = false;
    host.classList.remove('has-rating');
  }

  const deadline = setTimeout(fallbackOnly, 15000);
  widget.addEventListener('gmp-error', fallbackOnly);
  widget.addEventListener('gmp-load', () => {
    if (failed) return;
    clearTimeout(deadline);
    host.classList.add('has-rating');
    fallback.hidden = true;
  });
  window.gm_authFailure = fallbackOnly;
  window.aeGoogleReady = async () => {
    try {
      await google.maps.importLibrary('places');
      if (!failed && !widget.isConnected) host.appendChild(widget);
    } catch { fallbackOnly(); }
  };
  const loader = document.createElement('script');
  loader.async = true;
  loader.onerror = fallbackOnly;
  loader.referrerPolicy = 'strict-origin-when-cross-origin';
  loader.src = 'https://maps.googleapis.com/maps/api/js?' + new URLSearchParams({
    key, v: 'weekly', loading: 'async', callback: 'aeGoogleReady',
    language: 'en', region: 'GB', auth_referrer_policy: 'origin'
  });
  document.head.appendChild(loader);
})();
