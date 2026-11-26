# kotam.app

Static marketing site for **Kotam** (Android, `com.mybilgin.kotam`). No framework, no external
requests: plain HTML/CSS, a few lines of inline JS on the root page, built by one Python script.

## Layout

```
build.py                 the build; all config constants live at its top
src/page.html            landing page template (one per language)
src/privacy.html         privacy page shell
src/privacy-content.html policy text, copied unchanged from the app repo (docs/privacy/index.html)
i18n/<lang>.json         every visible string, one file per language (tr, en, de, es, pt-BR, id, hi)
static/                  copied as-is: site.css, logo, favicons, og.png, screenshots
static/assets/screens/<lang>/{summary,plans}.webp   app screenshots (540×1212)
docs/                    GENERATED output, served by GitHub Pages — never edit by hand
```

## Build

```sh
python3 build.py                                 # Python 3 standard library only
python3 -m http.server 8000 --directory docs     # preview at http://localhost:8000/
```

Commit `docs/` together with the sources; GitHub Pages serves it.

## Config (top of `build.py`)

| Constant | Meaning |
|---|---|
| `PLAY_URL` | Empty = "Coming soon on Google Play" label. Set to `https://play.google.com/store/apps/details?id=com.mybilgin.kotam` when the app is live; every page then gets a real link (text from `cta.live`). |
| `EFFECTIVE_DATE` | Privacy policy effective date. Still `{{TARIH}}` — set it before publishing. |
| `CONTACT_EMAIL` | `destek@kotam.app` |
| `LANGS` | Languages, URL folders and native names. A file with `"_status": "UNTRANSLATED"` builds as `noindex` and stays out of the switcher, hreflang, sitemap and root redirect. |

## Deploy (GitHub Pages)

1. Push this repo to GitHub.
2. Settings → Pages → Source: *Deploy from a branch*, branch `main`, folder `/docs`.
3. Custom domain `kotam.app` (the build writes `docs/CNAME`), then enable *Enforce HTTPS*.
4. DNS at the registrar: `A` records for the apex to `185.199.108.153`, `185.199.109.153`,
   `185.199.110.153`, `185.199.111.153` (and `AAAA` `2606:50c0:8000::153` … `8003::153`);
   `CNAME www → <user>.github.io`.

## Swapping in store screenshots

Replace `static/assets/screens/<lang>/summary.webp` and `plans.webp` (same names; keep a 9:20
portrait ratio or update `width`/`height` in `src/page.html`), then rebuild. Alt texts and captions
are `shots.*` in each i18n file. Only use screens that show the name "Kotam".

## Content rules

- "Kotam" is never translated. No operator brand names, no affiliation claims.
- No prices. Pro = one-time purchase with a 7-day free trial; free/Pro split follows `ProCatalog`
  in the app (`domain/Pro.kt`).
- Privacy claims must stay true: no INTERNET permission, no ads, no account, no analytics.
