(() => {
  const root = document.querySelector('.ae-gallery');
  if (!root) return;

  const jobs = [...root.querySelectorAll('.ae-job')];
  const filters = root.querySelector('.ae-tools');
  const rooms = [...filters.querySelectorAll('button[data-room]')];
  const area = filters.querySelector('select');
  const empty = root.querySelector('.ae-empty');
  const total = filters.querySelector('.ae-total');

  function filter(room, place) {
    for (const b of rooms) b.setAttribute('aria-pressed', String(b.dataset.room === room));
    area.value = place;
    let count = 0;
    for (const job of jobs) {
      job.hidden = (room !== 'all' && job.dataset.service !== room) || (place && job.dataset.area !== place);
      if (!job.hidden) count++;
    }
    empty.hidden = count > 0;
    total.textContent = count + (count === 1 ? ' project' : ' projects');
  }

  function restore() {
    const url = new URL(location.href);
    const service = url.searchParams.get('service');
    const chosen = rooms.find(b => b.dataset.room === service);
    const town = [...area.options].find(o => o.value === url.searchParams.get('area'));
    // A project link should always land on the requested job, even from a filtered view.
    let target;
    try { target = document.getElementById(decodeURIComponent(url.hash.slice(1))); } catch {}
    if (jobs.includes(target)) {
      filter('all', '');
      target.scrollIntoView({ block: 'start' });
    } else {
      filter(chosen ? service : 'all', town ? town.value : '');
    }
  }

  function update(room, place) {
    const url = new URL(location.href);
    url.hash = '';
    if (room === 'all') url.searchParams.delete('service');
    else url.searchParams.set('service', room);
    if (!place) url.searchParams.delete('area');
    else url.searchParams.set('area', place);
    filter(room, place);
    if (location.href !== url.href && /^https?:$/.test(location.protocol)) {
      history.pushState(null, '', url.href);
    }
  }

  rooms.forEach(b => b.addEventListener('click', () => update(b.dataset.room, area.value)));
  area.addEventListener('change', () => update(filters.querySelector('[aria-pressed="true"]').dataset.room, area.value));
  empty.querySelector('button').addEventListener('click', () => {
    update('all', '');
    rooms[0].focus();
  });
  filters.hidden = false;
  restore();
  window.addEventListener('popstate', restore);
  window.addEventListener('hashchange', restore);

  // The anchors and disclosure still expose all pictures without a native dialog.
  const viewer = root.querySelector('.ae-viewer');
  if (!viewer.showModal) return;
  const prev = viewer.querySelector('.ae-prev');
  const next = viewer.querySelector('.ae-next');
  const caption = viewer.querySelector('.ae-caption');
  const frame = viewer.querySelector('.ae-frame');
  const image = new Image();
  let slides = [];
  let index = 0;
  let trigger;
  const stages = ['Before', 'During', 'After', 'Photo'];

  function show(n) {
    index = (n + slides.length) % slides.length;
    const link = slides[index];
    image.alt = link.querySelector('img').alt;
    image.src = link.href;
    caption.textContent = link.dataset.stage + ' · ' + (index + 1) + ' of ' + slides.length;
  }

  function open(job, start, from) {
    trigger = from;
    viewer.querySelector('strong').textContent = job.querySelector('h2').textContent;
    slides = [...job.querySelectorAll('.ae-photo')].sort((a, b) =>
      stages.indexOf(a.dataset.stage) - stages.indexOf(b.dataset.stage));
    frame.replaceChildren(image);
    prev.hidden = next.hidden = slides.length < 2;
    show(start ? slides.indexOf(start) : 0);
    viewer.showModal();
  }

  for (const job of jobs) {
    const summary = job.querySelector('.ae-more summary');
    if (summary) summary.addEventListener('click', event => {
      event.preventDefault();
      open(job, null, summary);
    });
    job.querySelectorAll('.ae-photo').forEach(link => link.addEventListener('click', event => {
      if (event.ctrlKey || event.shiftKey || event.altKey || event.metaKey || event.button) return;
      event.preventDefault();
      open(job, link, link);
    }));
  }
  prev.addEventListener('click', () => show(index - 1));
  next.addEventListener('click', () => show(index + 1));
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft') show(index - 1);
    if (event.key === 'ArrowRight') show(index + 1);
  });
  viewer.addEventListener('click', event => {
    if (event.target === viewer || event.target.closest('.ae-close')) viewer.close();
  });
  viewer.addEventListener('close', () => {
    frame.replaceChildren();
    trigger?.focus({ preventScroll: true });
  });
})();
