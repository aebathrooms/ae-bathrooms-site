(() => {
  'use strict';
  const preview = document.documentElement.hasAttribute('data-preview')
    || location.protocol === 'file:' || ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
  const services = new Map([
    ['bathroom', 'Bathroom'],
    ['kitchen', 'Kitchen'],
    ['both', 'Bathroom and kitchen']
  ]);
  const form = document.querySelector('#quote form');
  const service = form?.elements.namedItem('service');
  const initial = new URLSearchParams(location.search).get('service');
  if (service && services.has(initial) && !service.value) service.value = services.get(initial);

  // Only fixed values can be passed as service context. Never forward field values or URLs.
  function serviceContext() {
    if (service) {
      for (const [key, value] of services) if (service.value === value) return key;
      return 'unspecified';
    }
    const route = location.pathname.replace(/\.html$/, '');
    if (route === '/bathroom-and-kitchen-renovation-bolton') return 'both';
    if (/^\/(howdens-|wren-)?kitchen-/.test(route)) return 'kitchen';
    if (/^\/(upvc-)?bathroom-/.test(route)) return 'bathroom';
    return 'unspecified';
  }
  function track(event, context) {
    try {
      if (!preview && localStorage.getItem('ck2') === 'a' && typeof window.gtag === 'function') {
        window.gtag('event', event, {service: context});
      }
    } catch { /* Storage and analytics failures must never block an enquiry. */ }
  }

  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link || preview || event.defaultPrevented) return;
    if (link.protocol === 'tel:') track('phone_click', serviceContext());
    else if (link.hostname === 'wa.me') track('whatsapp_click', serviceContext());
  });

  if (!form) return;
  const notice = document.getElementById('ae-enquiry-status');
  const fields = form.querySelector('fieldset');
  if (!notice || !fields) return;
  let pending = false;
  let sent = false;
  function show(state, text) {
    notice.dataset.state = state;
    notice.textContent = text;
    if (state !== 'sending') notice.focus();
  }

  form.addEventListener('submit', async event => {
    if (preview) {
      event.preventDefault();
      show('preview', 'Preview only. Your details have not been sent.');
      return;
    }
    if (pending || sent) {
      event.preventDefault();
      return;
    }
    // Leave the standard Web3Forms post in place for browsers without fetch.
    if (!window.fetch || !window.FormData || !window.AbortController) return;
    event.preventDefault();
    pending = true;
    const context = serviceContext();
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 30000);
    try {
      const body = new FormData(form);
      fields.disabled = true;
      show('sending', 'Sending your request…');
      const response = await fetch(form.action, {
        method: 'POST',
        headers: {Accept: 'application/json'},
        body,
        signal: controller.signal
      });
      const result = await response.json();
      if (!response.ok || result.success !== true) {
        show('error', 'Your request was not accepted. Check your details and try again, or call Adrian.');
        return;
      }
      sent = true;
      form.reset();
      form.hidden = true;
      show('success', 'Thank you. Your request was sent. Adrian will contact you to arrange your free home visit.');
      track('generate_lead', context);
    } catch {
      // A timeout can follow an accepted request. Never resend automatically.
      show('error', 'We couldn’t confirm delivery. Please call or WhatsApp Adrian to check before trying again.');
    } finally {
      clearTimeout(timer);
      pending = false;
      fields.disabled = false;
    }
  });
})();
