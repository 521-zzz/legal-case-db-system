/* 纯前端 SVG 数据可视化与交互，无外部依赖，数据由后端真实查询注入 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  function E(tag, attrs, txt) {
    const e = document.createElementNS(NS, tag);
    for (const k in (attrs || {})) e.setAttribute(k, attrs[k]);
    if (txt !== undefined) e.textContent = txt;
    return e;
  }
  function svg(w, h) {
    return E("svg", { width: "100%", height: h, viewBox: `0 0 ${w} ${h}` });
  }
  function txt(x, y, s, opt) {
    return E("text", Object.assign({ x, y, fill: "#8ba0ba", "font-size": 10.5, "font-family": "Microsoft YaHei" }, opt || {}), s);
  }
  function hit(el, kind, label, tip) {
    el.setAttribute("class", "chart-hit");
    el.setAttribute("data-kind", kind);
    el.setAttribute("data-label", label);
    el.setAttribute("data-tip", tip);
    return el;
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
  }
  function isStatic() {
    return location.pathname.endsWith(".html") || window.__STATIC_SITE__ === true;
  }
  function pageUrl(path, params) {
    const qs = Object.keys(params).map(k => encodeURIComponent(k) + "=" + encodeURIComponent(params[k])).join("&");
    if (isStatic()) {
      return path.replace(/^\//, "").replace(/\/?$/, ".html") + (qs ? "?" + qs : "");
    }
    return path + (qs ? "?" + qs : "");
  }

  /* 全局悬停提示与点击下钻（事件委托，重绘图表不会重复绑定） */
  function tipEl() {
    let t = document.getElementById("chartTip");
    if (!t) {
      t = document.createElement("div");
      t.id = "chartTip";
      t.className = "chart-tip";
      document.body.appendChild(t);
    }
    return t;
  }
  document.addEventListener("mouseover", function (e) {
    const el = e.target.closest && e.target.closest(".chart-hit");
    if (!el) return;
    const t = tipEl();
    t.innerHTML = el.getAttribute("data-tip") || "";
    t.style.display = "block";
  });
  document.addEventListener("mousemove", function (e) {
    const el = e.target.closest && e.target.closest(".chart-hit");
    const t = tipEl();
    if (!el) { t.style.display = "none"; return; }
    t.style.left = Math.min(window.innerWidth - 230, e.clientX + 14) + "px";
    t.style.top = Math.max(8, e.clientY - 42) + "px";
  });
  document.addEventListener("mouseout", function (e) {
    const el = e.target.closest && e.target.closest(".chart-hit");
    if (el) tipEl().style.display = "none";
  });
  document.addEventListener("click", function (e) {
    const el = e.target.closest && e.target.closest(".chart-hit");
    if (el) window.__CHART_CLICK__(el.getAttribute("data-kind"), el.getAttribute("data-label"));
  });

  /* 蓝绿渐变面积曲线图：按季度立案/结案趋势 */
  window.renderArea = function (id, data) {
    const el = document.getElementById(id); if (!el || !data || !data.length) return;
    const W = 720, H = 240, L = 42, R = 16, T = 18, B = 30;
    const s = svg(W, H), pw = W - L - R, ph = H - T - B;
    const defs = E("defs");
    const g1 = E("linearGradient", { id: "gBlue", x1: "0", y1: "0", x2: "0", y2: "1" });
    g1.appendChild(E("stop", { offset: "0%", "stop-color": "#4da3ff", "stop-opacity": ".55" }));
    g1.appendChild(E("stop", { offset: "100%", "stop-color": "#4da3ff", "stop-opacity": ".02" }));
    const g2 = E("linearGradient", { id: "gGreen", x1: "0", y1: "0", x2: "0", y2: "1" });
    g2.appendChild(E("stop", { offset: "0%", "stop-color": "#2ecfa6", "stop-opacity": ".45" }));
    g2.appendChild(E("stop", { offset: "100%", "stop-color": "#2ecfa6", "stop-opacity": ".02" }));
    defs.appendChild(g1); defs.appendChild(g2); s.appendChild(defs);
    const max = Math.max(4, ...data.map(d => Math.max(d.filing, d.closing))) + 1;
    for (let i = 0; i <= 4; i++) {
      const y = T + ph * i / 4;
      s.appendChild(E("line", { x1: L, y1: y, x2: W - R, y2: y, stroke: "#edf2f8", "stroke-width": 1 }));
      s.appendChild(txt(L - 8, y + 3, Math.round(max * (4 - i) / 4), { "text-anchor": "end" }));
    }
    const xs = data.map((_, i) => L + pw * i / Math.max(1, data.length - 1));
    const yOf = v => T + ph - ph * v / max;
    function smooth(vals) {
      const pts = xs.map((x, i) => [x, yOf(vals[i])]);
      let d = `M${pts[0][0]},${pts[0][1]}`;
      for (let i = 0; i < pts.length - 1; i++) {
        const xc = (pts[i][0] + pts[i + 1][0]) / 2;
        d += ` C${xc},${pts[i][1]} ${xc},${pts[i + 1][1]} ${pts[i + 1][0]},${pts[i + 1][1]}`;
      }
      return d;
    }
    const a1 = smooth(data.map(d => d.filing)), a2 = smooth(data.map(d => d.closing));
    s.appendChild(E("path", { d: a1 + ` L${xs[xs.length - 1]},${T + ph} L${xs[0]},${T + ph} Z`, fill: "url(#gBlue)" }));
    s.appendChild(E("path", { d: a2 + ` L${xs[xs.length - 1]},${T + ph} L${xs[0]},${T + ph} Z`, fill: "url(#gGreen)" }));
    s.appendChild(E("path", { d: a1, fill: "none", stroke: "#2b7de9", "stroke-width": 2.2 }));
    s.appendChild(E("path", { d: a2, fill: "none", stroke: "#1cb98a", "stroke-width": 2 }));
    const step = pw / Math.max(1, data.length - 1);
    xs.forEach((x, i) => {
      s.appendChild(txt(x, H - 8, data[i].month, { "text-anchor": "middle" }));
      const tip = `<b>${data[i].month}</b><br>立案 ${data[i].filing} 件　·　结案 ${data[i].closing} 件`;
      const x0 = Math.max(L, x - step / 2), x1 = Math.min(W - R, x + step / 2);
      s.appendChild(hit(E("rect", { x: x0, y: T, width: x1 - x0, height: ph, fill: "transparent" }),
        "area", data[i].month, tip));
    });
    xs.forEach((x, i) => {
      const yC = yOf(data[i].closing);
      s.appendChild(hit(E("circle", { cx: x, cy: yC, r: 9, fill: "transparent" }),
        "area", data[i].month, `<b>${data[i].month}</b><br>结案 ${data[i].closing} 件`));
    });
    xs.forEach((x, i) => {
      const yF = yOf(data[i].filing);
      s.appendChild(E("circle", { cx: x, cy: yF, r: 3, fill: "#fff", stroke: "#2b7de9", "stroke-width": 1.8 }));
      s.appendChild(hit(E("circle", { cx: x, cy: yF, r: 9, fill: "transparent" }),
        "area", data[i].month, `<b>${data[i].month}</b><br>立案 ${data[i].filing} 件`));
    });
    el.innerHTML = ""; el.appendChild(s);
  };

  /* 环形图与饼图：带颜色图例对应、悬停数值与点击下钻 */
  function donutOrPie(id, data, donut, kind) {
    const el = document.getElementById(id); if (!el || !data || !data.length) return;
    const W = 280, H = 210, cx = 130, cy = 104, r = 72, ir = donut ? 45 : 0;
    const cols = ["#2b7de9", "#38c9a5", "#8a74e8", "#f2b13c", "#ef6b7d", "#5bc0eb"];
    const s = svg(W, H), total = data.reduce((a, b) => a + Number(b.value || 0), 0) || 1;
    let ang = -Math.PI / 2;
    const pt = (a, rr) => [cx + rr * Math.cos(a), cy + rr * Math.sin(a)];
    data.forEach((d, i) => {
      const sweep = 2 * Math.PI * Number(d.value || 0) / total, end = ang + sweep;
      let path;
      if (sweep >= 2 * Math.PI - 1e-6) {
        path = `M${cx - r},${cy} A${r},${r} 0 1,1 ${cx + r},${cy} A${r},${r} 0 1,1 ${cx - r},${cy} Z`;
      } else {
        const [x1, y1] = pt(ang, r), [x2, y2] = pt(end, r);
        if (donut) {
          const [x3, y3] = pt(end, ir), [x4, y4] = pt(ang, ir);
          path = `M${x1},${y1} A${r},${r} 0 ${sweep > Math.PI ? 1 : 0},1 ${x2},${y2} L${x3},${y3} A${ir},${ir} 0 ${sweep > Math.PI ? 1 : 0},0 ${x4},${y4} Z`;
        } else {
          path = `M${cx},${cy} L${x1},${y1} A${r},${r} 0 ${sweep > Math.PI ? 1 : 0},1 ${x2},${y2} Z`;
        }
      }
      const col = cols[i % cols.length];
      const pct = Math.round(100 * Number(d.value || 0) / total);
      s.appendChild(hit(E("path", { d: path, fill: col, stroke: "#fff", "stroke-width": 1.5 }),
        kind, d.label, `<i style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${col};margin-right:5px"></i><b>${esc(d.label)}</b><br>${d.value} 件 · 占比 ${pct}%<br><span style="color:#9fc4f5">点击查看对应案件</span>`));
      const [lx, ly] = pt(ang + sweep / 2, r + 16);
      s.appendChild(txt(lx, ly + 3, pct + "%", { "text-anchor": "middle", "font-size": 9.5, fill: "#647b96" }));
      ang = end;
    });
    if (donut) {
      s.appendChild(txt(cx, cy + 4, total, { "text-anchor": "middle", "font-size": 22, "font-weight": 700, fill: "#1d3557" }));
      s.appendChild(txt(cx, cy + 20, "案件总数", { "text-anchor": "middle", "font-size": 10 }));
    }
    el.innerHTML = ""; el.appendChild(s);
  }
  window.renderDonut = (id, data) => donutOrPie(id, data, true, "court");
  window.renderPie = (id, data) => donutOrPie(id, data, false, "status");

  /* 雷达图：罪名分布，可点击查看该罪名案件 */
  window.renderRadar = function (id, data) {
    const el = document.getElementById(id); if (!el || !data || !data.length) return;
    const W = 300, H = 215, cx = 150, cy = 108, r = 68, n = data.length;
    const s = svg(W, H), max = Math.max(4, ...data.map(d => d.value));
    const P = (i, rr) => {
      const a = -Math.PI / 2 + 2 * Math.PI * i / n;
      return [cx + rr * Math.cos(a), cy + rr * Math.sin(a)];
    };
    [0.25, 0.5, 0.75, 1].forEach(f => {
      const pts = data.map((_, i) => P(i, r * f).join(",")).join(" ");
      s.appendChild(E("polygon", { points: pts, fill: "none", stroke: "#e8eef7", "stroke-width": 1 }));
    });
    data.forEach((d, i) => {
      const [x, y] = P(i, r);
      s.appendChild(E("line", { x1: cx, y1: cy, x2: x, y2: y, stroke: "#e8eef7" }));
      const [lx, ly] = P(i, r + 20);
      s.appendChild(hit(E("text", { x: lx, y: ly + 3, fill: "#647b96", "font-size": 10,
        "text-anchor": "middle", "font-family": "Microsoft YaHei" }, d.label),
        "crime", d.label, `<b>${esc(d.label)}</b><br>${d.value} 件<br><span style="color:#9fc4f5">点击查看该罪名案件</span>`));
    });
    const pts = data.map((d, i) => P(i, r * d.value / max).join(",")).join(" ");
    s.appendChild(E("polygon", { points: pts, fill: "#38bdf8", "fill-opacity": ".45", stroke: "#2b7de9", "stroke-width": 2 }));
    data.forEach((d, i) => {
      const [x, y] = P(i, r * d.value / max);
      s.appendChild(E("circle", { cx: x, cy: y, r: 3, fill: "#2b7de9" }));
      s.appendChild(hit(E("circle", { cx: x, cy: y, r: 11, fill: "transparent" }),
        "crime", d.label, `<b>${esc(d.label)}</b><br>${d.value} 件<br><span style="color:#9fc4f5">点击查看该罪名案件</span>`));
    });
    el.innerHTML = ""; el.appendChild(s);
  };

  /* 折柱组合图：各法院结案量与结案率 */
  window.renderCombo = function (id, data) {
    const el = document.getElementById(id); if (!el || !data || !data.length) return;
    const W = 440, H = 215, L = 30, R = 16, T = 18, B = 44;
    const s = svg(W, H), pw = W - L - R, ph = H - T - B;
    const max = Math.max(4, ...data.map(d => Math.max(d.total, d.closed))) + 1;
    for (let i = 0; i <= 4; i++) {
      const y = T + ph * i / 4;
      s.appendChild(E("line", { x1: L, y1: y, x2: W - R, y2: y, stroke: "#edf2f8" }));
      s.appendChild(txt(L - 6, y + 3, Math.round(max * (4 - i) / 4), { "text-anchor": "end" }));
    }
    const step = pw / data.length, bw = Math.min(24, step * 0.3);
    let d = "";
    data.forEach((row, i) => {
      const x = L + step * (i + 0.5);
      const h1 = ph * row.total / max, h2 = ph * row.closed / max;
      const tip = `<b>${esc(row.label)}</b><br>案件总数 ${row.total} 件 · 已结案 ${row.closed} 件<br>结案率 ${row.rate}%<br><span style="color:#9fc4f5">点击查看该法院案件</span>`;
      s.appendChild(hit(E("rect", { x: x - bw - 2, y: T + ph - h1, width: bw, height: h1, rx: 3, fill: "#7cb7ff" }), "court", row.label, tip));
      s.appendChild(hit(E("rect", { x: x + 2, y: T + ph - h2, width: bw, height: h2, rx: 3, fill: "#2b7de9" }), "court", row.label, tip));
      const short = row.label.replace("人民法院", "").replace("市", "").slice(0, 8);
      s.appendChild(txt(x, H - 24, short, { "text-anchor": "middle", "font-size": 9.5 }));
      s.appendChild(txt(x, H - 11, row.rate + "%", { "text-anchor": "middle", "font-size": 9.5, fill: "#1cb98a" }));
      d += (i === 0 ? "M" : " L") + `${x},${T + ph - ph * row.rate / 100}`;
    });
    s.appendChild(E("path", { d, fill: "none", stroke: "#f2b13c", "stroke-width": 2 }));
    data.forEach((row, i) => {
      const x = L + step * (i + 0.5), y = T + ph - ph * row.rate / 100;
      const tip = `<b>${esc(row.label)}</b><br>结案率 ${row.rate}%<br><span style="color:#9fc4f5">点击查看该法院案件</span>`;
      s.appendChild(E("circle", { cx: x, cy: y, r: 3.5, fill: "#fff", stroke: "#f2b13c", "stroke-width": 2 }));
      s.appendChild(hit(E("circle", { cx: x, cy: y, r: 8, fill: "transparent" }), "court", row.label, tip));
    });
    el.innerHTML = ""; el.appendChild(s);
  };

  /* 罪名下钻：在仪表盘内即时列出该罪名对应案件 */
  function drillCrime(label, D) {
    const panel = document.getElementById("crimeDrill");
    const list = (D && D.crimeCases) || [];
    const rows = list.filter(c => (c.crimes || "").indexOf(label) >= 0);
    if (!panel) { location.href = pageUrl("/cases", { crime: label }); return; }
    const badge = { "结案": "b-closed", "办理": "b-doing", "指派": "b-assign", "受理": "b-accept" };
    const hrefCase = cid => isStatic() ? "case-detail-" + cid + ".html" : "/case/" + cid;
    const trs = rows.map(c => `<tr data-handler="${esc(c.handler_name)}" data-status="${esc(c.status)}"><td class="num">${c.case_id}</td>`
      + `<td><a href="${hrefCase(c.case_id)}"><b>${esc(c.case_name)}</b></a></td><td>${esc(c.court_name)}</td>`
      + `<td><span class="badge ${badge[c.status] || "b-accept"}">${esc(c.status)}</span></td>`
      + `<td>${esc(c.handler_name)}</td><td class="num">${String(c.filing_date).slice(0, 10)}</td></tr>`).join("");
    document.getElementById("drillTitle").textContent = `罪名下钻：${label}（共 ${rows.length} 件）`;
    const more = document.getElementById("drillMore");
    if (more) more.href = pageUrl("/cases", { crime: label });
    document.getElementById("drillBody").innerHTML = rows.length
      ? `<table class="drill-list"><thead><tr><th>编号</th><th>案件名称</th><th>审理法院</th><th>办理状态</th><th>承办法官</th><th>立案日期</th></tr></thead><tbody>${trs}</tbody></table>`
      : `<div class="notice-d">当前账号可见范围内暂无「${esc(label)}」案件</div>`;
    panel.style.display = "";
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
    if (window.__APPLY_VISIBILITY__) window.__APPLY_VISIBILITY__();
  }

  window.__CHART_CLICK__ = function (kind, label) {
    if (!label) return;
    if (kind === "crime") { drillCrime(label, window.__DATA__); return; }
    if (kind === "court") { location.href = pageUrl("/cases", { court: label }); return; }
    if (kind === "status") { location.href = pageUrl("/cases", { status: label }); return; }
  };

  window.bootCharts = function (D) {
    window.__DATA__ = D;
    if (!D) return;
    if (D.area) renderArea("chart-area", D.area);
    if (D.donut) renderDonut("chart-donut", D.donut);
    if (D.radar) renderRadar("chart-radar", D.radar);
    if (D.pie) renderPie("chart-pie", D.pie);
    if (D.combo) renderCombo("chart-combo", D.combo);
  };

  /* 类案检索：罪名联想下拉 */
  window.bootSearch = function (catalog) {
    const input = document.getElementById("crimeInput");
    const box = document.getElementById("crimeSuggest");
    const arts = document.getElementById("articlesInput");
    const kws = document.getElementById("keywordsInput");
    const kwBox = document.getElementById("kwSuggest");
    const form = document.getElementById("searchForm");
    const list = catalog || (window.__DATA__ && window.__DATA__.catalog) || [];
    if (!list.length) return;
    function fill(c) {
      if (input) input.value = c.crime;
      if (arts) arts.value = c.articles;
      if (kws) kws.value = c.keywords;
      if (box) box.classList.remove("show");
    }
    if (input && box) {
      input.addEventListener("input", function () {
        const v = input.value.trim().replace(/[罪案]/g, "");
        const matches = list.filter(c => !v || c.crime.indexOf(v) >= 0 || c.crime.replace("罪", "").indexOf(v) >= 0);
        box.innerHTML = matches.map((c, i) => `<div class="suggest-item" data-i="${i}"><b>${esc(c.crime)}</b></div>`).join("")
          || '<div class="suggest-item" style="color:#9aabc0">库中无此罪名，请检查输入或改用条款号、关键词检索</div>';
        box.classList.add("show");
        const items = box.querySelectorAll(".suggest-item[data-i]");
        items.forEach(it => it.addEventListener("click", function () { fill(matches[Number(it.getAttribute("data-i"))]); }));
      });
      input.addEventListener("focus", function () { input.dispatchEvent(new Event("input")); });
    }
    // 案情关键词联想：一条只显示一个词条，避免逗号分隔的多词串
    if (kws && kwBox) {
      const words = [];
      list.forEach(function (c) {
        String(c.keywords || "").split(/[,，、;；\s]+/).forEach(function (w) {
          w = w.trim();
          if (w && words.indexOf(w) < 0) words.push(w);
        });
      });
      kws.addEventListener("input", function () {
        const v = kws.value.trim();
        const matches = words.filter(function (w) { return !v || w.indexOf(v) >= 0; }).slice(0, 12);
        kwBox.innerHTML = matches.map(function (w, i) {
          return '<div class="suggest-item" data-i="' + i + '"><b>' + esc(w) + '</b></div>';
        }).join("") || '<div class="suggest-item" style="color:#9aabc0">词库中无此关键词</div>';
        kwBox.classList.add("show");
        kwBox.querySelectorAll(".suggest-item[data-i]").forEach(function (it) {
          it.addEventListener("click", function () {
            kws.value = matches[Number(it.getAttribute("data-i"))];
            kwBox.classList.remove("show");
          });
        });
      });
      kws.addEventListener("focus", function () { kws.dispatchEvent(new Event("input")); });
    }
    document.addEventListener("click", function (e) {
      if (box && !e.target.closest(".crime-wrap")) box.classList.remove("show");
      if (kwBox && !e.target.closest(".kw-wrap")) kwBox.classList.remove("show");
    });
    const reset = document.getElementById("resetSearch");
    if (reset) reset.addEventListener("click", function () {
      if (input) input.value = "";
      if (arts) arts.value = "";
      if (kws) kws.value = "";
    });
    const onlyCrime = document.getElementById("onlyCrimeBtn");
    if (onlyCrime) onlyCrime.addEventListener("click", function () {
      if (arts) arts.value = "";
      if (kws) kws.value = "";
      if (form) form.submit();
    });
  };
})();
