#!/usr/bin/env python3
"""Build the gallery from the Pages CMS project collection, using the stdlib."""
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
START, END = '<!-- PROJECTS:START -->', '<!-- PROJECTS:END -->'
STAGES = ['Before', 'During', 'After', 'Photo']


def photo(item, title, lead=False, count=0):
    path = item['image'].strip().removeprefix('/')
    # Never emit remote, missing or executable destinations from editorial data.
    location = (ROOT / path).resolve()
    if not (location.is_relative_to(ROOT / 'images') and location.is_file()
            and location.suffix.lower() in {'.jpg', '.jpeg', '.png', '.webp', '.avif', '.gif'}):
        raise ValueError(f'Check the image path for {title}: {path}')
    src = '/' + quote(path)
    stage = item.get('label') or 'Photo'
    alt = escape(item.get('alt') or f'{title} — {stage}')
    ratio = re.fullmatch(r'([1-9]\d{0,3})\s*/\s*([1-9]\d{0,3})', item.get('ratio') or '')
    size = f' width="{ratio[1]}" height="{ratio[2]}"' if ratio else ''
    badge = ''
    if lead:
        noun = 'photo' if count == 1 else 'photos'
        badge = f'<span class="ae-count">{count} {noun}</span>'
    return (
        f'<figure><a class="ae-photo" href="{src}" data-stage="{escape(stage)}" '
        f'aria-label="Open photo — {alt}">'
        f'<img src="{src}" alt="{alt}" loading="lazy" decoding="async"{size}>{badge}</a>'
        f'<figcaption>{escape(stage)}</figcaption></figure>'
    )


def article(slug, data):
    title = data['title'].strip()
    area = escape(data['area'].strip())
    work = escape(data['work'].strip())
    photos = data['photos']
    if not (title and area and work and photos):
        raise ValueError(f'Incomplete project: {slug}')
    # Existing records have descriptive work text, not a room selector.
    room = data.get('service') or ('kitchen' if 'kitchen' in (slug + ' ' + title).lower() else 'bathroom')
    if room not in ('kitchen', 'bathroom'):
        raise ValueError(f'Unknown service for {slug}')
    days = escape(str(data.get('days') or '').strip())
    duration = f' · {days} {"day" if days == "1" else "days"}' if days else ''
    ordered = sorted(photos, key=lambda a: STAGES.index(a['label']) if a.get('label') in STAGES else 3)
    hero = next((p for p in ordered if p.get('label') == 'After'), ordered[0])
    others = ''.join(photo(p, title) for p in ordered if p is not hero)
    more = ''
    if others:
        more = (f'<details class="ae-more"><summary>View all {len(photos)} photos</summary>'
                f'<div class="ae-thumbs">{others}</div></details>')
    return (
        f'<article class="ae-job" id="{escape(slug)}" data-service="{room}" data-area="{area}">'
        f'{photo(hero, title, True, len(photos))}'
        f'<div class="ae-meta">{area}{duration}</div>'
        f'<h2>{escape(title)}</h2><p>{work}</p>'
        f'<div class="ae-job-links">{more}'
        f'<a href="/contact?service={room}#quote">Request a free visit <span aria-hidden="true">→</span></a>'
        f'</div></article>'
    )


def render():
    jobs = []
    ids = set()
    for path in sorted((ROOT / 'data/projects-new').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        slug = re.sub(r'[^\w-]+', '-', path.stem.lower()).strip('-')
        if not slug or slug in ids:
            raise ValueError(f'Check project filename: {path.name}')
        ids.add(slug)
        pos = data.get('order')
        jobs.append((float(pos) if pos not in (None, '') else float('inf'), slug, data))
    if not jobs:
        raise ValueError('No projects found. The existing gallery has been kept.')
    cards = '\n'.join(article(slug, data) for _, slug, data in sorted(jobs))
    options = ''.join(f'<option>{escape(area)}</option>' for area in sorted({d['area'].strip() for _, _, d in jobs}))
    return f'''<div class="ae-gallery">
<div class="ae-tools" hidden>
<div class="ae-types" role="group" aria-label="Filter by room">
<button type="button" data-room="all" aria-pressed="true">All work</button>
<button type="button" data-room="bathroom" aria-pressed="false">Bathrooms</button>
<button type="button" data-room="kitchen" aria-pressed="false">Kitchens</button>
</div>
<select aria-label="Filter by area"><option value="">All areas</option>{options}</select>
<span role="status" class="ae-total"></span>
</div>
<div class="ae-empty" hidden>No projects match these filters. <button type="button">Show all work</button></div>
<div class="ae-jobs">{cards}</div>
<dialog class="ae-viewer" aria-labelledby="ae-view-title">
<div class="ae-view-top"><strong id="ae-view-title"></strong><button type="button" class="ae-close" aria-label="Close photos">×</button></div>
<div class="ae-frame"></div>
<div class="ae-view-bottom">
<button type="button" class="ae-prev" aria-label="Previous photo">←</button>
<span class="ae-caption" aria-live="polite"></span>
<button type="button" class="ae-next" aria-label="Next photo">→</button>
</div>
</dialog>
</div>'''


def build():
    page = ROOT / 'our-work.html'
    text = page.read_text(encoding='utf-8')
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError('Expected exactly one marked projects section in our-work.html.')
    new = text.partition(START)[0] + START + render() + END + text.partition(END)[2]
    if new != text:
        page.write_bytes(new.encode('utf-8'))


if __name__ == '__main__':
    build()
