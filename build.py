#!/usr/bin/env python3
"""
Static-site generator for Vertex Society.

Reads the WordPress export (WXR) in this directory and produces a self-contained
static website (plain HTML + CSS) suitable for free GitHub Pages hosting.

Run:  python3 build.py
Output: index.html and per-page /<path>/index.html folders at the repo root,
        plus the sitemap. Safe to re-run; it overwrites generated pages.
        The look is in design.py and assets/css/; this file holds the content
        handling and the Google Forms wiring (FORM_CONFIG).

The two Jetpack contact forms (Application, Contact) are re-created as plain HTML
forms that POST to Google Forms, wired up in FORM_CONFIG (see README.md).
"""
import re, os, glob, html, datetime
import design

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_NAME = "Vertex Society"
SITE_DESC = "Fellows Society For Exceptionally And Profoundly Gifted"
SITE_URL = "https://vertexsociety.github.io/"

# ----------------------------------------------------------------------------
# 1. Parse the export
# ----------------------------------------------------------------------------
def load_export():
    # ignore generated .xml artifacts (e.g. sitemap.xml) so only the WXR export is read
    xmls = [x for x in glob.glob(os.path.join(ROOT, "*.xml"))
            if os.path.basename(x) != "sitemap.xml"]
    assert xmls, "No WordPress export .xml found in repo root"
    xml = max(xmls, key=os.path.getmtime)
    data = open(xml, encoding="utf-8").read()
    items = re.findall(r"<item>.*?</item>", data, re.S)
    pages = {}
    for it in items:
        def cd(tag):
            m = re.search(rf"<{tag}><!\[CDATA\[(.*?)\]\]></{tag}>", it, re.S)
            return m.group(1) if m else ""
        def fd(tag):
            m = re.search(rf"<{tag}>(.*?)</{tag}>", it, re.S)
            return m.group(1) if m else ""
        if cd("wp:post_type") != "page":
            continue
        pid = int(fd("wp:post_id"))
        pages[pid] = {
            "id": pid,
            "parent": int(fd("wp:post_parent") or 0),
            "order": int(fd("wp:menu_order") or 0),
            "status": cd("wp:status"),
            "slug": cd("wp:post_name"),
            "title": cd("title") or fd("title"),
            "content": cd("content:encoded"),
        }
    return pages

# ----------------------------------------------------------------------------
# 2. Routing: give every page a clean output directory (site-root relative)
# ----------------------------------------------------------------------------
# Clean slug overrides (the WP "About" page slug is the ugly "about-2", etc.)
SLUG_OVERRIDE = {
    30: "about",
    25: "",   # Home is the front page -> site root
    501: "we-are-gathered",
}

# Old permalink -> page id. WordPress kept these working via _wp_old_slug
# redirects; a static site has no redirects, so map them explicitly.
PERMALINK_ALIAS = {
    "fellows/vittorio-emanuel-lestat": 68,
}

# Retired/renamed URLs -> their new path. Each gets a tiny redirect stub
# (meta-refresh + canonical) so old links and search results keep working.
REDIRECTS = {
    "fellows/david-j-m-jollivet/": "fellows/david-jollivet/",
}

def build_routes(pages):
    def clean_slug(p):
        return SLUG_OVERRIDE.get(p["id"], p["slug"])
    def out_dir(pid, _seen=None):
        p = pages[pid]
        cs = clean_slug(p)
        if pid == 25:
            return ""  # home at root
        if p["parent"] and p["parent"] in pages:
            parent_dir = out_dir(p["parent"])
            return f"{parent_dir}{cs}/"
        return f"{cs}/"
    routes = {}          # pid -> output dir ("tests/", "", "fellows/olivier-r/")
    wp_perma = {}        # wp permalink path (no slashes) -> pid  (for link rewriting)
    for pid, p in pages.items():
        routes[pid] = out_dir(pid)
        # WP permalink uses the raw wp slugs of the ancestry
        parts, cur = [], pid
        while cur and cur in pages:
            parts.append(pages[cur]["slug"])
            cur = pages[cur]["parent"]
        wp_perma["/".join(reversed(parts)).strip("/")] = pid
    return routes, wp_perma

# ----------------------------------------------------------------------------
# 3. Link / image rewriting  ->  paths relative to each page
# ----------------------------------------------------------------------------
def rel_prefix(out_dir):
    """'../' * depth so links resolve at any base path (subfolder or root)."""
    depth = out_dir.count("/")
    return "../" * depth

def make_link_rewriter(routes, wp_perma, pages):
    id_dir = routes
    def resolve_internal(path):
        """Return site-root-relative output dir for an internal WP path, or None."""
        norm = path.strip("/")
        # images under wp-content -> local assets
        m = re.search(r"/wp-content/uploads/.*/([^/]+\.(?:jpg|jpeg|png|gif|webp|svg))$", "/" + norm, re.I)
        if m:
            return f"assets/img/{m.group(1)}"
        if norm == "" :
            return ""  # home
        if norm in PERMALINK_ALIAS:
            return id_dir[PERMALINK_ALIAS[norm]]
        if norm in wp_perma:
            return id_dir[wp_perma[norm]]
        # try matching by clean output dirs directly
        for pid, d in id_dir.items():
            if d.strip("/") == norm:
                return d
        # single-segment slug (e.g. "tests", "fellows") -> match any page slug
        for pid, p in pages.items():
            if p["slug"] == norm:
                return id_dir[pid]
        return None

    def rewrite(href, prefix):
        raw = href
        # strip the old site domain
        href = re.sub(r"^https?://vertexsociety\.wordpress\.com", "", href)
        href = re.sub(r"^https?://(www\.)?vertexsociety\.org(/main)?", "", href)
        if href.startswith("http://") or href.startswith("https://") or href.startswith("mailto:") or href.startswith("#"):
            return raw  # external / anchor -> leave as-is
        if not href.startswith("/"):
            return raw  # already relative, leave
        target = resolve_internal(href)
        if target is None:
            return raw
        if target.startswith("assets/"):
            return prefix + target
        return prefix + target  # target already ends with "/" (dir) or is "" (home)
    return rewrite

def apply_rewrites(body, prefix, rewrite):
    def repl_attr(m):
        attr, quote, url = m.group(1), m.group(2), m.group(3)
        return f'{attr}={quote}{rewrite(url, prefix)}{quote}'
    body = re.sub(r'(href|src)=(["\'])(.*?)\2', repl_attr, body)
    return body

# ----------------------------------------------------------------------------
# 4. wpautop  (mimic WordPress paragraph handling for classic-editor content)
# ----------------------------------------------------------------------------
BLOCK = (r"table|thead|tfoot|tbody|tr|td|th|div|dl|dd|dt|ul|ol|li|pre|form|"
         r"blockquote|address|p|h[1-6]|hr|fieldset|section|article|aside|"
         r"header|footer|nav|figure|figcaption|details|summary|iframe|img")

def strip_gutenberg(text):
    return re.sub(r"<!--\s*/?wp:.*?-->", "", text)

def wpautop(text):
    text = strip_gutenberg(text).replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    if not text.strip():
        return ""
    chunks = re.split(r"\n\s*\n", text)
    out = []
    for c in chunks:
        c = c.strip("\n")
        if not c.strip():
            continue
        if re.match(r"^\s*<(?:" + BLOCK + r")[\s>/]", c, re.I) or c.lstrip().startswith("<!--"):
            out.append(c)
        else:
            out.append("<p>" + c.replace("\n", "<br>\n") + "</p>")
    return "\n\n".join(out)

# ----------------------------------------------------------------------------
# 5. Contact-form shortcode  ->  Google-Forms-connected HTML form
# ----------------------------------------------------------------------------
# Google Forms wiring. To connect a form: set "action" to its .../formResponse
# URL and map each field key -> entry.<id> from the live form. Field keys are
# field_key(label) (lowercase, non-alphanumerics -> "_"). Any field not listed
# falls back to an entry.REPLACE_* placeholder. Leave a form out entirely to keep
# it fully on placeholders.
FORM_CONFIG = {
    "application": {
        "action": "https://docs.google.com/forms/d/e/"
                  "1FAIpQLSfsjzEWiQzfz0Rez7qZNXggJaOz6Uq4sShHdFZOmeEkbBGmPA/formResponse",
        "entries": {
            "test_s_and_score_s_you_wish_to_submit": "entry.1707064076",
            "first_name":              "entry.1292067187",
            "middle_name":             "entry.126964088",
            "last_name":               "entry.1626451527",
            "gender":                  "entry.1603117851",
            "birth_year":              "entry.2012472285",
            "your_email":              "entry.1044577070",
            "street":                  "entry.676065985",
            "postal_code":             "entry.2004101868",
            "city":                    "entry.1386069666",
            "phone_number":            "entry.302508348",
            "country":                 "entry.634898529",
            "first_spoken_language":   "entry.1213292129",
            "occupation":              "entry.1540008191",
            "education":               "entry.449955384",
            "hiq_society_memberships": "entry.1847616833",
            "interests":               "entry.1571417073",
            "website":                 "entry.1309912525",
            "comment":                 "entry.833545571",
        },
    },
    "contact": {
        "action": "https://docs.google.com/forms/d/e/"
                  "1FAIpQLSej9BYeT4hY6nbBbjI4tOO0_I7XOQP3R3_8WQAIQHJ-NUfXqg/formResponse",
        "entries": {
            "name":         "entry.1226186745",
            "email":        "entry.773623361",
            "your_message": "entry.1172621546",
        },
    },
}

def parse_contact_fields(shortcode):
    fields = []
    for fm in re.finditer(r"\[contact-field\s+(.*?)\]", shortcode, re.S):
        attrs = dict(re.findall(r"(\w+)\s*=\s*['\"]([^'\"]*)['\"]", fm.group(1)))
        fields.append(attrs)
    return fields

def field_key(label):
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")

def render_google_form(fields, form_slug):
    """form_slug: 'application' or 'contact'. Uses FORM_CONFIG if present,
    otherwise emits entry.REPLACE_* placeholders + a mapping comment."""
    cfg = FORM_CONFIG.get(form_slug, {})
    entries = cfg.get("entries", {})
    action = cfg.get("action") or f"GOOGLE_FORM_ACTION_{form_slug.upper()}"
    iframe = f"gform_target_{form_slug}"
    rows = []
    unmapped = []
    for f in fields:
        label = f.get("label", "").strip()
        ftype = f.get("type", "text")
        required = f.get("required", "") in ("1", "true", "yes")
        key = field_key(label)
        name = entries.get(key) or f"entry.REPLACE_{form_slug}_{key}"
        if key not in entries:
            unmapped.append((label, name))
        req_attr = " required" if required else ""
        star = ' <span class="req">*</span>' if required else ""
        fid = f"f_{form_slug}_{key}"
        if ftype == "textarea":
            control = f'<textarea id="{fid}" name="{name}" rows="5"{req_attr}></textarea>'
        elif ftype == "email":
            control = f'<input id="{fid}" type="email" name="{name}"{req_attr}>'
        elif ftype == "url":
            control = f'<input id="{fid}" type="url" name="{name}">'
        elif ftype == "radio":
            opts = [o.strip() for o in f.get("options", "").split(",") if o.strip()]
            radios = "".join(
                f'<label class="radio"><input type="radio" name="{name}" '
                f'value="{html.escape(o)}"{req_attr if i==0 else ""}> {html.escape(o)}</label>'
                for i, o in enumerate(opts))
            control = f'<div class="radio-group">{radios}</div>'
        else:  # name / text / anything else
            control = f'<input id="{fid}" type="text" name="{name}"{req_attr}>'
        rows.append(
            f'    <div class="field">\n'
            f'      <label for="{fid}">{html.escape(label)}{star}</label>\n'
            f'      {control}\n'
            f'    </div>')
    if unmapped:
        mc = ["    <!-- Unmapped fields — add each to FORM_CONFIG['%s']['entries']:" % form_slug]
        mc += [f"         {lbl!r:45} -> {nm}" for lbl, nm in unmapped]
        mc.append("    -->\n")
        mapping = "\n".join(mc)
    else:
        mapping = ""
    body = "\n".join(rows)
    return f"""{mapping}    <form class="vx-form" action="{action}" method="POST"
          target="{iframe}" onsubmit="this.dataset.sent='1';">
{body}
      <div class="field">
        <button type="submit">Submit</button>
      </div>
      <p class="form-note"><span class="req">*</span> required</p>
    </form>
    <iframe name="{iframe}" style="display:none" title="hidden"
            onload="var f=document.querySelector('form[target=&quot;{iframe}&quot;]');
                    if(f&&f.dataset.sent){{f.style.display='none';
                    document.getElementById('thanks_{form_slug}').style.display='block';}}"></iframe>
    <div id="thanks_{form_slug}" class="form-thanks" style="display:none">
      <h2>Thank you</h2>
      <p>Your submission has been received. You will be contacted shortly.</p>
    </div>"""

def render_form_page(page, routes, wp_perma, pages, rewrite):
    content = page["content"]
    m = re.search(r"\[contact-form.*?\[/contact-form\]", content, re.S)
    before = wpautop(content[:m.start()]) if m else wpautop(content)
    after = wpautop(content[m.end():]) if m else ""
    fields = parse_contact_fields(m.group(0)) if m else []
    slug = "application" if page["slug"] == "application" else "contact"
    form_html = render_google_form(fields, slug)
    return before + "\n" + form_html + "\n" + after

# ----------------------------------------------------------------------------
# 6. Tags for the <head> of every page (the layout itself is in design.py)
# ----------------------------------------------------------------------------
HEAD_META = f"""<meta name="description" content="{SITE_DESC}">
<meta name="google-site-verification" content="3PKZuE2sKOJobYjLxjf2e5FkToGl0DOKR3hJTSYNs-c" />"""

# ----------------------------------------------------------------------------
# 7. Build
# ----------------------------------------------------------------------------
def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)

def main():
    pages = load_export()
    routes, wp_perma = build_routes(pages)
    rewrite = make_link_rewriter(routes, wp_perma, pages)

    write(".nojekyll", "")

    # Content of every page, rendered from the export; design.py lays it out.
    content = {}
    for pid, p in pages.items():
        if p["slug"] in ("application", "contact"):
            body = render_form_page(p, routes, wp_perma, pages, rewrite)
        else:
            body = wpautop(p["content"])
        body = apply_rewrites(body, "/", rewrite)   # absolute links (root-domain site)
        content[routes[pid].strip("/")] = (p["title"], f'<div class="prose">\n{body}\n</div>')

    # One more page than the export holds: the 404, served for any unknown path.
    for path, doc in design.render(content, SITE_NAME, HEAD_META).items():
        write("404.html" if path == "404" else f"{path}/index.html".lstrip("/"), doc)
    count = len(content)

    # sitemap.xml + robots.txt (for Google Search Console)
    today = datetime.date.today().isoformat()
    locs = sorted(SITE_URL + routes[pid] for pid in pages)
    urls = "\n".join(
        f"  <url><loc>{loc}</loc><lastmod>{today}</lastmod></url>" for loc in locs)
    write("sitemap.xml",
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          f"{urls}\n</urlset>\n")
    write("robots.txt",
          "User-agent: *\nAllow: /\n\n"
          f"Sitemap: {SITE_URL}sitemap.xml\n")

    # redirect stubs for retired/renamed URLs (meta-refresh + canonical)
    for old, new in REDIRECTS.items():
        newurl = "/" + new.lstrip("/")
        write(f"{old}index.html",
              '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
              f'<meta http-equiv="refresh" content="0; url={newurl}">\n'
              f'<link rel="canonical" href="{SITE_URL}{new.lstrip("/")}">\n'
              '<meta name="robots" content="noindex">\n'
              '<title>Redirecting&hellip;</title>\n</head>\n<body>\n'
              f'<p>This page has moved to <a href="{newurl}">{newurl}</a>.</p>\n'
              '</body>\n</html>\n')

    print(f"Generated {count} pages + 404 + sitemap.xml + robots.txt "
          f"+ {len(REDIRECTS)} redirect(s).")

if __name__ == "__main__":
    main()
