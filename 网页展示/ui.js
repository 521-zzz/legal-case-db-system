/* 纯前端 SVG 数据可视化，无外部依赖，数据由后端真实查询注入 */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  function E(tag, attrs, txt) {
    const e = document.createElementNS(NS, tag);
    for (const k in (attrs || {})) e.setAttribute(k, attrs[k]);
    if (txt !== undefined) e.textContent = txt;
    return e;
  }
  function svg(w, h) {
    const s = E("svg", { width: "100%", height: h, viewBox: `0 0 ${w} ${h}` });
    return s;
  }
  function txt(x, y, s, opt) {
    return E("text", Object.assign({ x, y, fill: "#8ba0ba", "font-size": 10.5, "font-family": "Microsoft YaHei" }, opt || {}), s);
  }
  /* 蓝绿渐变面积曲线图：按月立案/结案趋势 */
  window.renderArea = function (id, data) {
    const el = document.getElementById(id); if (!el) return;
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
    function curve(vals) {
      return "M" + xs.map((x, i) => `${x},${yOf(vals[i])}`).join(" L");
    }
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
    xs.forEach((x, i) => {
      s.appendChild(txt(x, H - 8, data[i].month, { "text-anchor": "middle" }));
      s.appendChild(E("circle", { cx: x, cy: yOf(data[i].filing), r: 3, fill: "#fff", stroke: "#2b7de9", "stroke-width": 1.8 }));
    });
    el.appendChild(s);
  };
  /* 环形图与饼图 */
  function donutOrPie(id, data, donut) {
    const el = document.getElementById(id); if (!el) return;
    const W = 280, H = 210, cx = 130, cy = 104, r = 72, ir = donut ? 45 : 0;
    const cols = ["#2b7de9", "#38c9a5", "#8a74e8", "#f2b13c", "#ef6b7d", "#5bc0eb"];
    const s = svg(W, H), total = data.reduce((a, b) => a + b.value, 0) || 1;
    let ang = -Math.PI / 2;
    const pt = (a, rr) => [cx + rr * Math.cos(a), cy + rr * Math.sin(a)];
    data.forEach((d, i) => {
      const sweep = 2 * Math.PI * d.value / total, end = ang + sweep;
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
      s.appendChild(E("path", { d: path, fill: cols[i % cols.length], stroke: "#fff", "stroke-width": 1.5 }));
      ang = end;
    });
    if (donut) {
      s.appendChild(txt(cx, cy + 4, total, { "text-anchor": "middle", "font-size": 22, "font-weight": 700, fill: "#1d3557" }));
      s.appendChild(txt(cx, cy + 20, "案件总数", { "text-anchor": "middle", "font-size": 10 }));
    }
    el.appendChild(s);
  }
  window.renderDonut = (id, data) => donutOrPie(id, data, true);
  window.renderPie = (id, data) => donutOrPie(id, data, false);
  /* 雷达图 */
  window.renderRadar = function (id, data) {
    const el = document.getElementById(id); if (!el) return;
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
    data.forEach((_, i) => {
      const [x, y] = P(i, r);
      s.appendChild(E("line", { x1: cx, y1: cy, x2: x, y2: y, stroke: "#e8eef7" }));
      const [lx, ly] = P(i, r + 20);
      s.appendChild(txt(lx, ly + 3, data[i].label, { "text-anchor": "middle", "font-size": 10 }));
    });
    const pts = data.map((d, i) => P(i, r * d.value / max).join(",")).join(" ");
    s.appendChild(E("polygon", { points: pts, fill: "#38bdf8", "fill-opacity": ".45", stroke: "#2b7de9", "stroke-width": 2 }));
    data.forEach((d, i) => {
      const [x, y] = P(i, r * d.value / max);
      s.appendChild(E("circle", { cx: x, cy: y, r: 3, fill: "#2b7de9" }));
    });
    el.appendChild(s);
  };
  /* 折柱组合图：各法院结案量 */
  window.renderCombo = function (id, data) {
    const el = document.getElementById(id); if (!el) return;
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
      s.appendChild(E("rect", { x: x - bw - 2, y: T + ph - h1, width: bw, height: h1, rx: 3, fill: "#7cb7ff" }));
      s.appendChild(E("rect", { x: x + 2, y: T + ph - h2, width: bw, height: h2, rx: 3, fill: "#2b7de9" }));
      const short = row.label.replace("人民法院", "").replace("市", "").slice(0, 8);
      s.appendChild(txt(x, H - 24, short, { "text-anchor": "middle", "font-size": 9.5 }));
      s.appendChild(txt(x, H - 11, row.rate + "%", { "text-anchor": "middle", "font-size": 9.5, fill: "#1cb98a" }));
      d += (i === 0 ? "M" : " L") + `${x},${T + ph - ph * row.rate / 100}`;
    });
    s.appendChild(E("path", { d, fill: "none", stroke: "#f2b13c", "stroke-width": 2 }));
    data.forEach((row, i) => {
      const x = L + step * (i + 0.5);
      s.appendChild(E("circle", { cx: x, cy: T + ph - ph * row.rate / 100, r: 3.5, fill: "#fff", stroke: "#f2b13c", "stroke-width": 2 }));
    });
    el.appendChild(s);
  };
  window.bootCharts = function (D) {
    if (D.area) renderArea("chart-area", D.area);
    if (D.donut) renderDonut("chart-donut", D.donut);
    if (D.radar) renderRadar("chart-radar", D.radar);
    if (D.pie) renderPie("chart-pie", D.pie);
    if (D.combo) renderCombo("chart-combo", D.combo);
  };
})();
