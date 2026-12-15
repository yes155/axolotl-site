# -*- coding: utf-8 -*-
"""
ONE-TIME migration: freeze every published article into an editable content file.

Reads the currently published pages in public/ (the final result of the .docx
conversion plus every patch applied in build.py/config.py) and writes one file per
article to content/articles/. After this runs, build.py reads those files and the
original .docx files are no longer needed.

Usage:  python build/freeze_articles.py
"""
import json
import re
import sys
import html
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
OUT = ROOT / "content" / "articles"

END_MARKERS = ('</div><section class="related">', '</div><div class="share', '</div></div></div>')


def unesc(s):
    return html.unescape(s)


def grab(pattern, text, flags=re.S):
    m = re.search(pattern, text, flags)
    return m.group(1) if m else None


def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)


def article_jsonld(page):
    for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            data = json.loads(blob)
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for n in nodes:
            t = n.get("@type")
            if t == "Article" or (isinstance(t, list) and "Article" in t):
                return n
    return {}


def freeze(slug, fname, cfg_entry, source_kind):
    page_path = PUBLIC / slug / "index.html"
    page = page_path.read_text(encoding="utf-8")

    start_tag = '<div class="article-body">'
    s = page.index(start_tag) + len(start_tag)
    ends = [page.find(m, s) for m in END_MARKERS]
    ends = [e for e in ends if e != -1]
    if not ends:
        raise SystemExit(f"cannot find end of article body: {slug}")
    body = page[s:min(ends)]

    title = unesc(grab(r"<h1>(.*?)</h1>", page))
    title_tag = unesc(grab(r"<title>(.*?)</title>", page))
    meta = unesc(grab(r'<meta name="description" content="(.*?)">', page))
    intro = unesc(grab(r'<p class="standfirst">(.*?)</p>', page))
    date_modified = grab(r"Updated (\d{4}-\d{2}-\d{2})", page)
    jl = article_jsonld(page)
    date_published = (jl.get("datePublished") or date_modified or "")[:10]

    hero_block = grab(r'<figure class="article-hero">(.*?)</figure>', page) or ""
    hero = {
        "url": unesc(grab(r'src="([^"]*)"', hero_block) or ""),
        "alt": unesc(grab(r'alt="([^"]*)"', hero_block) or ""),
        "width": int(grab(r'width="(\d+)"', hero_block) or 1200),
        "height": int(grab(r'height="(\d+)"', hero_block) or 800),
        "caption": unesc(grab(r"<figcaption>(.*?)</figcaption>", hero_block) or ""),
    }
    ovr = config.HERO_IMAGE_OVERRIDES.get(slug)
    if ovr:
        hero["override"] = True
        hero["description"] = ovr.get("description", "")
        hero["credit"] = ovr.get("credit", "")

    num_m = re.match(r"^\s*(\d+)", fname or "")
    num = int(num_m.group(1)) if num_m else int(cfg_entry.get("num", 900))

    lines = ["---"]
    lines.append(f"title: {yaml_str(title)}")
    lines.append(f"title_tag: {yaml_str(title_tag)}")
    lines.append(f"slug: {yaml_str(slug)}")
    lines.append(f"hub: {yaml_str(cfg_entry.get('hub', slug.split('/')[0]))}")
    lines.append(f"num: {num}")
    lines.append(f"featured: {'true' if cfg_entry.get('featured') else 'false'}")
    lines.append(f"meta_description: {yaml_str(meta)}")
    lines.append(f"intro: {yaml_str(intro)}")
    lines.append(f"date_published: {yaml_str(date_published)}")
    lines.append(f"date_modified: {yaml_str(date_modified)}")
    lines.append("hero_image:")
    for k in ("url", "alt", "caption", "width", "height"):
        lines.append(f"  {k}: {yaml_str(hero[k])}")
    if hero.get("override"):
        lines.append("  override: true")
        lines.append(f"  description: {yaml_str(hero['description'])}")
        lines.append(f"  credit: {yaml_str(hero['credit'])}")
    # Structured-data FAQ: only stored when it differs from the visible FAQ section.
    vis = []
    for m in re.finditer(r'<details class="faq-item"><summary>(.*?)</summary>'
                         r'<div class="faq-answer">(.*?)</div></details>', body, re.S):
        a = re.sub(r"<[^>]+>", " ", m.group(2))
        a = re.sub(r"\s+", " ", a).strip()
        vis.append((html.unescape(m.group(1)), a))
    ld = []
    for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            data = json.loads(blob)
        except ValueError:
            continue
        for n in (data.get("@graph", [data]) if isinstance(data, dict) else data):
            if n.get("@type") == "FAQPage":
                ld = [(q["name"], q["acceptedAnswer"]["text"]) for q in n["mainEntity"]]
    if ld != vis:
        if ld:
            lines.append("faq_schema:")
            for q, a in ld:
                lines.append(f"  - q: {yaml_str(q)}")
                lines.append(f"    a: {yaml_str(a)}")
        else:
            lines.append("faq_schema: []")
    lines.append("---")
    text = "\n".join(lines) + "\n" + body

    out = OUT / (slug.replace("/", "--") + ".html")
    out.write_text(text, encoding="utf-8", newline="\n")
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for fname, cfg in config.ARTICLES.items():
        freeze(cfg["slug"], fname, cfg, "docx")
        n += 1
    for slug, cfg in config.CONFIG_ARTICLES.items():
        freeze(cfg["slug"], "", cfg, "config")
        n += 1
    print(f"Froze {n} articles into {OUT}")


if __name__ == "__main__":
    main()
