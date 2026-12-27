import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from src.generate_web_app import APP_HEAD, PAGES, install_web_app
from src.generate_publication_portal import build as build_portal, google_url


class WebAppTest(unittest.TestCase):
    def test_install_is_idempotent_and_preserves_page_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = '<!doctype html><html><head><title>Signal</title></head><body><main>Original data and equations</main></body></html>'
            for filename in PAGES:
                (root / filename).write_text(original)
            with contextlib.redirect_stdout(io.StringIO()):
                install_web_app(root)
                install_web_app(root)
            for filename in PAGES:
                html = (root / filename).read_text()
                self.assertEqual(html.count('<!-- RTLDI app frame -->'), 1)
                self.assertEqual(html.replace('\n' + APP_HEAD, ''), original)
            manifest = json.loads((root / 'manifest.webmanifest').read_text())
            self.assertEqual(manifest['scope'], './')
            self.assertEqual(manifest['start_url'], './app.html')
            self.assertEqual(manifest['display'], 'standalone')
            for icon in manifest['icons']:
                with Image.open(root / icon['src']) as image:
                    size = int(icon['sizes'].split('x')[0])
                    self.assertEqual(image.size, (size, size))
            for asset in ('app.css', 'app.js', 'sw.js', 'bootstrap.js', 'embedded.css', 'offline.html'):
                self.assertTrue((root / asset).is_file(), asset)
            self.assertTrue((root / 'theme.css').is_file())

    def test_frame_has_one_header_footer_and_correct_pdf_destinations(self):
        html = (Path('src/web_app') / 'app.html').read_text()
        self.assertEqual(html.count('<header '), 1)
        self.assertEqual(html.count('<footer '), 1)
        self.assertIn('releases/download/v2026.8.8/RTLDI_EUROZONE_CAPITAL_EXCLUSION_MAP_2026.pdf', html)
        self.assertIn('allow="fullscreen"', html)
        header = html.split('<header ', 1)[1].split('</header>', 1)[0]
        for filename in ('regression.html', 'vdem.html', 'world_bank.html'):
            self.assertNotIn(filename, header)
        for filename in ('levers.html', 'print.html', 'translations.html'):
            self.assertIn(f'data-view="{filename}"', header)
        self.assertIn('data-view="vdem.html">Sources</a>', html.split('<footer ', 1)[1])
        self.assertNotIn('atlas-source-links', html)

    def test_publication_portal_uses_pdfs_and_one_web_edition(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'print').mkdir()
            for name in ('RTLDI_ATLAS_2026_ebook.pdf', 'RTLDI_ATLAS_2026_fr_review.pdf',
                         'RTLDI_ATLAS_2026_es_review.pdf'):
                (root / 'print' / name).write_bytes(b'%PDF-1.4')
            (root / 'index.html').write_text(
                '<html><head></head><body><div class="atlas-overview">'
                '<nav class="atlas-review-languages">old links</nav>'
                '<section class="atlas-campaign">old hero</section>'
                '<nav class="atlas-campaign-paths">paths</nav></div></body></html>')
            (root / 'data.json').write_text('{"fixed":123}')
            site_url = 'https://sidhubbard.com/next/rtldi/'
            build_portal(root, site_url, review=True)
            build_portal(root, site_url, review=True)
            print_page = (root / 'print.html').read_text()
            translation_page = (root / 'translations.html').read_text()
            for lang in ('fr', 'es'):
                pdf = f'print/RTLDI_ATLAS_2026_{lang}_review.pdf'
                self.assertIn(pdf, print_page)
                self.assertIn(pdf, translation_page)
                self.assertIn(f'print.html#edition-{lang}', (root / f'{lang}.html').read_text())
            self.assertIn('action="https://translate.google.com/translate"', translation_page)
            self.assertIn('value="https://sidhubbard.com/next/rtldi/index.html?plain=1"', translation_page)
            self.assertIn('tl=fr', google_url(site_url, 'fr'))
            overview = (root / 'index.html').read_text()
            self.assertNotIn('atlas-review-languages', overview)
            self.assertEqual(overview.count('class="atlas-publication-band"'), 1)
            self.assertEqual((root / 'data.json').read_text(), '{"fixed":123}')

    def test_rotation_remains_time_based_without_a_visible_switch(self):
        source = Path('src/generate_enclosure_map.py').read_text()
        self.assertNotIn('auto-rotate-toggle', source)
        self.assertIn('360 / 86164090.5', source)
        self.assertIn('(Date.now() - baseWallTime) * earthRotationDegreesPerMs', source)
        self.assertIn('if (!mapPaused)', source)


if __name__ == '__main__':
    unittest.main()
