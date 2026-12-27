"""Build the Atlas publication and translation pages without rebuilding its data."""
from __future__ import annotations

from html import escape
from pathlib import Path
import re
from urllib.parse import urlencode, urljoin

from src.web_ui import SITE_CHROME_CSS, THEME_BOOT_SCRIPT, THEME_RUNTIME_SCRIPT, site_footer, site_header

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / 'outputs/atlas'
CANONICAL_URL = 'https://sjah9.github.io/rtldi-atlas/outputs/html-atlas/'
EUROZONE_PDF = ('https://github.com/SJAH9/rtldi-atlas/releases/download/v2026.8.8/'
                'RTLDI_EUROZONE_CAPITAL_EXCLUSION_MAP_2026.pdf')
EDITIONS = (
    ('en', 'English', 'Published reference edition', 'RTLDI_ATLAS_2026_ebook.pdf'),
    ('fr', 'Français', 'French accessibility edition', 'RTLDI_ATLAS_2026_fr.pdf'),
    ('es', 'Español', 'Spanish accessibility edition', 'RTLDI_ATLAS_2026_es.pdf'),
)
LANGUAGES = (
    ('ar', 'Arabic · العربية'), ('bn', 'Bangla · বাংলা'),
    ('zh-CN', 'Chinese (Simplified) · 简体中文'), ('zh-TW', 'Chinese (Traditional) · 繁體中文'),
    ('fr', 'French · Français'), ('de', 'German · Deutsch'), ('hi', 'Hindi · हिन्दी'),
    ('id', 'Indonesian · Bahasa Indonesia'), ('it', 'Italian · Italiano'),
    ('ja', 'Japanese · 日本語'), ('ko', 'Korean · 한국어'), ('ms', 'Malay · Bahasa Melayu'),
    ('fa', 'Persian · فارسی'), ('pt', 'Portuguese · Português'), ('ru', 'Russian · Русский'),
    ('es', 'Spanish · Español'), ('sw', 'Swahili · Kiswahili'), ('th', 'Thai · ไทย'),
    ('tr', 'Turkish · Türkçe'), ('uk', 'Ukrainian · Українська'), ('ur', 'Urdu · اردو'),
    ('vi', 'Vietnamese · Tiếng Việt'),
)
PAGE_LABELS = {
    'index.html': ('overview', 'Overview'),
    'global_interactive.html': ('map', 'Interactive Map'),
    'full_data.html': ('data', 'Country data'),
    'levers.html': ('levers', 'Nine protections'),
    'regression.html': ('regression', 'Regression and eta'),
    'vdem.html': ('vdem', 'V-Dem source'),
    'world_bank.html': ('world_bank', 'World Bank source'),
    'about.html': ('about', 'About the Atlas'),
}


def publication_page(title, active, content, *, review=False):
    robots = '<meta name="robots" content="noindex, nofollow">' if review else ''
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#12344c">
{robots}
<title>{escape(title)} | RTLDI Atlas 2026</title>
{THEME_BOOT_SCRIPT}
<style>{SITE_CHROME_CSS}</style>
<!-- RTLDI app frame -->
<link rel="stylesheet" href="embedded.css">
<link rel="stylesheet" href="portal.css">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="assets/icon-192.png">
<script src="bootstrap.js"></script>
</head>
<body>
<div class="site-shell publication-shell">
{site_header(active, title)}
<main class="publication-content">{content}</main>
{site_footer()}
</div>
{THEME_RUNTIME_SCRIPT}
</body>
</html>"""


def print_editions(destination, *, review=False):
    """Resolve files at the review destination or the standard release path."""
    for lang, name, status, filename in EDITIONS:
        if review and lang != 'en':
            filename = filename.replace('.pdf', '_review.pdf')
            status = f'{name} translation proof'
        staged = destination / 'print' / filename
        source = ATLAS / filename
        if staged.is_file():
            href, path = 'print/' + filename, staged
        elif source.is_file():
            href, path = '../atlas/' + filename, source
        else:
            continue
        yield dict(lang=lang, name=name, status=status, href=href,
                   mb=f'{path.stat().st_size / 1_000_000:.1f}')


def write_print_page(destination, editions, *, review):
    cards = []
    for edition in editions:
        lang, name, status, href, mb = (edition[k] for k in ('lang','name','status','href','mb'))
        cards.append(f"""<article class="publication-card" id="edition-{lang}">
<img class="publication-cover" src="assets/print-cover-{lang}.png" alt="{escape(name)} Atlas cover" width="340" height="481">
<div class="publication-card-copy">
  <h3 lang="{lang}">{escape(name)}</h3>
  <p class="publication-subtitle">{escape(status)}</p>
  <p>A4 · 290 pages<br>PDF · {mb} MB</p>
  <div class="publication-card-actions">
    <a class="publication-button" href="{escape(href)}" download aria-label="Download {escape(name)} print atlas PDF">Download PDF</a>
    <a class="publication-secondary" href="{escape(href)}" target="_blank" rel="noopener" aria-label="Open {escape(name)} print atlas PDF">Open</a>
  </div>
</div>
</article>""")
    edition_note = ('French and Spanish are accessibility translations of the published English reference edition, available as review proofs.' if review else 'French and Spanish are accessibility translations of the published English reference edition.')
    body = f"""<header class="publication-heading">
<h1>Print Atlas</h1>
<p>Free PDF editions of the 2026 Atlas for reading offline, printing, and sharing with lawmakers, public authorities, researchers and civil society.</p>
</header>
<section aria-labelledby="editions-title">
<h2 id="editions-title">Available editions</h2>
<div class="publication-catalog">{''.join(cards)}</div>
<p class="publication-edition-note">{edition_note} The figures, source dates and monetary units are carried through from that edition.</p>
</section>
<section class="publication-section" aria-labelledby="printing-title">
<h2 id="printing-title">How to print a copy</h2>
<div class="publication-printing-grid">
<ol>
<li><strong>Download your preferred language.</strong><p>Save the complete PDF to your computer or device, or provide the file directly to a printer.</p></li>
<li><strong>Choose a local printing service.</strong><p>A commercial print shop, office copy centre, public library or university reprographics service can print a PDF. <a href="https://www.google.com/maps/search/print+and+copy+shop/" target="_blank" rel="noopener">Find a local print shop</a>.</p></li>
<li><strong>Ask for an A4 bound copy.</strong><p>Request full-colour pages and double-sided printing, then choose a binding suited to a 290-page reference book. Review a sample page for legibility before printing the full volume.</p></li>
</ol>
<aside class="publication-spec" aria-labelledby="spec-title">
<h3 id="spec-title">Print specification</h3>
<dl>
<dt>Paper</dt><dd>A4 (210 × 297 mm)</dd>
<dt>Pages</dt><dd>290 (145 sheets duplex)</dd>
<dt>Scale</dt><dd>Actual size</dd>
<dt>Colour</dt><dd>Full colour</dd>
<dt>Binding</dt><dd>Long edge; spiral or book binding</dd>
<dt>Bleed</dt><dd>None required</dd>
</dl>
<p>The PDF is free to download. Your chosen printer sets the cost of physical production.</p>
</aside>
</div>
</section>
<section class="publication-section publication-companion" aria-labelledby="euro-title">
<div><h3 id="euro-title">Euro-area companion report</h3>
<p>Published 2026 euro-denominated estimates for the Eurozone, in English.</p></div>
<div><a href="{EUROZONE_PDF}" target="_blank" rel="noopener">Open the Eurozone PDF</a><br>
<a href="currency-editions.html">Published euro-area data</a></div>
</section>
<section class="publication-section publication-purpose" aria-labelledby="purpose-title">
<h2 id="purpose-title">Purpose and authorship</h2>
<p>The Atlas uses publicly available data to estimate potential economic gains associated with adopting protections of the right to life enjoyed in Western countries. Anyone may use the information to bring these protections to the attention of lawmakers and authorities capable of implementing them.</p>
<p>Produced and published at no cost for the public good by Sid J.A. Hubbard, who identified the deficit and described it in <em>Causality and Attraction: A Continuum of Steady States</em>. The Atlas is independent of the World Bank, banks and funds, and makes no offer to provide or introduce capital. Readers may take the information directly to the appropriate authorities.</p>
<p><a href="about.html">About the project and how to cite the Atlas</a> · <a href="translations.html">Read the web Atlas in your language</a></p>
</section>"""
    (destination / 'print.html').write_text(publication_page('Print Atlas', 'print', body, review=review), encoding='utf-8')


def google_url(site_url, lang):
    target = urljoin(site_url, 'index.html?plain=1')
    return 'https://translate.google.com/translate?' + urlencode({'sl': 'en', 'tl': lang, 'u': target})


def write_translations_page(destination, editions, site_url, *, review):
    choices = ''.join(f'<option value="{code}"{" selected" if code == "fr" else ""}>{escape(label)}</option>'
                      for code, label in LANGUAGES)
    target = escape(urljoin(site_url, 'index.html?plain=1'))
    offline = ''.join(
        f'<a href="{escape(e["href"])}" download lang="{e["lang"]}">{escape(e["name"])} <span>PDF · {e["mb"]} MB</span></a>'
        for e in editions if e['lang'] in {'fr', 'es'}
    )
    body = f"""<header class="publication-heading">
<h1>Translations</h1>
<p>Access to the Atlas should depend on the information people need, whichever language they read. Use a web translator for online reading or download a translated print edition for offline use.</p>
</header>
<div class="translation-feature">
<section class="translation-service" aria-labelledby="web-title">
<h2 id="web-title">Translate the web Atlas</h2>
<p>The interactive Atlas has one maintained English edition. Browser and website translation services let readers explore its published records and methods in their preferred language while the original source remains available for reference.</p>
<form class="translation-form" method="get" action="https://translate.google.com/translate" target="_blank" rel="noopener">
<input type="hidden" name="sl" value="en">
<input type="hidden" name="u" value="{target}">
<label>Reading language<select id="translation-language" name="tl">{choices}</select></label>
<button class="publication-button" type="submit">Open with Google Translate</button>
</form>
<div class="translation-quick-links">
<a href="{escape(google_url(site_url,'fr'))}" target="_blank" rel="noopener" lang="fr">Français</a>
<a href="{escape(google_url(site_url,'es'))}" target="_blank" rel="noopener" lang="es">Español</a>
<a href="https://translate.google.com/" target="_blank" rel="noopener">Other languages in Google Translate</a>
</div>
<p class="publication-edition-note">Automatic web translation requires an internet connection. Interactive map labels and specialized legal or economic terms may be translated differently by each service.</p>
</section>
<aside class="translation-offline" aria-labelledby="offline-title">
<h2 id="offline-title">Read offline</h2>
<p>The French and Spanish print editions are prepared to make the Atlas accessible in a form that can be downloaded, read, printed and circulated without a translator or an internet connection.</p>
<div class="translation-offline-links">{offline}</div>
<a href="print.html" class="publication-secondary">All PDF editions and printing instructions →</a>
</aside>
</div>
<section class="publication-section" aria-labelledby="tools-title">
<h2 id="tools-title">Recommended translation tools</h2>
<div class="translation-recommendations">
<article><h3>Google Translate</h3><p>Translate a website, selected passages or documents using Google's translation service.</p><a href="https://support.google.com/translate/answer/2534559?hl=en&amp;co=GENIE.Platform%3DDesktop" target="_blank" rel="noopener">Website translation instructions →</a></article>
<article><h3>Browser translation</h3><p>Chrome and Microsoft Edge provide page translation from the address bar or browser menu.</p><a href="https://support.google.com/chrome/answer/173424" target="_blank" rel="noopener">Chrome instructions</a> · <a href="https://support.microsoft.com/en-us/edge/use-microsoft-translator-in-microsoft-edge-browser" target="_blank" rel="noopener">Edge instructions</a></article>
<article><h3>DeepL</h3><p>Translate selected passages or documents and compare technical terminology with the source edition.</p><a href="https://www.deepl.com/en/translator" target="_blank" rel="noopener">Open DeepL Translator →</a></article>
</div>
</section>
<section class="publication-section publication-purpose" aria-labelledby="evidence-title">
<h2 id="evidence-title">Translation and the published record</h2>
<p>English is the source language of the Atlas. Translation changes the language of presentation; the published national figures, thresholds, source dates, monetary units and methodology are the reference for citation and analysis. Use the <a href="full_data.html">country data</a> and <a href="levers.html">methods</a> to verify technical terms and figures. The translated PDFs preserve the numerical content of the published edition.</p>
</section>
<script>
(() => {{
 const choice = new URLSearchParams(location.search).get('language');
 const select = document.getElementById('translation-language');
 if (choice && Array.from(select.options).some(option => option.value === choice)) select.value = choice;
}})();
</script>"""
    (destination / 'translations.html').write_text(publication_page('Translations', 'translations', body, review=review), encoding='utf-8')


def overview_hero():
    return """<section class="atlas-campaign" aria-labelledby="atlas-overview-title">
  <div class="atlas-campaign-copy">
    <p class="atlas-campaign-kicker">2026 edition · Independent research</p>
    <h1 id="atlas-overview-title" class="atlas-overview-title">Right to Life Deficit Index Atlas</h1>
    <p class="atlas-overview-subtitle">The economic opportunity of protecting life. Examine publicly available data and the estimated scale of capital exclusions associated with missing legal protections across UN Member States.</p>
    <div class="atlas-campaign-actions">
      <a class="atlas-campaign-action" href="global_interactive.html">Find your country</a>
      <a class="atlas-campaign-secondary" href="print.html">Print Atlas</a>
    </div>
  </div>
  <figure class="atlas-campaign-visual">
    <img src="maps/global.svg" alt="Published 2026 world map showing right-to-life protection scores by country" width="1200" height="620">
    <figcaption>Published 2026 overview · RTLP scores by country</figcaption>
  </figure>
</section>"""


def publication_band(editions):
    links = ' '.join(f'<a href="print.html#edition-{e["lang"]}" lang="{e["lang"]}">{escape(e["name"])}</a>'
                     for e in editions)
    return f"""<div class="atlas-publication-band">
<div class="publication-band-copy"><strong>Free print editions</strong><p>Download the full Atlas for offline reading, printing and public circulation.</p></div>
<div class="publication-band-languages">{links}<a href="translations.html">Translate the web Atlas</a></div>
</div>"""


def refresh_frozen_pages(destination, editions):
    """Update navigation and Overview presentation while retaining data/scripts."""
    for filename, (key, label) in PAGE_LABELS.items():
        path = destination / filename
        if not path.exists():
            continue
        source = path.read_text(encoding='utf-8')
        source = re.sub(r'<header\b[^>]*class="site-header"[^>]*>.*?</header>',
                        lambda _: site_header(key, label), source, count=1, flags=re.S)
        source = re.sub(r'<footer\b[^>]*class="site-footer"[^>]*>.*?</footer>',
                        lambda _: site_footer(), source, count=1, flags=re.S)
        source = source.replace('../../donate.html', 'https://sjah9.github.io/rtldi-atlas/donate.html')
        if filename == 'global_interactive.html':
            source = source.replace('../html-atlas/levers.html', 'levers.html')
        if filename == 'index.html':
            source = re.sub(r'<nav\b[^>]*class="atlas-review-languages"[^>]*>.*?</nav>', '', source, flags=re.S)
            source = re.sub(r'<link\b[^>]*href="launch-locales.css"[^>]*>\s*', '', source)
            source = re.sub(r'<section\b[^>]*class="atlas-campaign"[^>]*>.*?</section>',
                            lambda _: overview_hero(), source, count=1, flags=re.S)
            band = publication_band(editions)
            if 'class="atlas-publication-band"' not in source:
                source = re.sub(r'(<nav\b[^>]*class="atlas-campaign-paths"[^>]*>)',
                                lambda match: band + '\n' + match.group(), source, count=1)
            else:
                source = re.sub(r'<div class="atlas-publication-band">.*?</div>\s*</div>',
                                lambda _: band, source, count=1, flags=re.S)
            source = re.sub(r'<p class="atlas-overview-notes">.*?Review the international launch plan.*?</p>', '', source, count=1, flags=re.S)
            source = source.replace('href="global_interactive.html" target="_blank"', 'href="global_interactive.html"')
        path.write_text(source, encoding='utf-8')


def write_legacy_routes(destination):
    # Retain old bookmarks as entry points into the single English web edition.
    targets = {'fr.html': 'print.html#edition-fr', 'es.html': 'print.html#edition-es',
               'ar.html': 'translations.html?language=ar', 'bn.html': 'translations.html?language=bn',
               'ru.html': 'translations.html?language=ru', 'zh.html': 'translations.html?language=zh-CN',
               'es-VE.html': 'global_interactive.html?country=VEN'}
    for filename, target in targets.items():
        path = destination / filename
        escaped = escape(target)
        path.write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url={escaped}"><title>RTLDI Atlas</title></head>
<body><p><a href="{escaped}">Continue to the Atlas</a></p></body></html>""", encoding='utf-8')


def refresh_currency_page(destination, *, review):
    path = destination / 'currency-editions.html'
    if not path.exists():
        return
    original = path.read_text(encoding='utf-8')
    if 'class="publication-content"' in original:
        return
    main = re.search(r'<main[^>]*>(.*?)</main>', original, re.S)
    if not main:
        return
    content = main.group(1)
    content = re.sub(r'<p><a href="\./">Back to the Atlas</a></p>', '', content, count=1)
    content = re.sub(r'(<table\b[^>]*>)', r'<div class="publication-table-wrap">\1', content, count=1)
    content = content.replace('</table>', '</table></div>', 1)
    path.write_text(publication_page('Published euro-area estimates', 'print', content, review=review), encoding='utf-8')


def build(destination, site_url=CANONICAL_URL, *, review=False):
    destination = Path(destination)
    editions = list(print_editions(destination, review=review))
    write_print_page(destination, editions, review=review)
    write_translations_page(destination, editions, site_url, review=review)
    refresh_frozen_pages(destination, editions)
    refresh_currency_page(destination, review=review)
    write_legacy_routes(destination)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--site-url', default=CANONICAL_URL)
    parser.add_argument('--review', action='store_true')
    arguments = parser.parse_args()
    build(arguments.destination, arguments.site_url, review=arguments.review)
