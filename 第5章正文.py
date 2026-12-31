# -*- coding: utf-8 -*-
"""第 5 章 系统实现正文（示例第 5 章风格：简短说明 + 应用界面截图 + 图题）"""

PIC5 = os.path.join(OUT_DIR, "第五章截图")
add_para("第 5 章  系统实现", size=16, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=28, page_break=True)

# ---------- 5.1 实现方案与运行环境 ----------
add_para("5.1  实现方案与运行环境", size=14, bold=True, cn="黑体", indent=False)
add_para("应用端采用 B/S 结构，以 Python 标准库搭建本地 Web 服务，通过 pyodbc 直连 LegalCaseDB，"
         "页面由 HTML、CSS 与 JavaScript 渲染，图表使用纯前端 SVG 绘制，无外部组件依赖。"
         "案件、罪名、条款与统计指标均实时读取数据库，界面采用深蓝侧边导航与浅色数据卡片风格。"
         "系统运行环境如表 5.1 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 5.1  系统运行环境表", is_table=True)
add_table(["配置项", "技术选型", "说明"], [
    ("应用端语言", "Python 3.13、HTML5、CSS3、JavaScript", "标准库 HTTP 服务承载页面与表单交互"),
    ("数据库平台", "SQL Server 2022 Developer", "Windows 身份验证，本地实例 localhost"),
    ("数据访问", "pyodbc / ODBC Driver 17", "参数化查询，调用存储过程与触发器"),
    ("可视化方式", "纯前端 SVG 图表", "面积图、雷达图、环形图、饼图与折柱组合图"),
    ("浏览器", "Microsoft Edge 等现代浏览器", "访问 http://127.0.0.1:8765 进入系统"),
    ("部署方式", "本机单机部署", "工程项目文件含完整源码与数据库脚本"),
], [Cm(2.8), Cm(5.2), Cm(7.8)], bold_first=True)

add_para("为便于评审随时在线查看，本系统另提供免后端只读演示网页："
         "https://521-zzz.github.io/legal-case-db-system/，"
         "完整工程源码、数据库脚本与报告文件见 https://github.com/521-zzz/legal-case-db-system。"
         "在线网页为只读快照，交互式增删查改需按表 5.1 在本机部署运行。")

# ---------- 5.2 系统登录与主控界面 ----------
add_para("5.2  系统登录与主控界面", size=14, bold=True, cn="黑体", indent=False)
add_para("用户进入系统需输入账号与密码，服务端按 User 表校验身份并写入 LoginLog，"
         "依据 Role 表区分管理员、法官、律师与录入员权限，退出登录即销毁会话。登录界面如图 5-1 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-1_系统登录页.png"), "图 5-1  系统登录界面", width=Cm(11.0))

add_para("登录后进入仪表盘，展示案件总数、结案率与超期预警等 KPI 卡，以及立案结案趋势、罪名分布、"
         "法院占比与办理状态占比图；环形图与饼图附颜色图例并标注件数与占比，鼠标悬停可查看数值，"
         "点击图形即可下钻对应案件。统计口径按角色收敛，律师仅见已结案卷宗。仪表盘界面如图 5-2 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-2_仪表盘分析页.png"), "图 5-2  仪表盘分析界面", width=Cm(11.0))

# ---------- 5.3 案件管理与办理流程 ----------
add_para("5.3  案件管理与办理流程", size=14, bold=True, cn="黑体", indent=False)
add_para("案件管理页面支持按名称、状态、罪名与法院组合筛选，30 件卷宗按规范案号列出案由、法院、状态与承办法官；"
         "已结案卷宗全员可查，在办案件按承办人区分。案件管理界面如图 5-3 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-3_案件管理页.png"), "图 5-3  案件管理界面", width=Cm(11.0))

add_para("案件详情页按卷宗版式展示案号、案由、审理法院、四阶段流转条、基本案情、办理进度、关联《刑法》条文、"
         "脱敏被告人信息及裁判结果；基本案情字段记录行为时间、方式与涉案金额等裁判文书要素，"
         "并作为类案关键词检索的文本来源；登记新环节由触发器校验顺序，禁止跳级与回退。案件办理详情界面如图 5-4 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-4_案件办理详情页.png"), "图 5-4  案件办理详情界面", width=Cm(11.0))

# ---------- 5.4 类案检索功能实现 ----------
add_para("5.4  类案检索功能实现", size=14, bold=True, cn="黑体", indent=False)
add_para("类案检索提供案例库罪名候选联想，点击候选可自动填入对应条款与常用关键词，并支持「盗窃」等简称匹配；"
         "若输入库中未收录的罪名则直接提示并列出可选罪名。提交后按罪名 40 分、法条 40 分与关键词 20 分"
         "加权计算相似度，降序展示匹配案件及基本案情摘要。类案检索界面如图 5-5 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-5_类案检索页.png"), "图 5-5  类案检索界面", width=Cm(11.0))

# ---------- 5.5 统计分析与数据可视化 ----------
add_para("5.5  统计分析与数据可视化", size=14, bold=True, cn="黑体", indent=False)
add_para("统计分析页面以横向条形图展示高频罪名排行，以折柱组合图对比各法院结案量与结案率，"
         "并以表格汇总罪名大类的结案率与平均审理天数。统计分析界面如图 5-6 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-6_统计分析页.png"), "图 5-6  统计分析界面", width=Cm(11.0))

# ---------- 5.6 预警督办与账号权限管理 ----------
add_para("5.6  预警督办与账号权限管理", size=14, bold=True, cn="黑体", indent=False)
add_para("预警督办页面面向办案人员展示立案满 90 天仍未结案的待督办清单、超期天数与承办法官，"
         "清单底部标明超期标准，并以紧凑流程条呈现督办处置环节。预警督办界面如图 5-7 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-7_预警督办页.png"), "图 5-7  预警督办界面", width=Cm(11.0))

add_para("账号权限页面仅系统管理员可见，维护用户与角色分配，展示账号、姓名、角色与联系方式；"
         "普通角色登录后不显示该菜单。账号权限管理界面如图 5-8 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC5, "图5-8_账号权限页.png"), "图 5-8  账号权限管理界面", width=Cm(11.0))

# ---------- 5.7 本章小结 ----------
add_para("5.7  本章小结", size=14, bold=True, cn="黑体", indent=False)
add_para("四类角色的案件可见范围与功能权限对照如表 5.2 所示，已结案公开卷宗对所有角色开放，"
         "在办案件与督办信息按承办权限隔离。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 5.2  角色权限与可见范围对照表", is_table=True)
add_table(["角色", "可见案件范围", "预警督办", "账号权限"], [
    ("系统管理员", "全部案件（在办与已结案公开卷宗）", "全部", "可查看维护"),
    ("法官", "本人承办的在办案件 + 全部已结案公开卷宗", "本人承办", "不可见"),
    ("律师", "仅已结案公开卷宗", "不可见", "不可见"),
    ("录入员", "全部在办案件 + 全部已结案公开卷宗", "全部", "不可见"),
], [Cm(2.4), Cm(8.4), Cm(2.5), Cm(2.5)], bold_first=True)
add_para("本章实现登录鉴权、仪表盘总览、案件管理与办理流转、类案检索、统计可视化、超期督办与账号权限管理，"
         "各界面数据均由 SQL Server 实时查询获得，第 4 章的索引、视图、存储过程与触发器在应用端得到实际调用；"
         "前端通过悬停提示、颜色图例与点击下钻增强交互，并以会话与角色隔离兼顾公开查阅和办案安全。")
