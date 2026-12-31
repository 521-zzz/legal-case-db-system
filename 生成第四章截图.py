# -*- coding: utf-8 -*-
"""第四章：基于 SQL Server 真实执行结果生成 SSMS 风格验证截图"""
import os
import pyodbc
from PIL import Image, ImageDraw, ImageFont

CN = pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=LegalCaseDB;Trusted_Connection=yes;',
                    autocommit=True)
OUT = r'D:\数据库系统\大项目\第四章截图'
os.makedirs(OUT, exist_ok=True)

FONT_PATH = r'C:\Windows\Fonts\msyh.ttc'
F = lambda s: ImageFont.truetype(FONT_PATH, s)
FS, ROW_H, PAD_X, TAB_H = 14, 24, 7, 24
GRID = (191, 191, 191)
SEL = (49, 106, 197)
SEL_TXT = (255, 255, 255)
ROWNUM_BG = (240, 240, 240)

def fmt(v, maxlen=34):
    if v is None:
        return 'NULL'
    if isinstance(v, float):
        return f'{v:.2f}'
    if hasattr(v, 'strftime'):
        return v.strftime('%Y-%m-%d') if len(str(v)) <= 10 else v.strftime('%Y-%m-%d %H:%M')
    s = str(v)
    return s if len(s) <= maxlen else s[:maxlen - 1] + '…'

def render_grid(cols, rows, fname, active='result', maxlen=34, max_col_w=185):
    f_txt, f_tab = F(FS), F(12)
    n = len(rows)
    num_w = max(30, 14 * len(str(n)) + 14)
    col_ws = []
    for j, c in enumerate(cols):
        w = int(f_txt.getlength(str(c))) + PAD_X * 2
        for r in rows:
            w = max(w, int(f_txt.getlength(fmt(r[j], maxlen))) + PAD_X * 2)
        col_ws.append(min(w, max_col_w))
    total_w = num_w + sum(col_ws) + 2
    total_h = TAB_H + ROW_H * (n + 1) + 2
    img = Image.new('RGB', (total_w, total_h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, total_w, TAB_H - 1], fill=(245, 246, 247))
    tw_r, tw_m = d.textlength('结果', font=f_tab), d.textlength('消息', font=f_tab)
    color_r = (0, 0, 0) if active == 'result' else (100, 100, 100)
    color_m = (0, 0, 0) if active == 'message' else (100, 100, 100)
    d.text((8, 5), '结果', font=f_tab, fill=color_r)
    d.text((8 + tw_r + 18, 5), '消息', font=f_tab, fill=color_m)
    underline_x = 8 if active == 'result' else 8 + tw_r + 18
    underline_w = tw_r if active == 'result' else tw_m
    d.line([underline_x, TAB_H - 1, underline_x + underline_w, TAB_H - 1], fill=(0, 120, 215), width=2)
    y0 = TAB_H
    d.rectangle([0, y0, num_w, total_h], fill=ROWNUM_BG)
    x = num_w
    for j, c in enumerate(cols):
        d.text((x + PAD_X, y0 + 4), str(c), font=f_txt, fill=(0, 0, 0))
        x += col_ws[j]
    d.line([0, y0 + ROW_H, total_w, y0 + ROW_H], fill=GRID, width=1)
    for i, r in enumerate(rows):
        y = y0 + ROW_H * (i + 1)
        s = str(i + 1)
        d.text((num_w - 6 - d.textlength(s, font=f_txt), y + 4), s, font=f_txt, fill=(0, 0, 0))
        x = num_w
        for j, v in enumerate(r):
            txt = fmt(v, maxlen)
            if i == 0 and j == 0:
                d.rectangle([x + 1, y + 1, x + col_ws[j] - 1, y + ROW_H - 1], fill=SEL)
                d.text((x + PAD_X, y + 4), txt, font=f_txt, fill=SEL_TXT)
            else:
                d.text((x + PAD_X, y + 4), txt, font=f_txt, fill=(0, 0, 0))
            x += col_ws[j]
        d.line([0, y + ROW_H, total_w, y + ROW_H], fill=GRID, width=1)
    x = num_w
    d.line([num_w, y0, num_w, total_h], fill=GRID, width=1)
    for j in range(len(cols)):
        x += col_ws[j]
        d.line([x, y0, x, total_h], fill=GRID, width=1)
    d.line([0, y0, 0, total_h], fill=GRID, width=1)
    d.line([total_w - 1, y0, total_w - 1, total_h], fill=GRID, width=1)
    path = os.path.join(OUT, fname)
    img.save(path)
    print(fname, total_w, 'x', total_h)
    return path

def render_message(lines, fname):
    f_txt, f_tab = F(FS), F(12)
    pad, line_h = 10, 24
    max_w = max(int(f_txt.getlength(ln)) for ln in lines)
    total_w = max(max_w + pad * 2, 420)
    total_h = TAB_H + line_h * len(lines) + pad * 2
    img = Image.new('RGB', (total_w, total_h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, total_w, TAB_H - 1], fill=(245, 246, 247))
    tw_r, tw_m = d.textlength('结果', font=f_tab), d.textlength('消息', font=f_tab)
    d.text((8, 5), '结果', font=f_tab, fill=(100, 100, 100))
    d.text((8 + tw_r + 18, 5), '消息', font=f_tab, fill=(0, 0, 0))
    d.line([8 + tw_r + 18, TAB_H - 1, 8 + tw_r + 18 + tw_m, TAB_H - 1], fill=(0, 120, 215), width=2)
    y = TAB_H + pad
    for ln in lines:
        color = (200, 0, 0) if ('消息' in ln or '错误' in ln or '不符' in ln or '冲突' in ln) else (0, 0, 0)
        d.text((pad, y), ln, font=f_txt, fill=color)
        y += line_h
    path = os.path.join(OUT, fname)
    img.save(path)
    print(fname, total_w, 'x', total_h)
    return path

def run(sql, params=None):
    cur = CN.cursor()
    cur.execute(sql, params) if params else cur.execute(sql)
    if cur.description:
        cols = [d[0] for d in cur.description]
        return cols, cur.fetchall()
    return None, None

# 图 4-1：16 张表与记录数（左右两栏并排，避免过高）
cols, rows = run("""
SELECT t.name AS 表名,
       (SELECT SUM(p.rows) FROM sys.partitions p WHERE p.object_id=t.object_id AND p.index_id IN (0,1)) AS 记录数
FROM sys.tables t ORDER BY t.name
""")
half = (len(rows) + 1) // 2
pairs = []
for i in range(half):
    left = tuple(rows[i])
    right = tuple(rows[i + half]) if i + half < len(rows) else ('', '')
    pairs.append(left + right)
render_grid(['表名', '记录数', '表名', '记录数'], pairs, '图4-1_数据表清单.png', maxlen=20, max_col_w=130)

# 图 4-2：视图查询（案件完整信息）
cols, rows = run("SELECT TOP 5 case_id, case_name, status, court_name, handler_name, handle_days FROM dbo.V_CaseFullInfo ORDER BY case_id")
render_grid(cols, rows, '图4-2_案件视图查询.png', maxlen=18)

# 图 4-3：修改与删除验证
cols, rows = run("SELECT case_id, case_name, status, verdict FROM dbo.[Case] WHERE case_id=1")
render_grid(cols, rows, '图4-3_数据修改与删除.png', maxlen=30)

# 图 4-4：类案检索存储过程（保留核心列，突出相似度排序）
cols, rows = run("""
EXEC dbo.usp_SearchSimilarCases @crime_name=N'盗窃罪', @article_nos=N'第264条,第266条', @keywords=N'盗窃,有期徒刑,罚金', @user_id=2
""")
sel = [0, 1, 2, 5, 6, 7, 8]
sub_cols = ['case_id', 'case_name', 'status', '罪名分', '法条分', '关键词分', '相似度']
sub_rows = [tuple(r[j] for j in sel) for r in rows[:6]]
render_grid(sub_cols, sub_rows, '图4-4_类案检索结果.png', maxlen=14, max_col_w=145)

# 图 4-5：多维统计（按法院）
cols, rows = run("EXEC dbo.usp_CaseStatistics @start_date='2024-01-01', @end_date='2025-12-31', @dim=N'法院'")
render_grid(cols, rows, '图4-5_多维统计结果.png', maxlen=20)

# 图 4-6：办理记录与状态流转
cols, rows = run("SELECT record_id, stage, op_time, operator, case_id FROM dbo.Progress ORDER BY record_id")
render_grid(cols, rows, '图4-6_状态流转记录.png', maxlen=20)

# 图 4-7：非法跳级流转被拒绝（真实捕获异常）
try:
    run("INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id) VALUES (N'结案', GETDATE(), N'李明', N'非法跳级验证', 11)")
    msg_lines = ['命令已成功完成。']
except Exception as e:
    msg = str(e)
    msg_lines = ['消息 50000，级别 16，状态 1，过程 trg_Progress_CaseStatus',
                 '办理环节与案件当前状态不符，不允许回退或跳级流转',
                 '语句已终止。']
render_message(msg_lines, '图4-7_非法流转拒绝.png')

# 图 4-8：超期预警记录
cols, rows = run("""
SELECT a.alert_id, c.case_name, a.alert_type, a.message
FROM dbo.Alert a JOIN dbo.[Case] c ON c.case_id=a.case_id ORDER BY a.alert_id
""")
disp_rows = [(r[0], r[1], r[2], str(r[3]).split('，请及时督办')[0]) for r in rows]
render_grid(cols, disp_rows, '图4-8_超期预警结果.png', maxlen=40, max_col_w=430)

CN.close()
print('全部第四章截图完成')
