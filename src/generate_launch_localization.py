"""Build the publication portal and published currency companion.

The web Atlas has one maintained English edition. Translated print PDFs are
served through Print Atlas and automatic web translation through Translations.
"""
import csv
from decimal import Decimal
from html import escape
import json
from pathlib import Path
import shutil

from src.generate_publication_portal import (
    ATLAS, CANONICAL_URL, EUROZONE_PDF, build as build_portal, publication_page,
)

EUROZONE_FILE = 'rtl_di_atlas_eurozone_2026.csv'


def write_currency_edition(destination, *, review=False):
    source = ATLAS / EUROZONE_FILE
    with source.open(newline='') as stream:
        records = list(csv.DictReader(stream))
    summary = json.loads((ATLAS / 'rtl_di_atlas_eurozone_summary_2026.json').read_text())
    assert len(records) == summary['n_countries'] and {row['currency'] for row in records} == {'EUR'}
    rows = []
    for record in records:
        country = escape(record['country'])
        observation_year = escape(record['g0_year'])
        amount = Decimal(record['total_deficit_eur'])
        rows.append(f'<tr><th scope="row">{country}</th><td>{observation_year}</td>'
                    f'<td>€{amount:,.0f}</td></tr>')
    amount = Decimal(str(summary['total_eurozone_capital_exclusions_eur']))
    content = f"""<header class="publication-heading">
<h1>Published euro-area estimates</h1>
<p>2026 Atlas · Release v2026.8.8 · EUR</p>
</header>
<p class="review-total">€{amount:,.0f}</p>
<p>Modeled annual capital exclusions across {len(records)} euro-area members in the published edition. The euro-denominated GDP-per-person observations and matching population years are sourced from the World Bank. Display amounts are shown to the nearest euro. The source file preserves the published precision.</p>
<p><a href="{EUROZONE_PDF}" target="_blank" rel="noopener">Read the published Eurozone report</a> · <a href="{EUROZONE_FILE}" download>Download the original EUR data</a></p>
<div class="publication-table-wrap"><table><thead><tr><th scope="col">Country</th>
<th scope="col">GDP year</th><th scope="col">Annual capital exclusion</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>"""
    (destination / 'currency-editions.html').write_text(
        publication_page('Published euro-area estimates', 'print', content, review=review), encoding='utf-8')
    shutil.copyfile(source, destination / EUROZONE_FILE)


def build(destination, site_url=CANONICAL_URL, *, review=False):
    write_currency_edition(destination, review=review)
    build_portal(destination, site_url, review=review)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--site-url', default=CANONICAL_URL)
    parser.add_argument('--review', action='store_true')
    args = parser.parse_args()
    build(args.destination, args.site_url, review=args.review)
