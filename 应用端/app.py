# -*- coding: utf-8 -*-
"""法律案例管理与类案检索系统 —— 应用端（Python 标准库 + pyodbc，真实连接 SQL Server LegalCaseDB）
启动：python app.py  然后浏览器访问 http://127.0.0.1:8765
"""
import os, re, json, html, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote
import pyodbc

BASE = os.path.dirname(os.path.abspath(__file__))
CONN = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=LegalCaseDB;Trusted_Connection=yes;"
PORT = 8765
SESSIONS = {}   # 会话令牌 -> 当前登录用户，退出即销毁


def q(sql, params=()):
    cn = pyodbc.connect(CONN)
    cur = cn.cursor()
    cur.execute(sql, params)
    try:
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except TypeError:
        rows = []
    cn.close()
    return rows


def s(x):
    return html.escape(str(x)) if x is not None else ""


def j(x):
    return json.dumps(x, ensure_ascii=False, default=str)


def current_user(h):
    m = re.search(r"LCSESSION=([0-9a-f]{32})", h.headers.get("Cookie", ""))
    return SESSIONS.get(m.group(1)) if m else None


def user_by_id(uid):
    r = q("""SELECT u.user_id,u.username,u.name,u.role_id,r.role_name
             FROM dbo.[User] u JOIN dbo.Role r ON r.role_id=u.role_id WHERE u.user_id=?""", (uid,))
    return r[0] if r else None


def visible_where(u):
    """按角色限定可见案件：已结案公开卷宗全员可查；在办案件按承办人区分。"""
    role, name = u["role_name"], u["name"]
    if role == "律师":
        return "v.status = N'结案'", ()
    if role == "法官":
        safe = name.replace("'", "''")
        return f"(v.status = N'结案' OR v.handler_name = N'{safe}')", ()
    return "1=1", ()   # 管理员全量；录入员可见在办与结案以登记办理记录


def can_view_case(u, row):
    if u["role_name"] == "系统管理员" or row["status"] == "结案":
        return True
    if u["role_name"] == "律师":
        return False
    if u["role_name"] == "录入员":
        return True
    return row["handler_name"] == u["name"]


COURT_PREFIX = {1: ("京", "0105"), 2: ("沪", "0115"), 3: ("粤", "01"), 4: ("浙", "")}


def case_no(court_name, filing_date, cid):
    yr = str(filing_date)[:4]
    # 按法院名称匹配所在辖区代字，生成符合裁判文书惯例的案号
    mapping = {"朝阳": ("京", "0105"), "浦东": ("沪", "0115"),
               "广州": ("粤", "01"), "浙江": ("浙", "")}
    p, code = ("京", "0105")
    for k, v in mapping.items():
        if k in str(court_name):
            p, code = v
            break
    return f"（{yr}）{p}{code}刑初{1000 + int(cid):04d}号"


def scope_cond(u, alias="case_id"):
    """当前角色可见案件的 IN 子查询条件，供统计类查询统一套用。"""
    if u is None:
        return "1=1", ()
    w, p = visible_where(u)
    return f"{alias} IN (SELECT case_id FROM dbo.V_CaseFullInfo v WHERE {w})", p


CRIME_ART = {
    "盗窃罪": "第264条",
    "诈骗罪": "第266条",
    "故意伤害罪": "第234条",
    "危险驾驶罪": "第133条之一",
    "敲诈勒索罪": "第274条",
    "职务侵占罪": "第271条",
}

CRIME_KW = {
    "盗窃罪": "盗窃,窃取,现金,入户",
    "诈骗罪": "诈骗,骗取,转账,虚构",
    "故意伤害罪": "故意伤害,轻伤,殴打,赔偿",
    "危险驾驶罪": "醉酒,驾驶,血液,乙醇",
    "敲诈勒索罪": "敲诈,威胁,索要,转账",
    "职务侵占罪": "职务,侵占,公司,便利",
}


def crime_catalog():
    """案例库罪名字典：罪名、关联条款与常用案情关键词，供检索联想与候选提示。"""
    pairs = q("""SELECT cr.crime_name, s.article_no
                 FROM dbo.Crime cr
                 JOIN dbo.CaseCrime cc ON cc.crime_id = cr.crime_id
                 JOIN dbo.CaseStatute cs ON cs.case_id = cc.case_id
                 JOIN dbo.Statute s ON s.statute_id = cs.statute_id
                 GROUP BY cr.crime_id, cr.crime_name, s.statute_id, s.article_no
                 ORDER BY cr.crime_id, s.statute_id""")
    arts = {}
    for r in pairs:
        arts.setdefault(r["crime_name"], []).append(r["article_no"])
    return [{"crime": k, "articles": CRIME_ART.get(k, ",".join(v[:1])),
             "keywords": CRIME_KW.get(k, "")} for k, v in arts.items()]


def kpi_data(u=None):
    """按当前角色统计 KPI：案件总数、已结案件、结案率、超期预警、平均审理天数。"""
    w, p = visible_where(u) if u else ("1=1", ())
    r = q(f"""SELECT (SELECT COUNT(*) FROM dbo.V_CaseFullInfo v WHERE {w}) AS total,
                    (SELECT COUNT(*) FROM dbo.V_CaseFullInfo v WHERE {w} AND v.status=N'结案') AS closed,
                    (SELECT ISNULL(AVG(handle_days),0) FROM dbo.V_CaseFullInfo v WHERE {w} AND v.status=N'结案') AS avg_days""", p)[0]
    r["alerts"] = 0 if (u and u["role_name"] == "律师") else q("SELECT COUNT(*) AS n FROM dbo.Alert")[0]["n"]
    r["rate"] = round(100.0 * r["closed"] / r["total"], 1) if r["total"] else 0
    r["avg_days"] = round(float(r["avg_days"]), 1)
    return r


def chart_data(u=None):
    sc, sp = scope_cond(u)
    area = q(f"""SELECT CONVERT(varchar(4),YEAR(filing_date))+'-Q'+CONVERT(varchar(1),DATEPART(QUARTER,filing_date)) AS q,
                       COUNT(*) AS n FROM dbo.[Case] WHERE {sc} GROUP BY YEAR(filing_date),DATEPART(QUARTER,filing_date)
                ORDER BY YEAR(filing_date),DATEPART(QUARTER,filing_date)""", sp)
    closed = q(f"""SELECT CONVERT(varchar(4),YEAR(closing_date))+'-Q'+CONVERT(varchar(1),DATEPART(QUARTER,closing_date)) AS q,
                        COUNT(*) AS n FROM dbo.[Case] WHERE closing_date IS NOT NULL AND {sc}
                 GROUP BY YEAR(closing_date),DATEPART(QUARTER,closing_date)
                 ORDER BY YEAR(closing_date),DATEPART(QUARTER,closing_date)""", sp)
    cd = {x["q"]: x["n"] for x in closed}
    keys = sorted(set([x["q"] for x in area] + list(cd.keys())))
    area_rows = [{"month": k.replace("-", " "), "filing": next((x["n"] for x in area if x["q"] == k), 0),
                  "closing": cd.get(k, 0)} for k in keys]
    donut = q(f"""SELECT t.court_name AS label, COUNT(*) AS value FROM dbo.[Case] c
                  JOIN dbo.Court t ON t.court_id=c.court_id WHERE c.{sc}
                  GROUP BY t.court_name ORDER BY value DESC""", sp)
    status = q(f"SELECT status AS label, COUNT(*) AS value FROM dbo.[Case] WHERE {sc} GROUP BY status ORDER BY value DESC", sp)
    radar = q(f"""SELECT cr.crime_name AS label, COUNT(cc.case_id) AS value
                  FROM dbo.Crime cr LEFT JOIN dbo.CaseCrime cc ON cc.crime_id=cr.crime_id
                  AND cc.case_id IN (SELECT case_id FROM dbo.[Case] WHERE {sc})
                  GROUP BY cr.crime_name ORDER BY value DESC""", sp)
    return {"area": area_rows, "donut": donut, "radar": radar, "pie": status}


def combo_data(u=None):
    sc, sp = scope_cond(u, "k.case_id")
    rows = q(f"""SELECT c.court_name AS label, COUNT(k.case_id) AS total,
                       SUM(CASE WHEN k.status=N'结案' THEN 1 ELSE 0 END) AS closed
                FROM dbo.Court c LEFT JOIN dbo.[Case] k ON k.court_id=c.court_id AND {sc}
                GROUP BY c.court_name ORDER BY total DESC""", sp)
    for r in rows:
        r["rate"] = round(100.0 * r["closed"] / r["total"]) if r["total"] else 0
    return rows


def rank_data(u=None):
    sc, sp = scope_cond(u, "cc.case_id")
    return q(f"""SELECT cr.crime_name AS label, COUNT(*) AS value
                 FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
                 WHERE {sc} GROUP BY cr.crime_name ORDER BY value DESC""", sp)


def visible_cases(u):
    """当前角色可见的案件简要信息，供仪表盘罪名下钻与前端检索使用。"""
    w, p = visible_where(u)
    return q(f"""SELECT v.case_id, v.case_name, v.status, v.filing_date, v.closing_date,
                        v.verdict, v.case_fact, v.court_name, v.level, v.handler_name,
                        ISNULL((SELECT TOP 1 s.article_no FROM dbo.CaseCrime cc
                                JOIN dbo.CaseStatute cs ON cs.case_id=cc.case_id
                                JOIN dbo.Statute s ON s.statute_id=cs.statute_id
                                WHERE cc.case_id=v.case_id), N'') AS article_no,
                        ISNULL((SELECT STRING_AGG(cr.crime_name, N',') FROM dbo.CaseCrime cc
                                JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
                                WHERE cc.case_id=v.case_id), N'') AS crimes
                 FROM dbo.V_CaseFullInfo v WHERE {w} ORDER BY v.case_id""", p)


def similar_data(u, crime="", articles="", keywords=""):
    cn = pyodbc.connect(CONN)
    cur = cn.cursor()
    cur.execute("EXEC dbo.usp_SearchSimilarCases @crime_name=?, @article_nos=?, @keywords=?, @user_id=?",
                crime, articles, keywords, u["user_id"])
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    cn.commit(); cn.close()
    # 已结案公开案例均可检索；在办案例仅对承办人、录入员与管理员开放
    handlers = {r["case_id"]: r["handler_name"] for r in q("SELECT case_id, handler_name FROM dbo.V_CaseFullInfo")}
    for r in rows:
        r["handler_name"] = handlers.get(r["case_id"])
    if u["role_name"] == "律师":
        rows = [r for r in rows if r["status"] == "结案"]
    elif u["role_name"] == "法官":
        rows = [r for r in rows if r["status"] == "结案" or r["handler_name"] == u["name"]]
    return rows


NAV = [
    ("仪表盘", "/dashboard", "◫", "数据概览"),
    ("案件管理", "/cases", "▤", "业务管理"),
    ("类案检索", "/search", "⌕", "业务管理"),
    ("统计分析", "/stats", "◔", "业务管理"),
    ("预警督办", "/alerts", "⚑", "业务管理"),
    ("账号权限", "/users", "☰", "系统管理"),
]


def layout(u, page, crumb, active, body, data=None):
    nav_html = ""
    last_grp = None
    for name, href, ico, grp in NAV:
        if name == "账号权限" and u["role_name"] != "系统管理员":
            continue   # 账号权限仅管理员可见
        label = {"数据概览": "总览", "业务管理": "业务与管理", "系统管理": "系统管理"}[grp]
        if label != last_grp:
            nav_html += f'<div class="nav-sep">{label}</div>'
            last_grp = label
        cls = ("active " if active == href else "") + ("admin-only " if name == "账号权限" else "")
        nav_html += f'<a href="{href}" class="{cls.strip()}"><span class="ico">{ico}</span>{name}</a>'
    data_js = f"window.__DATA__={j(data or {})};" if data else ""
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{page} - 法律案例管理与类案检索系统</title>
<link rel="stylesheet" href="/ui.css"></head><body>
<div class="sidebar">
  <div class="logo"><div class="logo-mark">法</div><div class="logo-txt">法律案例管理系统<small>LEGAL CASE SYSTEM</small></div></div>
  <div class="nav">{nav_html}</div>
  <div class="side-foot">SQL Server 2022 · v1.0</div>
</div>
<div class="topbar"><div class="crumb">首页 / <b>{crumb}</b></div>
  <div class="top-right"><span class="role-pill" id="curRole">{s(u['role_name'])}</span><span class="avatar" id="curAvatar">{s(u['name'][0])}</span>
  <span id="curName">{s(u['name'])}</span><a class="logout-btn" id="logoutLink" href="/logout">退出登录</a></div>
</div>
<div class="main"><div class="page-title">{page}</div>
<div class="page-sub">法律案例管理与类案检索系统 · 数据实时来源于 LegalCaseDB</div>{body}</div>
<script>{data_js}</script><script src="/ui.js"></script>
<script>if(window.__DATA__ && window.bootCharts) window.bootCharts(window.__DATA__);if(window.bootSearch) window.bootSearch(window.__DATA__ && window.__DATA__.catalog);</script>
</body></html>"""


def kpi_cards(k):
    items = [
        ("案件总数", k["total"], "件", "▤", "ic-blue"),
        ("已结案件", k["closed"], "件", "✓", "ic-green"),
        ("结案率", k["rate"], "%", "◔", "ic-purple"),
        ("超期预警", k["alerts"], "条", "⚑", "ic-amber"),
        ("平均审理天数", k["avg_days"], "天", "◷", "ic-red"),
    ]
    return '<div class="kpis">' + "".join(
        f'<div class="kpi"><div><div class="kpi-lbl">{lbl}</div><div class="kpi-val num">{val}<span class="kpi-unit">{unit}</span></div></div>'
        f'<div class="kpi-ic {cls}">{ic}</div></div>' for lbl, val, unit, ic, cls in items) + "</div>"


def legend(items):
    return '<div class="legend">' + "".join(f'<span><i class="dot" style="background:{c}"></i>{t}</span>' for t, c in items) + "</div>"


def login_page(msg=""):
    demos = q("""SELECT u.username,u.password,u.name,r.role_name,r.description
                 FROM dbo.[User] u JOIN dbo.Role r ON r.role_id=u.role_id
                 WHERE u.username IN ('admin','judge01','judge02','lawyer01','clerk01') ORDER BY u.user_id""")
    cards = "".join(
        f'<button type="button" class="demo-acct" onclick="fill(\'{s(d["username"])}\',\'{s(d["password"])}\')">'
        f'<b>{s(d["name"])} · {s(d["role_name"])}</b><span>{s(d["username"])} / {s(d["password"])}</span></button>'
        for d in demos)
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>登录 - 法律案例管理与类案检索系统</title>
<link rel="stylesheet" href="/ui.css"></head><body class="login-body"><div class="login-box">
<div class="login-left">
<h1>法律案例管理<br>与类案检索系统</h1>
<p>面向刑事案例的结构化管理与类案辅助检索平台，基于《刑法》条款精确关联，支持多角色协同办理、状态流转与超期督办。</p>
<div class="login-feats"><div>▸ 30 件公开匿名刑事案例 · 条款级法条关联</div>
<div>▸ 罪名 + 条款 + 关键词加权类案相似度检索</div>
<div>▸ 受理→指派→办理→结案全流程校验</div>
<div>▸ 已结案卷宗全员可查，在办案件按承办人区分</div></div></div>
<div class="login-right"><h2>账号登录</h2><div class="sub">请输入账号与密码进入系统{'（' + s(msg) + '）' if msg else ''}</div>
<form method="post" action="/login">
<div class="fld"><label>用户账号</label><input id="u" name="username" value="admin" placeholder="请输入用户账号"></div>
<div class="fld"><label>登录密码</label><input id="p" name="password" type="password" value="Admin@123" placeholder="请输入登录密码"></div>
<button class="login-btn">登 录</button></form>
<div class="demo-title">演示账号（点击填入，不同角色可见案件不同）</div><div class="demo-list">{cards}</div>
</div></div>
<script>function fill(u,p){{document.getElementById('u').value=u;document.getElementById('p').value=p;}}</script>
</body></html>"""


def dashboard_page(u):
    k = kpi_data(u); c = chart_data(u)
    cols = ["#2b7de9", "#38c9a5", "#8a74e8", "#f2b13c", "#ef6b7d", "#5bc0eb"]
    total = sum(r["value"] for r in c["donut"]) or 1
    court_legend = legend([(f'{r["label"]} {r["value"]}件（{round(100*r["value"]/total)}%）', cols[i % len(cols)])
                           for i, r in enumerate(c["donut"])])
    st_total = sum(r["value"] for r in c["pie"]) or 1
    status_legend = legend([(f'{r["label"]} {r["value"]}件（{round(100*r["value"]/st_total)}%）', cols[i % len(cols)])
                            for i, r in enumerate(c["pie"])])
    scope_note = ("仅已结案公开卷宗，不显示在办案件及状态" if u["role_name"] == "律师" else
                  "本人承办的在办案件 + 全部已结案公开卷宗" if u["role_name"] == "法官" else
                  "全部案件（含在办与已结案公开卷宗）" if u["role_name"] == "系统管理员" else
                  "全部在办案件 + 全部已结案公开卷宗")
    body = ('<div class="scope-tip">当前视图：' + s(u["role_name"]) + ' · ' + s(u["name"]) +
            '　|　统计口径：' + scope_note + '　|　鼠标悬停可查看数值，点击图形可下钻案件</div>')
    body += kpi_cards(k)
    body += f"""<div class="card"><div class="card-hd"><div class="card-t">案件立案与结案趋势</div>
      {legend([("立案数", "#2b7de9"), ("结案数", "#1cb98a")])}
      </div><div id="chart-area"></div></div>
    <div class="grid-3">
      <div class="card"><div class="card-hd"><div class="card-t">罪名分布雷达图</div>
        <span style="font-size:11px;color:#9aabc0">点击罪名点查看案件</span></div>
        <div class="chart-wrap" id="chart-radar"></div></div>
      <div class="card"><div class="card-hd"><div class="card-t">法院案件占比</div></div>
        <div class="chart-wrap" id="chart-donut"></div>{court_legend}</div>
      <div class="card"><div class="card-hd"><div class="card-t">办理状态占比</div></div>
        <div class="chart-wrap" id="chart-pie"></div>{status_legend}</div>
    </div>
    <div class="card" id="crimeDrill" style="display:none"><div class="card-hd">
      <div class="card-t" id="drillTitle">罪名下钻案件</div>
      <a class="btn btn-light" id="drillMore" href="/cases">在案件管理中查看 →</a></div>
      <div id="drillBody"></div></div>"""
    c["crimeCases"] = visible_cases(u)
    return layout(u, "仪表盘分析", "仪表盘", "/dashboard", body, c)


def cases_page(u, kw="", status="", crime="", court=""):
    w, p = visible_where(u)
    cond, extra = "", []
    if status:
        cond += " AND v.status = ?"; extra.append(status)
    if crime:
        cond += (" AND EXISTS (SELECT 1 FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id "
                 "WHERE cc.case_id=v.case_id AND cr.crime_name=?)")
        extra.append(crime)
    if court:
        cond += " AND v.court_name = ?"; extra.append(court)
    rows = q(f"""SELECT v.case_id,v.case_name,v.court_name,v.level,v.status,v.filing_date,v.closing_date,
                        v.handler_name,v.handle_days,v.verdict,
                        ISNULL((SELECT TOP 1 cr.crime_name FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id WHERE cc.case_id=v.case_id),N'待关联') AS crime
                 FROM dbo.V_CaseFullInfo v WHERE {w} {cond} ORDER BY v.case_id DESC""", tuple(p) + tuple(extra))
    if kw:
        # 关键词同时匹配案号、案件名称、案由、法院、状态、承办法官与案情
        rows = [r for r in rows if kw in " ".join(str(r.get(k) or "") for k in
                ("court_name", "case_name", "crime", "status", "handler_name", "verdict", "case_fact"))
                or kw in case_no(r["court_name"], r["filing_date"], r["case_id"])
                or kw == str(r["case_id"])]
    badge = {"结案": "b-closed", "办理": "b-doing", "指派": "b-assign", "受理": "b-accept"}
    crimes = [r["crime_name"] for r in q("SELECT crime_name FROM dbo.Crime ORDER BY crime_id")]
    courts = [r["court_name"] for r in q("SELECT court_name FROM dbo.Court ORDER BY court_id")]
    copt = "".join(f'<option {"selected" if crime == c else ""}>{s(c)}</option>' for c in ["全部罪名"] + crimes)
    sopt = "".join(f'<option {"selected" if status == c else ""}>{c}</option>' for c in ["全部状态", "受理", "指派", "办理", "结案"])
    ptopt = "".join(f'<option {"selected" if court == c else ""}>{s(c)}</option>' for c in ["全部法院"] + courts)
    trs = ""
    for r in rows:
        is_mine = r["handler_name"] == u["name"] and r["status"] != "结案"
        scope = '<span class="scope-mine">我承办</span>' if is_mine else ('<span class="scope-pub">公开卷宗</span>' if r["status"] == "结案" else '<span class="scope-mine">在办</span>')
        trs += (f"<tr data-handler=\"{s(r['handler_name'])}\" data-status=\"{s(r['status'])}\">"
                f"<td class='num'>{s(case_no(r['court_name'], r['filing_date'], r['case_id']))}</td>"
                f"<td><b><a href='/case/{r['case_id']}'>{s(r['case_name'])}</a></b><br>{scope}</td>"
                f"<td>{s(r['crime'])}</td><td>{s(r['court_name'])}</td>"
                f"<td><span class='badge {badge.get(r['status'],'b-accept')}'>{s(r['status'])}</span></td>"
                f"<td class='num'>{str(r['filing_date'])[:10]}</td><td>{s(r['handler_name'])}</td>"
                f"<td class='ops'><a href='/case/{r['case_id']}'>查看详情</a></td></tr>")
    rule = ("全部案件（含在办与已结案公开卷宗）" if u["role_name"] == "系统管理员" else
            "仅已结案公开卷宗" if u["role_name"] == "律师" else
            "本人承办的在办案件 + 全部已结案公开卷宗" if u["role_name"] == "法官" else
            "全部在办案件（办理记录登记）+ 全部已结案公开卷宗")
    body = f"""<div class="scope-tip">当前身份：{s(u['name'])}（{s(u['role_name'])}）｜可见范围：{rule}</div>
    <form method="get" action="/cases" class="toolbar">
      <input class="inp" name="kw" value="{s(kw)}" style="width:220px" placeholder="按案件名称 / 案号 / 关键词检索">
      <select class="sel" name="status">{sopt}</select>
      <select class="sel" name="crime">{copt}</select>
      <select class="sel" name="court">{ptopt}</select>
      <button class="btn btn-primary">筛 选</button>
      <a class="btn btn-light" href="/cases">重置</a></form>
    <div class="card"><div class="card-hd"><div class="card-t">案件卷宗列表（共 {len(rows)} 件）</div>
      <span style="font-size:11px;color:#9aabc0">点击案件名称或“查看详情”查阅卷宗</span></div>
    <table><thead><tr><th>案号</th><th>案件名称 / 范围</th><th>案由</th><th>审理法院</th><th>办理状态</th><th>立案日期</th><th>承办法官</th><th>操作</th></tr></thead>
    <tbody>{trs or '<tr><td colspan="8" style="text-align:center;color:#9aabc0">未找到符合条件的案件</td></tr>'}</tbody></table></div>"""
    return layout(u, "案件管理", "案件管理", "/cases", body)


def case_detail_page(u, cid):
    r = q("SELECT * FROM dbo.V_CaseFullInfo WHERE case_id=?", (cid,))
    if not r:
        return '<div class="card"><div class="notice-t">未找到该案件卷宗</div></div>'
    r = r[0]
    if not can_view_case(u, r):
        return layout(u, "无权查看", "案件管理 / 案件详情", "/cases",
                      '<div class="card"><div class="card-t">当前账号无权查看此在办案件</div>'
                      '<div class="notice-d" style="margin-top:10px">在办案件仅限承办法官、录入员与系统管理员查阅；'
                      '案件结案并公开后，所有登录用户均可查阅卷宗。</div>'
                      '<a class="btn btn-primary" style="display:inline-block;margin-top:16px;line-height:32px" href="/cases">返回案件列表</a></div>')
    pro = q("SELECT stage,op_time,operator,remark FROM dbo.Progress WHERE case_id=? ORDER BY op_time", (cid,))
    # 展示案件关联《刑法》条款及条文内容
    defs = q("""SELECT s.article_no, s.content
                FROM dbo.CaseStatute cs JOIN dbo.Statute s ON s.statute_id=cs.statute_id
                WHERE cs.case_id=? ORDER BY s.statute_id""", (cid,))
    crimes = [x["crime_name"] for x in q("""SELECT cr.crime_name FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id WHERE cc.case_id=?""", (cid,))]
    drows = "".join(f"<tr><td><b>{s(d['article_no'])}</b></td>"
                    f"<td style='white-space:normal;line-height:1.8'>{s(d['content'])}</td></tr>" for d in defs)
    defs_p = q("SELECT name,gender,age,id_card FROM dbo.Defendant WHERE case_id=?", (cid,))
    prows = "".join(f"<tr><td>{s(d['name'])}</td><td>{s(d['gender'])}</td><td class='num'>{d['age']}</td>"
                    f"<td class='num'>{s(d['id_card'][:6]+'********'+d['id_card'][-4:])}</td></tr>" for d in defs_p)
    stages = ["受理", "指派", "办理", "结案"]
    cur_idx = stages.index(r["status"]) if r["status"] in stages else 0
    steps = "".join(f'<span class="flow-step {"done" if i <= cur_idx else ""}">{st}</span>'
                    + ('<span class="flow-arrow">→</span>' if i < 3 else '') for i, st in enumerate(stages))
    tl = "".join(f'<div class="tl-item"><div class="tl-t">{s(p["stage"])} · {s(p["operator"])}</div>'
                 f'<div class="tl-d">{str(p["op_time"])[:16]}　{s(p["remark"])}</div></div>' for p in pro)
    closed = r["status"] == "结案"
    body = f"""<div class="scope-tip"><a href="/cases">← 返回案件列表</a>　|　
      {'已公开裁判卷宗 · 全员可查阅' if closed else '在办案件 · 按承办权限查阅'}</div>
    <div class="card dossier-head" id="dossierHead" data-handler="{s(r['handler_name'])}" data-status="{s(r['status'])}">
      <div class="dossier-no">{s(case_no(r['court_name'], r['filing_date'], r['case_id']))}</div>
      <div class="dossier-title">{s(r['case_name'])}</div>
      <div class="dossier-sub">刑事一审案件 · 案由：{s('、'.join(crimes) or '待关联')} · 
        <span class="badge {'b-closed' if closed else 'b-doing'}">{s(r['status'])}</span></div>
      <div class="flow" style="margin-top:14px">{steps}</div>
    </div>
    <div class="card"><div class="card-hd"><div class="card-t">卷宗基本信息</div></div>
      <table class="dossier-info"><tbody>
      <tr><th>案件名称</th><td>{s(r['case_name'])}</td><th>审理法院</th><td>{s(r['court_name'])}（{s(r['level'])}审级）</td></tr>
      <tr><th>案　由</th><td>{s('、'.join(crimes) or '待关联')}</td><th>承办法官</th><td>{s(r['handler_name'])}</td></tr>
      <tr><th>立案日期</th><td class="num">{str(r['filing_date'])[:10]}</td>
          <th>{'裁判日期' if closed else '在办天数'}</th><td class="num">{str(r['closing_date'])[:10] if closed and r['closing_date'] else (str(r['handle_days']) + ' 天')}</td></tr>
      <tr><th>审理天数</th><td class="num">{r['handle_days']} 天</td><th>公开属性</th><td>{'裁判信息已公开' if closed else '暂未公开（办理中）'}</td></tr>
      </tbody></table></div>
    <div class="card"><div class="card-hd"><div class="card-t">基本案情</div>
      <span style="font-size:11px;color:#9aabc0">依据公开裁判文书摘要整理，当事人信息已匿名化</span></div>
      <div class="fact-box">{s(r['case_fact']) if r['case_fact'] else '案情材料正在整理归档中'}</div></div>
    <div class="grid-2">
      <div class="card"><div class="card-hd"><div class="card-t">当事人信息（被告人）</div></div>
        <table><thead><tr><th>姓名</th><th>性别</th><th>年龄</th><th>证件号码（脱敏）</th></tr></thead><tbody>{prows}</tbody></table>
        <div style="margin-top:14px"><div class="card-t" style="margin-bottom:6px">{'裁判结果' if closed else '审理进展'}</div>
        <div class="verdict-box">{s(r['verdict']) if closed and r['verdict'] else '案件尚在办理中，暂无生效裁判结果'}</div></div></div>
      <div class="card"><div class="card-hd"><div class="card-t">办理流程记录</div></div>
        <div class="timeline">{tl or '<div class="notice-d">暂无进度记录</div>'}</div></div></div>
    <div class="card"><div class="card-hd"><div class="card-t">法律依据（《中华人民共和国刑法》条款）</div></div>
      <table><thead><tr><th style="width:130px">条款号</th><th>条文内容</th></tr></thead><tbody>{drows}</tbody></table></div>"""
    return layout(u, "案件办理详情", "案件管理 / 案件详情", "/cases", body)


def match_crime(crime, catalog):
    """将用户输入规范化到案例库罪名（支持「盗窃」「盗窃案」等简称）。"""
    cn = re.sub(r"\s+", "", crime or "")
    core = cn.replace("罪", "").replace("案", "")
    if not core:
        return None
    for c in catalog:
        name = c["crime"]
        if name == cn or name.replace("罪", "") == core:
            return c
    for c in catalog:
        short = c["crime"].replace("罪", "")
        if core in short or short in core:
            return c
    return None


def search_page(u, crime="", articles="", keywords=""):
    catalog = crime_catalog()
    matched = match_crime(crime, catalog)
    crime = (crime or "").strip()
    articles = (articles or "").strip()
    keywords = (keywords or "").strip()
    unknown = bool(crime and not matched)
    empty_input = not (crime or articles or keywords)
    rows = [] if (unknown or empty_input) else similar_data(u, matched["crime"] if matched else crime, articles, keywords)
    badge = {"结案": "b-closed", "办理": "b-doing", "指派": "b-assign", "受理": "b-accept"}
    trs = ""
    for i, r in enumerate(rows[:10], 1):
        sim = float(r["similarity"])
        fact = (r.get("case_fact") or "")[:110] + ("…" if len(r.get("case_fact") or "") > 110 else "")
        trs += (f"<tr data-handler=\"{s(r['handler_name'])}\" data-status=\"{s(r['status'])}\">"
                f"<td class='num'>{i}</td><td><b><a href='/case/{r['case_id']}'>{s(r['case_name'])}</a></b>"
                f"<br><span style='color:#9aabc0;font-size:11px'>{s(r.get('matched_crime') or '')}</span></td>"
                f"<td><div class='bar-bg'><div class='bar-fg' style='width:{min(100,sim):.0f}%'></div></div>"
                f"<span class='sim-hi num'>{sim:.2f}</span></td>"
                f"<td class='num'>{float(r['crime_score']):.1f}</td><td class='num'>{float(r['article_score']):.2f}</td>"
                f"<td class='num'>{float(r['keyword_score']):.2f}</td>"
                f"<td><span class='badge {badge.get(r['status'],'b-accept')}'>{s(r['status'])}</span></td>"
                f"<td style='white-space:normal;max-width:320px;line-height:1.7'>{s(fact)}</td></tr>")
    chips = "".join(
        f'<button type="button" class="crime-chip" data-crime="{s(c["crime"])}" '
        f'data-articles="{s(c["articles"])}" data-keywords="{s(c["keywords"])}">'
        f'<b>{s(c["crime"])}</b><span>{s(c["articles"])}</span></button>' for c in catalog)
    if empty_input:
        result_html = ('<div class="empty-search"><div class="empty-t">请输入类案检索条件</div>'
                       '<div class="empty-d">可填写罪名、条款号或案情关键词后点击「相似度检索」，'
                       '也可在罪名输入框获得联想提示，或点击下方候选罪名一键填入。</div>'
                       f'<div class="chip-row">{chips}</div></div>')
    elif unknown:
        result_html = (f'<div class="empty-search"><div class="empty-t">案例库中暂无「{s(crime)}」罪名</div>'
                       '<div class="empty-d">本系统当前收录 6 类刑事罪名，请从下方候选罪名中选择，或直接在罪名输入框中键入关键字获得联想提示。</div>'
                       f'<div class="chip-row">{chips}</div></div>')
    elif not rows:
        result_html = ('<div class="empty-search"><div class="empty-t">未检索到同时满足全部条件的类案</div>'
                       '<div class="empty-d">可尝试放宽条款号或案情关键词，或点击下方「仅按罪名检索」。</div>'
                       f'<button class="btn btn-primary" style="margin-top:12px" id="onlyCrimeBtn">仅按「{s(matched["crime"] if matched else crime)}」检索</button>'
                       f'<div class="chip-row">{chips}</div></div>')
    else:
        result_html = (f'<table><thead><tr><th>排名</th><th>案件名称 / 罪名</th><th>综合相似度</th>'
                       '<th>罪名分</th><th>法条分</th><th>关键词分</th><th>状态</th><th>基本案情摘要</th></tr></thead>'
                       f'<tbody>{trs}</tbody></table>')
    body = f"""<div class="scope-tip">类案检索面向公开案例库；在办案件按当前角色权限过滤，点击案件名称可查阅完整卷宗与基本案情</div>
    <div class="card"><div class="card-hd"><div class="card-t">类案检索条件</div>
      <span style="font-size:11px;color:#9aabc0">罪名 40 分 + 法条条款 40 分 + 案情关键词 20 分</span></div>
      <form method="post" action="/search" class="toolbar" id="searchForm" style="margin-bottom:10px">
      <span style="color:#5c708a">罪名</span>
      <span class="crime-wrap"><input class="inp" id="crimeInput" name="crime" value="{s(crime)}" autocomplete="off" style="width:150px" placeholder="输入罪名或简称">
        <div class="suggest-box" id="crimeSuggest"></div></span>
      <span style="color:#5c708a">条款号</span><input class="inp" id="articlesInput" name="articles" value="{s(articles)}" style="width:170px" placeholder="如 第264条">
      <span style="color:#5c708a">案情关键词</span><input class="inp" id="keywordsInput" name="keywords" value="{s(keywords)}" style="width:220px" placeholder="逗号分隔">
      <button class="btn btn-primary">相似度检索</button><button type="button" class="btn btn-light" id="resetSearch">重置</button></form>
      <div class="chip-label">案例库可检索罪名（点击自动填入罪名、条款与关键词）：</div>
      <div class="chip-row">{chips}</div></div>
    <div class="card"><div class="card-hd"><div class="card-t">类案匹配结果（按相似度降序，共 {len(rows)} 条）</div>
      {legend([("罪名 40 分 + 法条 40 分 + 关键词 20 分", "#2b7de9")])}</div>
      {result_html}</div>"""
    return layout(u, "类案检索", "类案检索", "/search", body, {"catalog": catalog})


def stats_page(u):
    k = kpi_data(u); c = chart_data(u); combo = combo_data(u); rank = rank_data(u)
    sc, sp = scope_cond(u, "cc.case_id")
    st = q(f"""SELECT cat.category_name AS 罪名大类, COUNT(*) AS 案件数,
                     SUM(CASE WHEN k.status=N'结案' THEN 1 ELSE 0 END) AS 结案数,
                     ROUND(100.0*SUM(CASE WHEN k.status=N'结案' THEN 1 ELSE 0 END)/COUNT(*),1) AS 结案率,
                     ISNULL(AVG(CASE WHEN k.status=N'结案' THEN k.handle_days END),0) AS 平均审理天数
              FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
              JOIN dbo.CrimeCategory cat ON cat.crime_id=cr.crime_id
              JOIN dbo.V_CaseFullInfo k ON k.case_id=cc.case_id
              WHERE {sc} GROUP BY cat.category_name""", sp)
    rmax = max([r["value"] for r in rank], default=1)
    rrows = "".join(f'<div class="rank-row"><span class="rank-no">{i}</span><span class="rank-lbl">{s(r["label"])}</span>'
                    f'<div class="rank-track"><div class="rank-fill" style="width:{100*r["value"]/max(1,rmax):.0f}%"></div></div>'
                    f'<span class="rank-val">{r["value"]} 件</span></div>' for i, r in enumerate(rank, 1))
    trows = "".join(f"<tr><td>{s(r['罪名大类'])}</td><td class='num'>{r['案件数']}</td><td class='num'>{r['结案数']}</td>"
                    f"<td class='num'>{round(float(r['结案率']),1)}%</td><td class='num'>{round(float(r['平均审理天数']),1)}</td></tr>" for r in st)
    scope_note = ("统计口径：仅已结案公开卷宗" if u["role_name"] == "律师" else
                  "统计口径：本人承办的在办案件 + 全部已结案公开卷宗" if u["role_name"] == "法官" else
                  "统计口径：全部案件（含在办与已结案公开卷宗）")
    body = f'<div class="scope-tip">{scope_note}　|　鼠标悬停可查看数值，点击图形可下钻案件</div>' + kpi_cards(k) + f"""<div class="grid-2">
      <div class="card"><div class="card-hd"><div class="card-t">高频罪名排行</div></div>{rrows}</div>
      <div class="card"><div class="card-hd"><div class="card-t">各法院结案量与结案率</div>
        {legend([("案件总数", "#7cb7ff"), ("结案数", "#2b7de9"), ("结案率", "#f2b13c")])}</div>
        <div id="chart-combo"></div></div></div>
    <div class="card"><div class="card-hd"><div class="card-t">按罪名大类统计</div></div>
      <table><thead><tr><th>罪名大类</th><th>案件数</th><th>结案数</th><th>结案率</th><th>平均审理天数</th></tr></thead>
      <tbody>{trows}</tbody></table></div>"""
    return layout(u, "统计分析", "统计分析", "/stats", body, {"combo": combo})


def alerts_page(u):
    if u["role_name"] == "律师":
        body = ('<div class="scope-tip">当前身份：律师 · 仅可查阅已结案公开卷宗，不涉及在办案件督办</div>'
                '<div class="card"><div class="card-t">预警督办仅面向在办案件承办人员</div>'
                '<div class="notice-d" style="margin-top:10px">律师角色仅提供已公开裁判文书的检索与查阅，'
                '不参与在办案件办理与超期督办，因此本页不展示任何在办案件或预警信息。</div>'
                '<a class="btn btn-primary" style="display:inline-block;margin-top:16px;line-height:32px" href="/cases">查阅已结案公开卷宗</a></div>')
        return layout(u, "预警督办", "预警督办", "/alerts", body)
    rows = q("""SELECT a.alert_id,a.case_id,c.case_name,a.alert_time,a.message,c.status,
                       c.filing_date,v.handler_name,DATEDIFF(DAY,c.filing_date,GETDATE()) AS overdue_days
                FROM dbo.Alert a JOIN dbo.[Case] c ON c.case_id=a.case_id
                LEFT JOIN dbo.V_CaseFullInfo v ON v.case_id=c.case_id
                ORDER BY a.alert_time DESC""")
    if u["role_name"] == "法官":
        rows = [r for r in rows if r["handler_name"] == u["name"]]
    items = "".join(f"""<div class="notice-row" data-handler="{s(r['handler_name'])}"><div class="notice-ic">⚑</div><div style="flex:1">
      <div class="notice-t"><a href="/case/{r['case_id']}">{s(r['case_name'])}</a><span class="tag">已超期 {r['overdue_days']} 天</span></div>
      <div class="notice-d">承办法官：{s(r['handler_name'])}　|　当前状态：{s(r['status'])}　|　提醒时间：{str(r['alert_time'])[:16]}</div></div>
      <a class="btn btn-light" href="/case/{r['case_id']}">查看卷宗</a></div>""" for r in rows)
    body = f"""<div class="card"><div class="card-hd"><div class="card-t">待督办案件（共 {len(rows)} 件）</div>
      <span style="font-size:11px;color:#9aabc0">按超期提醒时间排序</span></div>
      {items or '<div class="notice-d">当前无超期督办事项</div>'}
      <div class="notice-d" style="padding:10px 4px 2px;border-top:1px solid #f0f3f8">超期标准：立案后 90 天仍未结案</div></div>
    <div class="card"><div class="card-hd"><div class="card-t">督办处置流程</div>
      <span style="font-size:11px;color:#9aabc0">自动提醒 · 闭环销号</span></div>
      <div class="flow" style="margin-bottom:8px"><span class="flow-step">自动提醒</span><span class="flow-arrow">→</span><span class="flow-step">法官核实</span><span class="flow-arrow">→</span><span class="flow-step">补录进度</span><span class="flow-arrow">→</span><span class="flow-step done">结案销号</span></div>
      <div class="notice-d">承办法官核实办理进度并及时补录审理环节，案件结案归档后提醒自动销号。</div>
    </div>"""
    return layout(u, "预警督办", "预警督办", "/alerts", body)


def users_page(u, msg="", ok=False):
    if u["role_name"] != "系统管理员":
        return layout(u, "无权访问", "系统管理", "/users",
                      '<div class="card"><div class="card-t">仅系统管理员可查看账号权限管理</div>'
                      '<div class="notice-d" style="margin-top:10px">如需调整账号或角色，请联系系统管理员。</div></div>')
    rows = q("SELECT u.user_id,u.username,u.name,r.role_name,u.phone,u.email FROM dbo.[User] u JOIN dbo.Role r ON r.role_id=u.role_id ORDER BY u.user_id")
    roles = q("SELECT role_id,role_name,description FROM dbo.Role ORDER BY role_id")
    trs = "".join(f"<tr><td class='num'>{r['user_id']}</td><td><b>{s(r['username'])}</b></td><td>{s(r['name'])}</td>"
                  f"<td><span class='badge b-doing'>{s(r['role_name'])}</span></td><td>{s(r['phone'])}</td><td>{s(r['email'])}</td>"
                  f"<td><span class='badge b-closed'>启用</span></td></tr>" for r in rows)
    rrs = "".join(f"<div class='notice-row'><div class='notice-ic' style='background:#eaf3ff;color:#2b7de9'>☰</div>"
                  f"<div><div class='notice-t'>{s(r['role_name'])}</div><div class='notice-d'>{s(r['description'])}</div></div></div>" for r in roles)
    role_opts = "".join(f"<option value='{r['role_id']}'>{s(r['role_name'])}</option>" for r in roles)
    tip = (f'<div class="scope-tip" style="{"#e9f8f0;border-color:#c8ebdd;color:#16805d" if ok else "#fff4ea;border-color:#f7dcc2;color:#b96a1b"}">'
           f'{s(msg)}</div>') if msg else ""
    body = f"""{tip}<div id="adminOnly"><div class="scope-tip">本页仅系统管理员可见，用于维护办案账号与角色分工、统一开户；普通角色登录后不显示该菜单</div>
    <div class="grid-32"><div class="card"><div class="card-hd"><div class="card-t">系统账号列表（共 {len(rows)} 个）</div>
      <button type="button" class="btn btn-primary" id="openAddUserBtn">＋ 新增账号</button></div>
      <table><thead><tr><th>编号</th><th>用户账号</th><th>姓名</th><th>角色</th><th>联系电话</th><th>邮箱</th><th>状态</th></tr></thead>
      <tbody>{trs}</tbody></table></div>
    <div class="card"><div class="card-hd"><div class="card-t">角色与案件可见范围</div></div>{rrs}
      <div class="notice-d" style="margin-top:10px;line-height:1.9">
      已结案公开卷宗所有角色均可查阅；在办案件按角色区分：法官仅见本人承办案件，录入员可登记办理记录，律师仅检索已公开裁判文书。</div></div></div></div>
    <div class="modal-mask" id="addUserModal"><div class="modal-box">
      <div class="modal-hd"><b>新增系统账号</b><button type="button" class="modal-close" id="closeAddUserBtn">×</button></div>
      <form method="post" action="/users/add" id="addUserForm">
        <div class="modal-body">
          <div class="fld"><label>用户账号（3～30 位字母、数字或下划线）</label><input name="username" required pattern="[A-Za-z0-9_]{{3,30}}" placeholder="如 judge04"></div>
          <div class="modal-grid"><div class="fld"><label>姓名</label><input name="name" required placeholder="请输入姓名"></div>
          <div class="fld"><label>角色</label><select name="role_id" class="sel modal-sel">{role_opts}</select></div></div>
          <div class="modal-grid"><div class="fld"><label>联系电话</label><input name="phone" required placeholder="请输入联系电话"></div>
          <div class="fld"><label>邮箱</label><input name="email" type="email" required placeholder="请输入邮箱"></div></div>
          <div class="fld"><label>初始登录密码</label><input name="password" type="text" required placeholder="请设置初始密码"></div>
        </div>
        <div class="modal-ft"><button type="button" class="btn btn-light" id="cancelAddUserBtn">取消</button><button type="submit" class="btn btn-primary">确认开户</button></div>
      </form></div></div>
    <script>(function(){{
      var m=document.getElementById('addUserModal');
      function close(){{m.classList.remove('show');}}
      document.getElementById('openAddUserBtn').onclick=function(){{m.classList.add('show');}};
      document.getElementById('closeAddUserBtn').onclick=close;
      document.getElementById('cancelAddUserBtn').onclick=close;
      m.addEventListener('click',function(e){{if(e.target===m)close();}});
    }})();</script>"""
    return layout(u, "账号权限", "账号权限", "/users", body)


class Handler(BaseHTTPRequestHandler):
    def send(self, text, ctype="text/html; charset=utf-8", status=200, cookie=None):
        b = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(b)

    def redirect(self, url, cookie=None):
        self.send_response(302)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def static(self, name):
        p = os.path.join(BASE, name.lstrip("/"))
        if os.path.exists(p):
            ctype = "text/css; charset=utf-8" if name.endswith(".css") else "application/javascript; charset=utf-8"
            self.send(open(p, encoding="utf-8").read(), ctype)
        else:
            self.send("Not Found", status=404)

    def form(self):
        n = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode("utf-8")).items()} if n else {}

    def do_GET(self):
        p = urlparse(self.path).path
        qs = parse_qs(urlparse(self.path).query)
        if p in ("/ui.css", "/ui.js"):
            return self.static(p)
        if p in ("/", "/login"):
            return self.send(login_page())
        u = current_user(self)
        if not u:
            return self.redirect("/login")
        if p == "/logout":
            m = re.search(r"LCSESSION=([0-9a-f]{32})", self.headers.get("Cookie", ""))
            if m:
                SESSIONS.pop(m.group(1), None)
            return self.redirect("/login", "LCSESSION=; Path=/; Max-Age=0; SameSite=Lax")
        routes = {
            "/dashboard": lambda: self.send(dashboard_page(u)),
            "/cases": lambda: self.send(cases_page(u, qs.get("kw", [""])[0], qs.get("status", [""])[0],
                                                    qs.get("crime", [""])[0], qs.get("court", [""])[0])),
            "/search": lambda: self.send(search_page(u, qs.get("crime", [""])[0],
                                                     qs.get("articles", [""])[0],
                                                     qs.get("keywords", [""])[0])),
            "/stats": lambda: self.send(stats_page(u)),
            "/alerts": lambda: self.send(alerts_page(u)),
            "/users": lambda: self.send(users_page(u, qs.get("msg", [""])[0], qs.get("ok", ["0"])[0] == "1")),
        }
        if p.startswith("/case/"):
            try:
                cid = int(p.split("/")[-1])
            except ValueError:
                return self.send("Not Found", status=404)
            return self.send(case_detail_page(u, cid))
        routes.get(p, lambda: self.send("Not Found", status=404))()

    def do_POST(self):
        p = urlparse(self.path).path
        f = self.form()
        if p == "/login":
            r = q("SELECT user_id FROM dbo.[User] WHERE username=? AND password=?",
                  (f.get("username", ""), f.get("password", "")))
            if r:
                uid = r[0]["user_id"]
                q("INSERT INTO dbo.LoginLog(user_id,login_time,ip) VALUES (?,GETDATE(),?)",
                  (uid, self.client_address[0]))
                tok = uuid.uuid4().hex
                SESSIONS[tok] = user_by_id(uid)
                return self.redirect("/dashboard", f"LCSESSION={tok}; Path=/; HttpOnly; SameSite=Lax")
            return self.send(login_page("账号或密码错误"))
        u = current_user(self)
        if not u:
            return self.redirect("/login")
        if p == "/search":
            return self.send(search_page(u, f.get("crime", ""), f.get("articles", ""), f.get("keywords", "")))
        if p == "/users/add":
            if u["role_name"] != "系统管理员":
                return self.send("无权访问", status=403)
            un = f.get("username", "").strip()
            name = f.get("name", "").strip()
            pw = f.get("password", "").strip()
            phone = f.get("phone", "").strip()
            email = f.get("email", "").strip()
            role_id = f.get("role_id", "").strip()
            err = ""
            if not re.match(r"^[A-Za-z0-9_]{3,30}$", un):
                err = "用户账号须为 3～30 位字母、数字或下划线"
            elif not name or not pw or not phone or not email:
                err = "姓名、初始密码、联系电话和邮箱均不能为空"
            elif not role_id.isdigit() or not q("SELECT role_id FROM dbo.Role WHERE role_id=?", (int(role_id),)):
                err = "请选择有效角色"
            elif q("SELECT user_id FROM dbo.[User] WHERE username=?", (un,)):
                err = "用户账号「" + un + "」已存在"
            if err:
                return self.redirect("/users?ok=0&msg=" + quote(err))
            cn = pyodbc.connect(CONN)
            try:
                cn.execute("INSERT INTO dbo.[User](username,password,name,phone,email,role_id) VALUES (?,?,?,?,?,?)",
                           (un, pw, name, phone, email, int(role_id)))
                cn.commit()
            finally:
                cn.close()
            return self.redirect("/users?ok=1&msg=" + quote("账号「" + un + "」已创建，可使用初始密码登录"))
        self.send("Not Found", status=404)


if __name__ == "__main__":
    print(f"法律案例管理与类案检索系统已启动: http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
