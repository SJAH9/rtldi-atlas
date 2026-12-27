"""Prepare translated print proofs from the frozen, published Atlas PDF.

Text is translated locally with Chrome's on-device Translator API. The existing
PDF supplies all numerical values, maps, layout, citations and pagination.
The translation cache is reusable, and no Atlas data or calculation is loaded.
Requires PyMuPDF, Playwright, Chrome, and its downloaded translation models.
"""
from collections import Counter
from dataclasses import dataclass
import argparse
import csv
import html
import json
from pathlib import Path
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading

import pymupdf as pdf
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FONT_FILE = Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf')
SOURCE = ROOT / 'outputs/atlas/RTLDI_ATLAS_2026_ebook.pdf'
NUMBERS = re.compile(r'(?<![A-Za-z])[-+±−]?(?:[$€])?\d+(?:[.,]\d+)*(?:[eE][-+]?\d+|[%KMBTkmbt])?')
LITERALS = re.compile(
    r'https?://[^\s]+|Causality and Attraction: A Continuum of Steady States|'
    r'Causality and Attraction|Sid J\.A\. Hubbard|'
    r'\b(?:RTLDI|RTLP|V-Dem|USD|EUR|SHA-256|NCM|ISO3|ISO2|G0|R|ΔG)\b|'
    r'(?<=\()[A-Z]{3}(?=\))|(?<=Flag code: )[A-Z]{2}\b|'
    r'\b10\.\d{4,9}/[^\s,;]+|\b(?:data|outputs|src)/[\w./-]+|'
    r'\b[a-f0-9]{64}\b|\bv2[a-z0-9_]+\b|'
    r'(?<![A-Za-z])[-+±−]?(?:[$€])?\d+(?:[.,]\d+)*(?:[eE][-+]?\d+|[%KMBTkmbt])?'
)
PLACEHOLDER = re.compile(r'⟦\s*(\d+)\s*⟧')
ALPHABETIC = re.compile(r'[A-Za-z]{2,}')

# Terms of art and the frequent country-profile labels are reviewed explicitly.
TERMS = {
    'fr': {
        'RTLDI ATLAS 2026': 'ATLAS RTLDI 2026',
        'Right to Life Deficit Index | Capital Exclusions': 'Indice du déficit du droit à la vie | Exclusions de capitaux',
        'UN REGIONAL SUMMARY': 'SYNTHÈSE RÉGIONALE DE L’ONU',
        'NATION PROFILE': 'FICHE NATIONALE',
        'GDP PER CAPITA G0': 'PIB PAR HABITANT G0',
        'CAPITAL EXCLUSIONS / CAP': 'CAPITAUX EXCLUS / HAB.',
        'CAPITAL EXCLUSIONS': 'EXCLUSIONS DE CAPITAUX',
        'GLOBAL CAPITAL EXCLUSIONS': 'EXCLUSIONS DE CAPITAUX MONDIALES',
        'POPULATION': 'POPULATION', 'COUNTRIES': 'PAYS',
        'WEIGHTED R': 'R PONDÉRÉ', 'YES': 'OUI', 'NO': 'NON',
        'Legal Protections': 'Garanties juridiques',
        'Independent Judiciary': 'Indépendance de la justice',
        'Law Enforcement Accountability': 'Responsabilité des forces de l’ordre',
        'Protection Against Arbitrary Detention': 'Protection contre la détention arbitraire',
        'Freedom from Torture and Inhumane Treatment': 'Protection contre la torture et les traitements inhumains',
        'Civilian Protection in Conflict Zones': 'Protection des civils dans les zones de conflit',
        'Access to Justice': 'Accès à la justice',
        'Freedom of Expression and Whistleblower Protections': 'Liberté d’expression et protection des lanceurs d’alerte',
        'Socioeconomic Conditions': 'Conditions socio-économiques',
        'Ordinary law applies consistently to state agents and everyone else.': 'La loi ordinaire s’applique uniformément aux agents de l’État et à tous.',
        'Courts can uphold right-to-life laws, including against the state.': 'Les tribunaux peuvent faire respecter le droit à la vie, y compris face à l’État.',
        'Law enforcement agencies are accountable for unlawful killings and violence.': 'Les forces de l’ordre répondent des homicides et violences illégaux.',
        'Arbitrary detention is prohibited with real legal recourse.': 'La détention arbitraire est interdite et des recours effectifs existent.',
        'Measures are in place to prevent torture and inhumane treatment.': 'Des mesures préviennent la torture et les traitements inhumains.',
        'Mechanisms protect civilians during conflict.': 'Des mécanismes protègent les civils durant les conflits.',
        'Ordinary people can bring serious claims and have them heard fairly.': 'Chacun peut faire examiner équitablement ses recours sérieux.',
        'Expression and whistleblower rights are protected from retaliation.': 'La liberté d’expression et les lanceurs d’alerte sont protégés contre les représailles.',
        'A minimum floor against extreme deprivation is maintained.': 'Un niveau minimal de protection contre la privation extrême est assuré.',
        'Country': 'Pays', 'Capital Exclusions ($)': 'Capitaux exclus ($)',
        'Source(s)': 'Sources', 'Sources': 'Sources',
        'Country View — Enclosure Strength (R)': 'Vue nationale — Indice R',
        'Country View - Enclosure Strength (R)': 'Vue nationale — Indice R',
        'NINE-LEVER RTLDI DISPLAY': 'LES NEUF GARANTIES DU RTLDI',
        'UN MEMBER STATES': 'ÉTATS MEMBRES DE L’ONU',
        'GDP baseline': 'PIB de référence',
        'annual, capped': 'annuel, plafonné',
    },
    'es': {
        'RTLDI ATLAS 2026': 'ATLAS RTLDI 2026',
        'Right to Life Deficit Index | Capital Exclusions': 'Índice del déficit del derecho a la vida | Exclusiones de capital',
        'UN REGIONAL SUMMARY': 'RESUMEN REGIONAL DE LA ONU',
        'NATION PROFILE': 'FICHA NACIONAL',
        'GDP PER CAPITA G0': 'PIB PER CÁPITA G0',
        'CAPITAL EXCLUSIONS / CAP': 'CAPITAL EXCLUIDO / HAB.',
        'CAPITAL EXCLUSIONS': 'EXCLUSIONES DE CAPITAL',
        'GLOBAL CAPITAL EXCLUSIONS': 'EXCLUSIONES DE CAPITAL MUNDIALES',
        'POPULATION': 'POBLACIÓN', 'COUNTRIES': 'PAÍSES',
        'WEIGHTED R': 'R PONDERADO', 'YES': 'SÍ', 'NO': 'NO',
        'Legal Protections': 'Garantías jurídicas',
        'Independent Judiciary': 'Independencia judicial',
        'Law Enforcement Accountability': 'Rendición de cuentas de las fuerzas del orden',
        'Protection Against Arbitrary Detention': 'Protección contra la detención arbitraria',
        'Freedom from Torture and Inhumane Treatment': 'Protección contra la tortura y los tratos inhumanos',
        'Civilian Protection in Conflict Zones': 'Protección de civiles en zonas de conflicto',
        'Access to Justice': 'Acceso a la justicia',
        'Freedom of Expression and Whistleblower Protections': 'Libertad de expresión y protección de denunciantes',
        'Socioeconomic Conditions': 'Condiciones socioeconómicas',
        'Ordinary law applies consistently to state agents and everyone else.': 'La ley ordinaria se aplica por igual a los agentes del Estado y a todos.',
        'Courts can uphold right-to-life laws, including against the state.': 'Los tribunales pueden garantizar el derecho a la vida, incluso frente al Estado.',
        'Law enforcement agencies are accountable for unlawful killings and violence.': 'Las fuerzas del orden responden por las muertes y la violencia ilegales.',
        'Arbitrary detention is prohibited with real legal recourse.': 'La detención arbitraria está prohibida y existen recursos legales efectivos.',
        'Measures are in place to prevent torture and inhumane treatment.': 'Existen medidas para prevenir la tortura y los tratos inhumanos.',
        'Mechanisms protect civilians during conflict.': 'Existen mecanismos de protección de civiles durante los conflictos.',
        'Ordinary people can bring serious claims and have them heard fairly.': 'Toda persona puede presentar reclamaciones y obtener una audiencia justa.',
        'Expression and whistleblower rights are protected from retaliation.': 'Se protege la libertad de expresión y a los denunciantes de represalias.',
        'A minimum floor against extreme deprivation is maintained.': 'Se mantiene un umbral mínimo de protección ante la privación extrema.',
        'Country': 'País', 'Capital Exclusions ($)': 'Capital excluido ($)',
        'Source(s)': 'Fuentes', 'Sources': 'Fuentes',
        'Country View — Enclosure Strength (R)': 'Vista nacional — Índice R',
        'Country View - Enclosure Strength (R)': 'Vista nacional — Índice R',
        'NINE-LEVER RTLDI DISPLAY': 'LAS NUEVE GARANTÍAS DEL RTLDI',
        'UN MEMBER STATES': 'ESTADOS MIEMBROS DE LA ONU',
        'GDP baseline': 'PIB de referencia',
        'annual, capped': 'anual, limitado',
    },
}

NOTICE = {
    'fr': (
        'Objet et usage public',
        'Cet atlas s’appuie sur des données accessibles au public pour estimer les gains économiques potentiels associés à l’adoption de garanties juridiques du droit à la vie dont bénéficient les populations des pays occidentaux. Ces informations sont organisées pour que toute personne puisse les porter à l’attention des législateurs et des autorités compétentes qui peuvent mettre en œuvre ces garanties.',
        'Cette publication de recherche est indépendante. Elle ne représente aucune banque ni aucun fonds. Bien qu’elle utilise les données ouvertes de la Banque mondiale, elle n’est pas affiliée à celle-ci. Elle ne constitue ni une offre de financement ni une offre de mise en relation avec des apporteurs de capitaux. Aucun interlocuteur ni démarche de suivi n’est prévu : chacun peut utiliser directement ces informations auprès des autorités compétentes.',
        'Ces informations sont produites et publiées gratuitement dans l’intérêt public par Sid J.A. Hubbard, qui a identifié ce déficit et présenté ses travaux dans son ouvrage Causality and Attraction: A Continuum of Steady States.',
        'Les chiffres et les unités monétaires de l’édition de référence sont conservés. B = milliard (10⁹), T = billion (10¹²), M = million (10⁶). Les figures cartographiques d’origine sont conservées.',
    ),
    'es': (
        'Objeto y uso público',
        'Este atlas utiliza datos de acceso público para estimar los posibles beneficios económicos asociados con la adopción de las garantías jurídicas del derecho a la vida de las que gozan las poblaciones de los países occidentales. La información está organizada para que cualquier persona pueda ponerla en conocimiento de los legisladores y las autoridades competentes que pueden aplicar dichas garantías.',
        'Esta publicación de investigación es independiente. No representa a ningún banco ni fondo. Aunque utiliza datos abiertos del Banco Mundial, no está afiliada a dicha institución. No constituye una oferta de financiación ni de intermediación para acceder a capital. No hay interlocutor ni trámite de seguimiento: cualquier persona puede utilizar directamente esta información ante las autoridades competentes.',
        'Esta información ha sido elaborada y publicada gratuitamente para el bien público por Sid J.A. Hubbard, quien identificó el déficit y expuso sus investigaciones en su libro Causality and Attraction: A Continuum of Steady States.',
        'Se conservan las cifras y unidades monetarias de la edición de referencia. B = mil millones (10⁹), T = billón (10¹²), M = millón (10⁶). Se conservan las figuras cartográficas originales.',
    ),
}
REVIEWED = json.loads(Path(__file__).with_name('print_atlas_reviewed_translations.json').read_text(encoding='utf-8'))


@dataclass
class TextGroup:
    text: str
    lines: list
    rect: pdf.Rect
    size: float
    color: int
    baseline: float


def normalized(text):
    return ' '.join(text.split())


def template(text):
    values = []
    def protect(match):
        index = len(values)
        values.append(match.group())
        return f'⟦{index}⟧'
    return LITERALS.sub(protect, text), values


def restore(translated, values):
    indices = [int(match.group(1)) for match in PLACEHOLDER.finditer(translated)]
    if sorted(indices) != list(range(len(values))):
        raise ValueError('Protected number or name changed during translation')
    return PLACEHOLDER.sub(lambda match: values[int(match.group(1))], translated)


def make_group(lines):
    spans = [s for line in lines for s in line['spans']]
    rect = pdf.Rect(lines[0]['bbox'])
    for line in lines[1:]:
        rect |= pdf.Rect(line['bbox'])
    text = normalized(' '.join(''.join(s['text'] for s in l['spans']) for l in lines))
    return TextGroup(text, lines, rect, spans[0]['size'], spans[0]['color'], spans[0]['origin'][1])


def groups(page):
    flags = pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES
    output = []
    for block in page.get_text('dict', flags=flags)['blocks']:
        if block['type'] != 0:
            continue
        block_text = normalized(' '.join(''.join(s['text'] for s in l['spans']) for l in block['lines']))
        # The justified Eurozone paragraph has separate PDF runs for its
        # first several words. Translate the paragraph together.
        if block_text.startswith('The Eurozone choropleth uses the same Mollweide'):
            output.append(make_group(block['lines']))
            continue
        pending = []
        for line in block['lines']:
            if not line['spans']:
                continue
            text = normalized(''.join(s['text'] for s in line['spans']))
            if not text:
                continue
            if pending:
                previous = pending[-1]
                before = normalized(''.join(s['text'] for s in previous['spans']))
                a, b = previous['spans'][0], line['spans'][0]
                gap = b['origin'][1] - a['origin'][1]
                same_paragraph = (
                    abs(previous['bbox'][0] - line['bbox'][0]) < 1.5
                    and abs(a['size'] - b['size']) < 0.1
                    and a['color'] == b['color']
                    and a['size'] * 0.82 < gap < a['size'] * 1.8
                    and len(before) >= 55
                    and not before.startswith(('http', 'raw:'))
                    and bool(ALPHABETIC.search(text))
                )
                if not same_paragraph:
                    output.append(make_group(pending))
                    pending = []
            pending.append(line)
        if pending:
            output.append(make_group(pending))
    return output


def source_key(text):
    protected, values = template(text)
    if not ALPHABETIC.search(protected):
        return None
    return protected


class TranslationPage(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(b'<button id="translate">Translate</button>')
    def log_message(self, *args):
        pass


def get_translations(keys, lang, cache_path, profile):
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    # Overrides are keyed in their protected form so abbreviations stay literal.
    for key, value in TERMS[lang].items():
        normalized_key, original_values = template(key)
        normalized_value, translated_values = template(value)
        if original_values == translated_values:
            cache[normalized_key] = normalized_value
        elif not original_values and not translated_values:
            cache[key] = value
    missing = sorted(set(keys) - set(cache))
    if not missing:
        return cache
    server = ThreadingHTTPServer(('127.0.0.1', 0), TranslationPage)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(profile), channel='chrome', headless=True,
                ignore_default_args=['--disable-component-update', '--disable-background-networking',
                                     '--disable-field-trial-config'])
            try:
                page = context.new_page()
                page.goto(f'http://127.0.0.1:{server.server_port}')
                page.evaluate("""lang => {
                  document.querySelector('#translate').addEventListener('click', async () => {
                    try {
                      window.translator = await Translator.create({
                        sourceLanguage: 'en', targetLanguage: lang
                      });
                      window.ready = true;
                    } catch (error) { window.error = error.message; }
                  });
                }""", lang)
                page.locator('#translate').click()
                page.wait_for_function('window.ready || window.error', timeout=120000)
                if page.evaluate('window.error'):
                    raise RuntimeError(page.evaluate('window.error'))
                # Use the established locale's geographic names and retain the
                # exact country identifiers from the released print edition.
                with (ROOT / 'data/raw/un_member_states.csv').open() as stream:
                    countries = list(csv.DictReader(stream))
                for country in countries:
                    country['ISO2'] = re.search(r'[A-Z]{2}', country['ISO2']).group()
                names = page.evaluate("""({lang, countries}) => {
                  const display = new Intl.DisplayNames([lang], {type:'region'});
                  return Object.fromEntries(countries.map(c => [c.ISO3, display.of(c.ISO2)]));
                }""", {'lang': lang, 'countries': countries})
                for country in countries:
                    iso3 = country['ISO3']
                    for name in (country['name_short'], country['name_official']):
                        cache[name] = names[iso3]
                        key, _ = template(f'{name} ({iso3})')
                        cache[key] = f'{names[iso3]} (⟦0⟧)'
                missing = sorted(set(keys) - set(cache))
                for i in range(0, len(missing), 24):
                    batch = missing[i:i+24]
                    translated = page.evaluate("""async batch => {
                      const out = [];
                      for (const text of batch) {
                        try { out.push(await window.translator.translate(text)); }
                        catch (error) { out.push(null); }
                      }
                      return out;
                    }""", batch)
                    for key, value in zip(batch, translated):
                        expected = sorted(int(m.group(1)) for m in PLACEHOLDER.finditer(key))
                        actual = sorted(int(m.group(1)) for m in PLACEHOLDER.finditer(value or ''))
                        if value is None or actual != expected:
                            # Translate only the prose fragments; protected numeric
                            # and bibliographic tokens are inserted verbatim.
                            parts = PLACEHOLDER.split(key)
                            fragments = parts[::2]
                            translations = page.evaluate("""async fragments => {
                              const out = [];
                              for (const part of fragments) {
                                if (!/[a-zA-Z]{2}/.test(part)) { out.push(part); continue; }
                                try {
                                  const translated = await window.translator.translate(part.trim());
                                  out.push(part.match(/^\\s*/)[0] + translated + part.match(/\\s*$/)[0]);
                                } catch (error) { out.push(part); }
                              }
                              return out;
                            }""", fragments)
                            value = ''.join(
                                translations[j//2] if j % 2 == 0 else f'⟦{part}⟧'
                                for j, part in enumerate(parts))
                        cache[key] = value
                    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding='utf-8')
                    if i % 240 == 0 or i+24 >= len(missing):
                        print(f'{lang}: {min(i+24,len(missing))}/{len(missing)} new text templates translated', flush=True)
            finally:
                context.close()
    finally:
        server.shutdown()
    return cache


def translate_group(group, translations, lang):
    reviewed = REVIEWED.get(group.text, {}).get(lang)
    if reviewed:
        if Counter(NUMBERS.findall(group.text)) != Counter(NUMBERS.findall(reviewed)):
            raise ValueError('A reviewed translation changed a source number')
        return reviewed
    if group.text.startswith(('Recent RTLDI projection', 'Three-position RTLDI projection')):
        phrases = {
            'fr': (
                ('Recent RTLDI projection', 'Projection récente du RTLDI'),
                ('Three-position RTLDI projection', 'Projection du RTLDI à trois dates'),
                ('(partial data)', '(données partielles)'),
                ('up to three years', 'jusqu’à trois ans'),
                ('R fixed at latest V-Dem value', 'R fixé à la dernière valeur V-Dem'),
                ('canonical global eta fixed at', 'eta mondial de référence fixé à'),
                ('G0 varies by year', 'G0 varie selon l’année'),
                ('total capital exclusions', 'capitaux exclus au total'),
                ('/cap', '/hab.'),
                ('Net increase from', 'Hausse nette de'),
                ('Net decrease from', 'Baisse nette de'),
                ('Net no change from', 'Aucune variation nette de'),
                (' to ', ' à '),
                ('insufficient GDP data for an up-to-three-year text trend.', 'données de PIB insuffisantes pour une tendance sur trois ans.'),
            ),
            'es': (
                ('Recent RTLDI projection', 'Proyección reciente del RTLDI'),
                ('Three-position RTLDI projection', 'Proyección del RTLDI en tres fechas'),
                ('(partial data)', '(datos parciales)'),
                ('up to three years', 'hasta tres años'),
                ('R fixed at latest V-Dem value', 'R fijo en el último valor de V-Dem'),
                ('canonical global eta fixed at', 'eta mundial de referencia fijo en'),
                ('G0 varies by year', 'G0 varía según el año'),
                ('total capital exclusions', 'capital excluido total'),
                ('/cap', '/hab.'),
                ('Net increase from', 'Aumento neto de'),
                ('Net decrease from', 'Disminución neta de'),
                ('Net no change from', 'Sin variación neta de'),
                (' to ', ' a '),
                ('insufficient GDP data for an up-to-three-year text trend.', 'datos de PIB insuficientes para una tendencia de tres años.'),
            ),
        }
        result = group.text
        # Longer source phrases first, to avoid translating a substring of one.
        for original, translated in sorted(phrases[lang], key=lambda pair: -len(pair[0])):
            result = result.replace(original, translated)
        return result
    key, values = template(group.text)
    if not ALPHABETIC.search(key):
        return group.text
    translated = translations[key]
    # The source's typography and financial quantities are preserved.
    result = restore(translated, values)
    if lang == 'fr':
        result = re.sub(r'exclusions? du capital', lambda m: 'exclusions de capitaux' if m[0].islower() else 'Exclusions de capitaux', result, flags=re.I)
        result = re.sub(r'passage(?:s)? (?:pour piétons|piéton(?:s)?)', 'table de correspondance', result, flags=re.I)
        result = re.sub(r'liberté de la torture', 'Protection contre la torture', result, flags=re.I)
    else:
        result = re.sub(r'paso(?:s)? (?:de peatones|peatonal(?:es)?)', 'tabla de correspondencia', result, flags=re.I)
        result = re.sub(r'libertad de (?:la )?tortura', 'Protección contra la tortura', result, flags=re.I)
    return result


def color_tuple(color):
    return ((color >> 16 & 255)/255, (color >> 8 & 255)/255, (color & 255)/255)


def bounds(group, all_groups, page_width, images):
    left = group.rect.x0
    right = page_width - 28
    for other in all_groups:
        if other is group:
            continue
        r = other.rect
        overlap = min(group.rect.y1, r.y1) - max(group.rect.y0, r.y0)
        if overlap > min(group.size, other.size) * 0.25 and r.x0 >= group.rect.x1 - 0.3:
            right = min(right, r.x0 - 7)
    for image in images:
        overlap = min(group.rect.y1, image.y1) - max(group.rect.y0, image.y0)
        if overlap > 0 and image.x0 >= group.rect.x1 - 0.3:
            right = min(right, image.x0 - 7)
    if len(group.lines) > 1 and group.rect.x1 < page_width * .67:
        right = min(right, group.rect.x1 + 12)
    right = max(right, group.rect.x1 + 0.5)
    return left, right


def redact_text(page, group):
    for line in group.lines:
        r = pdf.Rect(line['bbox'])
        # A narrow strip through the middle of the glyph box avoids touching
        # neighbouring lines and retains every non-text drawing and image.
        y = (r.y0 + r.y1) / 2
        if r.width > 0.1:
            page.add_redact_annot(pdf.Rect(r.x0 + 0.05, y - 0.15, r.x1 - 0.05, y + 0.15),
                                  fill=False, cross_out=False)


def fit_text(page, group, translated, all_groups, font, stats, images):
    x, right = bounds(group, all_groups, page.rect.width, images)
    size = group.size
    color = color_tuple(group.color)
    if len(group.lines) == 1:
        width = font.text_length(translated, fontsize=size)
        if group.rect.x1 > page.rect.width - 38 and group.rect.x0 > page.rect.width * 0.55:
            # Right-aligned section/folio labels may grow leftwards.
            left_limit = max([page.rect.width * 0.5] + [
                other.rect.x1 + 8 for other in all_groups
                if other is not group and other.rect.x1 < group.rect.x0
                and abs(other.baseline - group.baseline) < 1.5])
            right = group.rect.x1
            size = min(size, (right-left_limit) / max(width,0.1) * size)
            x = right - font.text_length(translated, fontsize=size)
        else:
            size = min(size, (right-x) / max(width,0.1) * size)
        if size < group.size * 0.7:
            stats['small'] += 1
        page.insert_text((x, group.baseline), translated, fontname='atlaslocalized',
                         fontsize=max(size, 1), color=color)
        return
    # Flow translated prose within its original paragraph envelope.
    target = pdf.Rect(x, group.rect.y0 - 1, right, group.rect.y1 + 1)
    while size >= 2:
        shape = page.new_shape()
        result = shape.insert_textbox(target, translated, fontname='atlaslocalized',
                                      fontsize=size, color=color, lineheight=1.12)
        if result >= 0:
            shape.commit(overlay=True)
            if size < group.size * 0.7:
                stats['small'] += 1
            return
        size -= 0.2
    raise RuntimeError(f'Cannot fit translated paragraph on page {page.number+1}')


def add_notice(page, lang):
    title, *paragraphs = NOTICE[lang]
    # The publication-record page has an unused lower half.
    left, top, right = 32, 397, page.rect.width - 32
    page.draw_line((left,top),(right,top),color=(0.06,0.49,0.40),width=1.5)
    page.insert_text((left,top+24), title, fontsize=15, fontname='atlaslocalized',color=(0.12,0.31,0.47))
    css = """
      body {font-family: sans-serif; font-size: 10pt; line-height: 1.4; color: #18202b}
      p {margin: 0 0 10pt 0} p:last-child {font-size: 8pt; color:#5b6770}
    """
    content = ''.join(f'<p>{html.escape(p)}</p>' for p in paragraphs)
    spare, scale = page.insert_htmlbox(pdf.Rect(left,top+34,right,785),content,css=css,scale_low=0.85)
    if spare < 0:
        raise RuntimeError('Public-purpose statement did not fit the publication-record page')


def localize_map_titles(page, source_groups, translations, lang, font):
    """Replace the caption strip inside native country/region map images.

    Only the original white title margin is covered. The map pixels, colors,
    legend and coordinates are kept from the published graphic.
    """
    country = next((g for g in source_groups if g.size >= 12 and
                    re.fullmatch(r'.+ \([A-Z]{3}\)', g.text)), None)
    region = None
    for i, group in enumerate(source_groups[:-1]):
        if group.text == 'UN REGIONAL SUMMARY':
            region = source_groups[i + 1]
            break
    for info in page.get_image_info():
        dims = (info['width'], info['height'])
        if country and dims == (570, 270):
            score = next((source_groups[i + 1].text for i, g in enumerate(source_groups[:-1])
                          if g.text == 'RTLP SCORE'), None)
            if score is None:
                score_match = re.search(r'RTLP R = (\d\.\d+)', ' '.join(g.text for g in source_groups))
                if score_match:
                    score = f'{float(score_match.group(1)):.2f}'
            if score is None or not re.fullmatch(r'\d\.\d{2}', score):
                continue
            name = translate_group(country, translations, lang).rsplit(' (', 1)[0]
            label = ('carte nationale' if lang == 'fr' else 'mapa nacional')
            title = f'{name} — {label} (R={score})'
            title_height = 11.5
        elif region and dims == (600, 300):
            name = translate_group(region, translations, lang)
            title = f'{name} — ' + ('Indice R' if lang == 'fr' else 'Índice R')
            title_height = 8.0
        elif dims == (780, 390) and any(g.text == 'Cartographic Approach and Eurozone Summary'
                                        for g in source_groups):
            title = ('États membres de la zone euro — Indice R' if lang == 'fr'
                     else 'Estados miembros de la zona euro — Índice R')
            title_height = 8.0
        else:
            continue
        area = pdf.Rect(info['bbox'])
        page.draw_rect(pdf.Rect(area.x0, area.y0, area.x1, area.y0 + title_height),
                       color=None, fill=(1, 1, 1), overlay=True)
        size = min(7.3, (area.width - 14) / max(font.text_length(title, fontsize=7.3), .1) * 7.3)
        page.insert_text((area.x0 + 8, area.y0 + title_height - 2.2), title,
                         fontname='atlaslocalized', fontsize=size, color=(0.25,0.34,0.46))


def render(source, output, lang, translations, manifest_path):
    document = pdf.open(source)
    font = pdf.Font(fontfile=str(FONT_FILE))
    manifest = {'language': lang, 'source': str(source.name), 'pages': len(document), 'numeric_checks': [], 'small_text': 0}
    stats = Counter()
    for page in document:
        source_groups = groups(page)
        images = [pdf.Rect(image['bbox']) for image in page.get_image_info()]
        changes = []
        for group in source_groups:
            if source_key(group.text) is None:
                continue
            translated = translate_group(group, translations, lang)
            if translated != group.text:
                changes.append((group, translated))
                redact_text(page, group)
        if changes:
            page.apply_redactions(images=pdf.PDF_REDACT_IMAGE_NONE,
                                  graphics=pdf.PDF_REDACT_LINE_ART_NONE,
                                  text=pdf.PDF_REDACT_TEXT_REMOVE)
            page.insert_font(fontname='atlaslocalized',fontfile=str(FONT_FILE))
            for group, translated in changes:
                fit_text(page, group, translated, source_groups, font, stats, images)
        # Compare numeric tokens before adding the new publication statement.
        original = Counter(NUMBERS.findall(' '.join(g.text for g in source_groups)))
        actual = Counter(NUMBERS.findall(normalized(page.get_text())))
        if original != actual:
            manifest['numeric_checks'].append({'page':page.number+1,
                'missing':dict(original-actual),'extra':dict(actual-original)})
        localize_map_titles(page, source_groups, translations, lang, font)
        if page.number == 1:
            add_notice(page, lang)
        if (page.number+1)%50 == 0:
            print(f'{lang}: rendered {page.number+1}/{len(document)} pages',flush=True)
    metadata = document.metadata
    metadata['title'] = 'Atlas RTLDI 2026 — ' + ('Édition française' if lang == 'fr' else 'Edición en español')
    document.set_metadata(metadata)
    manifest['small_text'] = stats['small']
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    document.subset_fonts()
    document.save(output, garbage=4, deflate=True)
    document.close()
    print(f'{lang}: {output}, numeric discrepancies on {len(manifest["numeric_checks"])} pages, small text groups {stats["small"]}',flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--languages', nargs='+', choices=TERMS, default=['fr','es'])
    parser.add_argument('--source',type=Path,default=SOURCE)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--profile',type=Path,required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    args.cache.mkdir(parents=True,exist_ok=True)
    pdf.TOOLS.set_small_glyph_heights(True)
    with pdf.open(args.source) as document:
        keys = {key for page in document for group in groups(page)
                if group.text not in REVIEWED and (key := source_key(group.text)) is not None}
    print(f'{len(keys)} unique text templates',flush=True)
    for lang in args.languages:
        translations = get_translations(keys,lang,args.cache/f'{lang}.json',args.profile)
        output=args.output/f'RTLDI_ATLAS_2026_{lang}_review.pdf'
        render(args.source,output,lang,translations,args.cache/f'{lang}-verification.json')


if __name__ == '__main__':
    main()
