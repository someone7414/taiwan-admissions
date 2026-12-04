// Shared helpers: language toggle, data loading, department rows, compare list and its draggable sheet.
(function () {
  var root = document.documentElement, saved = null;
  try { saved = localStorage.getItem("lang"); } catch (e) {}
  var lang = saved || ((navigator.language || "zh").toLowerCase().indexOf("zh") === 0 ? "zh" : "en");
  root.setAttribute("data-lang", lang);

  document.addEventListener("DOMContentLoaded", function () {
    // Translucent header: the soft edge appears only once content scrolls under it.
    var header = document.querySelector("header.site"), ticking = false;
    function edge() { ticking = false; header.classList.toggle("scrolled", window.scrollY > 4); }
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(edge); } }, { passive: true });
    edge();
    document.addEventListener("touchstart", function () {}, { passive: true }); // :active on touch-down in iOS Safari
    document.querySelector(".lang-toggle").addEventListener("click", function () {
      lang = lang === "zh" ? "en" : "zh";
      root.setAttribute("data-lang", lang);
      try { localStorage.setItem("lang", lang); } catch (e) {}
      document.dispatchEvent(new CustomEvent("langchange"));
    });
    ADM.initSheet();
    ADM.syncStars();
  });
})();

window.TW = {
  lang: function () { return document.documentElement.getAttribute("data-lang") || "zh"; },
  t: function (zh, en) { return TW.lang() === "en" ? en : zh; }
};

window.ADM = (function () {
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var SUBJ_EN = { "國": "Chinese", "英": "English", "數A": "Math A", "數B": "Math B", "社": "Social", "自": "Science",
    "數甲": "Math Adv. A", "數乙": "Math Adv. B", "物": "Physics", "化": "Chemistry", "生": "Biology",
    "歷": "History", "地": "Geography", "公": "Civics", "術": "Practical" };
  var AST = ["數甲", "數乙", "物", "化", "生", "歷", "地", "公"];
  var cache = null, waiting = [];

  function root() { return document.body.getAttribute("data-root") || ""; }
  function load(cb) {
    if (cache) return cb(cache);
    waiting.push(cb);
    if (waiting.length > 1) return;
    fetch(root() + "assets/data.json").then(function (r) { return r.json(); }).then(function (d) {
      cache = d; waiting.forEach(function (f) { f(d); }); waiting = [];
    });
  }
  function weights(s) {
    return s.split(" ").map(function (t) { var m = t.match(/^(.+?)([\d.]+)$/); return [m[1], parseFloat(m[2])]; });
  }
  function max(d) { return weights(d[3]).reduce(function (a, w) { return a + 60 * w[1]; }, 0); }
  function f(x) { return x == null ? "—" : Number(x).toFixed(2); }
  function chg(d) { return d[5] == null || d[7] == null || !d[9] ? -1 : Math.abs(d[5] - d[7]); }
  function delta(d) {
    if (d[5] == null || d[7] == null) return "";
    if (!d[9]) return '<span class="delta flat" title="' + TW.t("114 年採計科目或加權不同，不能直接比較", "2025 used different subjects or weights") + '">' + TW.t("採計不同", "new weights") + "</span>";
    var x = d[5] - d[7];
    if (Math.abs(x) < 0.005) return '<span class="delta flat">±0</span>';
    return '<span class="delta ' + (x > 0 ? "up" : "down") + '" title="' + TW.t("相較 114 年", "vs 2025") + '">' + (x > 0 ? "▲" : "▼") + Math.abs(x).toFixed(2) + "</span>";
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  // One department row; `you` adds the personal verdict.
  function row(D, d, you) {
    var s = D.schools[d[1]];
    var ws = weights(d[3]).map(function (w) { return '<span class="w" title="' + (SUBJ_EN[w[0]] || "") + '">' + w[0] + "<small>×" + w[1] + "</small></span>"; }).join("");
    var cut = d[5] == null
      ? '<span class="muted">' + TW.t("無人錄取", "No one admitted") + "</span>"
      : '<strong class="num">' + f(d[5]) + '</strong><span class="of">/ ' + max(d) + "</span>";
    var mine = "";
    if (you) {
      mine = '<div class="mine"><span class="pill ' + you.v + '">' + TW.t(you.label[0], you.label[1]) + "</span>" +
        '<span class="num">' + you.tot.toFixed(2) + '</span><span class="gap ' + (you.m >= 0 ? "up" : "down") + '">' +
        (you.m >= 0 ? "+" : "−") + Math.abs(you.tot - d[5]).toFixed(2) + "</span>" +
        (you.est ? '<span class="est" title="' + TW.t("含估算的學測 60 級分", "Includes estimated GSAT 60-point scores") + '">' + TW.t("估", "est.") + "</span>" : "") + "</div>";
    }
    return '<li class="dept' + (you ? " v-" + you.v : "") + '">' +
      '<div class="d-main"><a class="d-school" href="' + root() + "school/" + s[2] + '/">' + esc(s[0]) + "</a>" +
      '<span class="d-name">' + esc(d[2]) + "</span>" +
      '<div class="ws">' + ws + "</div></div>" +
      '<div class="d-score"><span class="lbl">' + TW.t("115 最低", "2026 cutoff") + "</span>" + cut +
      '<span class="prev">' + TW.t("114：", "2025: ") + f(d[7]) + " " + delta(d) + "</span></div>" +
      mine +
      '<button type="button" class="star" data-star="' + d[0] + '" aria-label="' + TW.t("加入比較", "Add to compare") + '">☆</button></li>';
  }

  // ---- compare list (max 4), persisted in localStorage
  var cmp = {
    get: function () { try { return JSON.parse(localStorage.getItem("adm-cmp") || "[]"); } catch (e) { return []; } },
    set: function (a) { try { localStorage.setItem("adm-cmp", JSON.stringify(a.slice(0, 4))); } catch (e) {} document.dispatchEvent(new CustomEvent("cmpchange")); },
    toggle: function (c) {
      var a = cmp.get(), i = a.indexOf(c);
      if (i >= 0) a.splice(i, 1);
      else { if (a.length >= 4) { toast(TW.t("最多比較 4 個系組", "You can compare up to 4")); return false; } a.push(c); }
      cmp.set(a); return true;
    }
  };
  var cmpA = {
    get: function () { try { return JSON.parse(localStorage.getItem("adm-cmp-a") || "[]"); } catch (e) { return []; } },
    set: function (a) { try { localStorage.setItem("adm-cmp-a", JSON.stringify(a.slice(0, 4))); } catch (e) {} document.dispatchEvent(new CustomEvent("cmpchange")); },
    toggle: function (c) {
      var a = cmpA.get(), i = a.indexOf(c);
      if (i >= 0) a.splice(i, 1);
      else { if (a.length >= 4) { toast(TW.t("個人申請最多比較 4 個系組", "You can compare up to 4 applications")); return false; } a.push(c); }
      cmpA.set(a); return true;
    }
  };
  var cacheA = null, waitA = [];
  function loadA(cb) {
    if (cacheA) return cb(cacheA);
    waitA.push(cb);
    if (waitA.length > 1) return;
    fetch(root() + "assets/apply.json").then(function (r) { return r.json(); }).then(function (d) {
      cacheA = d; waitA.forEach(function (f) { f(d); }); waitA = [];
    });
  }
  function syncStars() {
    var a = cmp.get();
    Array.prototype.forEach.call(document.querySelectorAll("[data-star]"), function (b) {
      var on = a.indexOf(b.getAttribute("data-star")) >= 0;
      b.classList.toggle("on", on); b.textContent = on ? "★" : "☆"; b.setAttribute("aria-pressed", on);
    });
    var b2 = cmpA.get();
    Array.prototype.forEach.call(document.querySelectorAll("[data-astar]"), function (b) {
      var on = b2.indexOf(b.getAttribute("data-astar")) >= 0;
      b.classList.toggle("on", on); b.textContent = on ? "★" : "☆"; b.setAttribute("aria-pressed", on);
    });
    var n = a.length + b2.length;
    Array.prototype.forEach.call(document.querySelectorAll("[data-cmp-count]"), function (x) { x.textContent = n ? n : ""; });
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-star],[data-astar]");
    if (!b) return;
    if (b.hasAttribute("data-astar")) cmpA.toggle(b.getAttribute("data-astar")); else cmp.toggle(b.getAttribute("data-star"));
  });
  document.addEventListener("cmpchange", function () { syncStars(); renderSheet(true); });
  document.addEventListener("langchange", function () { renderSheet(false); });

  function toast(msg) {
    var t = document.createElement("div"); t.className = "toast"; t.textContent = msg; document.body.appendChild(t);
    requestAnimationFrame(function () { t.classList.add("in"); });
    setTimeout(function () { t.classList.remove("in"); setTimeout(function () { t.remove(); }, 300); }, 1800);
  }

  // ---- spring (Apple's damping ratio + response), animates from the current value with a starting velocity
  function spring(from, to, v0, opt, step, done) {
    var k = Math.pow(2 * Math.PI / opt.response, 2), c = 4 * Math.PI * opt.damping / opt.response;
    var x = from, v = v0, last = performance.now(), id;
    function frame(now) {
      var dt = Math.min(0.064, (now - last) / 1000); last = now;
      for (var i = 0; i < 4; i++) { var h = dt / 4, a = -k * (x - to) - c * v; v += a * h; x += v * h; }
      if (Math.abs(x - to) < 0.3 && Math.abs(v) < 8) { step(to); if (done) done(); return; }
      step(x); id = requestAnimationFrame(frame);
    }
    id = requestAnimationFrame(frame);
    return function () { cancelAnimationFrame(id); };
  }
  function project(v, d) { d = d || 0.99; return (v / 1000) * d / (1 - d); }
  function rubber(over, dim) { var c = 0.55; return (over * dim * c) / (dim + c * Math.abs(over)); }

  // ---- compare sheet: drag 1:1, flick with momentum, rubber-band past the ends, interruptible at any time
  var sheet, list, y = 0, closedY = 0, stop = null, open = false, shown = false;
  function setY(v) { y = v; sheet.style.transform = "translate3d(0," + v + "px,0)"; }
  function measure() { closedY = Math.max(0, sheet.offsetHeight - document.getElementById("sheetGrab").offsetHeight); }
  function animateTo(target, v0, bouncy) {
    if (stop) stop();
    open = target === 0;
    document.getElementById("sheetToggle").setAttribute("aria-expanded", open);
    if (reduce) { setY(target); return; }
    stop = spring(y, target, v0 || 0, { damping: bouncy ? 0.8 : 1, response: bouncy ? 0.3 : 0.38 }, setY, function () { stop = null; });
  }
  function renderSheet(animate) {
    if (!sheet) return;
    var ids = cmp.get(), aids = cmpA.get(), want = ids.length + aids.length > 0 && !/\/compare\/$/.test(location.pathname);
    load(function (D) { (aids.length ? loadA : function (cb) { cb(null); })(function (A) {
      list.innerHTML = ids.map(function (c) {
        var d = D.d.find(function (x) { return x[0] === c; }); if (!d) return "";
        return '<li><span><b>' + esc(D.schools[d[1]][0]) + "</b> " + esc(d[2]) + '</span><span class="num">' + f(d[5]) + '</span><button type="button" class="star on" data-star="' + c + '" aria-label="' + TW.t("移除", "Remove") + '">★</button></li>';
      }).join("") + (A ? aids.map(function (c) {
        var d = A.d.find(function (x) { return x[0] + (x[3] || "") === c; }); if (!d) return "";
        return '<li><span><b>' + esc(A.schools[d[1]][0]) + "</b> " + esc(d[2]) + (d[3] ? " (" + d[3] + ")" : "") + ' <small class="muted">' + TW.t("個人申請", "Application") + '</small></span><span class="num">' + (d[7][0] ? d[7][0][0] + " " + d[7][0][1] : "—") + '</span><button type="button" class="star on" data-astar="' + c + '" aria-label="' + TW.t("移除", "Remove") + '">★</button></li>';
      }).join("") : "");
      measure();
      if (want && !shown) { // enter from below, along the same path it leaves by
        shown = true; sheet.hidden = false; measure();
        setY(sheet.offsetHeight + 24); animateTo(closedY, 0, false);
      } else if (!want && shown) {
        shown = false; if (stop) stop();
        if (reduce) { sheet.hidden = true; return; }
        stop = spring(y, sheet.offsetHeight + 24, 0, { damping: 1, response: 0.32 }, setY, function () { sheet.hidden = true; });
      } else if (shown) animateTo(open ? 0 : closedY, 0, false); // retarget from wherever it is now
      if (shown && animate && !open) { sheet.classList.remove("nudge"); void sheet.offsetWidth; sheet.classList.add("nudge"); }
    }); });
  }
  function initSheet() {
    sheet = document.getElementById("sheet"); list = document.getElementById("sheetList");
    if (!sheet) return;
    var grab = document.getElementById("sheetGrab"), startY = 0, startPos = 0, hist = [], dragging = false, moved = false;
    grab.addEventListener("pointerdown", function (e) {
      if (e.target.closest("a")) return;
      if (stop) { stop(); stop = null; } // grab it mid-flight: continue from where it is on screen
      dragging = true; moved = false; startY = e.clientY; startPos = y; hist = [[e.timeStamp, e.clientY]];
      grab.setPointerCapture(e.pointerId); sheet.classList.add("dragging");
    });
    grab.addEventListener("pointermove", function (e) {
      if (!dragging) return;
      var dy = e.clientY - startY;
      if (!moved && Math.abs(dy) < 6) return;
      moved = true;
      var p = startPos + dy;
      if (p < 0) p = rubber(p, sheet.offsetHeight);
      else if (p > closedY) p = closedY + rubber(p - closedY, sheet.offsetHeight);
      setY(p);
      hist.push([e.timeStamp, e.clientY]); if (hist.length > 5) hist.shift();
    });
    function end(e) {
      if (!dragging) return;
      dragging = false; sheet.classList.remove("dragging");
      if (!moved) { if (!e.target.closest("button.star")) animateTo(open ? closedY : 0, 0, false); return; }
      var a = hist[0], b = hist[hist.length - 1], dt = (b[0] - a[0]) / 1000, v = dt > 0 ? (b[1] - a[1]) / dt : 0;
      var landing = y + project(v), target = Math.abs(landing - 0) < Math.abs(landing - closedY) ? 0 : closedY;
      animateTo(target, v, Math.abs(v) > 300);
    }
    grab.addEventListener("pointerup", end);
    grab.addEventListener("pointercancel", end);
    document.getElementById("sheetToggle").addEventListener("click", function (e) { if (e.detail === 0) animateTo(open ? closedY : 0, 0, false); }); // keyboard
    document.getElementById("sheetToggle").addEventListener("keydown", function (e) { if (e.key === "Escape" && open) animateTo(closedY, 0, false); });
    window.addEventListener("resize", function () { if (shown) { measure(); setY(open ? 0 : closedY); } });
    renderSheet(false);
  }

  // segmented control: the selected thumb slides to the chosen segment
  function segMove(seg) {
    if (!seg) return;
    var on = seg.querySelector('[aria-selected="true"]');
    if (!on) return;
    seg.style.setProperty("--thumb-x", on.offsetLeft + "px");
    seg.style.setProperty("--thumb-w", on.offsetWidth + "px");
  }
  document.addEventListener("langchange", function () { Array.prototype.forEach.call(document.querySelectorAll(".seg"), segMove); });

  // field-of-study chips; the selection lives in ?f= and is shared across pages
  function fsel(G) {
    var p = new URLSearchParams(location.search).get("f"), keys;
    if (p != null) keys = p.split(",").filter(Boolean);
    else { try { keys = JSON.parse(localStorage.getItem("adm-f") || "[]"); } catch (e) { keys = []; } }
    var m = 0; G.forEach(function (g, i) { if (keys.indexOf(g[0]) >= 0) m |= 1 << i; }); return m;
  }
  function chips(el, G, cb) {
    var mask = fsel(G);
    function paint() {
      el.innerHTML = '<button type="button" class="chip" data-i="-1" aria-pressed="' + !mask + '">' + TW.t("全部領域", "All fields") + "</button>" +
        G.map(function (g, i) { return '<button type="button" class="chip" data-i="' + i + '" aria-pressed="' + !!(mask & (1 << i)) + '">' + TW.t(g[1], g[2]) + "</button>"; }).join("");
    }
    function save() {
      var keys = G.filter(function (g, i) { return mask & (1 << i); }).map(function (g) { return g[0]; });
      try { localStorage.setItem("adm-f", JSON.stringify(keys)); } catch (e) {}
      var u = new URLSearchParams(location.search);
      if (keys.length) u.set("f", keys.join(",")); else u.delete("f");
      var qs = u.toString(); history.replaceState(null, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
    }
    el.addEventListener("click", function (e) {
      var b = e.target.closest(".chip"); if (!b) return;
      var i = +b.dataset.i; mask = i < 0 ? 0 : mask ^ (1 << i);
      save(); paint(); cb(mask);
    });
    document.addEventListener("langchange", paint);
    paint(); if (mask) save();
    return function () { return mask; };
  }

  return { load: load, loadA: loadA, cmpA: cmpA, chips: chips, weights: weights, max: max, f: f, chg: chg, delta: delta, row: row, cmp: cmp,
    syncStars: syncStars, initSheet: initSheet, segMove: segMove, SUBJ_EN: SUBJ_EN, AST: AST };
})();
