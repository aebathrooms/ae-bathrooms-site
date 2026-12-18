#!/usr/bin/env python3
"""Check published files and exercise CMS edits in a disposable, offline copy."""
from collections import Counter
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "aebathroomsandkitchensfittersltd.co.uk"
ORIGIN = "https://" + DOMAIN
LEGACY = {
    "bathroom-fitter": "bathroom-fitting-bolton", "kitchen-fitter": "kitchen-fitting-bolton",
    "contact-us": "contact", "bathroom-fitting-faqs": "bathroom-faqs",
    "kitchen-fitting-faqs": "kitchen-faqs",
}
# Preserve the launch routes. New public pages can be added to the sitemap.
REQUIRED = set("""
index about-adrian areas-we-cover bathroom-and-kitchen-renovation-bolton
bathroom-faqs bathroom-fitting-bolton blog blog-bathroom-fitting-cost-bolton-manchester
blog-bathroom-ventilation-and-lighting blog-bathroom-waterproofing-tanking
blog-how-long-does-a-bathroom-fitting-take blog-how-long-does-a-kitchen-fitting-take
blog-how-to-choose-bathroom-kitchen-fitter-bolton-manchester
blog-howdens-or-wren-kitchen-fitting blog-kitchen-fitting-cost-bolton-manchester
blog-kitchen-worktops-what-to-think-about blog-looking-after-your-new-bathroom
blog-planning-your-kitchen-layout blog-prepare-for-bathroom-refit
blog-prepare-for-kitchen-fitting blog-shower-room-or-full-bathroom
blog-small-kitchen-ideas blog-upvc-panels-or-tiles-bathroom-bolton-manchester
blog-wet-room-or-walk-in-shower blog-what-to-ask-at-a-free-home-visit contact faqs
howdens-kitchen-fitting-bolton kitchen-faqs kitchen-fitting-bolton our-work privacy
saving-tips saving-tips-bathroom saving-tips-kitchen upvc-bathroom-bolton
wren-kitchen-fitting-bolton
""".split())


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return path.read_text(encoding="utf-8")


def load(path):
    return json.loads(read(path))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normal(text):
    return " ".join(text.split())


def route(name):
    return "/" if name == "index" else "/" + name


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.name = path.stem
        self.ids, self.refs, self.images = set(), [], []
        self.description, self.canonical, self.h1, self.title = [], [], [], []
        self.noindex, self.refresh = False, []
        self.jobs, self.job, self.capture = {}, None, None
        self.feed(read(path))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if a.get("id"):
            check(a["id"] not in self.ids, f"{self.name}: duplicate id {a['id']}")
            self.ids.add(a["id"])
        if tag == "meta":
            key = a.get("name", "").lower()
            content = a.get("content", "")
            if key == "description":
                self.description.append(content.strip())
            if key == "robots" and "noindex" in content.lower():
                self.noindex = True
            if a.get("http-equiv", "").lower() == "refresh":
                self.refresh.append(content)
        if tag == "link" and "canonical" in a.get("rel", "").split():
            self.canonical.append(a.get("href"))
        if tag in ("a", "link", "area") and "href" in a:
            self.refs.append(a["href"])
        if tag in ("img", "source", "script", "video", "audio", "iframe") and "src" in a:
            self.refs.append(a["src"])
        for attr in ("srcset", "imagesrcset"):
            if a.get(attr) and not a[attr].startswith("data:"):
                self.refs.extend(part.strip().split()[0] for part in a[attr].split(",") if part.strip())
        if tag == "article" and "ae-job" in a.get("class", "").split():
            self.job = {"titles": [], "images": []}
            self.jobs[a["id"]] = self.job
        if tag == "img":
            check(a.get("src"), f"{self.name}: image without source")
            check("alt" in a, f"{self.name}: missing alt for {a['src']}")
            self.images.append(a["src"])
            if self.job is not None:
                check(a["alt"].strip(), f"{self.name}: blank project image alt")
                self.job["images"].append(unquote(urlsplit(a["src"]).path).lstrip("/"))
        if tag in ("title", "h1") or (tag == "h2" and self.job is not None):
            self.capture = tag
            self.parts = []
        if tag == "script" and a.get("type") == "application/ld+json":
            self.capture, self.parts = tag, []

    def handle_data(self, data):
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if self.capture == tag:
            data = "".join(self.parts)
            if tag == "script":
                json.loads(data)
            elif tag == "h2":
                self.job["titles"].append(normal(data))
            else:
                getattr(self, tag).append(normal(data))
            self.capture = None
        if tag == "article":
            self.job = None


def static_checks(root):
    check(read(root / "CNAME").strip() == DOMAIN, "Unexpected CNAME")
    pages = {p.stem: Page(p) for p in root.glob("*.html")}
    active = set(pages) - set(LEGACY)
    check(REQUIRED <= active, f"Missing pages: {REQUIRED - active}")
    locs = [e.text for e in ET.parse(root / "sitemap.xml").iterfind(".//{*}loc")]
    expected = [ORIGIN + route(name) for name in active]
    check(Counter(locs) == Counter(expected), "Sitemap and public HTML pages disagree")
    titles = set()
    for name in active:
        pg = pages[name]
        for attr in ("h1", "title", "description"):
            values = getattr(pg, attr)
            check(len(values) == 1 and values[0], f"{name}: require one non-empty {attr}")
        check(not pg.noindex, f"{name}: indexable page marked noindex")
        check(pg.title[0] not in titles, f"{name}: duplicate title")
        titles.add(pg.title[0])
        check(pg.canonical == [ORIGIN + route(name)], f"{name}: canonical {pg.canonical}")
    for name in set(pages) & set(LEGACY):
        pg = pages[name]
        target = route(LEGACY[name])
        check(pg.canonical == [ORIGIN + target], f"{name}: incorrect redirect canonical")
        check(any(s.lower().strip().endswith(target) for s in pg.refresh),
              f"{name}: refresh must point to {target}")
    resources = {f.relative_to(root).as_posix() for f in root.rglob("*")
                 if ".git" not in f.parts and f.is_file()}
    urls = {route(name): pg for name, pg in pages.items()}
    for name, pg in pages.items():
        for ref in pg.refs:
            u = urlsplit(urljoin(ORIGIN + route(name), ref))
            if u.hostname != DOMAIN:
                continue
            path = unquote(u.path)
            dest = urls.get(path)
            if path.endswith(".html"):
                dest = pages.get(path[1:-5])
            check(dest or path.lstrip("/") in resources, f"{name}: broken link {ref}")
            if dest and u.fragment:
                check(unquote(u.fragment) in dest.ids, f"{name}: missing target {ref}")
    print(f"PASS {len(active)} public pages, {len(pages)-len(active)} legacy pages, "
          f"{sum(len(p.images) for p in pages.values())} images, "
          f"{sum(len(p.refs) for p in pages.values())} references")


def slug(path):
    return re.sub(r"[^\w-]+", "-", path.stem.lower()).strip("-")


def projects(root):
    files = (root / "data/projects-new").glob("*.json")
    def sort_key(pair):
        order = pair[1].get("order")
        return (float(order) if order not in (None, "") else float("inf"), slug(pair[0]))
    return sorted(((f, load(f)) for f in files), key=sort_key)


def check_gallery(root):
    jobs = Page(root / "our-work.html").jobs
    records = projects(root)
    check(len(records) >= 18, f"Unexpected project count {len(records)}")
    check(list(jobs) == [slug(path) for path, _ in records], "Gallery slugs/order mismatch")
    for path, item in records:
        job = jobs[slug(path)]
        check(job["titles"] == [normal(item["title"])], f"{path.name}: title mismatch")
        expected = [ph["image"].lstrip("/") for ph in item["photos"]]
        check(Counter(job["images"]) == Counter(expected), f"{path.name}: image mismatch")


def state(root):
    # Compare content across Windows checkouts and GitHub's Linux runner.
    result = {}
    for folder in (root, root / "data"):
        for path in folder.glob("*.html" if folder == root else "**/*.json"):
            result[path.relative_to(root)] = hashlib.sha256(read(path).encode()).digest()
    return result


def repeat(root, label, clean=False):
    previous = state(root)
    expected_projects = projects(root)
    for run in (1, 2):
        for tool in ("build_our_work.py", "build_site.py"):
            subprocess.run([sys.executable, "-B", "-X", "utf8", f"tools/{tool}"],
                           check=True, cwd=root)
        current = state(root)
        if clean or run == 2:
            changed = [str(p) for p in previous.keys() | current.keys()
                       if previous.get(p) != current.get(p)]
            check(not changed, f"{label} run {run}: unexpected changes {sorted(changed)[:10]}")
        check(projects(root) == expected_projects, f"{label}: build changed the project source")
        check_gallery(root)
        previous = current
    print(f"PASS {label}: two builds")


def exercise(root):
    check(re.search(r"(?m)^\s*path:\s*['\"]?data/projects-new['\"]?\s*$",
                    read(root / ".pages.yml")), "CMS edits wrong collection")
    repeat(root, "unchanged checkout", clean=True)
    records = projects(root)
    path, item = records[0]
    item["title"] = "Example bath & shower <QA>"
    write(path, item)
    repeat(root, "rename")
    item["order"] = max(float(d.get("order") or 0) for _, d in records) + 1
    write(path, item)
    repeat(root, "reorder")
    target = path.with_name("qa-sample-new-job.json")
    check(not target.exists(), "Test project filename taken")
    item.update(title="New bathroom & kitchen test", order=item["order"] + 1)
    write(target, item)
    repeat(root, f"add project {len(records)+1}")
    article = root / "data/texts/blog-bathroom-waterproofing-tanking.json"
    data = load(article)
    para = next(v for v in data["items"] if v.get("tag") == "p")
    marker = "Waterproofing QA & testing"
    para["text"] = marker
    write(article, data)
    repeat(root, "article edit")
    check(marker in unescape(read(root / (article.stem + ".html"))), "Article edit lost")
    check(any(i["text"] == marker for i in load(article)["items"]), "CMS article edit lost")
    static_checks(root)


if __name__ == "__main__":
    static_checks(ROOT)
    with tempfile.TemporaryDirectory(prefix="ae-check-") as tmp:
        sandbox = shutil.copytree(ROOT, Path(tmp) / "site",
                                  ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules"))
        exercise(sandbox)
    print("All checks passed. No source files or live services were changed.")
