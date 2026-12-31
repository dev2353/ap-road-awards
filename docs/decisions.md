# Design decisions

## Layers
- **Bronze** keeps rows exactly as exported, with file name and load order, so any later question
  can be traced back to a file.
- **Silver** is a small star model. Money and dates are cast strictly: a value that cannot be read
  stops the run instead of silently becoming empty.
- **Gold** holds summaries and the page's data file.

## SQL and Python
Deduplication, typing and summaries are set operations, so they are SQL run by DuckDB. Reading
places and road names needs many small rules and lookups, so that part is Python.

## Which row wins
Exports overlap. Files are ordered by `download_date` in the manifest, and the last row seen for a
Tender ID is kept, so a tender that moved from Published to Awarded is updated.

## Place matching
Telugu place names are spelled many ways in English. Each name gets a tolerant key, with a looser
consonant-only key as a fallback. Candidates are narrowed by the district written in the tender
and by distance from the issuing office, and places along one road must be near each other.
Matches that needed the looser key are drawn with a dashed outline on the map.

## Corrections
Fixes live in `data/reference/` and are applied last, so a re-run does not lose them:
- `corrections.csv`: override a tender's work type or district.
- `contractor_aliases.csv`: merge spellings of one contractor.
- `place_aliases.csv`: other names people type for a place or district. An unknown district stops the
  run; a place the data does not have is skipped and counted in the quality report.

## Supplies are not road works
Hired vehicles, computers, stationery and laboratory supplies are often tendered as a "Sub work" under
a road's name. Those are typed Other, and upkeep of office air-conditioning, CCTV and power backup is
typed Electrical. The rules match specific phrases, so some such tenders will still be typed as roads.

## Repeat awards are linked, not removed
The same description is sometimes awarded more than once. The earlier award points to the next one
(`later_tender_id`) so the page can say it "may be the same work". The export cannot show whether the
first contract was cancelled or whether these are separate jobs on one stretch, so totals still count
every award. Only identical descriptions (after normalising) are linked; there is no fuzzy matching. The
two awards must also be published on different days with estimates within 20% of each other: without
that rule, about 16 of 40 linked pairs read by hand looked like separate jobs.

## Page and marts
The page works out its own totals in JavaScript because every filter changes them. The gold marts
are for analysis with SQL or a notebook; the page does not read them. A check confirms that the
mart totals agree with the awards table.

## What was left out on purpose
No orchestrator, warehouse or server. The data is tens of thousands of rows and is refreshed by
hand, so one command is enough.
