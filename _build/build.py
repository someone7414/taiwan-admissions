#!/usr/bin/env python3
"""Generates the static pages and data file for the Taiwan university admissions explorer.

Run from anywhere:  python3 _build/build.py
Source data: _build/uac_raw.json, parsed from the official UAC PDFs listed in SOURCES.
Folders starting with "_" are not published.
"""
import html
import json
import os
import re
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CONFIG = {
    "site_url": "https://someone7414.github.io/taiwan-admissions/",
    "bmc_id": "oscarkuo",
    "adsense_client": "",
    "contact_email": "",
}

SITE_ZH = "大學落點探索"
SITE_EN = "Taiwan Admissions Explorer"
DATA_CHECKED = "2026-12-04"

SOURCES = [
    ("115學年度大學分發入學 各系組最低錄取標準及錄取人數一覽表", "UAC 2026 (ROC 115) lowest admission scores, all departments",
     "大學考試入學分發委員會", "https://www.uac.edu.tw/115data/115_result_school_data.pdf"),
    ("114學年度大學分發入學 各系組最低錄取標準及錄取人數一覽表", "UAC 2025 (ROC 114) lowest admission scores, all departments",
     "大學考試入學分發委員會", "https://www.uac.edu.tw/114data/114_result_school_data.pdf"),
    ("115學年度學科能力測驗各科成績標準（五標）", "2026 GSAT benchmarks (top / upper / mean / lower / bottom)",
     "大學甄選入學委員會（資料來源：大考中心）", "https://www.cac.edu.tw/apply115/system/ColQry_115xappLyfOrStu_Azd5gP29/AT115.htm"),
    ("115學年度大學分發入學招生簡章（計分規則）", "UAC 2026 admissions handbook (scoring rules)",
     "大學考試入學分發委員會", "https://www.uac.edu.tw/115data/115recruit.pdf"),
    ("115學年度申請入學 各校系篩選標準一覽表", "CAC 2026 personal-application screening results (per school)",
     "大學甄選入學委員會", "https://www.cac.edu.tw/cacportal/apply_his_report/115/115_sieve_standard/collegeList.htm"),
]

# 115 學測 五標 (15-point scale): top, upper, mean, lower, bottom
GSAT_STD = {
    "國": [13, 12, 10, 9, 7], "英": [13, 11, 8, 5, 3], "數A": [12, 10, 8, 5, 4],
    "數B": [11, 9, 5, 3, 2], "社": [13, 12, 10, 8, 7], "自": [13, 12, 9, 7, 5],
}
GSAT = [("國", "國文", "Chinese"), ("英", "英文", "English"), ("數A", "數學A", "Math A"),
        ("數B", "數學B", "Math B"), ("社", "社會", "Social studies"), ("自", "自然", "Science")]
AST = [("數甲", "數學甲", "Math (Adv. A)"), ("數乙", "數學乙", "Math (Adv. B)"), ("物", "物理", "Physics"),
       ("化", "化學", "Chemistry"), ("生", "生物", "Biology"), ("歷", "歷史", "History"),
       ("地", "地理", "Geography"), ("公", "公民與社會", "Civics")]
SUBJ_EN = {k: en for k, _, en in GSAT + AST}
SUBJ_EN["術"] = "Practical exam"

with open(os.path.join(HERE, "uac_raw.json"), encoding="utf-8") as f:
    RAW = json.load(f)


def kind_of(school):
    return "pub" if school.startswith("國立") or "市立" in school else "pri"


# ---------------------------------------------------------------- data
schools = []
for r in RAW["y115"]:
    if r["s"] not in schools:
        schools.append(r["s"])
prev = {(r["s"], r["d"]): r for r in RAW["y114"]}
DEPTS = []
for r in RAW["y115"]:
    p = prev.get((r["s"], r["d"]))
    DEPTS.append({
        "c": r["c"], "si": schools.index(r["s"]), "d": r["d"],
        "w": [[a, b] for a, b in r["w"]], "n": r["n"], "min": r["min"], "tie": r["tie"],
        "min114": p["min"] if p else None, "n114": p["n"] if p else None,
        "same": bool(p) and sorted(map(tuple, p["w"])) == sorted(map(tuple, r["w"])),
    })
SCHOOLS = [{"name": s, "kind": kind_of(s), "slug": f"{i + 1:03d}"} for i, s in enumerate(schools)]

# 個人申請 first-stage screening, OCR'd from the CAC result images (see "method" in _build/cac_apply.json)
with open(os.path.join(HERE, "cac_apply.json"), encoding="utf-8") as f:
    CAC = json.load(f)
with open(os.path.join(HERE, "cac_names.json"), encoding="utf-8") as f:
    CAC_NAMES = json.load(f)  # {"schools": [[code, name]], "names": {dept code: name}}
CAC_SCHOOLS = CAC_NAMES["schools"]
CAC_SI = {c: i for i, (c, _) in enumerate(CAC_SCHOOLS)}
STD_IDX = {"頂": 0, "前": 1, "均": 2, "後": 3, "底": 4}


# Fields of study for the filter chips, matched on department names (a department can sit in several)
GROUPS = [
    ("me", "機械・航太", "Mechanical & aerospace", r"機械|機電|動力|航太|航空|車輛|船舶|造船|輪機|系統工程|精密|飛機|機器人|工程科學|系統科學|太空"),
    ("ee", "電機・電子・光電", "Electrical & electronics", r"電機|電子|光電|半導體|電信|通訊|微電子|積體電路|控制|奈米|電力|能源|光學|照明|機器人"),
    ("cs", "資訊・AI", "Computing & AI", r"資訊|資工|電腦|軟體|人工智慧|智慧計算|數位|網路|資料科學|資安|大數據|多媒體|程式|APCS"),
    ("chem", "化工・材料", "Chemical & materials", r"化工|化學工程|材料|高分子|紡織|纖維|冶金"),
    ("civil", "土木・建築・環境", "Civil, architecture & environment", r"土木|營建|建築|水利|環境|測量|空間|都市|景觀|地政|防災|海洋工程|河海|水土保持|資源工程|土地資源|城市發展|消防"),
    ("sci", "數理・自然科學", "Maths & sciences", r"數學|統計|精算|物理|(?<!生物)化學(?!工程)|天文|地球科學|大氣|海洋|地質|地理|理學院"),
    ("bio", "生命・農・食品", "Life sciences, agriculture & food", r"生命|生物|生科|農|園藝|森林|動物|植物|昆蟲|畜|水產|漁|食品|獸醫|生態|生技|生醫|生化"),
    ("med", "醫藥・護理・健康", "Medicine, nursing & health", r"醫|藥|護理|牙|復健|治療|公共衛生|營養|放射|呼吸|聽力|健康|長期照|照護|衛生|保健|美容|化妝品|香粧品|化粧品"),
    ("biz", "商管・財金", "Business & finance", r"管理|企業|企管|經營|行銷|財務|金融|會計|保險|貿易|國企|(?<!諮)商|運輸|物流|不動產|財稅|財經|經營|人力資源|勞動|勞工"),
    ("hosp", "觀光・餐旅・休閒", "Tourism & hospitality", r"觀光|餐|旅|休閒|飯店|烘焙|廚藝|會展"),
    ("econ", "經濟・法政", "Economics, law & politics", r"經濟|法律|法學|財經法|政治|公共行政|行政|外交|國際事務|公共事務|警|犯罪|國家安全|國際關係|兩岸|海事|財政|東亞|民族|大陸事務"),
    ("soc", "社會・心理", "Social sciences & psychology", r"社會|社工|心理|輔導|諮商|人類學|家庭|兒童|性別|族群|原住民"),
    ("edu", "教育", "Education", r"教育|師資|幼兒|師範|教學|學習科學"),
    ("hum", "文史哲", "Humanities", r"中文|中國文學|國文|文學|歷史|史學|哲學|宗教|華語|人文|文化|圖書|檔案|古典|客家|臺灣|台灣"),
    ("lang", "外語", "Languages", r"外國語|外文|外語|英語|英文|英美|日文|日語|日本|德|法文|法語|法國|西班牙|俄|韓|阿拉伯|東南亞|歐洲|翻譯|語言|語文|斯拉夫|土耳其"),
    ("art", "傳播・設計・藝術", "Media, design & arts", r"傳播|新聞|廣告|廣播|廣電|設計|藝術|音樂|美術|戲劇|舞蹈|影|動畫|圖文|創意|表演|視覺|劇場|國樂|書畫|時尚|工藝|雕塑"),
    ("sport", "體育・運動", "Sport", r"體育|運動|競技|球類|技擊"),
    ("open", "不分系・跨領域", "Undeclared & interdisciplinary", r"不分系|學士班|招生|希望組|書院|跨域|展翅|屯蒙|柳川|研修|生死|西灣南星|智慧生活|創新科技|國際溝通"),
]
RX = [(k, re.compile(rx)) for k, _, _, rx in GROUPS]
def mask_of(name):
    m = 0
    for i, (k, rx) in enumerate(RX):
        if rx.search(name): m |= 1 << i
    return m


def cac_row(code, gender, quota, req, steps, over):
    return [code, CAC_SI[code[:3]], CAC_NAMES["names"][code], gender, quota,
            [STD_IDX.get(x) for x in req[:6]], "" if req[6] == "-" else req[6],
            [[re.match(r"(\D+)(\d+)$", t).group(1), int(re.match(r"(\D+)(\d+)$", t).group(2))] for t in steps.split()],
            over, mask_of(CAC_NAMES["names"][code])]


APPLY = [cac_row(*r) for r in CAC["rows"]]
APPLY_SP = [[c, CAC_SI[c[:3]], CAC_NAMES["names"][c], why] for c, why in CAC["special"]]


def write_data():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    compact = {
        "v": DATA_CHECKED,
        "schools": [[s["name"], s["kind"], s["slug"]] for s in SCHOOLS],
        # code, school index, dept, weights "國1.5 英1.25", admitted, min, tie-break, min114, admitted114, same weights in 114
        "d": [[d["c"], d["si"], d["d"], " ".join(f"{a}{b:g}" for a, b in d["w"]), d["n"], d["min"], d["tie"],
               d["min114"], d["n114"], 1 if d["same"] else 0, mask_of(d["d"])] for d in DEPTS],
        "std": GSAT_STD, "g": [[k, zh, en] for k, zh, en, _ in GROUPS],
    }
    with open(os.path.join(ROOT, "assets", "data.json"), "w", encoding="utf-8") as f:
        json.dump(compact, f, ensure_ascii=False, separators=(",", ":"))
    apply = {
        "v": DATA_CHECKED,
        "schools": [[name, kind_of(name), code] for code, name in CAC_SCHOOLS],
        # code, school index, dept, gender, quota, 檢定 per 國英數A數B社自 (0 頂 … 4 底, null none), 英聽, [[subjects, min]], 超額篩選
        "d": APPLY, "sp": APPLY_SP, "std": GSAT_STD, "g": [[k, zh, en] for k, zh, en, _ in GROUPS],
    }
    with open(os.path.join(ROOT, "assets", "apply.json"), "w", encoding="utf-8") as f:
        json.dump(apply, f, ensure_ascii=False, separators=(",", ":"))


def e(s):
    return html.escape(str(s), quote=True)


def Z(zh, en, tag="span", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<{tag} lang="zh-Hant"{c}>{zh}</{tag}><{tag} lang="en"{c}>{en}</{tag}>'


def fmt(x):
    return "—" if x is None else f"{x:.2f}"


def weights_html(w):
    return "".join(f'<span class="w" title="{e(SUBJ_EN.get(a, a))}">{e(a)}<small>×{b:g}</small></span>' for a, b in w)


# ---------------------------------------------------------------- pages
PAGES = []


def page(slug, title_zh, title_en, desc_zh, desc_en, body, script="", kind="page", nav=""):
    PAGES.append(dict(slug=slug, title_zh=title_zh, title_en=title_en, desc_zh=desc_zh, desc_en=desc_en,
                      body=body, script=script, kind=kind, nav=nav))


CHIP_CSS = """<style>
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 14px; }
.chip { font: inherit; font-size: .82rem; font-weight: 500; padding: 5px 10px; border-radius: var(--radius-ctl); border: 2px solid var(--line); background: var(--surface); color: var(--ink); cursor: pointer; }
.chip:hover { border-color: var(--ink); }
.chip:active { transform: scale(.96); }
.chip[aria-pressed="true"] { background: var(--pop, var(--accent)); color: var(--pop-ink, #fff); border-color: var(--ink); }
</style>"""


def score_inputs():
    g = "".join(
        f'<div class="field"><label for="g-{k}">{Z(zh, en)}</label>'
        f'<input id="g-{k}" data-g="{k}" type="number" inputmode="numeric" min="0" max="15" step="1" placeholder="0–15">'
        f'<span class="std" data-std="{k}"></span></div>' for k, zh, en in GSAT)
    g60 = "".join(
        f'<div class="field"><label for="g60-{k}">{Z(zh, en)}</label>'
        f'<input id="g60-{k}" data-g60="{k}" type="number" inputmode="numeric" min="0" max="60" step="1" placeholder="0–60"></div>'
        for k, zh, en in GSAT)
    a = "".join(
        f'<div class="field"><label for="a-{k}">{Z(zh, en)}</label>'
        f'<input id="a-{k}" data-a="{k}" type="number" inputmode="numeric" min="0" max="60" step="1" placeholder="0–60"></div>'
        for k, zh, en in AST)
    return f"""
<form class="card scores" id="scores" autocomplete="off" onsubmit="return false">
  <div class="sec-head">
    <h2>{Z("學測成績", "GSAT scores")} <small>{Z("15 級分", "15-point scale")}</small></h2>
  </div>
  <div class="fields">{g}</div>
  <details class="more" id="g60box">
    <summary>{Z("我知道學測的 60 級分（更準）", "I know my GSAT 60-point scores (more accurate)")}</summary>
    <p class="hint">{Z("分發入學用 60 級分制計分。沒填的科目會用「15 級分 × 4 − 2」粗估，可能差 ±2 級分。", "Admissions use a 60-point scale. Blank subjects are estimated as 15-point × 4 − 2, which can be off by about ±2.")}</p>
    <div class="fields">{g60}</div>
  </details>
  <div class="sec-head">
    <h2>{Z("分科測驗成績", "Advanced Subjects Test")} <small>{Z("60 級分・選填", "60-point scale · optional")}</small></h2>
  </div>
  <div class="fields">{a}</div>
  <div class="form-foot">
    <button type="button" class="btn ghost" id="clear">{Z("清除", "Clear")}</button>
    <p class="hint">{Z("成績只存在你的瀏覽器，不會上傳。", "Scores stay in your browser and are never uploaded")}</p>
  </div>
</form>
"""


HOME_BODY = score_inputs() + f"""
<section class="card" id="standing" hidden>
  <h2>{Z("你在 115 學測的位置", "Where you stand on the 2026 GSAT")}</h2>
  <div class="standing" id="standingList"></div>
  <p class="hint" style="margin:16px 0 0">{Z("黃銅刻度由左到右是 115 學測的底標、後標、均標、前標、頂標", "Brass ticks mark the 2026 GSAT bottom, lower, mean, upper and top standards, left to right")}</p>
</section>

<section id="results" aria-live="polite">
  <div class="results-head">
    <h2 id="resTitle">{Z("可能錄取的系組", "Departments within reach")}</h2>
    <div class="seg" role="tablist" id="verdictSeg">
      <button type="button" role="tab" aria-selected="true" data-v="all">{Z("全部", "All")}</button>
      <button type="button" role="tab" aria-selected="false" data-v="safe">{Z("穩上", "Safe")}</button>
      <button type="button" role="tab" aria-selected="false" data-v="target">{Z("可上", "Likely")}</button>
      <button type="button" role="tab" aria-selected="false" data-v="reach">{Z("衝刺", "Reach")}</button>
    </div>
  </div>
  <div class="filters">
    <input id="rq" type="search" placeholder="篩選學校或科系 / Filter">
    <select id="rkind"><option value="">公私立 / Any</option><option value="pub">國立・市立 / Public</option><option value="pri">私立 / Private</option></select>
  </div>
  <div class="chips" id="fchips"></div>{CHIP_CSS}
  <p class="empty" id="resEmpty">{Z("輸入分科測驗成績後，這裡會列出 115 年最低錄取分數在你分數附近的系組。分發入學每個系組都至少採計一科分科測驗。只有學測成績？看 <a href=\"../\">個人申請篩選落點</a>。", "Enter your Advanced Subjects Test scores to see departments whose 2026 cutoff is near your score. Every department in this round counts at least one Advanced Subjects Test subject. Only have GSAT scores? See <a href=\"../\">personal application screening</a>.")}</p>
  <ol class="dept-list" id="resList"></ol>
  <button type="button" class="btn ghost more-btn" id="resMore" hidden>{Z("顯示更多", "Show more")}</button>
</section>

<section class="card legend">
  <h2>{Z("怎麼判斷", "How the labels work")}</h2>
  <ul>
    <li><span class="pill safe">{Z("穩上", "Safe")}</span> {Z("你的加權總分高於 115 年最低錄取分數，差距超過滿分的 2%。", "Your weighted total beats the 2026 cutoff by more than 2% of the maximum.")}</li>
    <li><span class="pill target">{Z("可上", "Likely")}</span> {Z("在最低錄取分數上下 2% 之內，看當年競爭。", "Within 2% either side of the cutoff. Depends on the year.")}</li>
    <li><span class="pill reach">{Z("衝刺", "Reach")}</span> {Z("低於最低錄取分數 2% 到 6%，值得放在志願前段試試。", "2% to 6% below the cutoff. Worth a high slot on your list.")}</li>
  </ul>
  <p class="hint">{Z("這只是用去年結果做的估算，不代表今年一定錄取。請一併看 <a href=\"../data/\">資料說明與限制</a>。", "This is an estimate from last year's results, not a promise. Read <a href=\"../data/\">data notes and limits</a>.")}</p>
</section>
"""

HOME_JS = r"""
(function () {
  var form = document.getElementById("scores");
  var inputs = Array.prototype.slice.call(form.querySelectorAll("input"));
  var KEY = "adm-scores";
  try { var s = JSON.parse(localStorage.getItem(KEY) || "{}"); inputs.forEach(function (i) { if (s[i.id] != null) i.value = s[i.id]; }); if (inputs.some(function (i) { return i.dataset.g60 && i.value; })) document.getElementById("g60box").open = true; } catch (e) {}
  var verdict = "all", limit = 60, DATA = null, fm = function () { return 0; };
  var LABEL = { safe: ["穩上", "Safe"], target: ["可上", "Likely"], reach: ["衝刺", "Reach"] };
  var STD_NAMES = [["頂標", "Top"], ["前標", "Upper"], ["均標", "Mean"], ["後標", "Lower"], ["底標", "Bottom"]];

  function clampInput(i) {
    var max = +i.max, v = parseFloat(i.value);
    if (i.value === "" || isNaN(v)) return NaN;
    if (v > max) { i.value = max; v = max; }
    if (v < 0) { i.value = 0; v = 0; }
    return v;
  }
  function scores() {
    var sc = {}, est = {};
    inputs.forEach(function (i) {
      var v = clampInput(i);
      if (isNaN(v)) return;
      if (i.dataset.a) sc[i.dataset.a] = v;
    });
    inputs.forEach(function (i) {
      if (!i.dataset.g) return;
      var k = i.dataset.g, v = clampInput(i), v60 = clampInput(document.getElementById("g60-" + k));
      if (!isNaN(v60)) sc[k] = v60;
      else if (!isNaN(v)) { sc[k] = Math.max(0, v * 4 - 2); est[k] = true; }
    });
    return { sc: sc, est: est };
  }
  function save() {
    var o = {}; try { o = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
    inputs.forEach(function (i) { if (i.value !== "") o[i.id] = i.value; else delete o[i.id]; });
    try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {}
  }
  function standing() {
    var box = document.getElementById("standing"), list = document.getElementById("standingList"), any = false, out = "";
    inputs.forEach(function (i) {
      if (!i.dataset.g) return;
      var k = i.dataset.g, v = clampInput(i), tag = form.querySelector('[data-std="' + k + '"]');
      if (isNaN(v)) { tag.textContent = ""; tag.className = "std"; return; }
      any = true;
      var st = DATA.std[k], idx = st.findIndex(function (x) { return v >= x; });
      var name = idx < 0 ? TW.t("未達底標", "Below bottom") : TW.t(STD_NAMES[idx][0], STD_NAMES[idx][1]);
      tag.textContent = name; tag.className = "std s" + (idx < 0 ? 5 : idx);
      var pct = Math.min(100, v / 15 * 100);
      out += '<div class="bar-row"><span class="bar-k">' + k + '</span><div class="bar"><i style="width:' + pct + '%"></i>' +
        st.map(function (x, j) { return '<b style="left:' + (x / 15 * 100) + '%" title="' + STD_NAMES[j][0] + ' ' + x + '"></b>'; }).join("") +
        '</div><span class="bar-v">' + v + ' · ' + name + '</span></div>';
    });
    box.hidden = !any; list.innerHTML = out;
  }
  var lastSig = "";
  function render(force) {
    if (!DATA) return;
    // "change" fires on blur after "input" already rendered; re-rendering then would swap the row under a tap
    var sig = inputs.map(function (i) { return i.value; }).join(",") + "|" + document.getElementById("rq").value + "|" +
      document.getElementById("rkind").value + "|" + verdict + "|" + limit + "|" + TW.lang();
    if (sig === lastSig && force !== true) return;
    lastSig = sig;
    save(); standing();
    var r = scores(), sc = r.sc, q = document.getElementById("rq").value.trim().toLowerCase(), kind = document.getElementById("rkind").value;
    var hasAst = Object.keys(sc).some(function (k) { return ADM.AST.indexOf(k) >= 0; });
    var rows = [];
    if (hasAst) DATA.d.forEach(function (d) {
      if (d[5] == null) return;
      var w = ADM.weights(d[3]), tot = 0, max = 0, est = false;
      for (var j = 0; j < w.length; j++) {
        var k = w[j][0];
        if (sc[k] == null) return;
        tot += sc[k] * w[j][1]; max += 60 * w[j][1]; if (r.est[k]) est = true;
      }
      var m = (tot - d[5]) / max, v = m > 0.02 ? "safe" : m >= -0.02 ? "target" : m >= -0.06 ? "reach" : null;
      if (!v) return;
      var sch = DATA.schools[d[1]];
      if (kind && sch[1] !== kind) return;
      if (q && (sch[0] + d[2]).toLowerCase().indexOf(q) < 0) return;
      if (fm() && !(d[10] & fm())) return;
      rows.push({ d: d, tot: tot, m: m, v: v, est: est, pct: d[5] / max });
    });
    var counts = { all: rows.length, safe: 0, target: 0, reach: 0 };
    rows.forEach(function (x) { counts[x.v]++; });
    Array.prototype.forEach.call(document.querySelectorAll("#verdictSeg button"), function (b) {
      var k = b.dataset.v; b.setAttribute("data-n", counts[k]);
    });
    ADM.segMove(document.getElementById("verdictSeg"));
    if (verdict !== "all") rows = rows.filter(function (x) { return x.v === verdict; });
    // most competitive first: cutoff as a share of the maximum possible total
    rows.sort(function (a, b) { return b.pct - a.pct; });
    var empty = document.getElementById("resEmpty");
    if (!empty.dataset.orig) empty.dataset.orig = empty.innerHTML;
    empty.hidden = hasAst && rows.length > 0;
    empty.innerHTML = hasAst && !rows.length ? TW.t("沒有符合的系組。試著放寬篩選，或補上更多科目的成績。", "No departments match. Loosen the filters or add more subjects.") : empty.dataset.orig;
    var list = document.getElementById("resList");
    list.innerHTML = rows.slice(0, limit).map(function (x) {
      return ADM.row(DATA, x.d, { tot: x.tot, m: x.m, v: x.v, est: x.est, label: LABEL[x.v] });
    }).join("");
    document.getElementById("resMore").hidden = rows.length <= limit;
    ADM.syncStars();
  }
  Array.prototype.forEach.call(document.querySelectorAll("#verdictSeg button"), function (b) {
    b.addEventListener("click", function () {
      verdict = b.dataset.v; limit = 60;
      Array.prototype.forEach.call(document.querySelectorAll("#verdictSeg button"), function (x) { x.setAttribute("aria-selected", x === b); });
      ADM.segMove(document.getElementById("verdictSeg"));
      render();
    });
  });
  document.getElementById("resMore").addEventListener("click", function () { limit += 60; render(); });
  document.getElementById("clear").addEventListener("click", function () { inputs.forEach(function (i) { i.value = ""; }); render(); });
  ["input", "change"].forEach(function (ev) { document.addEventListener(ev, function (e) { if (e.target.closest && (e.target.closest("#scores") || e.target.closest(".filters"))) { limit = 60; render(); } }); });
  document.addEventListener("langchange", render);
  ADM.load(function (d) { DATA = d; fm = ADM.chips(document.getElementById("fchips"), d.g, function () { limit = 60; lastSig = ""; render(); }); ADM.segMove(document.getElementById("verdictSeg")); render(); });
})();
"""

SEARCH_BODY = f"""
<div class="card filters-card">
  <div class="filters">
    <input id="sq" type="search" placeholder="搜尋學校、科系、代碼 / Search" autofocus>
    <select id="skind"><option value="">公私立 / Any</option><option value="pub">國立・市立 / Public</option><option value="pri">私立 / Private</option></select>
    <select id="ssubj"><option value="">{'採計科目 / Any subject'}</option>{"".join(f'<option value="{k}">採計 {zh} / {en}</option>' for k, zh, en in AST)}</select>
    <select id="ssort"><option value="min">分數高到低 / Cutoff high → low</option><option value="minasc">分數低到高 / Cutoff low → high</option><option value="chg">變化最大 / Biggest change</option><option value="code">代碼 / Code</option></select>
  </div>
  <div class="chips" id="fchips" style="margin:14px 0 0"></div>{CHIP_CSS}
  <p class="count" id="scount" aria-live="polite"></p>
</div>
<ol class="dept-list" id="slist"></ol>
<button type="button" class="btn ghost more-btn" id="smore" hidden>{Z("顯示更多", "Show more")}</button>
"""

SEARCH_JS = r"""
(function () {
  var DATA = null, limit = 50, q = document.getElementById("sq"), fm = function () { return 0; };
  var params = new URLSearchParams(location.search); if (params.get("q")) q.value = params.get("q");
  function render() {
    if (!DATA) return;
    var terms = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean), kind = document.getElementById("skind").value,
      subj = document.getElementById("ssubj").value, sort = document.getElementById("ssort").value;
    var rows = DATA.d.filter(function (d) {
      var s = DATA.schools[d[1]], hay = (s[0] + " " + d[2] + " " + d[0]).toLowerCase();
      if (kind && s[1] !== kind) return false;
      if (fm() && !(d[10] & fm())) return false;
      if (subj && ADM.weights(d[3]).every(function (w) { return w[0] !== subj; })) return false;
      return terms.every(function (t) { return hay.indexOf(t) >= 0; });
    });
    var key = { min: function (a, b) { return (b[5] || 0) - (a[5] || 0); }, minasc: function (a, b) { return (a[5] || 999) - (b[5] || 999); },
      chg: function (a, b) { return ADM.chg(b) - ADM.chg(a); }, code: function (a, b) { return a[0] < b[0] ? -1 : 1; } }[sort];
    rows.sort(key);
    document.getElementById("scount").textContent = TW.t("共 " + rows.length + " 個系組", rows.length + " departments");
    document.getElementById("slist").innerHTML = rows.slice(0, limit).map(function (d) { return ADM.row(DATA, d); }).join("");
    document.getElementById("smore").hidden = rows.length <= limit;
    ADM.syncStars();
  }
  ["sq", "skind", "ssubj", "ssort"].forEach(function (id) { document.getElementById(id).addEventListener("input", function () { limit = 50; render(); }); });
  document.getElementById("smore").addEventListener("click", function () { limit += 50; render(); });
  document.addEventListener("langchange", render);
  ADM.load(function (d) { DATA = d; fm = ADM.chips(document.getElementById("fchips"), d.g, function () { limit = 50; render(); }); render(); });
})();
"""

COMPARE_BODY = f"""
<div class="card compare-card">
  <p class="empty" id="cEmpty">{Z("還沒有加入任何系組。在<a href=\"../\">個人申請</a>、<a href=\"../admissions/\">分發落點</a>或<a href=\"../search/\">搜尋</a>按 ☆ 加入，各最多 4 個。", "Nothing to compare yet. Tap ☆ in <a href=\"../\">applications</a>, <a href=\"../admissions/\">admissions round</a> or <a href=\"../search/\">search</a> to add up to 4 of each.")}</p>
  <div class="table-scroll compare-scroll"><table class="compare" id="ctable"></table></div>
</div>
<div class="card compare-card" id="aCard" hidden>
  <h2>{Z("個人申請第一階段", "Personal application, first stage")}</h2>
  <div class="table-scroll compare-scroll"><table class="compare" id="atable"></table></div>
</div>
"""

COMPARE_JS = r"""
(function () {
  var DATA = null;
  var p = new URLSearchParams(location.search).get("ids");
  if (p) ADM.cmp.set(p.split(",").slice(0, 4));
  function render() {
    if (!DATA) return;
    var ids = ADM.cmp.get(), ds = ids.map(function (c) { return DATA.d.find(function (d) { return d[0] === c; }); }).filter(Boolean);
    document.getElementById("cEmpty").hidden = ds.length > 0 || ADM.cmpA.get().length > 0;
    var t = document.getElementById("ctable");
    if (!ds.length) { t.innerHTML = ""; return; }
    var subj = [];
    ds.forEach(function (d) { ADM.weights(d[3]).forEach(function (w) { if (subj.indexOf(w[0]) < 0) subj.push(w[0]); }); });
    var sc = {}; try { var s = JSON.parse(localStorage.getItem("adm-scores") || "{}"); Object.keys(s).forEach(function (k) { var m = k.match(/^(?:a|g60)-(.+)$/); if (m) sc[m[1]] = +s[k]; else if ((m = k.match(/^g-(.+)$/)) && s["g60-" + m[1]] == null) sc[m[1]] = Math.max(0, +s[k] * 4 - 2); }); } catch (e) {}
    function cell(f) { return ds.map(function (d) { return "<td>" + f(d) + "</td>"; }).join(""); }
    var rows = [];
    rows.push("<thead><tr><th></th>" + ds.map(function (d) { var s = DATA.schools[d[1]]; return '<th><span class="c-school">' + s[0] + '</span><span class="c-dept">' + d[2] + '</span><button type="button" class="star on" data-star="' + d[0] + '" aria-label="移除 Remove">★</button></th>'; }).join("") + "</tr></thead>");
    rows.push("<tr><th>" + TW.t("115 最低錄取", "2026 cutoff") + "</th>" + cell(function (d) { return '<strong class="num">' + ADM.f(d[5]) + "</strong>"; }) + "</tr>");
    rows.push("<tr><th>" + TW.t("114 最低錄取", "2025 cutoff") + "</th>" + cell(function (d) { return ADM.f(d[7]) + " " + ADM.delta(d); }) + "</tr>");
    rows.push("<tr><th>" + TW.t("滿分", "Max possible") + "</th>" + cell(function (d) { return ADM.f(ADM.max(d)); }) + "</tr>");
    rows.push("<tr><th>" + TW.t("門檻佔滿分", "Cutoff as % of max") + "</th>" + cell(function (d) { return d[5] == null ? "—" : (d[5] / ADM.max(d) * 100).toFixed(1) + "%"; }) + "</tr>");
    rows.push("<tr><th>" + TW.t("115 錄取人數", "2026 admitted") + "</th>" + cell(function (d) { return d[4] == null ? "—" : d[4]; }) + "</tr>");
    rows.push("<tr><th>" + TW.t("114 錄取人數", "2025 admitted") + "</th>" + cell(function (d) { return d[8] == null ? "—" : d[8]; }) + "</tr>");
    var any = Object.keys(sc).length > 0;
    if (any) rows.push("<tr class='you'><th>" + TW.t("你的加權總分", "Your weighted total") + "</th>" + cell(function (d) {
      var w = ADM.weights(d[3]), t = 0;
      for (var i = 0; i < w.length; i++) { if (sc[w[i][0]] == null || isNaN(sc[w[i][0]])) return '<span class="muted">' + TW.t("缺 " + w[i][0], "Missing " + w[i][0]) + "</span>"; t += sc[w[i][0]] * w[i][1]; }
      var diff = d[5] == null ? null : t - d[5];
      return '<strong class="num">' + t.toFixed(2) + "</strong>" + (diff == null ? "" : ' <span class="delta ' + (diff >= 0 ? "up" : "down") + '">' + (diff >= 0 ? "+" : "") + diff.toFixed(2) + "</span>");
    }) + "</tr>");
    rows.push("<tr><th colspan='" + (ds.length + 1) + "' class='group'>" + TW.t("採計科目與加權", "Subjects and weights") + "</th></tr>");
    subj.forEach(function (k) {
      rows.push("<tr><th>" + k + " <small class='muted'>" + (ADM.SUBJ_EN[k] || "") + "</small></th>" + cell(function (d) { var w = ADM.weights(d[3]).find(function (x) { return x[0] === k; }); return w ? "×" + w[1].toFixed(2) : '<span class="muted">—</span>'; }) + "</tr>");
    });
    rows.push("<tr><th>" + TW.t("同分參酌", "Tie-break") + "</th>" + cell(function (d) { return d[6] || "—"; }) + "</tr>");
    rows.push("<tr><th>" + TW.t("代碼", "Code") + "</th>" + cell(function (d) { return d[0]; }) + "</tr>");
    t.innerHTML = rows.join("");
    history.replaceState(null, "", "?ids=" + ids.join(","));
  }
  document.addEventListener("cmpchange", render);
  document.addEventListener("langchange", render);
  ADM.load(function (d) { DATA = d; render(); });
})();
(function () {
  var A = null, STDN = ["頂標", "前標", "均標", "後標", "底標"], SUBJ = ["國", "英", "數A", "數B", "社", "自"];
  function render() {
    if (!A) return;
    var ids = ADM.cmpA.get(), ds = ids.map(function (c) { return A.d.find(function (d) { return d[0] + (d[3] || "") === c; }); }).filter(Boolean);
    var t = document.getElementById("atable");
    document.getElementById("aCard").hidden = !ds.length;
    if (ds.length) document.getElementById("cEmpty").hidden = true;
    if (!ds.length) { t.innerHTML = ""; return; }
    var g = {}; try { var s = JSON.parse(localStorage.getItem("adm-scores") || "{}"); Object.keys(s).forEach(function (k) { var m = k.match(/^g-(.+)$/); if (m && s[k] !== "") g[m[1]] = Math.round(+s[k]); }); } catch (e) {}
    function cell(f) { return ds.map(function (d) { return "<td>" + f(d) + "</td>"; }).join(""); }
    var n = 0; ds.forEach(function (d) { n = Math.max(n, d[7].length); });
    var rows = [];
    rows.push("<thead><tr><th></th>" + ds.map(function (d) { var s = A.schools[d[1]]; return '<th><span class="c-school">' + s[0] + '</span><span class="c-dept">' + d[2] + (d[3] ? " (" + d[3] + ")" : "") + '</span><button type="button" class="star on" data-astar="' + d[0] + (d[3] || "") + '" aria-label="移除 Remove">★</button></th>'; }).join("") + "</tr></thead>");
    rows.push("<tr><th>" + TW.t("招生名額", "Places") + "</th>" + cell(function (d) { return '<strong class="num">' + d[4] + "</strong>"; }) + "</tr>");
    rows.push("<tr><th>" + TW.t("檢定", "Thresholds") + "</th>" + cell(function (d) {
      var x = []; d[5].forEach(function (r, j) { if (r != null) x.push(SUBJ[j] + " " + STDN[r]); }); if (d[6]) x.push("英聽 " + d[6]);
      return x.join("<br>") || "—";
    }) + "</tr>");
    for (var i = 0; i < n; i++) (function (i) {
      rows.push("<tr><th>" + TW.t("篩選順序 ", "Screening step ") + (i + 1) + "</th>" + cell(function (d) {
        var st = d[7][i]; if (!st) return '<span class="muted">—</span>';
        var subs = st[0].match(/數A|數B|國|英|社|自/g), you = 0;
        for (var k = 0; k < subs.length; k++) { if (g[subs[k]] == null || isNaN(g[subs[k]])) { you = null; break; } you += g[subs[k]]; }
        return st[0] + ' <strong class="num">' + st[1] + "</strong>" + (you == null ? "" : ' <span class="you"><span class="delta ' + (you >= st[1] ? "up" : "down") + '">' + TW.t("你 ", "you ") + you + "</span></span>");
      }) + "</tr>");
    })(i);
    rows.push("<tr><th>" + TW.t("超額篩選", "Tie-break used") + "</th>" + cell(function (d) { return d[8] ? TW.t("有", "Yes") : TW.t("無", "No"); }) + "</tr>");
    rows.push("<tr><th>" + TW.t("代碼", "Code") + "</th>" + cell(function (d) { return d[0]; }) + "</tr>");
    t.innerHTML = rows.join("");
  }
  document.addEventListener("cmpchange", render);
  document.addEventListener("langchange", render);
  ADM.loadA(function (d) { A = d; render(); });
})();
"""


STAR114 = '<sup title="114 年採計不同 Weights differed in 2025">*</sup>'


def school_page(si, s):
    ds = [d for d in DEPTS if d["si"] == si]
    ds.sort(key=lambda d: -(d["min"] or 0))
    rows = "".join(
        f'<tr><td><a href="../../search/?q={e(d["c"])}">{e(d["d"])}</a><div class="ws">{weights_html(d["w"])}</div></td>'
        f'<td class="num">{fmt(d["min"])}</td><td class="num muted">{fmt(d["min114"])}{"" if d["same"] or d["min114"] is None else STAR114}</td>'
        f'<td class="num">{d["n"] if d["n"] is not None else "—"}</td>'
        f'<td><button type="button" class="star" data-star="{d["c"]}" aria-label="加入比較 Add to compare">☆</button></td></tr>'
        for d in ds)
    vals = [d["min"] for d in ds if d["min"]]
    hi = max(vals) if vals else 0
    lo = min(vals) if vals else 0
    name = s["name"]
    arows = [r for r in APPLY if CAC_SCHOOLS[r[1]][1] == name]
    steps_html = lambda r: " → ".join(f'{e(a)} <b class="num">{m}</b>' for a, m in r[7]) or '<span class="muted">—</span>'
    req_html = lambda r: " ".join(f'<span class="w">{k} {"頂前均後底"[x]}標</span>' for k, x in zip(["國", "英", "數A", "數B", "社", "自"], r[5]) if x is not None) + (f'<span class="w">英聽 {r[6]}</span>' if r[6] else "")
    apply_rows = "".join(
        f'<tr><td>{e(r[2])}{" (" + r[3] + ")" if r[3] else ""}<div class="ws">{req_html(r)}</div></td><td>{steps_html(r)}</td>'
        f'<td class="num">{r[4]}</td><td><button type="button" class="star" data-astar="{r[0]}{r[3]}" aria-label="加入比較 Add to compare">☆</button></td></tr>'
        for r in arows)
    apply_card = f"""
<div class="card">
  <h2>{Z("個人申請第一階段篩選（115）", "Personal application, first-stage screening (2026)")}</h2>
  <div class="table-scroll tall"><table class="school-table">
    <thead><tr><th>{Z("系組・檢定", "Department · thresholds")}</th><th>{Z("篩選順序與最低級分", "Screening steps and minimums")}</th><th>{Z("名額", "Places")}</th><th></th></tr></thead>
    <tbody>{apply_rows}</tbody>
  </table></div>
  <p class="hint">{Z("學測級分，依序篩選。數字由官方圖片辨識，請以甄選會原圖為準。", "GSAT points, screened in order. Read from the official images by OCR; the CAC image is authoritative.")}</p>
</div>
""" if arows else ""
    body = f"""
<div class="card stat-row">
  <div><span class="stat">{len(ds)}</span>{Z("個分發系組", "departments")}</div>
  <div><span class="stat">{sum(d["n"] or 0 for d in ds)}</span>{Z("115 錄取人數", "admitted in 2026")}</div>
  <div><span class="stat">{lo:.0f}–{hi:.0f}</span>{Z("最低錄取分數範圍", "cutoff range")}</div>
</div>
<div class="card">
  <div class="table-scroll tall"><table class="school-table">
    <thead><tr><th>{Z("系組・採計加權", "Department · weights")}</th><th>{Z("115 最低", "2026 cutoff")}</th><th>{Z("114 最低", "2025 cutoff")}</th><th>{Z("錄取", "Admitted")}</th><th></th></tr></thead>
    <tbody>{rows}</tbody>
  </table></div>
  <p class="hint">{Z("分數為加權總分，各系組採計科目與加權不同，不能直接互相比較高低。標 * 的系組 114 年採計科目或加權不同，兩年分數不能直接比較。", "Scores are weighted totals. Each department weights different subjects, so totals are not directly comparable across departments. * means the 2025 subjects or weights were different, so the two years are not directly comparable.")}</p>
</div>
{apply_card}"""
    page(f"school/{s['slug']}", f"{name} 分發入學最低錄取分數", f"{name}: admission cutoffs",
         f"{name} 115 學年度分發入學各系組最低錄取分數、採計科目與加權，並對照 114 年分數。資料來自大學考試入學分發委員會。",
         f"2026 (ROC 115) university admission cutoffs for every department at {name}, with subjects, weights and the 2025 comparison. Data from UAC.",
         body, kind="school")


for i, s in enumerate(SCHOOLS):
    school_page(i, s)

SCHOOL_INDEX = "".join(
    f'<a href="{s["slug"]}/"><span>{e(s["name"])}</span><small>{sum(1 for d in DEPTS if d["si"] == i)}</small></a>'
    for i, s in enumerate(SCHOOLS))
page("school", "各校分發最低錄取分數", "Cutoffs by university",
     f"{len(SCHOOLS)} 所大學 115 學年度分發入學各系組最低錄取分數一覽。",
     f"2026 admission cutoffs for {len(SCHOOLS)} universities in Taiwan, department by department.",
     f'<div class="school-grid">{SCHOOL_INDEX}</div>', nav="school")

page("search", "科系搜尋", "Search departments",
     f"搜尋 {len(DEPTS)} 個分發入學系組的最低錄取分數、採計科目與加權，並加入比較。",
     f"Search {len(DEPTS)} departments by school, name or subject, see cutoffs and weights, and add them to compare.",
     SEARCH_BODY, SEARCH_JS, nav="search")

page("compare", "系組比較", "Compare departments",
     "把最多 4 個系組放在一起比較：最低錄取分數、兩年變化、採計科目、加權與你的加權總分。",
     "Compare up to 4 departments side by side: cutoffs, year-over-year change, subjects, weights and your own weighted total.",
     COMPARE_BODY, COMPARE_JS, nav="compare")

# ---------------------------------------------------------------- 個人申請 page
APPLY_FIELDS = "".join(
    f'<div class="field"><label for="g-{k}">{Z(zh, en)}</label>'
    f'<input id="g-{k}" data-g="{k}" type="number" inputmode="numeric" min="0" max="15" step="1" placeholder="0–15">'
    f'<span class="std" data-std="{k}"></span></div>' for k, zh, en in GSAT) + (
    f'<div class="field"><label for="ting">{Z("英聽", "English listening")}</label>'
    '<select id="ting" data-ting="1"><option value="">未填 / —</option><option value="A">A</option>'
    '<option value="B">B</option><option value="C">C</option><option value="F">F</option></select></div>')
N_APPLY = len({r[0] for r in APPLY})
APPLY_BODY = f"""
<style>
.dept.apply .steps {{ display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 8px; font-size: .8rem; color: var(--muted); }}
.dept.apply .step small {{ display: inline-grid; place-items: center; width: 1.4em; height: 1.4em; margin-right: 4px; border-radius: 4px; background: var(--fill); font-size: .7rem; }}
.dept.apply .step b {{ color: var(--ink); font-weight: 600; }}
.dept.apply .step i {{ font-style: normal; margin-left: 6px; font-weight: 500; }}
.dept.apply .step.up i {{ color: var(--safe); }} .dept.apply .step.down i {{ color: var(--reach); }} .dept.apply .step.eq i {{ color: var(--target); }}
.dept.apply .w.ok {{ background: var(--safe-soft); color: var(--safe); }}
.dept.apply {{ grid-template-columns: minmax(0, 1fr) auto auto; padding-right: 56px; }}
.dept.apply .mine {{ min-width: 76px; }}
.more-sp summary {{ cursor: pointer; font-weight: 500; }}
.sp-list {{ list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 12px; }}
.sp-list a {{ font-weight: 500; margin-right: 6px; }}
.sp-list .w {{ display: inline-block; margin: 2px 4px 2px 0; }}
@media (max-width: 640px) {{ .dept.apply {{ grid-template-columns: 1fr auto; padding-right: 50px; }} }}
</style>
<form class="card scores" id="scores" autocomplete="off" onsubmit="return false">
  <div class="sec-head">
    <h2>{Z("學測成績", "GSAT scores")} <small>{Z("15 級分", "15-point scale")}</small></h2>
  </div>
  <div class="fields">{APPLY_FIELDS}</div>
  <div class="form-foot">
    <button type="button" class="btn ghost" id="clear">{Z("清除", "Clear")}</button>
    <p class="hint">{Z("和分發落點頁共用同一組成績，只存在你的瀏覽器。", "Shared with the admissions-round page and stored only in your browser")}</p>
  </div>
</form>

<section class="card" id="standing" hidden>
  <h2>{Z("你在 115 學測的位置", "Where you stand on the 2026 GSAT")}</h2>
  <div class="standing" id="standingList"></div>
  <p class="hint" style="margin:16px 0 0">{Z("黃銅刻度由左到右是 115 學測的底標、後標、均標、前標、頂標", "Brass ticks mark the 2026 GSAT bottom, lower, mean, upper and top standards, left to right")}</p>
</section>

<section id="results" aria-live="polite">
  <div class="results-head">
    <h2>{Z("第一階段篩選落點", "First-stage screening")}</h2>
    <div class="seg" role="tablist" id="verdictSeg">
      <button type="button" role="tab" aria-selected="true" data-v="all">{Z("全部", "All")}</button>
      <button type="button" role="tab" aria-selected="false" data-v="safe">{Z("通過", "Pass")}</button>
      <button type="button" role="tab" aria-selected="false" data-v="target">{Z("同分邊緣", "Tied")}</button>
      <button type="button" role="tab" aria-selected="false" data-v="reach">{Z("差一點", "Close")}</button>
    </div>
  </div>
  <div class="filters">
    <input id="rq" type="search" placeholder="篩選學校或科系 / Filter">
    <select id="rkind"><option value="">公私立 / Any</option><option value="pub">國立・市立 / Public</option><option value="pri">私立 / Private</option></select>
  </div>
  <div class="chips" id="fchips"></div>{CHIP_CSS}
  <p class="empty" id="resEmpty">{Z("輸入學測成績後，這裡會列出 115 學年度個人申請第一階段篩選你可能通過的系組。", "Enter your GSAT scores to see which departments' 2026 first-stage screening you would likely have passed.")}</p>
  <p class="hint" id="resNote" hidden></p>
  <ol class="dept-list" id="resList"></ol>
  <button type="button" class="btn ghost more-btn" id="resMore" hidden>{Z("顯示更多", "Show more")}</button>
</section>

<section class="card legend">
  <h2>{Z("怎麼判斷", "How the labels work")}</h2>
  <ul>
    <li><span class="pill safe">{Z("通過", "Pass")}</span> {Z("你過了檢定，而且在某個篩選順序上高於當年的最低級分。", "You meet every threshold and beat the published minimum at some screening step.")}</li>
    <li><span class="pill target">{Z("同分邊緣", "Tied")}</span> {Z("每個篩選順序都剛好等於最低級分，當年是否通過要看超額篩選。", "You equal the minimum at every step. Whether that passed depended on the tie rules that year.")}</li>
    <li><span class="pill reach">{Z("差一點", "Close")}</span> {Z("過了檢定，但在某個篩選順序差 1 到 2 級分。", "You meet the thresholds but fall 1 to 2 points short at one screening step.")}</li>
  </ul>
  <p class="hint">{Z("篩選是依順序比較：高於該順序的最低級分就通過，等於就看下一個順序，低於就沒通過。這是 115 年的結果，今年的名額與報名人數不同，只能當參考。數字是從官方圖片辨識的，請看 <a href=\"data/\">資料說明</a>。", "Screening goes step by step: above a step's minimum passes, equal moves to the next step, below fails. These are 2026 results; quotas and applicants change every year. Figures were read from the official images, see <a href=\"data/\">data notes</a>.")}</p>
</section>

<details class="card more-sp" id="spBox">
  <summary>{Z(f"另有 {len(APPLY_SP)} 個需要 APCS 或術科的系組沒有列入", f"{len(APPLY_SP)} departments that need APCS or practical exams are not matched")}</summary>
  <p class="hint">{Z("這些系組的篩選表格式不同（APCS 成績、術科主修等），請直接看各校的官方篩選結果圖。", "Their screening tables use APCS scores or practical-exam majors, so check each school's official results image.")}</p>
  <ul class="sp-list" id="spList"></ul>
</details>
"""

APPLY_JS = r"""
(function () {
  var form = document.getElementById("scores");
  var inputs = Array.prototype.slice.call(form.querySelectorAll("input,select"));
  var KEY = "adm-scores", DATA = null, verdict = "all", limit = 60, fm = function () { return 0; };
  var SUBJ = ["國", "英", "數A", "數B", "社", "自"];
  var STDN = [["頂標", "Top"], ["前標", "Upper"], ["均標", "Mean"], ["後標", "Lower"], ["底標", "Bottom"]];
  var LABEL = { safe: ["通過", "Pass"], target: ["同分邊緣", "Tied"], reach: ["差一點", "Close"] };
  var PICT = "https://www.cac.edu.tw/cacportal/apply_his_report/115/115_sieve_standard/report/pict/";
  function store() { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { return {}; } }
  var s0 = store(); inputs.forEach(function (i) { if (s0[i.id] != null) i.value = s0[i.id]; });
  function save() {
    var o = store(); inputs.forEach(function (i) { if (i.value !== "") o[i.id] = i.value; else delete o[i.id]; });
    try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {}
  }
  function val(i) {
    var v = parseFloat(i.value); if (i.value === "" || isNaN(v)) return null;
    if (v > 15) { i.value = 15; v = 15; } if (v < 0) { i.value = 0; v = 0; } return Math.round(v);
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function split(s) { return s.match(/數A|數B|國|英|社|自/g); }
  // One department: threshold checks, then screening steps in order.
  function judge(d, g, ting) {
    var miss = false, chk = [];
    for (var j = 0; j < 6; j++) {
      var req = d[5][j]; if (req == null) continue;
      var k = SUBJ[j], need = DATA.std[k][req], ok = g[k] == null ? null : g[k] >= need;
      if (ok === null) miss = true;
      chk.push({ k: k, req: req, ok: ok });
    }
    if (d[6]) {
      var ok2 = !ting ? null : "ABCF".indexOf(ting) <= "ABCF".indexOf(d[6]);
      if (ok2 === null) miss = true;
      chk.push({ k: "英聽", req: d[6], ok: ok2 });
    }
    if (chk.some(function (c) { return c.ok === false; })) return { v: "fail", chk: chk };
    var steps = [], res = null, gap = 0;
    for (var i = 0; i < d[7].length; i++) {
      var subs = split(d[7][i][0]), m = d[7][i][1], sum = 0;
      for (var t = 0; t < subs.length; t++) { if (g[subs[t]] == null) { miss = true; sum = null; break; } sum += g[subs[t]]; }
      steps.push({ s: d[7][i][0], m: m, you: sum });
      if (res) continue;
      if (sum == null) { res = "miss"; continue; }
      if (sum > m) res = "pass"; else if (sum < m) { res = "fail"; gap = m - sum; }
    }
    if (res === "miss" || (miss && res !== "fail")) return { v: "miss", chk: chk, steps: steps };
    var v = res === "pass" || !steps.length ? "safe" : res === "fail" ? (gap <= 2 ? "reach" : "fail") : "target";
    return { v: v, chk: chk, steps: steps, gap: gap, open: !steps.length };
  }
  function rowHtml(d, r) {
    var s = DATA.schools[d[1]];
    var chk = r.chk.map(function (c) {
      var name = c.k === "英聽" ? TW.t("英聽 ", "Listening ") + c.req : c.k + " " + TW.t(STDN[c.req][0], STDN[c.req][1]);
      return '<span class="w' + (c.ok ? " ok" : "") + '">' + name + "</span>";
    }).join("") || '<span class="w">' + TW.t("無檢定", "No thresholds") + "</span>";
    var steps = r.open ? '<span class="muted">' + TW.t("115 年未篩選，過檢定即可", "No screening in 2026; thresholds only") + "</span>" :
      r.steps.map(function (x, i) {
        var cls = x.you == null ? "" : x.you > x.m ? " up" : x.you < x.m ? " down" : " eq";
        return '<span class="step' + cls + '"><small>' + (i + 1) + "</small>" + x.s + " <b class=\"num\">" + x.m + "</b>" +
          (x.you == null ? "" : '<i class="num">' + TW.t("你 ", "you ") + x.you + "</i>") + "</span>";
      }).join("");
    return '<li class="dept apply v-' + r.v + '">' +
      '<div class="d-main"><a class="d-school" href="' + PICT + s[2] + '.png" target="_blank" rel="noopener" title="' + TW.t("官方篩選結果圖", "Official results image") + '">' + esc(s[0]) + "</a>" +
      '<span class="d-name">' + esc(d[2]) + (d[3] ? ' <span class="w">' + TW.t(d[3], d[3] === "男" ? "Male" : "Female") + "</span>" : "") + "</span>" +
      '<div class="ws">' + chk + '</div><div class="steps">' + steps + "</div></div>" +
      '<div class="d-score"><span class="lbl">' + TW.t("招生名額", "Places") + '</span><strong class="num">' + d[4] + "</strong>" +
      (d[8] ? '<span class="prev" title="' + TW.t("當年有同級分超額篩選", "Ties exceeded the quota that year") + '">' + TW.t("有超額篩選", "tie-break used") + "</span>" : "") + "</div>" +
      '<div class="mine">' + (LABEL[r.v] ? '<span class="pill ' + r.v + '">' + TW.t(LABEL[r.v][0], LABEL[r.v][1]) + "</span>" : "") +
      (r.v === "reach" ? '<span class="gap down">−' + r.gap + "</span>" : "") + "</div>" +
      '<button type="button" class="star" data-astar="' + d[0] + (d[3] || "") + '" aria-label="' + TW.t("加入比較", "Add to compare") + '">☆</button></li>';
  }
  function standing(g) {
    var out = "";
    inputs.forEach(function (i) {
      if (!i.dataset.g) return;
      var k = i.dataset.g, tag = form.querySelector('[data-std="' + k + '"]');
      if (g[k] == null) { tag.textContent = ""; tag.className = "std"; return; }
      var st = DATA.std[k], idx = st.findIndex(function (x) { return g[k] >= x; });
      var name = idx < 0 ? TW.t("未達底標", "Below bottom") : TW.t(STDN[idx][0], STDN[idx][1]);
      tag.textContent = name; tag.className = "std s" + (idx < 0 ? 5 : idx);
      out += '<div class="bar-row"><span class="bar-k">' + k + '</span><div class="bar"><i style="width:' + (g[k] / 15 * 100) + '%"></i>' +
        st.map(function (x, j) { return '<b style="left:' + (x / 15 * 100) + '%" title="' + STDN[j][0] + " " + x + '"></b>'; }).join("") +
        '</div><span class="bar-v">' + g[k] + " · " + name + "</span></div>";
    });
    document.getElementById("standing").hidden = !out;
    document.getElementById("standingList").innerHTML = out;
  }
  var lastSig = "";
  function render() {
    if (!DATA) return;
    var sig = inputs.map(function (i) { return i.value; }).join(",") + "|" + document.getElementById("rq").value + "|" +
      document.getElementById("rkind").value + "|" + verdict + "|" + limit + "|" + TW.lang();
    if (sig === lastSig) return;
    lastSig = sig; save();
    var g = {}, any = false;
    inputs.forEach(function (i) { if (i.dataset.g) { var v = val(i); if (v != null) { g[i.dataset.g] = v; any = true; } } });
    var ting = document.getElementById("ting").value;
    standing(g);
    var q = document.getElementById("rq").value.trim().toLowerCase(), kind = document.getElementById("rkind").value;
    var rows = [], missN = 0;
    // without scores, list every department so students can browse by field
    DATA.d.forEach(function (d) {
      var sch = DATA.schools[d[1]];
      if (kind && sch[1] !== kind) return;
      if (q && (sch[0] + d[2]).toLowerCase().indexOf(q) < 0) return;
      if (fm() && !(d[9] & fm())) return;
      var r = judge(d, any ? g : {}, any ? ting : "");
      if (!any) r = { v: "none", chk: r.chk, steps: r.steps || [], open: !d[7].length };
      else if (r.v === "miss") { missN++; return; }
      if (r.v === "fail") return;
      var f = d[7][0], hard = f ? f[1] / (15 * split(f[0]).length) : 0;
      rows.push({ d: d, r: r, hard: hard });
    });
    var counts = { all: rows.length, safe: 0, target: 0, reach: 0 };
    rows.forEach(function (x) { counts[x.r.v]++; });
    Array.prototype.forEach.call(document.querySelectorAll("#verdictSeg button"), function (b) { if (any) b.setAttribute("data-n", counts[b.dataset.v]); else b.removeAttribute("data-n"); });
    ADM.segMove(document.getElementById("verdictSeg"));
    if (any && verdict !== "all") rows = rows.filter(function (x) { return x.r.v === verdict; });
    var RANK = { safe: 0, target: 1, reach: 2 };
    // passes first, then ties, then near misses; most selective first within each
    rows.sort(function (a, b) { return RANK[a.r.v] - RANK[b.r.v] || b.hard - a.hard; });
    var empty = document.getElementById("resEmpty"), note = document.getElementById("resNote");
    if (!empty.dataset.orig) empty.dataset.orig = empty.innerHTML;
    empty.hidden = any && rows.length > 0;
    empty.innerHTML = any && !rows.length ? TW.t("沒有符合的系組。試著放寬篩選，或補上更多科目的成績。", "No departments match. Loosen the filters or add more subjects.") : empty.dataset.orig;
    note.hidden = !(any && missN);
    note.textContent = TW.t("另有 " + missN + " 個系組需要你還沒填的科目或英聽成績。", missN + " more departments need a subject or listening grade you have not entered.");
    document.getElementById("resList").innerHTML = rows.slice(0, limit).map(function (x) { return rowHtml(x.d, x.r); }).join("");
    document.getElementById("resMore").hidden = rows.length <= limit;
    ADM.syncStars();
  }
  function renderSp() {
    var by = {};
    DATA.sp.forEach(function (x) { (by[x[1]] = by[x[1]] || []).push(x); });
    document.getElementById("spList").innerHTML = Object.keys(by).map(function (si) {
      var s = DATA.schools[si];
      return '<li><a href="' + PICT + s[2] + '.png" target="_blank" rel="noopener">' + esc(s[0]) + "</a> " +
        by[si].map(function (x) { return '<span class="w">' + esc(x[2]) + "</span>"; }).join("") + "</li>";
    }).join("");
  }
  Array.prototype.forEach.call(document.querySelectorAll("#verdictSeg button"), function (b) {
    b.addEventListener("click", function () {
      verdict = b.dataset.v; limit = 60;
      Array.prototype.forEach.call(document.querySelectorAll("#verdictSeg button"), function (x) { x.setAttribute("aria-selected", x === b); });
      ADM.segMove(document.getElementById("verdictSeg")); render();
    });
  });
  document.getElementById("resMore").addEventListener("click", function () { limit += 60; render(); });
  document.getElementById("clear").addEventListener("click", function () { inputs.forEach(function (i) { i.value = ""; }); render(); });
  ["input", "change"].forEach(function (ev) { document.addEventListener(ev, function (e) { if (e.target.closest && (e.target.closest("#scores") || e.target.closest(".filters"))) { limit = 60; render(); } }); });
  document.addEventListener("langchange", function () { lastSig = ""; render(); });
  fetch((document.body.getAttribute("data-root") || "") + "assets/apply.json").then(function (r) { return r.json(); }).then(function (d) {
    DATA = d; fm = ADM.chips(document.getElementById("fchips"), d.g, function () { limit = 60; lastSig = ""; render(); });
    ADM.segMove(document.getElementById("verdictSeg")); renderSp(); render();
  });
})();
"""

page("admissions", "分發入學落點分析", "Where can your scores get you?",
     f"輸入學測與分科測驗成績，對照 {len(DEPTS)} 個系組的 115 學年度分發入學最低錄取分數，看看哪些科系穩上、可上或值得衝刺。",
     f"Enter your GSAT and Advanced Subjects Test scores and compare them with the 2026 admission cutoffs of {len(DEPTS)} university departments in Taiwan.",
     HOME_BODY, HOME_JS, nav="admissions")


src_list = "".join(
    f'<li><a href="{u}" rel="noopener" target="_blank">{Z(e(zh), e(en))}</a><span class="hint">{e(org)}</span></li>'
    for zh, en, org, u in SOURCES)
page("data", "資料來源與限制", "Data sources and limits",
     "本站使用的官方資料、年份、計算方式，以及這個工具做不到的事。",
     "The official data this site uses, which years, how scores are computed, and what this tool cannot tell you.",
     f"""
<div class="card explain">
  <h2>{Z("資料來源", "Sources")}</h2>
  <ul class="sources">{src_list}</ul>
  <p class="hint">{Z(f"資料整理日期：{DATA_CHECKED}。系組、採計與分數皆依官方 PDF 轉錄；若與官方公告不同，以官方為準。", f"Compiled {DATA_CHECKED}. Departments, weights and scores are transcribed from the official PDFs. If anything differs, the official publication wins.")}</p>
  <h2>{Z("怎麼計算", "How the estimate works")}</h2>
  <p lang="zh-Hant">分發入學以 60 級分制計分：學測與分科測驗各科的 60 級分乘上系組的加權後加總，就是加權總分。本站把你的加權總分和該系組 115 學年度的「普通生最低錄取分數」比較。學測若只填 15 級分，會以「級分 × 4 − 2」估算 60 級分；實際 60 級分是由原始分數換算，可能差 ±2 級分，請盡量填入成績單上的 60 級分。</p>
  <p lang="en">The admissions round scores every subject on a 60-point scale. Each subject score is multiplied by the department's weight and summed into a weighted total. We compare your weighted total with the department's 2026 lowest admitted score for regular applicants. If you only give 15-point GSAT scores, we estimate 60-point scores as 4 × score − 2. Real 60-point scores come from your raw marks and can differ by about ±2, so use the 60-point scores from your score report when you can.</p>
  <h2>{Z("個人申請資料怎麼來的", "How the personal-application data was made")}</h2>
  <p lang="zh-Hant">甄選會把 115 學年度各校的篩選結果公布成每校一張圖片。我們把圖片切成表格儲存格，把每個字形和已確認的字形比對（共 111,493 個字形，每一個都明確對到唯一的字，沒有模稜兩可的），再檢查：{N_APPLY} 個校系代碼全部對得上甄選會的校系名單、每個篩選級分都在合理範圍內、並抽樣和原圖逐格核對。即使如此，辨識仍可能出錯，報名前請以各校的官方原圖為準（每個系組的學校名稱都連到該校原圖）。</p>
  <p lang="en">CAC published each university's 2026 screening results as a single image. We cut the images into table cells and matched every glyph against verified glyph shapes (111,493 glyphs, each matching exactly one character with a clear margin). We then checked that all {N_APPLY} department codes match CAC's department list, that every minimum is within the possible range, and compared sampled rows cell by cell with the original images. Mistakes are still possible, so check the official image before you apply. Each school name in the results links to its image.</p>
  <h2>{Z("這個工具做不到的事", "What this tool cannot tell you")}</h2>
  <ul lang="zh-Hant">
    <li>最低錄取分數每年都會變：名額、考題難度、熱門程度都會影響。去年的分數只能當參考。</li>
    <li>沒有檢查學測「檢定」標準、英聽門檻、各採計組合的「最低登記標準」、術科、性別限制與特種生加分。這些條件不符合就不會被分發，請看招生簡章的校系分則。</li>
    <li>採計術科的系組不在落點結果中（仍可在搜尋中查看）。</li>
    <li>同分參酌只列出官方公告的內容，沒有納入計算。</li>
    <li>個人申請的檢定與篩選最低級分，官方只以圖片公布。本站用文字辨識（OCR）轉成資料，做法見上方說明；需要 APCS 或術科的 {len(APPLY_SP)} 個系組沒有收錄。</li>
    <li>個人申請落點只看第一階段（學測）。第二階段的指定項目甄試、書審與面試無法預測。</li>
    <li>114 年分數是用「學校＋系組名稱」對照的；系組更名或改組的 {len(DEPTS) - sum(1 for d in DEPTS if d["min114"] is not None)} 個系組沒有 114 年資料。</li>
    <li>本站與大考中心、甄選會、考分會沒有任何關係。</li>
  </ul>
  <ul lang="en">
    <li>Cutoffs move every year with quotas, exam difficulty and popularity. Last year's number is a guide only.</li>
    <li>We do not check GSAT qualification thresholds, the English listening requirement, the minimum registration score for each subject combination, practical exams, gender limits or special-status bonuses. Failing any of these means you will not be placed, so read each department's rules in the official handbook.</li>
    <li>Departments that count a practical exam are left out of the score match (you can still find them in search).</li>
    <li>Tie-break rules are shown as published but are not used in the calculation.</li>
    <li>Personal-application thresholds and screening minimums are published only as images. We turned them into data with OCR (see above). {len(APPLY_SP)} departments that need APCS or practical exams are not included.</li>
    <li>The personal-application match covers the first stage (GSAT) only. Second-stage portfolios, interviews and tests cannot be predicted.</li>
    <li>2025 cutoffs are matched by school and department name. {len(DEPTS) - sum(1 for d in DEPTS if d["min114"] is not None)} departments that were renamed or reorganised have no 2025 figure.</li>
    <li>This site is not affiliated with CEEC, CAC or UAC.</li>
  </ul>
</div>
""", nav="data")

page("about", "關於本站", "About", "大學落點探索的介紹。", "About Taiwan Admissions Explorer.", f"""
<div class="card explain">
  <p lang="zh-Hant">大學落點探索把大學考試入學分發委員會公布的最低錄取分數整理成可以搜尋、比較的形式。輸入成績後，所有計算都在你的瀏覽器中完成。資料來源、年份與限制請看<a href="../data/">資料說明</a>。</p>
  <p lang="en">Taiwan Admissions Explorer turns the lowest admission scores published by the University Admission Committee into something you can search and compare. When you enter scores, everything is calculated in your browser. See <a href="../data/">data notes</a> for sources, years and limits.</p>
  <h2>{Z("發現錯誤？", "Spotted a mistake?")}</h2>
  <p lang="zh-Hant">如果某個系組的資料和官方不同，歡迎告訴我們。</p>
  <p lang="en">If a department's figures differ from the official ones, please let us know.</p>
  {"<p>" + Z("聯絡我們：", "Contact: ") + CONFIG["contact_email"] + "</p>" if CONFIG["contact_email"] else ""}
</div>
""")

page("privacy", "隱私權政策", "Privacy policy", "大學落點探索的隱私權政策。", "Privacy policy for Taiwan Admissions Explorer.", f"""
<div class="card explain">
  <h2>{Z("我們收集的資料", "What we collect")}</h2>
  <p lang="zh-Hant">本站是靜態網站，沒有會員系統。你輸入的成績、比較清單與語言偏好只儲存在你的瀏覽器（localStorage），不會傳送到我們的伺服器。清除瀏覽器資料即可刪除。</p>
  <p lang="en">This is a static site with no accounts. The scores you enter, your compare list and your language choice are stored only in your browser (localStorage) and are never sent to us. Clearing your browser data removes them.</p>
  <h2>{Z("廣告與 Cookie", "Advertising and cookies")}</h2>
  <p lang="zh-Hant">本站可能使用 Google AdSense 等第三方廣告服務。Google 等第三方供應商會使用 Cookie，根據使用者先前造訪本站或其他網站的紀錄放送廣告。使用者可前往 <a href="https://www.google.com/settings/ads" rel="noopener">Google 廣告設定</a> 停用個人化廣告，或前往 <a href="https://www.aboutads.info/choices/" rel="noopener">aboutads.info</a> 停用第三方供應商的 Cookie。詳情請參考 <a href="https://policies.google.com/technologies/ads" rel="noopener">Google 廣告政策</a>。</p>
  <p lang="en">This site may show ads from third parties such as Google AdSense. Google and other vendors use cookies to serve ads based on your previous visits to this and other websites. You can opt out of personalised ads in <a href="https://www.google.com/settings/ads" rel="noopener">Google Ads Settings</a> or opt out of third-party vendor cookies at <a href="https://www.aboutads.info/choices/" rel="noopener">aboutads.info</a>. See <a href="https://policies.google.com/technologies/ads" rel="noopener">how Google uses data in ads</a>.</p>
  <h2>{Z("贊助按鈕與外部網站", "Support button and other sites")}</h2>
  <p lang="zh-Hant">本站載入 Buy Me a Coffee 的贊助按鈕，該服務有自己的隱私權政策。連到官方網站的連結也各有其隱私權政策。</p>
  <p lang="en">This site loads the Buy Me a Coffee support button, which has its own privacy policy. Official sites we link to have their own policies too.</p>
  <p class="hint">{Z("最後更新：", "Last updated: ")}{date.today().isoformat()}</p>
</div>
""")


# ---------------------------------------------------------------- layout
NAV = [("", "個人申請", "Applications"), ("admissions", "分發落點", "Admissions round"), ("search", "搜尋", "Search"), ("compare", "比較", "Compare"),
       ("school", "各校", "By university"), ("data", "資料說明", "Data & limits")]
SISTERS = [("https://someone7414.github.io/taiwan-calculators/", "台灣生活計算機", "Taiwan calculators"),
           ("https://someone7414.github.io/taiwan-student-deals/", "台灣學生優惠大全", "Student discounts"),
           ("https://someone7414.github.io/japan-trip-planner/", "日本自由行規劃", "Japan trip planner")]


def layout(p):
    depth = 0 if p["slug"] == "" else p["slug"].count("/") + 1
    prefix = "../" * depth
    is_home = p["slug"] == ""
    cur = p.get("nav", "") if not is_home else ""
    nav = "".join(
        f'<a href="{prefix}{s + "/" if s else ""}"{" aria-current=page" if (s == cur and (s or is_home)) else ""}>{Z(zh, en)}'
        f'{"<span class=cmp-n data-cmp-count></span>" if s == "compare" else ""}</a>' for s, zh, en in NAV)
    url = CONFIG["site_url"] + (p["slug"] + "/" if p["slug"] else "")
    title = f'{p["title_zh"]} | {SITE_ZH}' if not is_home else f"{SITE_ZH}：學測個人申請篩選與分科落點分析 | {SITE_EN}"
    adsense_head = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={CONFIG["adsense_client"]}" crossorigin="anonymous"></script>'
        if CONFIG["adsense_client"] else "<!-- AdSense: set adsense_client in _build/build.py once approved -->")
    bmc = (f'<script data-name="BMC-Widget" data-cfasync="false" src="https://cdnjs.buymeacoffee.com/1.0.0/widget.prod.min.js" '
           f'data-id="{CONFIG["bmc_id"]}" data-description="Support me on Buy me a coffee!" data-message="" '
           f'data-color="#5F7FFF" data-position="Right" data-x_margin="18" data-y_margin="18"></script>' if CONFIG["bmc_id"] else "")
    support = (f'<div class="card support">{Z("每年八月依大學分發委員會的 PDF 更新分數。請我喝杯咖啡，支持這份更新。", "Cutoffs are updated every August from the official UAC PDFs. A coffee helps keep that going.", "p")}'
               f'<a class="bmc" href="https://www.buymeacoffee.com/{CONFIG["bmc_id"]}" rel="noopener" target="_blank"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 2v2M14 2v2M6 2v2"/><path d="M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1"/></svg>Buy me a coffee</a></div>'
               if CONFIG["bmc_id"] else "")
    ld = {"@context": "https://schema.org", "@type": "WebSite" if is_home else "WebPage",
          "name": p["title_zh"], "alternateName": p["title_en"], "url": url, "inLanguage": ["zh-TW", "en"],
          "description": p["desc_zh"]}
    sisters = " · ".join(f'<a href="{u}">{Z(zh, en)}</a>' for u, zh, en in SISTERS)
    return f"""<!DOCTYPE html>
<html lang="zh-Hant-TW" data-lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#f3f1ea" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0c1513" media="(prefers-color-scheme: dark)">
<title>{title}</title>
<meta name="description" content="{e(p["desc_zh"])} {e(p["desc_en"])}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{e(p["title_zh"])}">
<meta property="og:description" content="{e(p["desc_zh"])}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect width=%22100%22 height=%22100%22 rx=%2224%22 fill=%22%230e5a4b%22/><path d=%22M50 22 14 40l36 18 36-18z%22 fill=%22%23d9a441%22/><path d=%22M28 50v16c0 6 10 12 22 12s22-6 22-12V50L50 61z%22 fill=%22%23f3f1ea%22/></svg>">
<link rel="stylesheet" href="{prefix}assets/style.css">
<script src="{prefix}assets/site.js"></script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{adsense_head}
</head>
<body data-root="{prefix}">
<header class="site"><div class="wrap">
  <a class="brand" href="{prefix or './'}"><span class="mark" aria-hidden="true"></span>{Z("大學<em>落點</em>探索", "Admissions <em>Explorer</em>")}</a>
  <button class="lang-toggle" type="button" aria-label="切換語言 Switch language"><span class="seg-zh">中</span><span class="seg-en">EN</span></button>
</div>
<nav class="tabs"><div class="wrap">{nav}</div></nav>
</header>
<div class="wrap">
<main>
<h1>{Z(p["title_zh"], p["title_en"])}</h1>
<p class="lead">{Z(p["desc_zh"], p["desc_en"])}</p>
{p["body"]}
<div class="ad-slot"><!-- ad unit goes here once AdSense is approved --></div>
{support}
</main>
</div>
<footer class="site"><div class="wrap">
  <p><a href="{prefix}data/">{Z("資料來源與限制", "Data & limits")}</a> · <a href="{prefix}about/">{Z("關於本站", "About")}</a> · <a href="{prefix}privacy/">{Z("隱私權政策", "Privacy")}</a></p>
  <p>{Z("分數取自大學考試入學分發委員會公布的 114、115 學年度資料，僅供參考，實際以官方公告為準。", "Scores come from the University Admission Committee's 2025 and 2026 publications. For reference only; official announcements prevail.")}</p>
  <p class="sisters">{Z("更多工具：", "More tools: ")}{sisters}</p>
</div></footer>
<aside class="sheet" id="sheet" aria-label="比較清單 Compare list" hidden>
  <div class="sheet-grab" id="sheetGrab">
    <span class="handle" aria-hidden="true"></span>
    <button type="button" class="sheet-title" id="sheetToggle" aria-expanded="false">{Z("比較清單", "Compare list")} <span class="cmp-n" data-cmp-count></span></button>
    <a class="btn small" href="{prefix}compare/">{Z("開始比較", "Compare")}</a>
  </div>
  <ul class="sheet-list" id="sheetList"></ul>
</aside>
{"<script>" + p["script"] + "</script>" if p["script"] else ""}
{bmc}
</body>
</html>
"""


def main():
    write_data()
    home = dict(slug="", kind="home", title_zh="學測個人申請篩選落點", title_en="GSAT personal application screening",
                desc_zh=f"只有學測成績也能查：對照 {N_APPLY} 個系組 115 學年度個人申請第一階段的檢定與篩選最低級分，看看你可能通過哪些系組。",
                desc_en=f"GSAT scores only: check {N_APPLY} departments' 2026 personal-application thresholds and first-stage screening minimums.",
                body=APPLY_BODY, script=APPLY_JS)
    for p in [home] + PAGES:
        d = os.path.join(ROOT, p["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(layout(p))
    # the 個人申請 checker lived at /apply/ before it became the home page
    os.makedirs(os.path.join(ROOT, "apply"), exist_ok=True)
    with open(os.path.join(ROOT, "apply", "index.html"), "w", encoding="utf-8") as f:
        f.write(f'<!DOCTYPE html>\n<html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>{SITE_ZH}</title>'
                f'<link rel="canonical" href="{CONFIG["site_url"]}"><meta name="robots" content="noindex">'
                '<meta http-equiv="refresh" content="0; url=../"><script>location.replace("../" + location.search + location.hash)</script>'
                '</head><body><p><a href="../">個人申請篩選落點 / Personal application screening</a></p></body></html>\n')
    urls = [CONFIG["site_url"]] + [CONFIG["site_url"] + p["slug"] + "/" for p in PAGES]
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        f.writelines(f"  <url><loc>{u}</loc><lastmod>{DATA_CHECKED}</lastmod></url>\n" for u in urls)
        f.write("</urlset>\n")
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {CONFIG['site_url']}sitemap.xml\n")
    print("built", len(PAGES) + 1, "pages,", len(DEPTS), "departments,", len(SCHOOLS), "schools")


if __name__ == "__main__":
    main()
