#!/usr/bin/env python3
"""Regenerate the shared shell and update explicitly marked CMS fields. No external dependencies."""
from pathlib import Path
import html
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MAIN = re.compile(r'<main\b.*?</main>', re.S)
FIELD = re.compile(r'<(?P<tag>[a-zA-Z0-9]+)\b[^>]*?\bdata-copy="(?P<key>[\w-]+)"[^>]*>(?P<value>[^<]*)</(?P=tag)>')
LINKS = [('/bathroom-fitting-bolton','Bathrooms'),('/kitchen-fitting-bolton','Kitchens'),
         ('/our-work','Our work'),('/about-adrian','About Adrian'),('/areas-we-cover','Areas')]
EXTRA = [('/bathroom-and-kitchen-renovation-bolton','Both rooms'),('/blog','Advice'),('/saving-tips','Saving tips'),
         ('/faqs','FAQs'),('/contact','Contact')]
def read(file):
    return file.read_text(encoding="utf-8")

def export(dest, text):
    if read(dest) != text:
        dest.write_bytes(text.encode('utf-8'))

def dump(d):
    return json.dumps(d, indent=2, ensure_ascii=False)+'\n'

def contact(site):
    n=re.sub(r'\D','',site['phone'])
    if not re.fullmatch(r'0\d{9,10}', n) or not re.fullmatch(r'[A-Za-z0-9_.+\-]+@[a-zA-Z0-9.\-]+',site['email']):
        raise ValueError('Check the UK phone number and email')
    if not re.fullmatch(r'[0-9 ()-]+',site['phone']):
        raise ValueError('Use a UK phone number')
    times=[site[k].strip() for k in ('open_time','close_time')]
    if not all(re.fullmatch(r'(?:[01]?\d|2[0-3]):[0-5]\d',t) for t in times):
        raise ValueError('Opening hours must use HH:MM')
    return dict(local=site['phone'], tel='+44'+n[1:], pretty='+44 '+n[1:6]+' '+n[6:],
                wa='44'+n[1:], mail=site['email'], hours=' to '.join(times),
                opens=times[0].zfill(5), closes=times[1].zfill(5))

def intent(slug):
    if slug=='bathroom-and-kitchen-renovation-bolton': return 'both'
    if 'bathroom' in slug and 'kitchen' in slug: return ''
    if 'kitchen' in slug or 'howdens' in slug: return 'kitchen'
    if 'bathroom' in slug or 'shower' in slug or 'upvc' in slug: return 'bathroom'
    return ''

def shell(slug, c, main, head):
    service=intent(slug)
    url='/contact'+('?service='+service if service else '')+'#quote'
    if slug=='contact': url='#quote'
    at='/'+slug
    def nav(rows):
        return '\n'.join('<a href="'+href+'"'+(' aria-current="page"' if at==href else '')+'>'+name+'</a>' for href,name in rows)
    extras=''
    if slug=='our-work':
        extras='<link rel="stylesheet" href="/assets/gallery.css"><script defer src="/assets/gallery.js"></script>'
    if slug=='contact':extras='<link rel="stylesheet" href="/assets/enquiries.css">'
    if slug=='blog':extras='<script defer src="/assets/guides.js"></script>'
    dock='' if slug=='contact' else f'''<div class="dock" role="group" aria-label="Contact Adrian">
<a class="button" href="{url}">Free quote</a>
<a class="button outline" href="tel:{c['tel']}">Call Adrian</a>
<a class="button outline" href="https://wa.me/{c['wa']}">WhatsApp</a></div>'''
    return f'''<!doctype html>
<html lang="en-GB">
<head>
{head}
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/assets/media/favicon-192.png" type="image/png" sizes="192x192"><link rel="apple-touch-icon" href="/assets/media/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/site.css?v=ae-shield-1">
<script defer src="/assets/site.js"></script>
<script defer src="/assets/enquiries.js"></script>
{extras}
</head>
<body class="page-{slug}">
<a class="skip" href="#content">Skip to content</a>
<header class="mast">
<div class="wide mast-inner">
<a class="brand" href="/" aria-label="AE Bathrooms and Kitchens home"><img src="/assets/media/ae-shield.png" width="420" height="420" alt="AE Bathrooms &amp; Kitchens"><span class="brand-name" aria-hidden="true">Bathrooms <span>&amp; Kitchens</span><small>Fitters Ltd</small></span></a>
<nav id="site-nav" aria-label="Main">{nav(LINKS)}<div class="extra-nav">{nav(EXTRA)}</div></nav>
<a class="phone" href="tel:{c['tel']}">{c['local']}</a>
<a class="button visit" href="{url}">Request a free visit<span aria-hidden="true">→</span></a>
<button id="menu-button" aria-label="Menu" aria-controls="site-nav" aria-expanded="false"><span></span></button>
</div></header>
{main}
<footer class="site-footer">
<div class="wide foot-cols">
<div><a class="foot-brand" href="/">AE Bathrooms &amp; Kitchens</a><p>Bolton &amp; Greater Manchester</p>
<a href="tel:{c['tel']}">{c['local']}</a><p>Every day, {c['hours']}</p><a href="https://wa.me/{c['wa']}">WhatsApp Adrian</a></div>
<div><strong>Explore</strong>{nav(LINKS)}</div>
<div><strong>Planning</strong>{nav(EXTRA)}</div>
<div><strong>Specialist fitting</strong>{nav([('/upvc-bathroom-bolton','UPVC bathrooms'),('/howdens-kitchen-fitting-bolton','Howdens kitchens'),('/wren-kitchen-fitting-bolton','Wren kitchens'),('/bathroom-faqs','Bathroom FAQs'),('/kitchen-faqs','Kitchen FAQs')])}</div>
</div>
<div class="wide fine">AE Bathrooms and Kitchens Fitters Ltd · Companies House 11965776
<a href="/privacy">Privacy</a><button type="button" id="cookies-open">Cookie settings</button></div>
</footer>
{dock}
<aside id="cookie" aria-label="Cookie choices" hidden><div class="wide">
<p>May we use Google Analytics to measure site visits? <a href="/privacy">Privacy</a></p>
<button class="button outline" data-consent="r">Reject</button>
<button class="button outline" data-consent="a">Accept</button></div></aside>
</body></html>
'''

def update(slug,page,record,contact_map,convert):
    head = re.search(r'<head>(.*?)</head>',page,re.S).group(1).strip()
    head = re.split(r'<link rel="icon" href="(?:/favicon\.ico|/assets/media/(?:logo\.webp|ae-shield\.png))"',head,1)[0].strip()
    main = MAIN.search(page).group(0)
    head,main = convert(head),convert(main)
    for k in ('title','description'):
        record[k]=convert(record[k])
    head = re.sub(r'<title>.*?</title>',lambda m:'<title>'+html.escape(record['title'],quote=False)+'</title>',head,flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">',lambda m:'<meta name="description" content="'+html.escape(record['description'])+'">',head)
    values = {}
    seen=set()
    for item in record['items']:
        key=item['key']
        if not key or key in values: raise ValueError(f'{slug}: duplicate or missing key {key}')
        item['text']=convert(item['text'])
        values[key]=item['text']
    def fill(m):
        k=m['key']
        if k in seen: raise ValueError(f'{slug}: repeated field {k}')
        seen.add(k)
        if k not in values: raise ValueError(f'{slug}: field {k} missing in CMS data')
        if html.unescape(m['value'])==values[k]: return m[0]
        return m[0][:m.start('value')-m.start()]+html.escape(values[k],quote=False)+'</'+m['tag']+'>'
    parts = re.split(r'(<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->)',main,flags=re.S)
    main=''.join(v if i%2 else FIELD.sub(fill,v) for i,v in enumerate(parts))
    if seen!=set(values):raise ValueError(f'{slug}: unknown text fields {set(values)-seen}')
    return shell(slug,contact_map,main,head)

def build():
    site=json.loads(read(DATA/'site.json'))
    c=contact(site)
    old=contact(json.loads(read(DATA/'site-applied.json')))
    swaps=[(old[k],v) for k,v in c.items() if old[k]!=v and k not in ('opens','closes')]
    def convert(s):
        for a,b in swaps:s=s.replace(a,b)
        for k in ('opens','closes'):
            if old[k]!=c[k]:
                s=re.sub(r'("'+k+r'"\s*:\s*")'+re.escape(old[k])+r'"',lambda m:m[1]+c[k]+'"',s)
        return s
    out={}
    for file in sorted((DATA/'texts').glob('*.json')):
        target=ROOT/(file.stem+'.html')
        fields=json.loads(read(file))
        out[target]=update(file.stem,read(target),fields,c,convert)
        out[file]=dump(fields)
    # Validate everything before writing. Run the gallery builder before this step.
    for path,s in out.items():export(path,s)
    export(DATA/'site-applied.json',dump(site))

if __name__=='__main__':build()
