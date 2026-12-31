# Who built Andhra Pradesh's roads?

A small data pipeline that turns manual exports from the Andhra Pradesh e-procurement portal into
one offline web page: which contractor won which road work, for how much, and roughly where.

The portal lists open tenders prominently, but awarded ones are hard to browse. This project makes
the awarded Roads & Buildings (R&B) works searchable by place, road and contractor.

![The page: list of roads beside a district map](docs/screenshot.jpg)

> An award record is not evidence of poor quality or wrongdoing. This is not an official site, and
> the data does not show whether a work was finished.

## What it does

```mermaid
flowchart LR
    X[Portal Excel exports<br/>+ manifest] --> B[(Bronze<br/>rows as exported)]
    B --> S[(Silver<br/>typed awards + dimensions)]
    G[GeoNames<br/>district outlines] --> S
    R[Corrections and<br/>alias CSVs] --> S
    S --> M[(Gold<br/>marts, data.json)]
    M --> P[One static<br/>HTML page]
    Q{{Quality gates}} -.-> B
    Q -.-> S
    Q -.-> M
```

| Stage | What happens | Where |
|---|---|---|
| Bronze | Load every export; verify row count and SHA-256 against the manifest | [ingest.py](pipeline/ingest.py) |
| Silver | Newest export wins per Tender ID; strict dates and Indian-format money (SQL) | [silver_awards.sql](pipeline/sql/silver_awards.sql) |
| Silver | Read type of work, road, place and district from free text | [enrich.py](pipeline/enrich.py) |
| Gold | Summary marts in DuckDB SQL, plus the compact JSON for the page | [sql/marts/](pipeline/sql/marts) |
| Page | Vanilla JavaScript, map and dashboard, English and Telugu, no server | [template.html](site/template.html) |

Stack: Python, DuckDB, Parquet, pandas (for Excel), plain HTML/CSS/JavaScript.

## Results on the full data (2016 to 2026, R&B only)

| | |
|---|---|
| Tenders loaded | 59,917 |
| Awarded works | 43,245 |
| Road and bridge works | 34,909 |
| Contractor names | 3,354 |
| Places matched | 3,675 |
| Road works with at least one place | 25,562 (73%) |

The full list of checks is in the [quality report](docs/quality_report.md).

## Run it

Needs Python 3.11 or newer. Node 20 or newer is only for the page test.

```
pip install -r requirements-dev.txt
python -m pipeline --sample
```

That builds `dist/sample.html` from **made-up tenders** ([data/sample](data/sample)). The first run
downloads the GeoNames India file (about 16 MB) and the state outlines.

To use real data, follow [data/raw/README.md](data/raw/README.md), then:

```
python -m pipeline
```

This takes about a minute and a half on a laptop and writes `dist/index.html` (about 12 MB), which
opens by double-click. Real exports are not included in this repository.

It also writes `dist/site/`, the folder to upload to a static host such as Cloudflare Pages. There the
page loads a small core file first and fetches work descriptions when they are needed.

## Tests

```
python -m pytest -q
npm install
npm run test:sample
```

- `pytest` covers the text rules and runs the whole pipeline on a tiny offline fixture, including
  the cases that must stop a run (altered file, unlisted file, future date, unreadable amount).
- `npm run test:sample` loads the built page in jsdom. `npm test` runs the fuller checks on real data.

## Design choices

- **Manual download.** The portal asks for a CAPTCHA, so a person downloads the exports. The
  pipeline never tries to get around it. The manifest records what was downloaded.
- **One template, two outputs, no server.** The standalone file opens offline and embeds all the data
  (about 12 MB). The hosted version loads under 1 MB first and the rest on demand ([site.py](pipeline/site.py)).
- **Every view has a link.** The address holds the filters, so a road, place or tender can be shared.
- **Approximate fields stay marked as approximate.** Places and roads come from free text.

More in [docs/decisions.md](docs/decisions.md) and the [data dictionary](docs/data_dictionary.md).

## Known limits

- Only R&B. Panchayat Raj, municipal and national highway works from other agencies are not here.
- Places, roads, districts and type of work are read by rules, so some are wrong. In a hand-read
  sample of 40 road works, 26 had a place and 1 of those was clearly wrong. Coordinates were not
  verified. This sample is too small to quote as an accuracy figure.
- There is no contractor ID, so contractors are grouped by name. Different firms with one name are
  merged, and one firm spelled two ways is counted twice.
- A work that was awarded again can be counted more than once. Later awards with the same description
  and a similar estimate are linked as a hint; totals are not changed.
- The Telugu wording has not been reviewed by a fluent reader.

## What could come next

- **Measure place matching** on 200 to 300 hand-labelled tenders and report precision and recall.
- **Confirm repeat awards** (2nd call, 3rd call) so value is not counted twice.
- **Review contractor name variants** and record them in `data/reference/contractor_aliases.csv`.
- **Run the tests on every push** with GitHub Actions, using the sample data.
- **Add other departments**.

## Credits and licence

- Tender data: Andhra Pradesh e-procurement portal, <https://tender.apeprocurement.gov.in>.
- Place names and coordinates: [GeoNames](https://www.geonames.org/), CC BY 4.0.
- District outlines: [india-maps-data](https://github.com/udit-001/india-maps-data); see that
  repository for its terms.
- Built with AI assistance (Claude Code).

The code is under the [MIT licence](LICENSE). The licence does not cover the data from the sources above.
