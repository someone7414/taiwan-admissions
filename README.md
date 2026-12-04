# 大學落點探索 · Taiwan Admissions Explorer

Static GitHub Pages site: enter 學測 / 分科測驗 scores and compare them with the official
分發入學 lowest admission scores (115 學年度, with 114 for comparison). Search departments,
browse by university, and compare up to 4 side by side. The home page matches
學測-only scores against 個人申請 first-stage thresholds (檢定, 英聽) and screening minimums;
the 分發 explorer is at `/admissions/` (`/apply/` redirects home). zh-TW default with an English toggle.

Live: https://someone7414.github.io/taiwan-admissions/

## How it's built
- `_build/uac_raw.json`: departments parsed from the official UAC PDFs
  (`115_result_school_data.pdf`, `114_result_school_data.pdf` on www.uac.edu.tw).
- `_build/build.py`: generates every page, `assets/data.json`, `sitemap.xml` and `robots.txt`.
  Settings (AdSense id, Buy Me a Coffee id, contact email) are in `CONFIG` at the top.
- GitHub Actions (`.github/workflows/pages.yml`) runs the build on every push to `main` and deploys.
  Generated files are git-ignored.
- `_build/cac_apply.json` + `_build/cac_names.json`: 115 個人申請 screening results for 2,000
  departments, read by OCR from CAC's per-school result images
  (`cacportal/apply_his_report/115/115_sieve_standard/report/pict/NNN.png`). Rows are
  `[code, gender, quota, 檢定 國英數A數B社自+英聽, screening steps, 超額篩選]`. Glyphs were matched
  against hand-verified shapes; codes were checked against CAC's department list. APCS and
  practical-exam departments are listed in `special` only.

## Yearly update (each August after 分發 results)
1. Download the new `NNN_result_school_data.pdf` from uac.edu.tw and parse it into the same
   shape as `uac_raw.json` (keys `y115`/`y114` → rename for the new years in `build.py`).
2. Each spring, after 個人申請 第一階段 results, redo the OCR for `cac_apply.json` and `cac_names.json`.
3. Update `GSAT_STD` (學測五標, published each February) and `SOURCES` / `DATA_CHECKED` in `build.py`.

## Not included (see /data/ on the site)
For the 分發 match: 學測檢定、英聽、最低登記標準、術科、特種生加分.
For the 個人申請 match: second-stage tests, APCS and practical-exam departments.
