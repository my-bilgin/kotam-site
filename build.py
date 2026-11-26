#!/usr/bin/env python3
"""Builds the Kotam site: src/ + i18n/<lang>.json + static/ -> docs/ (served by GitHub Pages).

Python 3 standard library only. Run: python3 build.py
"""
import datetime
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

# ---- configuration (the only place these values live) -----------------------------------
SITE_URL = "https://kotam.app"
# Empty until the app is published. Then set it to
# "https://play.google.com/store/apps/details?id=com.mybilgin.kotam"
# and the "coming soon" label becomes a real link on every page.
PLAY_URL = ""
# Effective date of the privacy policy. Replace the placeholder before publishing.
EFFECTIVE_DATE = "26.11.2026"
CONTACT_EMAIL = "destek@kotam.app"
# App screenshots: static/assets/screens/<lang>/{summary,plans}.webp (540x1212). Swap the files
# for the final store screenshots; the language code is the i18n file name (tr, en, pt-BR, ...).
DEFAULT_LANG = "en"
# (code = i18n file and hreflang, path = URL folder, name = the language's own name, og locale)
LANGS = [
    ("tr", "tr", "Türkçe", "tr_TR"),
    ("en", "en", "English", "en_US"),
    ("de", "de", "Deutsch", "de_DE"),
    ("es", "es", "Español", "es_ES"),
    ("pt-BR", "pt-br", "Português (Brasil)", "pt_BR"),
    ("id", "id", "Bahasa Indonesia", "id_ID"),
    ("hi", "hi", "हिन्दी", "hi_IN"),
]
# -----------------------------------------------------------------------------------------

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
UNTRANSLATED = "UNTRANSLATED"
CURRENT = ' aria-current="page"'


def lookup(ctx, path):
    cur = ctx
    for part in path.split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def render(tpl, ctx):
    """{{a.b.0.c}} values and {{#each a.b}}…{{.}} / {{.field}}…{{/each}} loops. Missing keys fail."""

    def each(m):
        out = []
        for item in lookup(ctx, m.group(1)):
            out.append(re.sub(
                r"\{\{\.(\w*)\}\}",
                lambda k: str(item if not k.group(1) else item[k.group(1)]),
                m.group(2)))
        return "".join(out)

    tpl = re.sub(r"\{\{#each ([\w.-]+)\}\}(.*?)\{\{/each\}\}", each, tpl, flags=re.S)
    return re.sub(r"\{\{([\w.-]+)\}\}", lambda m: str(lookup(ctx, m.group(1))), tpl)


def write(rel, text):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)

    strings = {code: json.loads((ROOT / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
               for code, *_ in LANGS}
    # A language still marked UNTRANSLATED is built (so it can be previewed) but stays out of
    # the switcher, hreflang, the sitemap and the root redirect, and is marked noindex.
    live = [l for l in LANGS if strings[l[0]].get("_status") != UNTRANSLATED]
    css = (ROOT / "static/assets/site.css").read_bytes()
    common = {
        "site": SITE_URL, "email": CONTACT_EMAIL, "year": datetime.date.today().year,
        "v": hashlib.sha1(css).hexdigest()[:8], "policy": "/gizlilik/",
    }
    alternates = "".join(
        f'<link rel="alternate" hreflang="{code}" href="{SITE_URL}/{path}/">\n'
        for code, path, *_ in live
    ) + f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}/">'
    page = (ROOT / "src/page.html").read_text(encoding="utf-8")

    for code, path, name, og in LANGS:
        s = strings[code]
        is_live = (code, path, name, og) in live
        items = "".join(
            f'<li><a href="/{p}/" hreflang="{c}" lang="{c}"'
            f'{CURRENT if c == code else ""}>{n}</a></li>'
            for c, p, n, _ in live)
        switcher = (f'<details class="lang"><summary aria-label="{html.escape(s["nav"]["language"])}">'
                    f'{name}</summary><ul>{items}</ul></details>')
        lang_links = "".join(
            f'<a href="/{p}/" hreflang="{c}" lang="{c}"'
            f'{CURRENT if c == code else ""}>{n}</a>'
            for c, p, n, _ in live)
        if PLAY_URL:
            cta = f'<a class="btn" href="{PLAY_URL}" rel="noopener">{s["cta"]["live"]}</a>'
        else:
            cta = f'<span class="btn soon">{s["cta"]["soon"]}</span>'
        url = f"{SITE_URL}/{path}/"
        head = f'<link rel="canonical" href="{url}">\n' + (
            alternates if is_live else '<meta name="robots" content="noindex">')
        ctx = dict(s, _=dict(common, lang=code, url=url, home=f"/{path}/", og_locale=og,
                             head=head, switcher=switcher, lang_links=lang_links, cta=cta,
                             screens=f"/assets/screens/{code}"))
        write(f"{path}/index.html", render(page, ctx))

    # Privacy policy: /gizlilik/ is canonical, /privacy/ serves the same page.
    content = (ROOT / "src/privacy-content.html").read_text(encoding="utf-8")
    policy = render((ROOT / "src/privacy.html").read_text(encoding="utf-8"),
                    {"_": dict(common, content="%%CONTENT%%")})
    policy = policy.replace("%%CONTENT%%", content).replace("{{TARIH}}", EFFECTIVE_DATE)
    write("gizlilik/index.html", policy)
    write("privacy/index.html", policy)

    # Root: language list (works without JS) + redirect by browser language.
    en = strings[DEFAULT_LANG]
    paths = {c.lower(): p for c, p, *_ in live}
    lang_list = "".join(f'<li><a href="/{p}/" hreflang="{c}" lang="{c}">{n}</a></li>'
                        for c, p, n, _ in live)
    simple_head = f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="stylesheet" href="/assets/site.css?v={common['v']}">"""
    write("index.html", f"""<!doctype html>
<html lang="{DEFAULT_LANG}">
<head>
{simple_head}
<title>{en['meta']['title']}</title>
<meta name="description" content="{html.escape(en['meta']['description'])}">
<link rel="canonical" href="{SITE_URL}/">
{alternates}
<meta property="og:title" content="{html.escape(en['meta']['title'])}">
<meta property="og:description" content="{html.escape(en['meta']['description'])}">
<meta property="og:image" content="{SITE_URL}/assets/og.png">
<meta property="og:url" content="{SITE_URL}/">
<meta name="twitter:card" content="summary_large_image">
<script>
(function(){{var m={json.dumps(paths)},l=navigator.languages||[navigator.language||""];
for(var i=0;i<l.length;i++){{var c=String(l[i]).toLowerCase(),p=m[c]||m[c.split("-")[0]]||(c.indexOf("pt")==0&&m["pt-br"]);
if(p){{location.replace("/"+p+"/");return}}}}
location.replace("/{dict((c, p) for c, p, *_ in LANGS)[DEFAULT_LANG]}/")}})();
</script>
</head>
<body>
<main class="simple"><div>
<img src="/assets/logo.svg" alt="" width="72" height="72">
<h1>Kotam</h1>
<ul>{lang_list}</ul>
</div></main>
</body>
</html>
""")

    # 404: Turkish and English lines, both from the string files.
    nf = "".join(
        f'<div lang="{c}"><h1>{strings[c]["notfound"]["title"]}</h1><p>{strings[c]["notfound"]["body"]}</p>'
        f'<ul><li><a href="/{c}/">{strings[c]["notfound"]["home"]}</a></li></ul></div>'
        for c in ("tr", "en"))
    write("404.html", f"""<!doctype html>
<html lang="tr">
<head>
{simple_head}
<title>404 — Kotam</title>
<meta name="robots" content="noindex">
<style>.simple div div+div{{margin-top:48px}}</style>
</head>
<body>
<main class="simple"><div>
<img src="/assets/logo.svg" alt="" width="72" height="72">
{nf}
</div></main>
</body>
</html>
""")

    today = datetime.date.today().isoformat()
    urls = [f"{SITE_URL}/"] + [f"{SITE_URL}/{p}/" for _, p, *_ in live] + [f"{SITE_URL}/gizlilik/"]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls)
          + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    write("CNAME", "kotam.app\n")
    write(".nojekyll", "")
    write("site.webmanifest", json.dumps({
        "name": "Kotam", "short_name": "Kotam", "start_url": "/", "display": "browser",
        "background_color": "#fbfbff", "theme_color": "#0b57d0",
        "icons": [{"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"}],
    }, indent=1))
    print(f"Built {len(LANGS)} languages ({len(live)} live: {', '.join(c for c, *_ in live)}) -> {OUT}")


if __name__ == "__main__":
    main()
