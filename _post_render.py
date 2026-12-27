#!/usr/bin/env python3
"""Post-render step (project: post-render in _quarto.yml): Subresource Integrity for the tags Quarto writes itself.

Quarto's HTML template writes the MathJax <script> (its URL is pinned in _quarto.yml, html-math-method) and, before it,
the ES6 polyfill from cdnjs.cloudflare.com/polyfill, which no option turns off. After each render this script, for every
rendered page:
  - adds integrity (SHA-384, from SRI below) and crossorigin="anonymous" to each CDN <script> whose URL is in SRI;
  - removes the polyfill <script>: its content is generated per browser, so it cannot be pinned or hashed, and no browser
    that can run the site needs it (the next inline script in the same template is ES6 already);
  - removes HTML comments (outside <script>, <style>, <pre> and <textarea>): pandoc copies the source's <!-- ... --> notes
    (build notes, generated-block markers) into every page, and they are for the source only. The page's text, markup and
    scripts are unchanged.
  - adds og:url, equal to the page's canonical link (Quarto writes the canonical link, canonical-url in _quarto.yml, but
    no og:url);
  - marks the navbar link of the section a nested page belongs to (Projects for projects/*, Learn for learn/*, Notes for
    field-notes/*): class "active" as on the section's own page, and aria-current="true" (aria-current="page" stays on
    the exact match, which Quarto marks);
  - listing pages whose post titles come straight after the page title (Briefings, Perspectives): the titles become <h2>
    and the margin's "Categories" heading <h2> too, so no heading level is skipped; the class h3 or h5 keeps their look;
  - 404.html: a robots noindex meta (Quarto already leaves it out of the sitemap and the search index).
Python's bytecode caches, which are copied with the course programs they lie beside, are taken out of the output.
Then the sitemap's directory indexes are written as the canonical links write them (.../learn/, not .../learn/index.html).
The search index (search.json) gets what Quarto leaves out: one entry for each lesson of Learn, with the page's subtitle,
its description and the terms that it teaches (Quarto indexes only the headings of a lesson, because its content is HTML);
the name of the course after a page title that both semester courses use, such as "Midterm"; and formulas as plain text,
because the search box shows what Quarto stores, which is their TeX source.
Checks (the render fails on any): every page except 404.html has exactly one canonical link and an og:url equal to it;
every og:image is an address on this site whose file was rendered.
A CDN <script> or stylesheet without integrity that is not in SRI is reported and the render fails, so a version bump
cannot ship without its hash: after changing a version, run the SRI update step; it recomputes the hashes here and
in the other files that hold them.
Standard library only. Quarto sets QUARTO_PROJECT_OUTPUT_DIR and QUARTO_PROJECT_OUTPUT_FILES.
"""
import html as H
import json
import os
import re
import shutil
import sys

SRI = {   # URL (exact version) -> SHA-384 of the file served there
    "https://cdn.jsdelivr.net/npm/mathjax@4.1.3/tex-chtml.js": "sha384-IgpmJyK7IVIVd18E1Ubslp9a1s6/6VBt9aJFbpzNIJPPMaxwEV7OxR/xY0hHbSck",
}
POLYFILL = re.compile(r'[ \t]*<script src="https://cdnjs\.cloudflare\.com/polyfill/v3/polyfill\.min\.js\?features=es6"></script>\n?')
SCRIPT = re.compile(r"<script\b[^>]*\bsrc=\"(https://[^\"]+)\"[^>]*>")
CDN = re.compile(r"<(?:script|link)\b[^>]*\b(?:src|href)=\"https://(?:cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com|unpkg\.com|code\.jquery\.com)/[^>]*>")
TEMPLATE = re.compile(r"<template\b.*?</template>", re.S)   # inert markup (the visitor widget) is not loaded as is
KEEP = re.compile(r"(<(script|style|pre|textarea)\b.*?</\2\s*>)", re.S | re.I)   # raw text: comments there are not markup
COMMENT = re.compile(r"<!--(?!\[if|<!\[endif).*?-->", re.S)
CANON = re.compile(r'<link rel="canonical" href="([^"]+)">')
OGURL = re.compile(r'<meta property="og:url" content="([^"]*)">')
OGIMG = re.compile(r'<meta property="og:image" content="([^"]*)">')
HEADER = re.compile(r'<header id="quarto-header".*?</header>', re.S)
NAVLINK = re.compile(r'<a class="nav-link" href="([^"#?]+)">')
LISTING_H3 = re.compile(r'<h3 class="no-anchor listing-title">(.*?)</h3>', re.S)
CATEGORY_H5 = re.compile(r'<h5 class="quarto-listing-category-title">(.*?)</h5>', re.S)


def site_url():
    """The site's address from _quarto.yml (website: site-url), with a trailing slash; None without one."""
    try:
        m = re.search(r'^\s*site-url:\s*"?([^"\s]+)"?\s*$', open("_quarto.yml", encoding="utf8").read(), re.M)
    except OSError:
        return None
    return m.group(1).rstrip("/") + "/" if m else None


def outside_raw(html, fn):
    """fn applied to the markup outside <script>, <style>, <pre> and <textarea> (their text is not markup)."""
    parts = KEEP.split(html)   # [outside, block, tag name, outside, block, tag name, ...]
    out = []
    for i in range(0, len(parts), 3):
        out.append(fn(parts[i]))
        if i + 1 < len(parts):
            out.append(parts[i + 1])
    return "".join(out)


def og_url(html):
    """An og:url equal to the canonical link, after og:site_name (or after the canonical link)."""
    m = CANON.search(html)
    if not m or OGURL.search(html):
        return html
    tag = '<meta property="og:url" content="%s">' % m.group(1)
    site_name = re.search(r'<meta property="og:site_name" content="[^"]*">', html)
    at = site_name.end() if site_name else m.end()
    return html[:at] + "\n" + tag + html[at:]


def nav_section(html, rel, out):
    """On a nested page, the navbar link of its section gets class active and aria-current="true". A link's section is
    the folder of its target when the target is a folder's index (learn/index.html -> learn/), or the folder named like
    the target page (projects.html -> projects/, field-notes.html -> field-notes/)."""
    page_dir = os.path.dirname(rel)

    def mark(header):
        def one(m):
            target = os.path.normpath(os.path.join(page_dir, m.group(1))).replace(os.sep, "/")
            if target == rel:
                return m.group(0)
            if os.path.basename(target) == "index.html":
                section = os.path.dirname(target)
            else:
                section = target[:-5] if target.endswith(".html") else ""
                if not os.path.isdir(os.path.join(out, section)):
                    section = ""
            if section and section != "." and rel.startswith(section + "/"):
                return '<a class="nav-link active" href="%s" aria-current="true">' % m.group(1)
            return m.group(0)
        return NAVLINK.sub(one, header)
    return HEADER.sub(lambda h: mark(h.group(0)), html, count=1)


def listing_headings(html):
    """Post titles of a listing straight after the page title (no <h2> in <main> before the first one) become <h2>;
    the margin's "Categories" heading becomes <h2>. Changed outside raw text only."""
    first = LISTING_H3.search(html)
    main = html.find("<main")
    lift = bool(first and 0 <= main < first.start() and not re.search(r"<h2\b", html[main:first.start()]))

    def sub(part):
        if lift:
            part = LISTING_H3.sub(lambda m: '<h2 class="no-anchor listing-title h3">%s</h2>' % m.group(1), part)
        return CATEGORY_H5.sub(lambda m: '<h2 class="quarto-listing-category-title h5">%s</h2>' % m.group(1), part)
    return outside_raw(html, sub)


def noindex(html):
    if 'name="robots"' in html:
        return html
    return re.sub(r'(<meta charset="utf-8">)', r'\1\n<meta name="robots" content="noindex">', html, count=1)


def problems_of(html, rel, out, base):
    """What the checks find wrong with one page (canonical, og:url, og:image)."""
    found = []
    canon = CANON.findall(html)
    ogurl = OGURL.findall(html)
    if rel == "404.html":
        if canon or ogurl:
            found.append("404.html has a canonical link or og:url")
    elif len(canon) != 1:
        found.append("%d canonical links" % len(canon))
    elif ogurl != canon:
        found.append("og:url %s does not match the canonical link %s" % (ogurl, canon[0]))
    for img in OGIMG.findall(html):
        if not base or not img.startswith(base):
            found.append("og:image %s is not on this site" % img)
        elif not os.path.isfile(os.path.join(out, img[len(base):].split("?")[0].split("#")[0])):
            found.append("og:image %s has no rendered file" % img)
    return found


def sitemap(out, base):
    """Directory indexes in the sitemap as the canonical links write them (.../ rather than .../index.html). A partial
    render looks its pages up by the .../index.html address and adds them again, so entries with the same address are
    then merged into one, with the latest lastmod."""
    f = os.path.join(out, "sitemap.xml")
    if not base or not os.path.exists(f):
        return
    text = open(f, encoding="utf8").read()
    new = re.sub(r"<loc>(%s(?:[^<]*/)?)index\.html</loc>" % re.escape(base), r"<loc>\1</loc>", text)
    blocks = re.findall(r"[ \t]*<url>.*?</url>\n?", new, re.S)

    def mod(block):
        m = re.search(r"<lastmod>([^<]*)</lastmod>", block)
        return m.group(1) if m else ""
    keep = {}   # address -> its entry (first position, latest lastmod)
    for b in blocks:
        loc = re.search(r"<loc>([^<]*)</loc>", b).group(1)
        if loc not in keep or mod(b) > mod(keep[loc]):
            keep[loc] = b
    if blocks and len(keep) < len(blocks):
        start, end = new.find(blocks[0]), new.rfind(blocks[-1]) + len(blocks[-1])
        new = new[:start] + "".join(keep.values()) + new[end:]
    if new != text:
        open(f, "w", encoding="utf8").write(new)


def main_terms(text):
    """The terms that a lesson names as its subjects (keywords of its structured data)."""
    m = re.search(r'"keywords": (\[[^\]]*\])', text)
    return json.loads(m.group(1)) if m else []


def lesson_entry(text, href, names):
    """The entry of one lesson: the page as a whole, so without a section, as Quarto writes it for a page without headings.
    The search box shows it first among the entries of the page. None for a page without a title (an old address)."""
    def first(pattern):
        m = re.search(pattern, text, re.S)
        return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip() if m else ""
    title = first(r'<h1 class="title">(.*?)</h1>')
    if not title:
        return None
    about = re.sub(r"^(.{1,60}?) of Energy Systems, Step by Step[:.,] ?", r"\1: ", first(r'<div class="description">(.*?)</div>'))
    parts = [first(r'<p class="subtitle lead">(.*?)</p>'), about, first(r'<meta name="description" content="([^"]*)">'), "Terms: " + ", ".join(names) if names else ""]
    body = " ".join(p if p[-1] in ".?!" else p + "." for p in parts if p)
    return {"objectID": href, "href": href, "title": title, "section": "", "text": H.escape(body, quote=False), "added": True}   # the box shows the text as HTML


# TeX commands and the characters that stand for them in a search result; any other command is left out
SIGNS = dict(zip("le leq ge geq ne neq approx equiv ll gg lambda mu omega pi theta rho alpha beta gamma delta varepsilon epsilon sigma eta tau zeta nu phi varphi psi xi kappa chi ell "
                 "Delta Gamma Pi Sigma Phi Theta Omega Lambda Psi top star sum prod cdot times pm oplus odot in notin subseteq cup cap setminus emptyset forall exists nabla partial infty "
                 "to rightarrow Rightarrow mapsto dots ldots cdots vdots lVert rVert Vert lvert rvert vert mid langle rangle lfloor rfloor lceil rceil perp circ prime succeq preceq colon "
                 "min max inf sup arg log exp det Pr".split(),
                 "≤ ≤ ≥ ≥ ≠ ≠ ≈ ≡ ≪ ≫ λ μ ω π θ ρ α β γ δ ε ε σ η τ ζ ν φ φ ψ ξ κ χ ℓ "
                 "Δ Γ Π Σ Φ Θ Ω Λ Ψ ᵀ * ∑ ∏ · × ± ⊕ ⊙ ∈ ∉ ⊆ ∪ ∩ \\ ∅ ∀ ∃ ∇ ∂ ∞ "
                 "→ → ⇒ ↦ … … … … ‖ ‖ ‖ | | | | ⟨ ⟩ ⌊ ⌋ ⌈ ⌉ ⟂ ∘ ′ ⪰ ⪯ : "
                 "min max inf sup arg log exp det Pr".split()))
ACCENTS = {"hat": "\u0302", "widehat": "\u0302", "bar": "\u0304", "overline": "\u0304", "tilde": "\u0303", "underline": "\u0332"}


def plain_formula(tex, numbers):
    """A formula as one line of plain text. numbers: the label of each numbered equation of the page -> its number."""
    def accent(m):
        letter = m.group(2) or m.group(3)
        letter = SIGNS.get(letter[1:], letter) if letter.startswith("\\") else letter
        return letter + ACCENTS[m.group(1)] if len(letter) == 1 else letter
    t = H.unescape(tex)
    t = re.sub(r"\\eqref\{([^}]*)\}", lambda m: "(%s)" % numbers.get(m.group(1), "?"), t)
    t = re.sub(r"\\tag\{([^}]*)\}", r" (\1)", t)
    t = re.sub(r"\\(?:label|begin|end)\{[^}]*\}(?:\{[lcr|]*\})?", " ", t)
    t = re.sub(r"\\(hat|widehat|bar|overline|tilde|underline)\s*(?:\{([^{}]*)\}|(\\[A-Za-z]+|[A-Za-z0-9]))", accent, t)
    for _ in range(4):   # from the innermost braces outwards
        t = re.sub(r"\\[td]?frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", t)
        t = re.sub(r"\\[td]?frac(\d)(\d)", r"\1/\2", t)
        t = re.sub(r"\\sqrt\{([^{}]*)\}", r"√(\1)", t)
        t = re.sub(r"\\(?:text|mathrm|mathcal|mathbb|mathbf|operatorname|boxed)\*?\{([^{}]*)\}", r"\1", t)
        t = re.sub(r"([_^])\{([^{}\s]{1,12})\}", r"\1\2", t)
    t = re.sub(r"\\([A-Za-z]+)", lambda m: SIGNS.get(m.group(1), " "), t)
    t = re.sub(r"\\[,;:!> ]|\\\\|&|~", " ", t)
    t = re.sub(r"\^\s*([ᵀ*])", r"\1", t)
    return H.escape(re.sub(r"\s+", " ", re.sub(r"[{}]|\\(?! )", "", t)).strip(), quote=False)


def plain_formulas(docs):
    """Every formula in the texts of the index, with the numbers of the equations that it refers to."""
    numbers = {}   # page -> {label: number}
    for d in docs:
        page = numbers.setdefault(d["href"].split("#")[0], {})
        page.update((b, a) for a, b in re.findall(r"\\tag\{([^}]*)\}\s*\\label\{([^}]*)\}", d["text"]))
        page.update(re.findall(r"\\label\{([^}]*)\}\s*\\tag\{([^}]*)\}", d["text"]))
    for d in docs:
        page = numbers[d["href"].split("#")[0]]
        d["text"] = re.sub(r"\\\((.*?)\\\)|\\\[(.*?)\\\]", lambda m: plain_formula(m.group(1) or m.group(2) or "", page), d["text"], flags=re.S)


def search_index(out):
    """Adds the entries of the lessons to search.json and names the course in the titles that both courses use. A partial
    render keeps the other pages' entries and replaces those of its own, so both steps start from what they would find
    after a full render: an entry of ours is written anew, a course name that is already there is taken off first."""
    f = os.path.join(out, "search.json")
    if not os.path.exists(f):
        return
    old = open(f, encoding="utf8").read()
    docs = [d for d in json.loads(old) if not d.get("added")]
    whole = {d["href"] for d in docs}   # an entry without "#" is the page as a whole
    learn, g = os.path.join(out, "learn"), os.path.join(out, "assets/learn/data/glossary.json")
    pages = {"learn/" + n: open(os.path.join(learn, n), encoding="utf8").read()
             for n in (sorted(os.listdir(learn)) if os.path.isdir(learn) else []) if n.endswith(".html") and "learn/" + n not in whole}
    names = {href: main_terms(text) for href, text in pages.items()}
    taken = {t for ts in names.values() for t in ts}   # the subject of some lesson: found there, not where the glossary met it first
    for t in (json.load(open(g, encoding="utf8")).values() if os.path.exists(g) else []):
        if t["term"] not in taken and "learn/" + t["href"] in names:
            names["learn/" + t["href"]].append(t["term"])
    docs += [e for e in (lesson_entry(text, href, names[href]) for href, text in pages.items()) if e]

    course = {}   # folder of a course -> its title
    for d in docs:
        m = re.match(r"(learn/courses/[^/]+/)index\.html(?:#|$)", d["href"])
        if m:
            course[m.group(1)] = d["title"]
    own = [(d, re.match(r"learn/courses/[^/]+/", d["href"])) for d in docs]
    own = [(d, m.group(0)) for d, m in own if m and m.group(0) in course]
    used = {}   # title -> the courses that use it
    for d, c in own:
        d["title"] = d["title"].removesuffix(" \u00b7 " + course[c])
        used.setdefault(d["title"], set()).add(c)
    for d, c in own:
        if len(used[d["title"]]) > 1:
            d["title"] += " \u00b7 " + course[c]
    plain_formulas(docs)
    new = json.dumps(docs, ensure_ascii=False, indent=2)
    if new != old:
        open(f, "w", encoding="utf8").write(new)


def strip_comments(html):
    return outside_raw(html, lambda part: COMMENT.sub("", part))


def fix(page, out, base):
    text = open(page, encoding="utf8").read()
    rel = os.path.relpath(page, out).replace(os.sep, "/")
    new = strip_comments(POLYFILL.sub("", text))
    new = listing_headings(nav_section(og_url(new), rel, out))   # head tags and the navbar hold no raw text
    if rel == "404.html":
        new = noindex(new)

    def add(m):
        tag, url = m.group(0), m.group(1)
        if url in SRI and "integrity=" not in tag:
            tag = tag[:-1] + ' integrity="%s" crossorigin="anonymous">' % SRI[url]
        return tag
    new = SCRIPT.sub(add, new)
    if new != text:
        open(page, "w", encoding="utf8").write(new)
    page_problems = problems_of(new, rel, out, base) if "<head" in new else []
    return [t for t in CDN.findall(TEMPLATE.sub("", new)) if "integrity=" not in t], page_problems


def main():
    out = os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site")
    files = [f for f in os.environ.get("QUARTO_PROJECT_OUTPUT_FILES", "").splitlines() if f.endswith(".html")]
    if not files:
        files = [os.path.join(d, n) for d, _, ns in os.walk(out) for n in ns if n.endswith(".html")]
    base = site_url()
    missing, wrong = {}, []
    for f in files:
        if os.path.exists(f) and not re.match(r"google[0-9a-f]+\.html$", os.path.basename(f)):
            tags, page_problems = fix(f, out, base)
            for tag in tags:
                missing.setdefault(tag, []).append(f)
            wrong += ["%s: %s" % (os.path.relpath(f, out), p) for p in page_problems]
    sitemap(out, base)
    search_index(out)
    for d, dirs, _ in os.walk(out):
        if "__pycache__" in dirs:
            shutil.rmtree(os.path.join(d, "__pycache__"))
            dirs.remove("__pycache__")
    for tag, pages in missing.items():
        print(f"post-render: no SRI hash for {tag} ({len(pages)} pages, e.g. {pages[0]}); "
              "run the SRI update step", file=sys.stderr)
    for w in wrong:
        print("post-render: " + w, file=sys.stderr)
    sys.exit(1 if missing or wrong else 0)


if __name__ == "__main__":
    main()
