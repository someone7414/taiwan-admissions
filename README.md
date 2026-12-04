# 大學落點探索 · Taiwan Admissions Explorer

Static GitHub Pages site: enter 學測 / 分科測驗 scores and compare them with the official
分發入學 lowest admission scores (115 學年度, with 114 for comparison). Search departments,
browse by university, and compare up to 4 side by side. zh-TW default with an English toggle.

Live: https://someone7414.github.io/taiwan-admissions/

## How it's built
- `_build/uac_raw.json`: departments parsed from the official UAC PDFs
  (`115_result_school_data.pdf`, `114_result_school_data.pdf` on www.uac.edu.tw).
- `_build/build.py`: generates every page, `assets/data.json`, `sitemap.xml` and `robots.txt`.
  Settings (AdSense id, Buy Me a Coffee id, contact email) are in `CONFIG` at the top.
- GitHub Actions (`.github/workflows/pages.yml`) runs the build on every push to `main` and deploys.
  Generated files are git-ignored.

## Yearly update (each August after 分發 results)
1. Download the new `NNN_result_school_data.pdf` from uac.edu.tw and parse it into the same
   shape as `uac_raw.json` (keys `y115`/`y114` → rename for the new years in `build.py`).
2. Update `GSAT_STD` (學測五標, published each February) and `SOURCES` / `DATA_CHECKED` in `build.py`.

## Not included (see /data/ on the site)
學測檢定、英聽、最低登記標準、術科、特種生加分 and 個人申請 first-stage screening
(published only as images by CAC).
