/* 公开只读演示页：登录退出、角色权限、检索与图表交互（数据快照来自 LegalCaseDB 实跑结果） */
(function () {
  window.__STATIC_SITE__ = true;
  var DATA = window.__SITE_DATA__ || {};
  var EXTRA_KEY = "lcNewUsers";
  function extraUsers() {
    try { return JSON.parse(localStorage.getItem(EXTRA_KEY) || "[]"); } catch (e) { return []; }
  }
  function allAccounts() {
    var m = {};
    (DATA.accounts || []).forEach(function (a) { m[a.username] = a; });
    extraUsers().forEach(function (a) { m[a.username] = a; });
    return m;
  }
  var ACCTS = allAccounts();
  var LOGIN = "login.html";
  var COLS = ["#2b7de9", "#38c9a5", "#8a74e8", "#f2b13c", "#ef6b7d", "#5bc0eb"];
  var BADGE = { "结案": "b-closed", "办理": "b-doing", "指派": "b-assign", "受理": "b-accept" };
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
  }
  function getUser() {
    try { return JSON.parse(sessionStorage.getItem("lcUser") || "null"); } catch (e) { return null; }
  }
  function setUser(u) { sessionStorage.setItem("lcUser", JSON.stringify(u)); }
  function logout() { sessionStorage.removeItem("lcUser"); location.href = LOGIN; }
  window.logout = logout;

  if (document.body.classList.contains("login-body")) {
    var lf = document.querySelector("form");
    if (lf) lf.addEventListener("submit", function (e) {
      e.preventDefault();
      var un = document.getElementById("u").value.trim();
      var pw = document.getElementById("p").value.trim();
      var a = ACCTS[un];
      if (a && (a.password || a.pw) === pw) {
        setUser({ username: un, name: a.name, role: a.role_name });
        location.href = "dashboard.html";
      } else {
        var sub = document.querySelector(".login-right .sub");
        if (sub) sub.textContent = "账号或密码错误，请重新输入";
      }
    });
    return;
  }

  var qm = /[?&]user=([a-z0-9]+)/.exec(location.search);
  if (qm && ACCTS[qm[1]]) {
    setUser({ username: qm[1], name: ACCTS[qm[1]].name, role: ACCTS[qm[1]].role_name });
  }
  var u = getUser();
  if (!u) { location.href = LOGIN; return; }
  var roleEl = document.getElementById("curRole"), nameEl = document.getElementById("curName"),
      av = document.getElementById("curAvatar");
  if (roleEl) roleEl.textContent = u.role;
  if (nameEl) nameEl.textContent = u.name;
  if (av) av.textContent = u.name[0];
  var lo = document.getElementById("logoutLink");
  if (lo) { lo.href = LOGIN; lo.onclick = function (e) { e.preventDefault(); logout(); }; }

  document.querySelectorAll(".admin-only").forEach(function (x) {
    x.style.display = u.role === "系统管理员" ? "" : "none";
  });
  var ao = document.getElementById("adminOnly");
  if (ao && u.role !== "系统管理员") {
    ao.innerHTML = '<div class="card"><div class="card-t">仅系统管理员可查看账号权限管理</div>'
      + '<div class="notice-d" style="margin-top:10px">当前身份：' + esc(u.name) + '（' + esc(u.role) + '），如需调整账号请联系系统管理员。</div></div>';
  }

  function ruleText() {
    return u.role === "系统管理员" ? "全部案件（含在办与已结案公开卷宗）"
      : u.role === "律师" ? "仅已结案公开卷宗，不显示在办案件及状态"
      : u.role === "法官" ? "本人承办的在办案件 + 全部已结案公开卷宗"
      : "全部在办案件（办理记录登记）+ 全部已结案公开卷宗";
  }
  function visibleCase(c) {
    if (u.role === "系统管理员") return true;
    if (c.status === "结案") return true;
    if (u.role === "律师") return false;
    if (u.role === "法官") return c.handler_name === u.name;
    return true;
  }
  function visibleEl(el) {
    if (u.role === "系统管理员") return true;
    var st = el.getAttribute("data-status") || "";
    var hd = el.getAttribute("data-handler") || "";
    if (st === "结案") return true;
    if (u.role === "律师") return false;
    if (u.role === "法官") return hd === u.name;
    return true;
  }
  var VIS = (DATA.cases || []).filter(visibleCase);
  function qs(name) {
    return new URLSearchParams(location.search).get(name) || "";
  }
  function legendHtml(items) {
    var total = items.reduce(function (a, b) { return a + Number(b.value || 0); }, 0) || 1;
    return '<div class="legend">' + items.map(function (d, i) {
      return '<span><i class="dot" style="background:' + COLS[i % COLS.length] + '"></i>'
        + esc(d.label) + ' ' + d.value + '件（' + Math.round(100 * d.value / total) + '%）</span>';
    }).join("") + '</div>';
  }
  function groupCount(arr, keyFn) {
    var m = {};
    arr.forEach(function (c) {
      var k = keyFn(c);
      if (k) m[k] = (m[k] || 0) + 1;
    });
    return Object.keys(m).map(function (k) { return { label: k, value: m[k] }; })
      .sort(function (a, b) { return b.value - a.value; });
  }
  function qtr(dateStr) {
    var d = String(dateStr || "").slice(0, 10);
    if (d.length < 7) return "";
    return d.slice(0, 4) + " Q" + (Math.floor((Number(d.slice(5, 7)) - 1) / 3) + 1);
  }
  function applyVisibility() {
    document.querySelectorAll("tbody tr[data-handler], .notice-row[data-handler], #crimeDrill tbody tr[data-handler]")
      .forEach(function (el) { el.style.display = visibleEl(el) ? "" : "none"; });
  }
  window.__APPLY_VISIBILITY__ = applyVisibility;

  // 详情页权限拦截（在办案件仅承办人、录入员与管理员可见）
  var dh = document.getElementById("dossierHead");
  if (dh && !visibleEl(dh)) {
    document.querySelector(".main").innerHTML = '<div class="card"><div class="card-t">当前账号无权查看此在办案件</div>'
      + '<div class="notice-d" style="margin-top:10px">在办案件仅限承办法官、录入员与系统管理员查阅；案件结案并公开后，所有登录用户均可查阅卷宗。</div>'
      + '<a class="btn btn-primary" style="display:inline-block;margin-top:16px;line-height:32px" href="cases.html">返回案件列表</a></div>';
    return;
  }

  var tip = document.querySelector(".scope-tip");
  if (tip) {
    var base = tip.textContent || "";
    var detail = base.indexOf("鼠标悬停") >= 0 ? "　|　鼠标悬停可查看数值，点击图形可下钻案件"
      : base.indexOf("点击案件名称") >= 0 ? "　|　点击案件名称可查阅完整卷宗与基本案情"
      : "";
    tip.innerHTML = "当前身份：<b>" + esc(u.name) + "</b>（" + esc(u.role) + "）｜可见范围：" + ruleText()
      + detail + '　|　<a href="login.html" onclick="event.preventDefault();logout()">切换账号 / 退出</a>';
  }

  // 按角色重算 KPI 与仪表盘图表
  function setKpi(label, value, unit) {
    document.querySelectorAll(".kpi").forEach(function (k) {
      if (k.querySelector(".kpi-lbl") && k.querySelector(".kpi-lbl").textContent.trim() === label) {
        var v = k.querySelector(".kpi-val");
        if (v) v.innerHTML = value + '<span class="kpi-unit">' + unit + '</span>';
      }
    });
  }
  var closed = VIS.filter(function (c) { return c.status === "结案"; });
  var avgDays = closed.length ? Math.round(closed.reduce(function (a, c) { return a + Number(c.handle_days || 0); }, 0) / closed.length * 10) / 10 : 0;
  setKpi("案件总数", VIS.length, "件");
  setKpi("已结案件", closed.length, "件");
  setKpi("结案率", VIS.length ? Math.round(1000 * closed.length / VIS.length) / 10 : 0, "%");
  setKpi("超期预警", u.role === "律师" ? 0 : (DATA.alerts || []).length, "条");
  setKpi("平均审理天数", avgDays, "天");

  if (document.getElementById("chart-donut")) {
    var am = {}, cm = {};
    VIS.forEach(function (c) {
      var fq = qtr(c.filing_date); if (fq) am[fq] = (am[fq] || 0) + 1;
      if (c.status === "结案" && c.closing_date) {
        var cq = qtr(c.closing_date); if (cq) cm[cq] = (cm[cq] || 0) + 1;
      }
    });
    var keys = Object.keys(am).concat(Object.keys(cm)).filter(function (v, i, a) { return a.indexOf(v) === i; }).sort();
    var area = keys.map(function (k) { return { month: k, filing: am[k] || 0, closing: cm[k] || 0 }; });
    var donut = groupCount(VIS, function (c) { return c.court_name; });
    var pie = groupCount(VIS, function (c) { return c.status; });
    var radar = (DATA.catalog || []).map(function (c) {
      return { label: c.crime, value: VIS.filter(function (x) { return x.crimes.split(",").indexOf(c.crime) >= 0; }).length };
    });
    var D = { area: area, donut: donut, pie: pie, radar: radar, crimeCases: VIS, catalog: DATA.catalog || [] };
    var dl = document.getElementById("chart-donut").nextElementSibling;
    if (dl && dl.classList.contains("legend")) dl.outerHTML = legendHtml(donut);
    var pl = document.getElementById("chart-pie").nextElementSibling;
    if (pl && pl.classList.contains("legend")) pl.outerHTML = legendHtml(pie);
    if (window.bootCharts) window.bootCharts(D);
  }

  // 统计分析页按角色重算
  if (document.getElementById("chart-combo")) {
    var courts = {};
    VIS.forEach(function (c) {
      if (!courts[c.court_name]) courts[c.court_name] = { label: c.court_name, total: 0, closed: 0 };
      courts[c.court_name].total++;
      if (c.status === "结案") courts[c.court_name].closed++;
    });
    var combo = Object.keys(courts).map(function (k) {
      var r = courts[k]; r.rate = Math.round(100 * r.closed / r.total); return r;
    }).sort(function (a, b) { return b.total - a.total; });
    var rank = (DATA.catalog || []).map(function (c) {
      return { label: c.crime, value: VIS.filter(function (x) { return x.crimes.split(",").indexOf(c.crime) >= 0; }).length };
    }).sort(function (a, b) { return b.value - a.value; });
    var rmax = Math.max.apply(null, rank.map(function (r) { return r.value; }).concat([1]));
    var firstRank = document.querySelector(".rank-row");
    if (firstRank) {
      firstRank.parentNode.innerHTML = rank.map(function (r, i) {
        return '<div class="rank-row"><span class="rank-no">' + (i + 1) + '</span><span class="rank-lbl">'
          + esc(r.label) + '</span><div class="rank-track"><div class="rank-fill" style="width:'
          + Math.round(100 * r.value / rmax) + '%"></div></div><span class="rank-val">' + r.value + ' 件</span></div>';
      }).join("");
    }
    var stRows = {};
    VIS.forEach(function (c) {
      (c.categories || "").split(",").forEach(function (cat) {
        if (!cat) return;
        if (!stRows[cat]) stRows[cat] = { name: cat, n: 0, closed: 0, days: 0 };
        stRows[cat].n++;
        if (c.status === "结案") { stRows[cat].closed++; stRows[cat].days += Number(c.handle_days || 0); }
      });
    });
    var catTable = document.querySelector("table thead th");
    if (catTable && catTable.textContent.indexOf("罪名大类") >= 0) {
      var tb = catTable.closest("table").querySelector("tbody");
      tb.innerHTML = Object.keys(stRows).map(function (k) {
        var r = stRows[k];
        var rate = Math.round(1000 * r.closed / r.n) / 10;
        var days = r.closed ? Math.round(r.days / r.closed * 10) / 10 : 0;
        return "<tr><td>" + esc(r.name) + "</td><td class='num'>" + r.n + "</td><td class='num'>" + r.closed
          + "</td><td class='num'>" + rate + "%</td><td class='num'>" + days + "</td></tr>";
      }).join("");
    }
    if (window.bootCharts) window.bootCharts({ combo: combo });
  }

  // 案件管理页：表单筛选 + URL 参数 + 角色权限联动
  if (location.pathname.endsWith("cases.html")) {
    var caseForm = document.querySelector("form.toolbar");
    function normVal(v) { return String(v == null ? "" : v).trim(); }
    function isAllOpt(v) { return !v || v.indexOf("全部") === 0; }
    function caseFilterVal(n) {
      var el = caseForm && caseForm.querySelector('[name="' + n + '"]');
      return el ? el.value : "";
    }
    function applyCasesFilter(kw, st, cr, ct, syncUrl) {
      kw = normVal(kw); st = normVal(st); cr = normVal(cr); ct = normVal(ct);
      if (syncUrl && history.replaceState) {
        var sp = new URLSearchParams();
        if (kw) sp.set("kw", kw);
        if (!isAllOpt(st)) sp.set("status", st);
        if (!isAllOpt(cr)) sp.set("crime", cr);
        if (!isAllOpt(ct)) sp.set("court", ct);
        var qstr = sp.toString();
        history.replaceState(null, "", location.pathname + (qstr ? "?" + qstr : ""));
      }
      var trs = document.querySelectorAll("tbody tr[data-handler]"), shown = 0;
      trs.forEach(function (tr) {
        var cells = tr.children;
        var txt = Array.prototype.map.call(cells, function (c) { return c.textContent || ""; }).join(" ");
        var cellCrime = cells[2] ? cells[2].textContent : "";
        var courtCell = cells[3] ? cells[3].textContent : "";
        var ok = visibleEl(tr)
          && (!kw || txt.indexOf(kw) >= 0)
          && (isAllOpt(st) || tr.getAttribute("data-status") === st)
          && (isAllOpt(cr) || cellCrime.indexOf(cr) >= 0)
          && (isAllOpt(ct) || courtCell.indexOf(ct) >= 0);
        tr.style.display = ok ? "" : "none";
        if (ok) shown++;
      });
      var tbody = document.querySelector("tbody");
      if (tbody && trs.length) {
        var empty = tbody.querySelector("tr.no-filter-result");
        if (!shown) {
          if (!empty) {
            empty = document.createElement("tr");
            empty.className = "no-filter-result";
            empty.innerHTML = '<td colspan="8" style="text-align:center;color:#9aabc0;padding:24px">未找到符合条件的案件</td>';
            tbody.appendChild(empty);
          }
          empty.style.display = "";
        } else if (empty) {
          empty.style.display = "none";
        }
      }
      document.querySelectorAll(".card-t").forEach(function (t) {
        if (/案件卷宗列表（共 \d+ 件）/.test(t.textContent)) t.textContent = "案件卷宗列表（共 " + shown + " 件）";
      });
    }
    if (caseForm) {
      caseForm.addEventListener("submit", function (e) {
        e.preventDefault();
        applyCasesFilter(caseFilterVal("kw"), caseFilterVal("status"), caseFilterVal("crime"), caseFilterVal("court"), true);
      });
      var resetBtn = caseForm.querySelector('a[href="cases.html"]');
      if (resetBtn) resetBtn.addEventListener("click", function (e) {
        e.preventDefault();
        var kwEl = caseForm.querySelector('input[name="kw"]');
        if (kwEl) kwEl.value = "";
        ["status", "crime", "court"].forEach(function (n) {
          var sel = caseForm.querySelector('select[name="' + n + '"]');
          if (sel) sel.selectedIndex = 0;
        });
        applyCasesFilter("", "", "", "", true);
      });
      var initKw = qs("kw"), initSt = qs("status"), initCr = qs("crime"), initCt = qs("court");
      var kwEl = caseForm.querySelector('input[name="kw"]');
      if (kwEl) kwEl.value = initKw;
      ["status", "crime", "court"].forEach(function (n) {
        var sel = caseForm.querySelector('select[name="' + n + '"]');
        var v = qs(n);
        if (sel) Array.from(sel.options).forEach(function (o) {
          if ((o.value === v || o.textContent === v) && !isAllOpt(v)) o.selected = true;
        });
      });
      applyCasesFilter(initKw, initSt, initCr, initCt, false);
    }
  }

  // 预警督办页：律师不可见，法官仅见本人承办
  if (location.pathname.endsWith("alerts.html")) {
    if (u.role === "律师") {
      document.querySelector(".main").innerHTML = '<div class="page-title">预警督办</div>'
        + '<div class="scope-tip">当前身份：律师 · 仅可查阅已结案公开卷宗，不涉及在办案件督办</div>'
        + '<div class="card"><div class="card-t">预警督办仅面向在办案件承办人员</div>'
        + '<div class="notice-d" style="margin-top:10px">律师角色仅提供已公开裁判文书的检索与查阅，'
        + '不参与在办案件办理与超期督办，因此本页不展示任何在办案件或预警信息。</div>'
        + '<a class="btn btn-primary" style="display:inline-block;margin-top:16px;line-height:32px" href="cases.html">查阅已结案公开卷宗</a></div>';
      return;
    }
    var alerts = (DATA.alerts || []).filter(function (a) {
      if (u.role === "法官" && a.handler_name !== u.name) return false;
      return VIS.some(function (c) { return c.case_id === a.case_id; });
    });
    var card = document.querySelector(".card");
    if (card) {
      var rows = alerts.map(function (a) {
        return '<div class="notice-row" data-handler="' + esc(a.handler_name) + '"><div class="notice-ic">⚑</div><div style="flex:1">'
          + '<div class="notice-t"><a href="case-detail-' + a.case_id + '.html">' + esc(a.case_name) + '</a>'
          + '<span class="tag">已超期 ' + a.overdue_days + ' 天</span></div>'
          + '<div class="notice-d">承办法官：' + esc(a.handler_name) + '　|　当前状态：' + esc(a.status)
          + '　|　提醒时间：' + String(a.alert_time).slice(0, 16) + '</div></div>'
          + '<a class="btn btn-light" href="case-detail-' + a.case_id + '.html">查看卷宗</a></div>';
      }).join("") || '<div class="notice-d">当前无超期督办事项</div>';
      card.innerHTML = '<div class="card-hd"><div class="card-t">待督办案件（共 ' + alerts.length + ' 件）</div>'
        + '<span style="font-size:11px;color:#9aabc0">按超期提醒时间排序</span></div>'
        + rows
        + '<div class="notice-d" style="padding:10px 4px 2px;border-top:1px solid #f0f3f8">超期标准：立案后 90 天仍未结案</div>';
    }
    applyVisibility();
  }

  // 类案检索页：按角色可见范围复现加权相似度检索
  if (location.pathname.endsWith("search.html")) {
    var catalog = DATA.catalog || [];
    var crime = qs("crime"), articles = qs("articles"), keywords = qs("keywords");
    // 默认不预填任何检索条件；罪名联想下拉与候选罪名按钮保留
    ["crimeInput", "articlesInput", "keywordsInput"].forEach(function (id, i) {
      var el = document.getElementById(id);
      if (el) el.value = [crime, articles, keywords][i];
    });
    function matchCrime(v) {
      var cn = String(v || "").replace(/\s+/g, ""), core = cn.replace(/[罪案]/g, "");
      if (!core) return null;
      var c = catalog.find(function (x) { return x.crime === cn || x.crime.replace("罪", "") === core; });
      if (c) return c;
      return catalog.find(function (x) {
        var short = x.crime.replace("罪", "");
        return core.indexOf(short) >= 0 || short.indexOf(core) >= 0;
      }) || null;
    }
    function split(s) {
      return String(s || "").replace(/[，、;；\s]+/g, ",").split(",")
        .map(function (x) { return x.trim(); }).filter(Boolean);
    }
    function chipsHtml() {
      return '<div class="chip-row">' + catalog.map(function (c) {
        return '<button type="button" class="crime-chip" data-crime="' + esc(c.crime) + '" data-articles="'
          + esc(c.articles) + '" data-keywords="' + esc(c.keywords) + '"><b>' + esc(c.crime)
          + '</b><span>' + esc(c.articles) + '</span></button>';
      }).join("") + '</div>';
    }
    var matched = matchCrime(crime), unknown = Boolean(crime && !matched);
    var arts = split(articles), kws = split(keywords), results = [];
    var emptyInput = !crime && !arts.length && !kws.length;
    if (!emptyInput && !unknown && (crime || arts.length || kws.length)) {
      results = VIS.map(function (c) {
        var cs = matched && c.crimes.split(",").indexOf(matched.crime) >= 0 ? 40 : 0;
        var hitA = arts.filter(function (a) { return c.articles.split(",").indexOf(a) >= 0; }).length;
        var text = c.case_name + " " + (c.verdict || "") + " " + (c.case_fact || "") + " " + (c.defendants || "");
        var hitK = kws.filter(function (k) { return text.indexOf(k) >= 0; }).length;
        var as = Math.round(4000 * hitA / Math.max(1, arts.length)) / 100;
        var ks = Math.round(2000 * hitK / Math.max(1, kws.length)) / 100;
        return Object.assign({}, c, { crime_score: cs, article_score: as, keyword_score: ks,
          similarity: Math.round((cs + as + ks) * 100) / 100, matched_crime: matched ? matched.crime : "" });
      }).filter(function (c) {
        if (matched && c.crime_score === 0) return false;
        if (!matched && crime) return false;
        if (arts.length && c.article_score === 0) return false;
        if (kws.length && c.keyword_score === 0) return false;
        return true;
      }).sort(function (a, b) { return b.similarity - a.similarity || a.case_id - b.case_id; }).slice(0, 10);
    }
    var resultHtml;
    if (emptyInput) {
      resultHtml = '<div class="empty-search"><div class="empty-t">请输入类案检索条件</div>'
        + '<div class="empty-d">可填写罪名、条款号或案情关键词后点击「相似度检索」，'
        + '也可在罪名输入框获得联想提示，或点击下方候选罪名一键填入。</div>'
        + chipsHtml() + '</div>';
    } else if (unknown) {
      resultHtml = '<div class="empty-search"><div class="empty-t">案例库中暂无「' + esc(crime) + '」罪名</div>'
        + '<div class="empty-d">本系统当前收录 6 类刑事罪名，请从下方候选罪名中选择，或直接在罪名输入框中键入关键字获得联想提示。</div>'
        + chipsHtml() + '</div>';
    } else if (!results.length) {
      resultHtml = '<div class="empty-search"><div class="empty-t">未检索到同时满足全部条件的类案</div>'
        + '<div class="empty-d">可尝试放宽条款号或案情关键词，或点击下方「仅按罪名检索」。</div>'
        + (matched ? '<button class="btn btn-primary" style="margin-top:12px" id="onlyCrimeBtn">仅按「'
          + esc(matched.crime) + '」检索</button>' : '')
        + chipsHtml() + '</div>';
    } else {
      resultHtml = '<table><thead><tr><th>排名</th><th>案件名称 / 罪名</th><th>综合相似度</th>'
        + '<th>罪名分</th><th>法条分</th><th>关键词分</th><th>状态</th><th>基本案情摘要</th></tr></thead><tbody>'
        + results.map(function (r, i) {
          var fact = (r.case_fact || "").slice(0, 110) + ((r.case_fact || "").length > 110 ? "…" : "");
          return '<tr data-handler="' + esc(r.handler_name) + '" data-status="' + esc(r.status) + '"><td class="num">'
            + (i + 1) + '</td><td><b><a href="case-detail-' + r.case_id + '.html">' + esc(r.case_name)
            + '</a></b><br><span style="color:#9aabc0;font-size:11px">' + esc(r.matched_crime) + '</span></td>'
            + '<td><div class="bar-bg"><div class="bar-fg" style="width:' + Math.min(100, r.similarity)
            + '%"></div></div><span class="sim-hi num">' + r.similarity.toFixed(2) + '</span></td>'
            + '<td class="num">' + r.crime_score.toFixed(1) + '</td><td class="num">' + r.article_score.toFixed(2)
            + '</td><td class="num">' + r.keyword_score.toFixed(2) + '</td>'
            + '<td><span class="badge ' + (BADGE[r.status] || "b-accept") + '">' + esc(r.status)
            + '</span></td><td style="white-space:normal;max-width:320px;line-height:1.7">' + esc(fact) + '</td></tr>';
        }).join("") + '</tbody></table>';
    }
    var cards = document.querySelectorAll(".card");
    var resCard = cards[cards.length - 1];
    if (resCard) {
      var hd = resCard.querySelector(".card-t");
      if (hd) hd.textContent = "类案匹配结果（按相似度降序，共 " + results.length + " 条）";
      Array.from(resCard.children).forEach(function (ch) {
        if (!ch.classList.contains("card-hd")) resCard.removeChild(ch);
      });
      resCard.insertAdjacentHTML("beforeend", resultHtml);
    }
    applyVisibility();
    if (window.bootSearch) window.bootSearch(catalog);
  } else if (window.bootSearch) {
    window.bootSearch(DATA.catalog || []);
  }

  // 账号权限页：管理员统一开户（新增账号保存在本地浏览器，供公开演示）
  if (location.pathname.endsWith("users.html") && u.role === "系统管理员") {
    var m = document.getElementById("addUserModal");
    if (m) {
      function closeModal() { m.classList.remove("show"); }
      document.getElementById("openAddUserBtn").onclick = function () { m.classList.add("show"); };
      document.getElementById("closeAddUserBtn").onclick = closeModal;
      document.getElementById("cancelAddUserBtn").onclick = closeModal;
      m.addEventListener("click", function (e) { if (e.target === m) closeModal(); });
      var form = document.getElementById("addUserForm");
      var tip = document.getElementById("addUserTip");
      function showTip(text, ok) {
        tip.textContent = text;
        tip.style.display = "block";
        tip.style.background = ok ? "#e9f8f0" : "#fff4ea";
        tip.style.borderColor = ok ? "#c8ebdd" : "#f7dcc2";
        tip.style.color = ok ? "#16805d" : "#b96a1b";
      }
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var f = function (n) { return form.querySelector('[name="' + n + '"]').value.trim(); };
        var un = f("username"), name = f("name"), roleId = f("role_id"),
            phone = f("phone"), email = f("email"), pw = f("password");
        var roleMap = { "1": "系统管理员", "2": "法官", "3": "律师", "4": "录入员" };
        if (!/^[A-Za-z0-9_]{3,30}$/.test(un)) {
          showTip("用户账号须为 3～30 位字母、数字或下划线", false); return;
        }
        if (!name || !pw || !phone || !email) {
          showTip("姓名、初始密码、联系电话和邮箱均不能为空", false); return;
        }
        if (ACCTS[un]) { showTip("用户账号「" + un + "」已存在", false); return; }
        var extra = extraUsers();
        extra.push({ username: un, name: name, role_name: roleMap[roleId],
          phone: phone, email: email, password: pw });
        localStorage.setItem(EXTRA_KEY, JSON.stringify(extra));
        ACCTS = allAccounts();
        var tb = document.querySelector("#adminOnly table tbody");
        var tr = document.createElement("tr");
        tr.innerHTML = "<td class='num'>" + (tb.rows.length + 1) + "</td><td><b>" + esc(un) + "</b></td><td>"
          + esc(name) + "</td><td><span class='badge b-doing'>" + esc(roleMap[roleId])
          + "</span></td><td>" + esc(phone) + "</td><td>" + esc(email)
          + "</td><td><span class='badge b-closed'>启用</span></td>";
        tb.appendChild(tr);
        var cardT = document.querySelector("#adminOnly .card-t");
        if (cardT) cardT.textContent = "系统账号列表（共 " + tb.rows.length + " 个）";
        showTip("账号「" + un + "」已创建，可使用初始密码登录", true);
        form.reset(); closeModal();
      });
    }
  }
})();
