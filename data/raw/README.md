# Raw exports

The Excel files are not committed. `manifest.csv` records exactly which files produced the
published numbers (row count and SHA-256).

To get your own:

1. Open https://tender.apeprocurement.gov.in
2. MIS Reports, then Tender Details
3. Choose the department, enter the CAPTCHA, then ExportExcel
4. Save the file in this folder
5. Remove the rows in `manifest.csv` for files you do not have, then run `python -m pipeline register`

Do not edit an export. Fixes go in `data/reference/`.
