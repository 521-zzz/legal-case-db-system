# -*- coding: utf-8 -*-
"""将真实连库应用端导出为免后端的静态只读演示站点，供 GitHub Pages / 公开链接访问。
登录后角色、案件可见范围与退出行为由 static.js 在浏览器端按实跑数据快照模拟。
"""
import os, re, json, shutil, urllib.request, urllib.parse, http.cookiejar, pyodbc

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(BASE, "网页展示")
APP = "http://127.0.0.1:8765"
REPO = "https://github.com/521-zzz/legal-case-db-system"
ANALYTICS = '<script async src="https://cdn.jsdelivr.net/npm/@tencent-ai/workbuddy-analytics@latest/lib/analytics.global.js"></script>'
TIP = '<div class="online-tip">公开演示页 · 数据快照来自 SQL Server LegalCaseDB 实跑结果 · <a href="index.html">项目首页</a> · <a href="login.html">登录 / 切换角色</a> · <a href="报告正文.pdf" target="_blank">查看报告 PDF</a></div>'

# 重新构建站点目录，避免旧页面残留
if os.path.isdir(SITE):
    shutil.rmtree(SITE)
os.makedirs(SITE, exist_ok=True)

for fn in ("ui.css", "ui.js", "static.js"):
    shutil.copyfile(os.path.join(BASE, "应用端", fn), os.path.join(SITE, fn))
shutil.copyfile(os.path.join(BASE, "报告正文.pdf"), os.path.join(SITE, "报告正文.pdf"))
shutil.copyfile(os.path.join(BASE, "数据库实现.sql"), os.path.join(SITE, "数据库实现.sql"))

for sub in ("第五章截图", "第四章图", "第四章截图", "案例图"):
    src = os.path.join(BASE, sub)
    dst = os.path.join(SITE, "截图", sub)
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        if f.lower().endswith(".png"):
            shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))

# 以管理员身份登录本地应用，抓取最新页面快照
CJ = http.cookiejar.CookieJar()
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))
login_data = urllib.parse.urlencode({"username": "admin", "password": "Admin@123"}).encode()
OPENER.open(urllib.request.Request(APP + "/login", data=login_data), timeout=20)

cn = pyodbc.connect("DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;"
                    "DATABASE=LegalCaseDB;Trusted_Connection=yes;", timeout=10)
cur = cn.cursor()
CASE_IDS = [int(r[0]) for r in cur.execute("SELECT case_id FROM dbo.[Case] ORDER BY case_id").fetchall()]

def rows_of(sql):
    c2 = cn.cursor()
    c2.execute(sql)
    cols = [d[0] for d in c2.description]
    return [dict(zip(cols, r)) for r in c2.fetchall()]

CASES = rows_of("""SELECT v.case_id, v.case_name, v.status, v.filing_date, v.closing_date,
                          v.verdict, v.case_fact, v.court_name, v.level, v.handler_name, v.handle_days,
                          ISNULL(STUFF((SELECT ',' + cr.crime_name FROM dbo.CaseCrime cc
                                        JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
                                        WHERE cc.case_id=v.case_id FOR XML PATH('')),1,1,''),'') AS crimes,
                          ISNULL(STUFF((SELECT ',' + s.article_no FROM dbo.CaseStatute cs
                                        JOIN dbo.Statute s ON s.statute_id=cs.statute_id
                                        WHERE cs.case_id=v.case_id FOR XML PATH('')),1,1,''),'') AS articles,
                          ISNULL(STUFF((SELECT ',' + cat.category_name FROM dbo.CaseCrime cc
                                        JOIN dbo.Crime cr ON cr.crime_id=cc.crime_id
                                        JOIN dbo.CrimeCategory cat ON cat.crime_id=cr.crime_id
                                        WHERE cc.case_id=v.case_id FOR XML PATH('')),1,1,''),'') AS categories,
                          ISNULL(STUFF((SELECT ',' + d.name FROM dbo.Defendant d
                                        WHERE d.case_id=v.case_id FOR XML PATH('')),1,1,''),'') AS defendants
                   FROM dbo.V_CaseFullInfo v ORDER BY v.case_id""")
CATALOG = rows_of("""SELECT cr.crime_name AS crime,
                            ISNULL(STUFF((SELECT DISTINCT ',' + s.article_no
                                          FROM dbo.CaseCrime cc JOIN dbo.CaseStatute cs ON cs.case_id=cc.case_id
                                          JOIN dbo.Statute s ON s.statute_id=cs.statute_id
                                          WHERE cc.crime_id=cr.crime_id FOR XML PATH('')),1,1,''),'') AS articles
                     FROM dbo.Crime cr ORDER BY cr.crime_id""")
ART = {"盗窃罪": "第264条", "诈骗罪": "第266条", "故意伤害罪": "第234条",
       "危险驾驶罪": "第133条之一", "敲诈勒索罪": "第274条", "职务侵占罪": "第271条"}
KW = {"盗窃罪": "盗窃,窃取,现金,入户", "诈骗罪": "诈骗,骗取,转账,虚构",
      "故意伤害罪": "故意伤害,轻伤,殴打,赔偿", "危险驾驶罪": "醉酒,驾驶,血液,乙醇",
      "敲诈勒索罪": "敲诈,威胁,索要,转账", "职务侵占罪": "职务,侵占,公司,便利"}
for c in CATALOG:
    c["articles"] = ART.get(c["crime"], c["articles"].split(",")[0])
    c["keywords"] = KW.get(c["crime"], "")
ALERTS = rows_of("""SELECT a.alert_id, a.case_id, c.case_name, a.alert_time, c.status,
                           c.filing_date, v.handler_name,
                           DATEDIFF(DAY, c.filing_date, GETDATE()) AS overdue_days
                    FROM dbo.Alert a JOIN dbo.[Case] c ON c.case_id=a.case_id
                    LEFT JOIN dbo.V_CaseFullInfo v ON v.case_id=c.case_id
                    ORDER BY a.alert_time DESC""")
ACCOUNTS = rows_of("""SELECT u.username, u.password, u.name, r.role_name
                      FROM dbo.[User] u JOIN dbo.Role r ON r.role_id=u.role_id""")
cn.close()
with open(os.path.join(SITE, "data.js"), "w", encoding="utf-8") as fp:
    fp.write("window.__SITE_DATA__=" + json.dumps(
        {"cases": CASES, "catalog": CATALOG, "alerts": ALERTS, "accounts": ACCOUNTS},
        ensure_ascii=False, default=str) + ";")
print("exported data.js", len(CASES), "cases", len(CATALOG), "crimes")

ROUTE_MAP = {"/dashboard": "dashboard.html", "/cases": "cases.html", "/search": "search.html",
             "/stats": "stats.html", "/alerts": "alerts.html", "/users": "users.html"}
PAGES = [(r, f) for r, f in ROUTE_MAP.items()] + [("/case/%d" % cid, "case-detail-%d.html" % cid) for cid in CASE_IDS]


def rewrite(html, is_login=False):
    html = html.replace('href="/ui.css"', 'href="ui.css"')
    html = html.replace('src="/ui.js"', 'src="ui.js"')
    html = html.replace('href="/"', 'href="index.html"')
    html = html.replace('href="/logout"', 'href="login.html"')
    html = html.replace('action="/login"', 'action="login.html"')
    html = html.replace('action="/search"', 'action="search.html"')
    html = html.replace('<form method="post" action="search.html"', '<form method="get" action="search.html"')
    for r, f in ROUTE_MAP.items():
        html = html.replace('href="' + r + '"', 'href="' + f + '"')
        html = html.replace("href='" + r + "'", 'href="' + f + '"')
    html = re.sub(r"href=['\"]/case/(\d+)['\"]",
                  lambda m: 'href="case-detail-%s.html"' % m.group(1), html)
    html = html.replace('</head>', ANALYTICS + '</head>')
    if not is_login:
        html = html.replace('<body>', '<body>' + TIP)
    html = html.replace('</body>', '<script src="data.js"></script><script src="static.js"></script></body>')
    return html


# 登录页（演示登录与角色切换入口）
login_html = rewrite(OPENER.open(APP + "/login", timeout=20).read().decode("utf-8"), is_login=True)
with open(os.path.join(SITE, "login.html"), "w", encoding="utf-8") as fp:
    fp.write(login_html)
print("exported login.html", len(login_html))

# 业务页面与逐案卷宗详情页
for route, fname in PAGES:
    html = OPENER.open(APP + route, timeout=20).read().decode("utf-8")
    html = rewrite(html)
    with open(os.path.join(SITE, fname), "w", encoding="utf-8") as fp:
        fp.write(html)
    print("exported", fname, len(html))

# 旧入口兼容
if CASE_IDS:
    shutil.copyfile(os.path.join(SITE, "case-detail-%d.html" % CASE_IDS[0]),
                    os.path.join(SITE, "case-detail.html"))

GALLERY = [
    ("仪表盘分析", "截图/第五章截图/图5-2_仪表盘分析页.png"),
    ("案件管理", "截图/第五章截图/图5-3_案件管理页.png"),
    ("案件办理详情", "截图/第五章截图/图5-4_案件办理详情页.png"),
    ("类案检索", "截图/第五章截图/图5-5_类案检索页.png"),
    ("统计分析", "截图/第五章截图/图5-6_统计分析页.png"),
    ("预警督办", "截图/第五章截图/图5-7_预警督办页.png"),
    ("账号权限", "截图/第五章截图/图5-8_账号权限页.png"),
    ("系统登录", "截图/第五章截图/图5-1_系统登录页.png"),
]
cards = "\n".join(
    f'<a class="shot" href="{p}" target="_blank"><img src="{p}" alt="{t}"><div class="shot-cap">{t}</div></a>'
    for t, p in GALLERY)

index = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>法律案例管理与类案检索系统 · 数据库系统大项目</title>
<link rel="stylesheet" href="ui.css">
""" + ANALYTICS + """
<style>
:root{--navy:#132a4a;--blue:#2b7de9;--ink:#1d3557;--muted:#647b96;--line:#e6edf6}
*{box-sizing:border-box}
body{margin:0;background:#f4f7fb;color:var(--ink);font-family:"Microsoft YaHei","PingFang SC",sans-serif}
a{text-decoration:none;color:inherit}
.hero{background:linear-gradient(125deg,#0f2544 0%,#1b3f73 58%,#2159a8 100%);color:#fff;padding:56px 24px 92px;position:relative;overflow:hidden}
.hero:after{content:"";position:absolute;right:-120px;top:-120px;width:460px;height:460px;border-radius:50%;border:1px solid rgba(255,255,255,.12);box-shadow:0 0 0 60px rgba(255,255,255,.03),0 0 0 120px rgba(255,255,255,.02)}
.wrap{max-width:1120px;margin:0 auto;position:relative;z-index:1}
.badge{display:inline-block;padding:5px 13px;border:1px solid rgba(255,255,255,.35);border-radius:20px;font-size:12px;letter-spacing:.5px;margin-bottom:18px}
.hero h1{margin:0 0 14px;font-size:38px;line-height:1.3;letter-spacing:1px}
.hero p{margin:0;max-width:720px;color:#cfe0f5;font-size:15px;line-height:1.9}
.hero-actions{margin-top:28px;display:flex;gap:12px;flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;gap:7px;padding:11px 20px;border-radius:8px;font-size:14px;font-weight:600;transition:.2s}
.btn-pri{background:#fff;color:#164683}
.btn-pri:hover{background:#eaf3ff;transform:translateY(-1px)}
.btn-ghost{border:1px solid rgba(255,255,255,.45);color:#fff}
.btn-ghost:hover{background:rgba(255,255,255,.12)}
.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin-top:-44px}
.stat{background:#fff;border-radius:12px;padding:20px 18px;box-shadow:0 8px 26px rgba(20,48,90,.08);border:1px solid var(--line)}
.stat b{display:block;font-size:26px;color:var(--blue);line-height:1.2}
.stat span{font-size:12px;color:var(--muted)}
main{max-width:1120px;margin:0 auto;padding:38px 24px 72px}
h2{font-size:21px;margin:0 0 6px;color:var(--ink)}
.sub{color:var(--muted);font-size:13px;margin:0 0 20px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:38px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:20px;box-shadow:0 2px 10px rgba(20,48,90,.03)}
.card h3{margin:0 0 8px;font-size:15px;color:var(--ink)}
.card p{margin:0;font-size:13px;color:var(--muted);line-height:1.8}
.card .tag{display:inline-block;margin-top:12px;background:#eaf3ff;color:#1d63c6;padding:4px 10px;border-radius:6px;font-size:11px}
.grid2{display:grid;grid-template-columns:1.35fr 1fr;gap:20px;margin-bottom:38px}
.shots{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.shot{background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden;display:block;transition:.2s}
.shot:hover{box-shadow:0 8px 22px rgba(20,48,90,.12);transform:translateY(-2px)}
.shot img{width:100%;height:120px;object-fit:cover;object-position:top;display:block;background:#eef3fa}
.shot-cap{padding:8px 10px;font-size:12px;color:var(--ink);font-weight:600}
ul.clean{margin:10px 0 0;padding-left:18px;font-size:13px;color:var(--muted);line-height:2}
.links a{display:flex;justify-content:space-between;align-items:center;padding:12px 14px;border:1px solid var(--line);border-radius:8px;margin-bottom:10px;font-size:13px;background:#fbfdff;transition:.2s}
.links a:hover{border-color:var(--blue);background:#eef6ff}
.links a span:last-child{color:var(--blue);font-weight:600}
footer{background:#132a4a;color:#b9cde6;text-align:center;padding:26px;font-size:12px;line-height:2}
footer a{color:#8fc0ff}
.online-tip{background:#eaf3ff;color:#1d63c6;font-size:12px;padding:7px 24px;text-align:center;border-bottom:1px solid #d6e7ff}
.online-tip a{text-decoration:underline;margin:0 4px}
@media(max-width:900px){.stats{grid-template-columns:repeat(2,1fr)}.grid,.grid2,.shots{grid-template-columns:repeat(2,1fr)}.hero h1{font-size:28px}}
@media(max-width:560px){.grid,.grid2,.shots{grid-template-columns:1fr}}
</style></head><body>
<div class="online-tip">公开演示页 · 数据快照来自 SQL Server LegalCaseDB 实跑结果 · <a href="login.html">登录 / 切换角色</a> · <a href="报告正文.pdf" target="_blank">查看报告 PDF</a></div>
<div class="hero"><div class="wrap">
<div class="badge">数据库系统（双语·中瑞）期末大项目 · 2026</div>
<h1>法律案例管理与类案检索系统</h1>
<p>面向刑事案例的结构化管理与类案辅助检索平台。基于《中华人民共和国刑法》公开条款精确关联，采用 SQL Server 2022 建模与实现，涵盖 16 张规范化业务表、30 件公开匿名刑事卷宗、条款级法条关联、加权相似度检索、案件状态流转校验与超期督办预警。</p>
<div class="hero-actions">
<a class="btn btn-pri" href="login.html">▸ 登录并进入系统演示</a>
<a class="btn btn-ghost" href="报告正文.pdf" target="_blank">查看完整设计报告 PDF</a>
<a class="btn btn-ghost" href="REPO_URL" target="_blank">GitHub 源码仓库</a>
</div></div></div>
<div class="wrap stats">
<div class="stat"><b>16</b><span>规范化数据表</span></div>
<div class="stat"><b>30</b><span>公开匿名刑事卷宗</span></div>
<div class="stat"><b>2</b><span>实用存储过程</span></div>
<div class="stat"><b>2</b><span>业务触发器</span></div>
<div class="stat"><b>50</b><span>页设计报告</span></div>
</div>
<main>
<h2>系统核心能力</h2><p class="sub">围绕「受理 → 指派 → 办理 → 结案」全流程构建的刑事案例管理闭环</p>
<div class="grid">
<div class="card"><h3>▤ 案件全流程管理</h3><p>30 件卷宗含规范案号、基本案情、被告人、法条依据与裁判结果；已结案全员可查，在办案件按承办人区分，触发器校验状态流转合法性。</p><span class="tag">图 5-3 / 5-4</span></div>
<div class="card"><h3>⌕ 类案相似度检索</h3><p>罪名候选联想与简称兼容，罪名 40 分 + 条款 40 分 + 案情关键词 20 分加权计算，按相似度降序返回类案并记录检索日志。</p><span class="tag">usp_SearchSimilarCases</span></div>
<div class="card"><h3>◔ 多维统计与可视化</h3><p>立案结案趋势、罪名分布雷达、法院占比环形与结案率折柱组合图，附颜色图例、悬停提示与点击下钻案件。</p><span class="tag">usp_CaseStatistics</span></div>
<div class="card"><h3>⚑ 超期预警督办</h3><p>立案满 90 天仍未结案自动列入督办清单，同案只提醒一次，承办法官补录进度、结案后自动销号。</p><span class="tag">闭环督办</span></div>
<div class="card"><h3>☰ 多角色权限分离</h3><p>系统管理员、法官、律师、录入员四类角色分权管理；账号权限页仅管理员可见，登录与退出完整演示。</p><span class="tag">Role / User / LoginLog</span></div>
<div class="card"><h3>▧ 条款级法条关联</h3><p>合成统一法条表，案件与罪名、法条通过中间表消解多对多关系，精确关联至《刑法》具体条款与条文内容。</p><span class="tag">CaseStatute / CaseCrime</span></div>
</div>
<h2>系统界面一览</h2><p class="sub">点击任意缩略图查看高清真实界面（数据均来自 SQL Server 实跑）</p>
<div class="shots">""" + cards + """</div>
<div style="height:38px"></div>
<h2>交付资料</h2><p class="sub">在线查看设计报告、数据库脚本或进入 GitHub 获取完整源码</p>
<div class="grid2">
<div class="card"><h3>项目与数据说明</h3>
<ul class="clean">
<li>数据库：SQL Server 2022 Developer · LegalCaseDB</li>
<li>数据：公开《刑法》条文与 30 件匿名化刑事卷宗，精确到条款</li>
<li>实现：Python 标准库 HTTP 服务 + pyodbc，纯前端 SVG 图表，零外部依赖</li>
<li>团队：张宗正（组长，60%）、周唐弘珂（30%）、龙静之（10%）</li>
<li>本页为只读数据快照演示；本地运行完整可交互版本请下载仓库并启动应用端</li>
</ul></div>
<div class="card links"><h3>快速访问</h3>
<a href="login.html"><span>登录并进入系统演示（可切换角色）</span><span>进入 →</span></a>
<a href="报告正文.pdf" target="_blank"><span>完整设计报告（Word / PDF 同源导出）</span><span>查看 PDF →</span></a>
<a href="数据库实现.sql" target="_blank"><span>建库、存储过程、触发器完整 SQL</span><span>查看 SQL →</span></a>
<a href="REPO_URL" target="_blank"><span>GitHub 源码仓库（含截图与生成脚本）</span><span>打开仓库 →</span></a>
</div></div>
</main>
<footer>法律案例管理与类案检索系统 · 数据库系统期末大项目<br>
代码与资料开源于 <a href="REPO_URL" target="_blank">github.com/521-zzz/legal-case-db-system</a></footer>
</body></html>"""
index = index.replace("REPO_URL", REPO)

with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as fp:
    fp.write(index)
print("index.html done, cases:", len(CASE_IDS))
