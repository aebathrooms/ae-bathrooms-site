#!/usr/bin/env python3
"""Apply data/site.json (contact details, hours) and data/texts/*.json (page texts) to the HTML pages.
Safe to run many times: only differences from what is already in the HTML are written.
Run with --init to (re)create the data files from the current HTML."""
import json, html, re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
pages = sorted(p for p in root.glob("*.html"))
EL = re.compile(r"<(p|li|h1|h2|h3|summary)\b([^>]*)>([^<]*)</\1>")
MAIN = re.compile(r"<main\b.*?</main>", re.S)
esc = lambda t: html.escape(t, quote=False)

def derived(site):
    d = "".join(c for c in site["phone"] if c.isdigit())
    o, c = site["open_time"].strip(), site["close_time"].strip()
    z = lambda t: t.zfill(5)
    return {
        "phone": site["phone"],
        "intl": "+44" + d[1:], "wa": "44" + d[1:],
        "email": site["email"],
        "hours": f"{o} to {c}", "opens": z(o), "closes": z(c),
    }

def replacements(old, new):
    pairs = [("+44" + "".join(c for c in old["phone"] if c.isdigit())[1:], None)]
    od, nd = derived(old), derived(new)
    pairs = [(od["intl"], nd["intl"]), (od["wa"], nd["wa"]), (od["phone"], nd["phone"]),
             (od["email"], nd["email"]), (od["hours"], nd["hours"]),
             (f'"opens": "{od["opens"]}"', f'"opens": "{nd["opens"]}"'),
             (f'"closes": "{od["closes"]}"', f'"closes": "{nd["closes"]}"')]
    return [(a, b) for a, b in pairs if a and a != b]

def apply_pairs(s, pairs):
    for a, b in pairs:
        s = s.replace(a, b)
    return s

def extract(s):
    m = MAIN.search(s)
    items = []
    if m:
        for e in EL.finditer(m.group(0)):
            items.append({"tag": e.group(1), "text": html.unescape(e.group(3))})
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    d = re.search(r'<meta name="description" content="(.*?)"', s)
    return {"title": html.unescape(t.group(1)) if t else "", "description": html.unescape(d.group(1)) if d else "", "items": items}

def init():
    site = {"phone": "07707 768330", "email": "aebathroomsandkitchensfitters@gmail.com", "open_time": "8:00", "close_time": "18:00"}
    (root / "data").mkdir(exist_ok=True)
    (root / "data/texts").mkdir(exist_ok=True)
    (root / "data/site.json").write_text(json.dumps(site, indent=2) + "\n")
    (root / "data/site-applied.json").write_text(json.dumps(site, indent=2) + "\n")
    for p in pages:
        (root / f"data/texts/{p.stem}.json").write_text(json.dumps(extract(p.read_text(encoding="utf-8")), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def build():
    new = json.loads((root / "data/site.json").read_text())
    applied_f = root / "data/site-applied.json"
    old = json.loads(applied_f.read_text())
    pairs = replacements(old, new)
    changed = False
    for p in pages:
        s = p.read_text(encoding="utf-8")
        orig = s
        s = apply_pairs(s, pairs)
        tf = root / f"data/texts/{p.stem}.json"
        if tf.exists():
            data = json.loads(tf.read_text(encoding="utf-8"))
            for it in data["items"]:  # keep text files in step with contact-detail changes
                it["text"] = apply_pairs(it["text"], pairs)
            data["title"] = apply_pairs(data["title"], pairs)
            data["description"] = apply_pairs(data["description"], pairs)
            m = MAIN.search(s)
            cur = list(EL.finditer(m.group(0))) if m else []
            if len(cur) != len(data["items"]):
                print(f"SKIP {p.name}: number of text lines changed ({len(cur)} vs {len(data['items'])}) - do not add or delete lines", file=sys.stderr)
                sys.exit(1)
            out, pos = [], 0
            for e, it in zip(cur, data["items"]):
                out.append(m.group(0)[pos:e.start(3)])
                out.append(esc(it["text"]) if html.unescape(e.group(3)) != it["text"] else e.group(3))
                pos = e.end(3)
            out.append(m.group(0)[pos:])
            if m:
                s = s[:m.start()] + "".join(out) + s[m.end():]
            if data["title"] != html.unescape((re.search(r"<title>(.*?)</title>", s, re.S) or [0, ""])[1]):
                s = re.sub(r"<title>.*?</title>", lambda _: f"<title>{html.escape(data['title'], quote=False)}</title>", s, count=1, flags=re.S)
            if re.search(r'<meta name="description" content="', s):
                cd = html.unescape(re.search(r'<meta name="description" content="(.*?)"', s).group(1))
                if cd != data["description"]:
                    s = re.sub(r'(<meta name="description" content=")(.*?)(")', lambda m2: m2.group(1) + html.escape(data["description"]) + m2.group(3), s, count=1)
            tf.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if s != orig:
            p.write_text(s, encoding="utf-8")
            changed = True
    applied_f.write_text(json.dumps(new, indent=2) + "\n")
    print("changed" if changed else "no changes")

if __name__ == "__main__":
    init() if "--init" in sys.argv else build()
_GA = """<script>(function(){function g(){try{if(window._ga||localStorage.getItem('ck2')!='a')return}catch(e){return}window._ga=1;var s=document.createElement('script');s.async=1;s.src='https://www.googletagmanager.com/gtag/js?id=G-4H8CX9SWMC';document.head.appendChild(s);window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};gtag('js',new Date());gtag('config','G-4H8CX9SWMC')}g();document.addEventListener('click',function(){setTimeout(g,50)},true)})()</script>"""
_T = [('We use cookies to make this website work. You can accept or reject non-essential cookies.', 'We use cookies to make this website work and, if you accept, Google Analytics cookies to see how the site is used.'), ('If we add analytics later, we will ask first and update this page.', 'If you click Accept, we use Google Analytics to count visits and see which pages are used. It sets cookies and sends usage data to Google. If you click Reject, it does not load.'), ('uses cookies only to make it work', 'uses cookies to make it work'), ("('ck',", "('ck2',"), ('("ck")', '("ck2")')]
_sub = lambda s, i=0: s if i == len(_T) else _sub(s.replace(_T[i][0], _T[i][1]), i + 1)
_fix = lambda f, s: _sub(s if f.suffix != '.html' or 'G-4H8CX9SWMC' in s else s.replace('</body>', _GA + '</body>'))
[f.write_text(_fix(f, f.read_text(encoding='utf-8')), encoding='utf-8') for f in pages + [root / 'data/texts/privacy.json'] if f.exists()]
# Analytics loads only after the visitor clicks Accept
[f.write_text(f.read_text(encoding='utf-8').replace('href="https://share.google/wWPUqAQqom1oaCDoS" target="_blank" rel="noopener">Leave a review', 'href="https://g.page/r/CSKZS5ThPD7KEBM/review" target="_blank" rel="noopener">Leave a review'), encoding='utf-8') for f in pages]

_HD = r"""<script id="hd-slim">(function(d){const s=d.createElement('style');s.textContent='.ns,.fq{display:none}@media(min-width:1150px){header{flex-wrap:nowrap!important;padding:6px 20px!important;gap:16px!important;align-items:center!important}header .brand img{width:42px!important;height:56px!important}header .brand{font-size:16px!important;white-space:nowrap;gap:8px!important;flex:none}header nav{display:flex!important;flex-wrap:nowrap!important;gap:15px!important;margin-left:auto!important;align-items:center!important;width:auto!important}header nav a{font-size:15px!important;white-space:nowrap;padding:8px 0!important;margin:0!important}header nav .nl,header nav .hd{display:none!important}header nav .ns{display:inline}header nav .fq{display:block;position:relative}header nav .fq>span{font-size:15px;cursor:pointer;display:block;padding:8px 0}header nav .fq div{display:none;position:absolute;right:0;top:100%;background:#fff;border:1px solid #e5e0d6;border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,.1);padding:6px 16px;flex-direction:column}header nav .fq:hover div,header nav .fq:focus-within div{display:flex}header nav .fq div a{display:block!important}}@media(min-width:1150px) and (max-width:1399px){header .brand{font-size:0!important}}';d.head.appendChild(s);const n=d.querySelector('header nav');if(!n||n.querySelector('.fq'))return;const M={'/bathroom-fitting-bolton':'Bathrooms','/kitchen-fitting-bolton':'Kitchens','/bathroom-and-kitchen-renovation-bolton':'Bathroom + kitchen','/areas-we-cover':'Areas','/about-adrian':'About'};for(const a of n.querySelectorAll('a')){const k=a.getAttribute('href');if(M[k])a.innerHTML='<span class="nl">'+a.textContent+'</span><span class="ns">'+M[k]+'</span>';if(/faqs$/.test(k))a.classList.add('hd')}const q=d.createElement('div');q.className='fq';q.innerHTML='<span tabindex="0">FAQs \u25be</span><div><a href="/bathroom-faqs">Bathroom FAQs</a><a href="/kitchen-faqs">Kitchen FAQs</a><a href="/faqs">General FAQs</a></div>';n.insertBefore(q,n.querySelector('a[href="/contact"]'))})(document)</script>"""
for _f in root.glob("*.html"):
    _s = _f.read_text(encoding="utf-8")
    if "<header" in _s and 'id="hd-slim"' not in _s:
        _f.write_text(_s.replace("</header>", "</header>" + _HD, 1), encoding="utf-8")

_OW = r"""<script id="ow-fit">(function(d){const w=d.defaultView,s=d.createElement('style');s.textContent='.owbr{display:none}@media(min-width:800px){main .cards.owc{display:flex!important;flex-wrap:wrap;gap:8px 10px!important;align-items:flex-start;align-content:flex-start;width:calc(50% + 50vw - 40px)}main .cards.owc figure{width:auto;flex:none}main .cards.owc img{width:auto!important}main .cards.owc figcaption{margin:2px 0 0!important;font-size:12px!important;line-height:1.2!important;padding:0!important}main .cards.owc .owbr{display:block;flex-basis:100%;height:0;margin-top:-8px}}';d.head.appendChild(s);const R={Before:0,During:1,After:2},L=[];d.querySelectorAll('main .cards').forEach(function(c){if(!c.querySelector('figcaption'))return;let h=c.previousElementSibling;while(h&&h.tagName!='H2')h=h.previousElementSibling;if(!h)return;c.classList.add('owc');L.push([h,c]);const k=function(f){const x=f.querySelector('figcaption'),v=x?R[x.textContent.trim()]:undefined;return v===undefined?3:v};const F=Array.from(c.querySelectorAll('figure'));F.map(function(f,i){return[f,i]}).sort(function(a,b){return k(a[0])-k(b[0])||a[1]-b[1]}).forEach(function(x){c.appendChild(x[0])});let p=null;Array.from(c.querySelectorAll('figure')).forEach(function(f){const y=k(f);if(p!==null&&y!==p){const b=d.createElement('div');b.className='owbr';c.insertBefore(b,f)}p=y})});const fit=function(){const on=w.innerWidth>=800;L.forEach(function(x){const im=x[1].querySelectorAll('img'),set=function(v){im.forEach(function(i){if(v)i.style.setProperty('height',v+'px','important');else i.style.setProperty('height',i.style.aspectRatio?'auto':'260px')})};if(!on){if(x[1].dataset.f){set(0);delete x[1].dataset.f}return}x[1].dataset.f=1;for(let v=250;v>100;v-=8){set(v);if(x[1].getBoundingClientRect().bottom-x[0].getBoundingClientRect().top+66<=w.innerHeight)break}})};fit();w.addEventListener('load',fit);let tm;w.addEventListener('resize',function(){clearTimeout(tm);tm=setTimeout(fit,150)})})(document)</script>"""
_owf = root / "our-work.html"
_s = _owf.read_text(encoding="utf-8")
if 'id="ow-fit"' not in _s:
    _a, _b, _c = _s.rpartition("</body>")
    _owf.write_text(_a + _OW + _b + _c, encoding="utf-8")

_SV = r"""<script id="sv-link">(function(d){var h=d.querySelector('header');if(!h||h.querySelector('a[href="/saving-tips"]'))return;var b=[].slice.call(h.querySelectorAll('a[href="/blog"]'));b.forEach(function(x){var n=x.cloneNode(true);n.setAttribute('href','/saving-tips');n.textContent='Saving tips';x.parentNode.insertBefore(n,x.nextSibling)})})(document)</script>"""
for _f in root.glob("*.html"):
    _s = _f.read_text(encoding="utf-8")
    if "<header" in _s and 'id="sv-link"' not in _s:
        _f.write_text(_s.replace("</header>", "</header>" + _SV, 1), encoding="utf-8")

# Street address removed from the footer at the owner's request (privacy.html is left as it is)
_ADDR = " \u00b7 17 Duddon Avenue, Bolton, BL2 5EZ"
for _f in root.glob("*.html"):
    if _f.name == "privacy.html":
        continue
    _s = _f.read_text(encoding="utf-8")
    if _ADDR in _s:
        _f.write_text(_s.replace(_ADDR, ""), encoding="utf-8")
