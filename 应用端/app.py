# -*- coding: utf-8 -*-
"""法律案例管理与类案检索系统 —— 应用端（Python 标准库 + pyodbc，真实连接 SQL Server LegalCaseDB）
启动：python app.py  然后浏览器访问 http://127.0.0.1:8765
"""
import os, json, html, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote
import pyodbc

BASE = os.path.dirname(os.path.abspath(__file__))
CONN = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=LegalCaseDB;Trusted_Connection=yes;"
PORT = 8765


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


def kpi_data():
    r = q("""SELECT (SELECT COUNT(*) FROM dbo.[Case]) AS total,
                    (SELECT COUNT(*) FROM dbo.[Case] WHERE status=N'结案') AS closed,
                    (SELECT COUNT(*) FROM dbo.Alert WHERE alert_type=N'超期预警') AS alerts,
                    (SELECT ISNULL(AVG(handle_days),0) FROM dbo.V_CaseFullInfo WHERE status=N'结案') AS avg_days""")[0]
    r["rate"] = round(100.0 * r["closed"] / r["total"], 1) if r["total"] else 0
    r["avg_days"] = round(float(r["avg_days"]), 1)
    return r


def chart_data():
    area = q("""SELECT CONVERT(varchar(4),YEAR(filing_date))+'-Q'+CONVERT(varchar(1),DATEPART(QUARTER,filing_date)) AS q,
                       COUNT(*) AS n FROM dbo.[Case] GROUP BY YEAR(filing_date),DATEPART(QUARTER,filing_date)
                ORDER BY YEAR(filing_date),DATEPART(QUARTER,filing_date)""")
    closed = q("""SELECT CONVERT(varchar(4),YEAR(closing_date))+'-Q'+CONVERT(varchar(1),DATEPART(QUARTER,closing_date)) AS q,
                        COUNT(*) AS n FROM dbo.[Case] WHERE closing_date IS NOT NULL
                 GROUP BY YEAR(closing_date),DATEPART(QUARTER,closing_date)
                 ORDER BY YEAR(closing_date),DATEPART(QUARTER,closing_date)""")
    cd = {x["q"]: x["n"] for x in closed}
    keys = sorted(set([x["q"] for x in area] + list(cd.keys())))
    area_rows = [{"month": k.replace("-", " "), "filing": next((x["n"] for x in area if x["q"] == k), 0),
                  "closing": cd.get(k, 0)} for k in keys]
    donut = q("SELECT t.court_name AS label, COUNT(*) AS value FROM dbo.[Case] c JOIN dbo.Court t ON t.court_id=c.court_id GROUP BY t.court_name ORDER BY value DESC")
    status = q("SELECT status AS label, COUNT(*) AS value FROM dbo.[Case] GROUP BY status ORDER BY value DESC")
    radar = q("""SELECT cr.crime_name AS label, COUNT(cc.case_id) AS value
                 FROM dbo.Crime cr LEFT JOIN dbo.CaseCrime cc ON cc.crime_id=cr.crime_id
                 GROUP BY cr.crime_name ORDER BY value DESC""")
    return {"area": area_rows, "donut": donut, "radar": radar, "pie": status}


def combo_data():
    rows = q("""SELECT c.court_name AS label, COUNT(*) AS total,
                       SUM(CASE WHEN k.status=N'结案' THEN 1 ELSE 0 END) AS closed
                FROM dbo.Court c LEFT JOIN dbo.[Case] k ON k.court_id=c.court_id
                GROUP BY c.court_name ORDER BY total DESC""")
    for r in rows:
        r["rate"] = round(100.0 * r["closed"] / r["total"]) if r["total"] else 0
    return rows


def rank_data():
    return q("""SELECT cr.crime_name AS label, COUNT(*) AS value
                FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
                GROUP BY cr.crime_name ORDER BY value DESC""")


def similar_data(crime="盗窃罪", articles="第264条,第266条", keywords="盗窃,有期徒刑,罚金"):
    cn = pyodbc.connect(CONN)
    cur = cn.cursor()
    cur.execute("EXEC dbo.usp_SearchSimilarCases @crime_name=?, @article_nos=?, @keywords=?, @user_id=2",
                crime, articles, keywords)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    cn.commit(); cn.close()
    return rows


NAV = [
    ("仪表盘", "/dashboard", "◫", "数据概览"),
    ("案件管理", "/cases", "▤", "业务管理"),
    ("类案检索", "/search", "⌕", "业务管理"),
    ("统计分析", "/stats", "◔", "业务管理"),
    ("预警督办", "/alerts", "⚑", "业务管理"),
    ("账号权限", "/users", "☰", "系统管理"),
]


def layout(page, crumb, active, body, data=None, raw=False):
    nav_html = ""
    for name, href, ico, grp in NAV:
        if grp != "数据概览" and "nav-sep" not in nav_html:
            nav_html += '<div class="nav-sep">业务与管理</div>'
        nav_html += f'<a href="{href}" class="{"active" if active == href else ""}"><span class="ico">{ico}</span>{name}</a>'
    data_js = f"window.__DATA__={j(data or {})};" if data else ""
    content = body if raw else (
        f'<div class="main"><div class="page-title">{page}</div>'
        f'<div class="page-sub">法律案例管理与类案检索系统 · 数据实时来源于 LegalCaseDB</div>{body}</div>')
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{page} - 法律案例管理与类案检索系统</title>
<link rel="stylesheet" href="/ui.css"></head><body>
<div class="sidebar">
  <div class="logo"><div class="logo-mark">法</div><div class="logo-txt">法律案例管理系统<small>LEGAL CASE SYSTEM</small></div></div>
  <div class="nav"><div class="nav-sep">总览</div>{nav_html}</div>
  <div class="side-foot">SQL Server 2022 · v1.0</div>
</div>
<div class="topbar"><div class="crumb">首页 / <b>{crumb}</b></div>
  <div class="top-right"><div class="top-search">⌕ 搜索案件、法条或关键词</div><span class="avatar">张</span><span>张宗正 · 管理员</span></div>
</div>
{content}
<script>{data_js}</script><script src="/ui.js"></script>
<script>if(window.__DATA__ && window.bootCharts) window.bootCharts(window.__DATA__);</script>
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


def login_page():
    return """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>登录 - 法律案例管理与类案检索系统</title>
<link rel="stylesheet" href="/ui.css"></head><body class="login-body"><div class="login-box">
<div class="login-left"><span class="login-badge">JXUFE · 数据库系统期末大项目</span>
<h1>法律案例管理<br>与类案检索系统</h1>
<p>面向刑事案例的结构化管理与类案辅助检索平台，基于《刑法》条款精确关联，支持多角色协同办理、状态流转与超期督办。</p>
<div class="login-feats"><div>▸ 16 张规范化业务表 · 条款级法条关联</div>
<div>▸ 罪名 + 条款 + 关键词加权类案相似度检索</div>
<div>▸ 受理→指派→办理→结案全流程校验</div>
<div>▸ 多维统计分析与超期预警自动督办</div></div></div>
<div class="login-right"><h2>账号登录</h2><div class="sub">请输入账号与密码进入系统</div>
<form method="post" action="/login">
<div class="fld"><label>用户账号</label><input name="username" value="admin" placeholder="请输入用户账号"></div>
<div class="fld"><label>登录密码</label><input name="password" type="password" value="123456" placeholder="请输入登录密码"></div>
<button class="login-btn">登 录</button></form>
<div class="login-role">支持角色：系统管理员 / 法官 / 律师 / 录入员</div></div></div></body></html>"""


def dashboard_page():
    k = kpi_data(); c = chart_data()
    body = kpi_cards(k)
    body += f"""<div class="card"><div class="card-hd"><div class="card-t">案件立案与结案趋势</div>
      {legend([("立案数", "#2b7de9"), ("结案数", "#1cb98a")])}
      </div><div id="chart-area"></div></div>
    <div class="grid-3">
      <div class="card"><div class="card-hd"><div class="card-t">罪名分布雷达图</div></div><div class="chart-wrap" id="chart-radar"></div></div>
      <div class="card"><div class="card-hd"><div class="card-t">法院案件占比</div></div><div class="chart-wrap" id="chart-donut"></div></div>
      <div class="card"><div class="card-hd"><div class="card-t">办理状态占比</div>
        {legend([("结案", "#2b7de9"), ("办理", "#38c9a5"), ("受理", "#8a74e8")])}</div><div class="chart-wrap" id="chart-pie"></div></div>
    </div>"""
    return layout("仪表盘分析", "仪表盘", "/dashboard", body, c)


def cases_page():
    rows = q("""SELECT v.case_id,v.case_name,court_name,status,filing_date,handler_name,handle_days,
                      ISNULL((SELECT TOP 1 cr.crime_name FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id WHERE cc.case_id=v.case_id),N'待关联') AS crime
               FROM dbo.V_CaseFullInfo v ORDER BY v.case_id""")
    badge = {"结案": "b-closed", "办理": "b-doing", "指派": "b-assign", "受理": "b-accept"}
    trs = ""
    for r in rows:
        trs += (f"<tr><td class='num'>{r['case_id']}</td><td><b>{s(r['case_name'])}</b></td><td>{s(r['crime'])}</td>"
                f"<td>{s(r['court_name'])}</td><td><span class='badge {badge.get(r['status'],'b-accept')}'>{s(r['status'])}</span></td>"
                f"<td class='num'>{str(r['filing_date'])[:10]}</td><td>{s(r['handler_name'])}</td>"
                f"<td class='ops'><span><a href='/case/{r['case_id']}'>详情</a></span><span>办理</span><span>归档</span></td></tr>")
    body = f"""<div class="toolbar"><input class="inp" style="width:220px" placeholder="按案件名称 / 关键词检索">
      <select class="sel"><option>全部状态</option><option>受理</option><option>指派</option><option>办理</option><option>结案</option></select>
      <select class="sel"><option>全部罪名</option><option>盗窃罪</option><option>诈骗罪</option><option>故意伤害罪</option></select>
      <button class="btn btn-primary">＋ 新增案件</button><button class="btn btn-light">批量导入</button></div>
    <div class="card"><div class="card-hd"><div class="card-t">案件列表（共 {len(rows)} 条）</div><span style="font-size:11px;color:#9aabc0">每页 10 条</span></div>
    <table><thead><tr><th>序号</th><th>案件名称</th><th>主要罪名</th><th>审理法院</th><th>办理状态</th><th>立案日期</th><th>承办法官</th><th>操作</th></tr></thead>
    <tbody>{trs}</tbody></table></div>"""
    return layout("案件管理", "案件管理", "/cases", body)


def case_detail_page(cid):
    r = q("SELECT * FROM dbo.V_CaseFullInfo WHERE case_id=?", (cid,))[0]
    pro = q("SELECT stage,op_time,operator,remark FROM dbo.Progress WHERE case_id=? ORDER BY op_time", (cid,))
    defs = q("""SELECT cr.crime_name,s.article_no,s.law_name FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
                LEFT JOIN dbo.CaseStatute cs ON cs.case_id=cc.case_id LEFT JOIN dbo.Statute s ON s.statute_id=cs.statute_id WHERE cc.case_id=?""", (cid,))
    steps = "".join(f'<span class="flow-step {"done" if p["stage"] in ("受理","指派","办理","结案") else ""}">{s(p["stage"])}</span>'
                    + ('<span class="flow-arrow">→</span>' if i < 3 else '')
                    for i, p in enumerate(pro))
    if not steps:
        steps = '<span class="flow-step">受理</span><span class="flow-arrow">→</span><span class="flow-step">指派</span><span class="flow-arrow">→</span><span class="flow-step">办理</span><span class="flow-arrow">→</span><span class="flow-step">结案</span>'
    tl = "".join(f'<div class="tl-item"><div class="tl-t">{s(p["stage"])} · {s(p["operator"])}</div>'
                 f'<div class="tl-d">{str(p["op_time"])[:16]}　{s(p["remark"])}</div></div>' for p in pro)
    drows = "".join(f"<tr><td>{s(d['crime_name'])}</td><td>{s(d['article_no'])}</td><td>{s(d['law_name'])}</td></tr>" for d in defs)
    defs_p = q("SELECT name,gender,age,id_card FROM dbo.Defendant WHERE case_id=?", (cid,))
    prows = "".join(f"<tr><td>{s(d['name'])}</td><td>{s(d['gender'])}</td><td class='num'>{d['age']}</td>"
                    f"<td class='num'>{s(d['id_card'][:6]+'********'+d['id_card'][-4:])}</td></tr>" for d in defs_p)
    body = f"""<div class="card"><div class="card-hd"><div class="card-t">{s(r['case_name'])} · 案件办理详情</div>
      <button class="btn btn-primary">登记办理环节</button></div>
      <div class="toolbar" style="margin-bottom:8px"><span class="badge b-doing">{s(r['status'])}</span>
      <span style="color:#7f91a8">审理法院：{s(r['court_name'])}　|　承办法官：{s(r['handler_name'])}　|　立案日期：{str(r['filing_date'])[:10]}　|　审理天数：{r['handle_days']} 天</span></div>
      <div class="flow">{steps}</div></div>
    <div class="grid-2"><div class="card"><div class="card-hd"><div class="card-t">办理进度记录</div></div><div class="timeline">{tl or '<div class="notice-d">暂无进度记录</div>'}</div></div>
    <div class="card"><div class="card-hd"><div class="card-t">关联罪名与《刑法》条款</div></div>
      <table><thead><tr><th>罪名</th><th>条款号</th><th>法律依据</th></tr></thead><tbody>{drows}</tbody></table>
      <div style="margin-top:14px"><div class="card-t" style="margin-bottom:6px">判决结果</div>
      <div style="font-size:12px;color:#465b76;line-height:1.8">{s(r['verdict']) or '尚在办理中'}</div></div></div></div>
    <div class="card"><div class="card-hd"><div class="card-t">被告人信息（案件与被告人一对多关系）</div></div>
      <table><thead><tr><th>姓名</th><th>性别</th><th>年龄</th><th>证件号码（脱敏）</th></tr></thead><tbody>{prows}</tbody></table></div>"""
    return layout("案件办理详情", "案件管理 / 案件详情", "/cases", body)


def search_page(crime="盗窃罪", articles="第264条,第266条", keywords="盗窃,有期徒刑,罚金"):
    rows = similar_data(crime, articles, keywords)
    badge = {"结案": "b-closed", "办理": "b-doing", "受理": "b-accept"}
    trs = ""
    for i, r in enumerate(rows[:8], 1):
        sim = float(r["similarity"])
        trs += (f"<tr><td class='num'>{i}</td><td><b>{s(r['case_name'])}</b></td>"
                f"<td><div class='bar-bg'><div class='bar-fg' style='width:{min(100,sim):.0f}%'></div></div>"
                f"<span class='sim-hi num'>{sim:.2f}</span></td>"
                f"<td class='num'>{float(r['crime_score']):.1f}</td><td class='num'>{float(r['article_score']):.2f}</td>"
                f"<td class='num'>{float(r['keyword_score']):.2f}</td>"
                f"<td><span class='badge {badge.get(r['status'],'b-accept')}'>{s(r['status'])}</span></td>"
                f"<td style='white-space:normal;max-width:290px'>{s(r['verdict'])}</td></tr>")
    body = f"""<div class="card"><div class="card-hd"><div class="card-t">类案检索条件</div><span style="font-size:11px;color:#9aabc0">调用 usp_SearchSimilarCases</span></div>
      <form method="post" action="/search" class="toolbar" style="margin-bottom:0">
      <span style="color:#5c708a">罪名</span><input class="inp" name="crime" value="{s(crime)}" style="width:130px">
      <span style="color:#5c708a">条款号</span><input class="inp" name="articles" value="{s(articles)}" style="width:180px">
      <span style="color:#5c708a">案情关键词</span><input class="inp" name="keywords" value="{s(keywords)}" style="width:220px">
      <button class="btn btn-primary">相似度检索</button></form></div>
    <div class="card"><div class="card-hd"><div class="card-t">类案匹配结果（按相似度降序，共 {len(rows)} 条）</div>
      {legend([("罪名 40 分 + 法条 40 分 + 关键词 20 分", "#2b7de9")])}</div>
      <table><thead><tr><th>排名</th><th>案件名称</th><th>综合相似度</th><th>罪名分</th><th>法条分</th><th>关键词分</th><th>状态</th><th>判决要点</th></tr></thead>
      <tbody>{trs}</tbody></table></div>"""
    return layout("类案检索", "类案检索", "/search", body)


def stats_page():
    k = kpi_data(); c = chart_data(); combo = combo_data(); rank = rank_data()
    st = q("""SELECT cat.category_name AS 罪名大类, COUNT(*) AS 案件数,
                     SUM(CASE WHEN k.status=N'结案' THEN 1 ELSE 0 END) AS 结案数,
                     ROUND(100.0*SUM(CASE WHEN k.status=N'结案' THEN 1 ELSE 0 END)/COUNT(*),1) AS 结案率,
                     ISNULL(AVG(CASE WHEN k.status=N'结案' THEN k.handle_days END),0) AS 平均审理天数
              FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
              JOIN dbo.CrimeCategory cat ON cat.crime_id=cr.crime_id
              JOIN dbo.V_CaseFullInfo k ON k.case_id=cc.case_id
              GROUP BY cat.category_name""")
    rrows = "".join(f'<div class="rank-row"><span class="rank-no">{i}</span><span class="rank-lbl">{s(r["label"])}</span>'
                    f'<div class="rank-track"><div class="rank-fill" style="width:{100*r["value"]/max(1,rank[0]["value"]):.0f}%"></div></div>'
                    f'<span class="rank-val">{r["value"]} 件</span></div>' for i, r in enumerate(rank, 1))
    trows = "".join(f"<tr><td>{s(r['罪名大类'])}</td><td class='num'>{r['案件数']}</td><td class='num'>{r['结案数']}</td>"
                    f"<td class='num'>{round(float(r['结案率']),1)}%</td><td class='num'>{round(float(r['平均审理天数']),1)}</td></tr>" for r in st)
    body = kpi_cards(k) + f"""<div class="grid-2">
      <div class="card"><div class="card-hd"><div class="card-t">高频罪名排行</div></div>{rrows}</div>
      <div class="card"><div class="card-hd"><div class="card-t">各法院结案量与结案率</div>
        {legend([("案件总数", "#7cb7ff"), ("结案数", "#2b7de9"), ("结案率", "#f2b13c")])}</div>
        <div id="chart-combo"></div></div></div>
    <div class="card"><div class="card-hd"><div class="card-t">按罪名大类统计（usp_CaseStatistics）</div></div>
      <table><thead><tr><th>罪名大类</th><th>案件数</th><th>结案数</th><th>结案率</th><th>平均审理天数</th></tr></thead>
      <tbody>{trows}</tbody></table></div>"""
    return layout("统计分析", "统计分析", "/stats", body, {"combo": combo})


def alerts_page():
    rows = q("""SELECT a.alert_id,c.case_name,a.alert_type,a.alert_time,a.message,c.status
                FROM dbo.Alert a JOIN dbo.[Case] c ON c.case_id=a.case_id ORDER BY a.alert_time DESC""")
    threshold = q("SELECT param_value FROM dbo.SysConfig WHERE param_name='overdue_days'")[0]["param_value"]
    items = "".join(f"""<div class="notice-row"><div class="notice-ic">⚑</div><div style="flex:1">
      <div class="notice-t">{s(r['case_name'])}<span class="tag">{s(r['alert_type'])}</span></div>
      <div class="notice-d">{s(r['message'])}　|　触发时间：{str(r['alert_time'])[:16]}　|　当前状态：{s(r['status'])}</div></div>
      <button class="btn btn-light">督办处理</button></div>""" for r in rows)
    body = f"""<div class="toolbar"><span class="badge b-accept">预警阈值：立案后 {s(threshold)} 天未结案</span>
      <span style="color:#8b9cb4">由触发器 trg_Case_OverdueAlert 自动生成，同一案件不重复预警</span></div>
    <div class="card"><div class="card-hd"><div class="card-t">超期督办预警（共 {len(rows)} 条）</div><button class="btn btn-primary">全部标记已阅</button></div>
      {items or '<div class="notice-d">当前无超期预警</div>'}</div>
    <div class="grid-2"><div class="card"><div class="card-hd"><div class="card-t">预警触发规则</div></div>
      <table><tbody>
      <tr><td style="color:#7f91a8;width:110px">阈值来源</td><td>SysConfig 表 overdue_days 参数（当前 {s(threshold)} 天）</td></tr>
      <tr><td style="color:#7f91a8">触发条件</td><td>案件状态不为“结案”且立案天数超过阈值</td></tr>
      <tr><td style="color:#7f91a8">去重策略</td><td>同一案件同类型预警仅生成一次，不重复写入</td></tr>
      <tr><td style="color:#7f91a8">触发时机</td><td>Case 表 INSERT / UPDATE 后由 trg_Case_OverdueAlert 执行</td></tr>
      </tbody></table></div>
    <div class="card"><div class="card-hd"><div class="card-t">督办处置流程</div></div>
      <div class="flow"><span class="flow-step">自动预警</span><span class="flow-arrow">→</span><span class="flow-step">法官督办</span><span class="flow-arrow">→</span><span class="flow-step">补录进度</span><span class="flow-arrow">→</span><span class="flow-step done">结案销号</span></div>
      <div class="notice-d" style="margin-top:12px;line-height:1.9">预警信息写入 Alert 表并实时展示在督办页面，承办法官据此催办案件；完成结案后触发器不再新增预警，形成闭环管理。</div>
    </div></div>"""
    return layout("预警督办", "预警督办", "/alerts", body)


def users_page():
    rows = q("SELECT u.user_id,u.username,u.name,r.role_name,u.phone,u.email FROM dbo.[User] u JOIN dbo.Role r ON r.role_id=u.role_id ORDER BY u.user_id")
    roles = q("SELECT role_name,description FROM dbo.Role ORDER BY role_id")
    trs = "".join(f"<tr><td class='num'>{r['user_id']}</td><td><b>{s(r['username'])}</b></td><td>{s(r['name'])}</td>"
                  f"<td><span class='badge b-doing'>{s(r['role_name'])}</span></td><td>{s(r['phone'])}</td><td>{s(r['email'])}</td>"
                  f"<td><span class='badge b-closed'>启用</span></td><td class='ops'><span>编辑</span><span>重置密码</span></td></tr>" for r in rows)
    rrs = "".join(f"<div class='notice-row'><div class='notice-ic' style='background:#eaf3ff;color:#2b7de9'>☰</div>"
                  f"<div><div class='notice-t'>{s(r['role_name'])}</div><div class='notice-d'>{s(r['description'])}</div></div></div>" for r in roles)
    body = f"""<div class="toolbar"><input class="inp" style="width:220px" placeholder="搜索账号 / 姓名">
      <select class="sel"><option>全部角色</option><option>系统管理员</option><option>法官</option><option>律师</option><option>录入员</option></select>
      <button class="btn btn-primary">＋ 新增账号</button></div>
    <div class="grid-32"><div class="card"><div class="card-hd"><div class="card-t">系统账号列表（共 {len(rows)} 个）</div></div>
      <table><thead><tr><th>编号</th><th>用户账号</th><th>姓名</th><th>角色</th><th>联系电话</th><th>邮箱</th><th>状态</th><th>操作</th></tr></thead>
      <tbody>{trs}</tbody></table></div>
    <div class="card"><div class="card-hd"><div class="card-t">角色权限说明</div></div>{rrs}</div></div>"""
    return layout("账号权限", "账号权限", "/users", body)


class Handler(BaseHTTPRequestHandler):
    def send(self, text, ctype="text/html; charset=utf-8", status=200):
        b = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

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
        routes = {
            "/": lambda: self.send(login_page()),
            "/login": lambda: self.send(login_page()),
            "/ui.css": lambda: self.static("ui.css"),
            "/ui.js": lambda: self.static("ui.js"),
            "/dashboard": lambda: self.send(dashboard_page()),
            "/cases": lambda: self.send(cases_page()),
            "/search": lambda: self.send(search_page()),
            "/stats": lambda: self.send(stats_page()),
            "/alerts": lambda: self.send(alerts_page()),
            "/users": lambda: self.send(users_page()),
        }
        if p.startswith("/case/"):
            cid = int(p.split("/")[-1])
            return self.send(case_detail_page(cid))
        routes.get(p, lambda: self.send("Not Found", status=404))()

    def do_POST(self):
        p = urlparse(self.path).path
        f = self.form()
        if p == "/login":
            try:
                u = q("SELECT user_id,name FROM dbo.[User] WHERE username=? AND password=?", (f.get("username", ""), f.get("password", "")))
                if u:
                    q("INSERT INTO dbo.LoginLog(user_id,login_time,ip) VALUES (?,GETDATE(),?)", (u[0]["user_id"], self.client_address[0]))
                    return self.send(dashboard_page())
            except Exception:
                pass
            return self.send(login_page() + "<script>alert('账号或密码错误')</script>")
        if p == "/search":
            return self.send(search_page(f.get("crime", "盗窃罪"), f.get("articles", ""), f.get("keywords", "")))
        if p == "/cases":
            q("INSERT INTO dbo.[Case](case_name,status,filing_date,court_id) VALUES (?,N'受理',GETDATE(),1)", (f.get("case_name", "新录入案件"),))
            return self.send(cases_page())
        self.send("Not Found", status=404)


if __name__ == "__main__":
    print(f"法律案例管理与类案检索系统已启动: http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
