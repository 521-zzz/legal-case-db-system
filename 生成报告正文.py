# -*- coding: utf-8 -*-
"""
按示例报告风格生成《概念结构设计 + 逻辑结构设计》Word 文档：
- 实体属性图：每个实体单独一小张，图题居中在下
- E-R 图：紧凑黑白线稿，图题居中在下
- 数据库表：六列三线表（序号/名称/类型/长度/是否主键/说明），表题居中在上
- 防串页且紧凑：描述+表题+整表同页；描述+图片+图题同页；
  正文严格保持老师要求（宋体四号、固定值 22 磅、页边距 2.54/2.54/3.0/2.2cm）
"""
import sys, os, re, json
sys.path.insert(0, r"D:\数据库系统\大项目")
from 表结构数据 import TABLES

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_DIR = r"D:\数据库系统\大项目"
PIC_DIR = os.path.join(OUT_DIR, "案例图")

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)       # A4，与模板一致（默认 Letter 为 21.59×27.94，不符合要求）
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.54)
sec.bottom_margin = Cm(2.54)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(2.2)

def set_font(run, cn="宋体", en="Times New Roman", size=14, bold=False):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    rPr = run._element.rPr
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), cn)

def add_para(text, size=14, bold=False, cn="宋体", align=None, indent=True, spacing=22, page_break=False):
    """正文段落：宋体四号、固定值 22 磅、首行缩进 2 字符（老师格式硬要求）"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(spacing)
    if indent:
        pf.first_line_indent = Pt(28)
    if align:
        p.alignment = align
    if bold and cn == "黑体" and not indent:
        pf.keep_with_next = True      # 章/节标题不与正文分离
    if page_break:
        pf.page_break_before = True   # 每章另起一页
    r = p.add_run(text)
    set_font(r, cn=cn, size=size, bold=bold)
    return p

def add_chapter(num, title, page_break=False):
    """一级标题：居左，数字 Times New Roman 三号、汉字加粗宋体三号"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(28)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.keep_with_next = True
    if page_break:
        pf.page_break_before = True
    r1 = p.add_run(str(num) + ".")
    set_font(r1, cn="宋体", en="Times New Roman", size=16, bold=True)
    r2 = p.add_run(title)
    set_font(r2, cn="宋体", en="Times New Roman", size=16, bold=True)
    return p

# ============ 目录（按示例格式：各级标题均列出并标注页码，点线引导，正文页码自 1 起算） ============
TOC_ITEMS = [
    ("1.需求分析", 1),
    ("1.1  设计任务", 2), ("1.2  用户角色分析", 2), ("1.3  功能模块分解", 2),
    ("1.4  业务需求分析", 2), ("1.4.1  案例管理模块", 3), ("1.4.2  类案检索模块", 3),
    ("1.4.3  统计分析模块", 3), ("1.4.4  权限管理模块", 3),
    ("1.5  数据流分析", 2), ("1.6  数据字典", 2), ("1.7  非功能性需求", 2), ("1.8  系统运行环境", 2),
    ("2.概念结构设计", 1),
    ("2.1  实体及属性定义", 2), ("2.2  联系分析", 2), ("2.3  实体联系汇总", 2),
    ("3.逻辑结构设计", 1),
    ("3.1  关系模式转换", 2), ("3.2  数据库表设计", 2),
    ("4.数据库实现", 1),
    ("4.1  数据库实现总体架构", 2), ("4.2  数据库实现功能模块与对象统计", 2),
    ("4.3  索引与视图设计", 2), ("4.4  数据操作实现", 2),
    ("4.5  存储过程实现", 2), ("4.5.1  类案检索相似度存储过程", 3), ("4.5.2  案件多维统计存储过程", 3),
    ("4.6  触发器实现", 2), ("4.6.1  状态流转一致性触发器", 3), ("4.6.2  案件超期预警触发器", 3),
    ("4.7  完整性约束验证与本章小结", 2),
    ("5.系统实现", 1),
    ("5.1  实现方案与运行环境", 2), ("5.2  系统登录与主控界面", 2),
    ("5.3  案件管理与办理流程", 2), ("5.4  类案检索功能实现", 2),
    ("5.5  统计分析与数据可视化", 2), ("5.6  预警督办与账号权限管理", 2), ("5.7  本章小结", 2),
    ("附  录", 1),
]
_toc_file = os.path.join(OUT_DIR, "目录页码.json")
_toc_pages = json.load(open(_toc_file, encoding="utf-8")) if os.path.exists(_toc_file) else {}
add_para("目  录", size=14, bold=False, cn="宋体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=22)
for _title, _level in TOC_ITEMS:
    _p = add_para(_title + "\t" + str(_toc_pages.get(_title, "")), size=14, cn="宋体",
                  bold=(_level == 1), indent=False, spacing=22)
    if _level > 1:
        _p.paragraph_format.left_indent = Cm((_level - 1) * 0.74)
    _p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

# 目录页单独成节，正文另起一节并从第 1 页开始编号
sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
sec2.page_width = Cm(21.0)
sec2.page_height = Cm(29.7)
sec2.top_margin = Cm(2.54)
sec2.bottom_margin = Cm(2.54)
sec2.left_margin = Cm(3.0)
sec2.right_margin = Cm(2.2)
sec2.footer.is_linked_to_previous = False
_pg = OxmlElement('w:pgNumType')
_pg.set(qn('w:start'), '1')
sec2._sectPr.append(_pg)
_fp = sec2.footer.paragraphs[0]
_fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
_fr = _fp.add_run()
_f1 = OxmlElement('w:fldChar'); _f1.set(qn('w:fldCharType'), 'begin')
_f2 = OxmlElement('w:instrText'); _f2.set(qn('xml:space'), 'preserve'); _f2.text = 'PAGE'
_f3 = OxmlElement('w:fldChar'); _f3.set(qn('w:fldCharType'), 'end')
_fr._r.append(_f1); _fr._r.append(_f2); _fr._r.append(_f3)
set_font(_fr, cn="宋体", size=12)

# 报告正题（模板「XX系统」）：黑体二号居中加粗
add_para("刑事卷宗管理系统", size=22, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=32)

def set_cell_border(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn('w:tcBorders'))
    if borders is None:
        borders = OxmlElement('w:tcBorders')
        tcPr.append(borders)
    for name, val in (('top', top), ('bottom', bottom)):
        if val is None:
            continue
        el = borders.find(qn('w:' + name))
        if el is None:
            el = OxmlElement('w:' + name)
            borders.append(el)
        el.set(qn('w:val'), val.get('val', 'single'))
        el.set(qn('w:sz'), str(val.get('sz', 4)))
        el.set(qn('w:color'), '000000')

def cell_text(cell, text, bold=False, size=11, cn="宋体", align='center'):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align == 'center' else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(16)      # 表内行距对齐案例，页面填充更饱满；正文仍为固定 22 磅
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    r = p.add_run(text)
    set_font(r, cn=cn, size=size, bold=bold)

def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn('w:cantSplit')) is None:
        trPr.append(OxmlElement('w:cantSplit'))

def set_row_keep_with_next(row, keep=True):
    for cell in row.cells:
        for p in cell.paragraphs:
            p.paragraph_format.keep_with_next = keep

def set_cell_margins(cell, lr=50, tb=0):
    """收紧单元格左右内边距（默认 108 dxa），为字段名让出宽度"""
    tcPr = cell._tc.get_or_add_tcPr()
    mar = tcPr.find(qn('w:tcMar'))
    if mar is None:
        mar = OxmlElement('w:tcMar')
        tcPr.append(mar)
    for side, val in (('top', tb), ('bottom', tb), ('left', lr), ('right', lr)):
        el = mar.find(qn('w:' + side))
        if el is None:
            el = OxmlElement('w:' + side)
            mar.append(el)
        el.set(qn('w:w'), str(val))
        el.set(qn('w:type'), 'dxa')

def fix_table_width(table, widths):
    """固定表格总宽与列宽，防止 Word/预览器自动伸缩导致单元格折行、表格串页"""
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblW = tblPr.find(qn('w:tblW'))
    if tblW is None:
        tblW = OxmlElement('w:tblW')
        tblPr.append(tblW)
    tblW.set(qn('w:w'), str(int(sum(w.twips for w in widths))))
    tblW.set(qn('w:type'), 'dxa')
    layout = tblPr.find(qn('w:tblLayout'))
    if layout is None:
        layout = OxmlElement('w:tblLayout')
        tblPr.append(layout)
    layout.set(qn('w:type'), 'fixed')
    for j, w in enumerate(widths):
        table.columns[j].width = w
        for row in table.rows:
            row.cells[j].width = w
            set_cell_margins(row.cells[j])

def add_three_line_table(fields):
    """案例六列三线表：序号 / 名称 / 类型 / 长度 / 是否主键 / 说明"""
    headers = ["序号", "名称", "类型", "长度", "是否主键", "说明"]
    table = doc.add_table(rows=len(fields) + 1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell_text(table.cell(0, j), h, bold=True, size=11)
    for i, (fname, ftype, flen, ispk, note) in enumerate(fields):
        row = table.rows[i + 1]
        t = ftype.lower().replace('nvarchar', 'varchar')
        l = flen if t == 'varchar' and flen else ''
        pk = '是' if ispk in ('是', '复合') else ''
        vals = [str(i + 1), fname, t, l, pk, note]
        for j, v in enumerate(vals):
            cell_text(row.cells[j], v, size=11, align='left' if j == 5 else 'center')
    for row in table.rows:
        for cell in row.cells:
            set_cell_border(cell, top={'val':'nil'}, bottom={'val':'nil'})
    for c in table.rows[0].cells:
        set_cell_border(c, top={'val':'single','sz':12})
        set_cell_border(c, bottom={'val':'single','sz':6})
    for c in table.rows[-1].cells:
        set_cell_border(c, bottom={'val':'single','sz':12})
    widths = [Cm(1.2), Cm(3.15), Cm(1.75), Cm(1.15), Cm(1.85), Cm(6.7)]
    fix_table_width(table, widths)
    # 防串页：单行不拆、行行相链，保证整表不跨页
    for i, row in enumerate(table.rows):
        set_row_cant_split(row)
        set_row_keep_with_next(row, keep=(i < len(table.rows) - 1))
    return table

def add_figure(path, caption, width=Cm(8.5), keep_next=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True   # 图片与图题同页
    p.add_run().add_picture(path, width=width)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    cap.paragraph_format.line_spacing = Pt(16)
    cap.paragraph_format.space_after = Pt(4)
    cap.paragraph_format.keep_with_next = keep_next
    r = cap.add_run(caption)
    set_font(r, cn="宋体", size=11, bold=True)

def add_table(headers, rows, widths, bold_first=False, first_align='center'):
    """通用三线表：上下粗线、表头下细线，整表不跨页"""
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell_text(table.cell(0, j), h, bold=True, size=11)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            if j == 0 and bold_first:
                cell_text(table.cell(i + 1, j), v, bold=True, size=11, align=first_align)
            else:
                cell_text(table.cell(i + 1, j), v, size=11,
                          align='left' if j == len(headers) - 1 else 'center')
    for row in table.rows:
        for cell in row.cells:
            set_cell_border(cell, top={'val':'nil'}, bottom={'val':'nil'})
    for c in table.rows[0].cells:
        set_cell_border(c, top={'val':'single','sz':12})
        set_cell_border(c, bottom={'val':'single','sz':6})
    for c in table.rows[-1].cells:
        set_cell_border(c, bottom={'val':'single','sz':12})
    fix_table_width(table, widths)
    for i, row in enumerate(table.rows):
        set_row_cant_split(row)
        set_row_keep_with_next(row, keep=(i < len(table.rows) - 1))
    return table


def add_caption(text, is_table=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.paragraph_format.line_spacing = Pt(20)
    p.paragraph_format.space_before = Pt(0 if is_table else 2)
    p.paragraph_format.space_after = Pt(4 if is_table else 6)
    p.paragraph_format.keep_with_next = is_table
    r = p.add_run(text)
    set_font(r, cn="黑体" if is_table else "宋体", size=11, bold=True)
    return p

def add_code_block(code_lines, indent="    "):
    """核心 SQL 代码清单：五号字、固定 14 磅、浅灰底细框，整块不跨页"""
    lines = code_lines.strip("\n").split("\n")
    for i, line in enumerate(lines):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Pt(12)
        pf.right_indent = Pt(6)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(12.5)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.keep_together = True
        pf.keep_with_next = (i < len(lines) - 1)
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:fill'), 'F3F3F3')
        pPr.append(shd)
        pBdr = OxmlElement('w:pBdr')
        for side in ('left', 'right'):
            e = OxmlElement('w:' + side)
            e.set(qn('w:val'), 'single')
            e.set(qn('w:sz'), '4')
            e.set(qn('w:color'), 'BFBFBF')
            pBdr.append(e)
        if i == 0 or i == len(lines) - 1:
            side = 'top' if i == 0 else 'bottom'
            e = OxmlElement('w:' + side)
            e.set(qn('w:val'), 'single')
            e.set(qn('w:sz'), '4')
            e.set(qn('w:color'), 'BFBFBF')
            pBdr.append(e)
        pPr.append(pBdr)
        r = p.add_run(indent + line)
        set_font(r, cn="宋体", en="Consolas", size=10)


def add_appendix_code(code_text):
    """附录核心代码：英文四号 Times New Roman、中文四号宋体、固定 22 磅，符合报告正文格式"""
    def disp_width(s):
        return sum(2 if ord(ch) > 127 else 1 for ch in s)

    max_w = 62   # 四号字在 15.8cm 版心内约容 62 个半角字符
    out_lines = []
    for raw in code_text.rstrip("\n").split("\n"):
        line = raw.rstrip()
        if disp_width(line) <= max_w:
            out_lines.append(line)
            continue
        indent = line[:len(line) - len(line.lstrip())]
        body = line.lstrip()
        first = True
        while body:
            prefix = indent if first else "    "
            avail = max_w - disp_width(prefix)
            if disp_width(body) <= avail:
                break
            # 优先在逗号或空格处折行，避免拆开 SQL 标识符与字符串字面量
            cut = -1
            w = 0
            for i, ch in enumerate(body):
                w += 2 if ord(ch) > 127 else 1
                if w > avail:
                    break
                if ch == ',' or (ch == ' ' and i > 0):
                    cut = i
            if cut < 0:
                cut = max(1, avail // 2)
            out_lines.append(prefix + body[:cut + 1])
            body = body[cut + 1:].lstrip()
            first = False
        if body:
            out_lines.append((indent if first else "    ") + body)

    for line in out_lines:
        add_para(line if line else " ", size=14, bold=False, cn="宋体",
                 indent=False, spacing=22)


def build_chapter1():
    # ---------- 1.1 设计任务 ----------
    add_chapter(1, "需求分析")
    add_para("1.1  设计任务", size=14, bold=True, cn="黑体", indent=False)
    add_para("随着裁判文书公开力度不断加大，司法机关、律师及法律研究者积累了大量刑事案例数据。然而传统的案例管理方式主要依赖人工建档与表格检索，"
             "存在案件信息分散、罪名与适用法条难以对应、相似案例比对效率低、案件办理进度缺乏跟踪、缺少多维统计分析手段等问题，"
             "难以支撑类案同判与司法数据研判的实际需要。")
    add_para("本系统的设计任务是面向刑事案例构建一套集案例管理、类案检索、统计分析与权限管理于一体的数据库应用系统。"
             "系统以案件信息为核心，以罪名与法条为法律依据，支持案件从受理、指派、办理到结案的全过程记录与超期预警，"
             "能够通过罪名匹配、法条条款重合度和案情关键词加权计算案例相似度，并按法院、罪名、年份、审理周期等维度开展统计分析。")
    add_para("在数据库层面，系统采用 SQL Server 作为数据管理平台，按照需求分析、概念结构设计、逻辑结构设计与数据库实现的流程开展规范化设计，"
             "数据表遵循第三范式，主码与外码约束完整，并通过存储过程封装类案检索与统计汇总逻辑，通过触发器维护办理状态一致性与案件超期预警，"
             "使数据库设计能够直接支撑系统的核心业务价值。")

    # ---------- 1.2 用户角色分析 ----------
    add_para("1.2  用户角色分析", size=14, bold=True, cn="黑体", indent=False)
    add_para("根据系统业务的实际参与主体，将用户划分为系统管理员、法官、律师和录入员四类角色。"
             "不同角色对应不同的数据访问范围与操作权限，既保证案件数据的安全，又满足各类用户的使用需求。"
             "各角色的具体说明分别如表 1.1 至表 1.4 所示。")
    roles = [
        ("系统管理员", "表 1.1  系统管理员说明表", [
            ("账号管理", "用户增删改、角色分配", "维护四类角色账号并分配操作权限"),
            ("日志审计", "查看登录与检索日志", "追踪异常登录行为与热点检索词"),
            ("系统配置", "维护超期预警阈值", "通过系统参数表调整预警天数"),
            ("统计分析", "查看全量统计报表", "掌握案件量、裁判结果与审理周期分布"),
        ]),
        ("法官", "表 1.2  法官说明表", [
            ("案件办理", "立案、指派、办理、结案", "按流程推进案件状态流转并录入判决结果"),
            ("类案检索", "按罪名法条检索相似案例", "辅助量刑参考与裁判一致性研判"),
            ("统计分析", "查看本法院案件统计", "分析审理效率与裁判趋势"),
        ]),
        ("律师", "表 1.3  律师说明表", [
            ("类案检索", "检索相似案例与关联法条", "为代理意见提供类案与法条依据"),
            ("案件查询", "查看已公开案件信息", "了解定罪量刑依据与审理法院"),
        ]),
        ("录入员", "表 1.4  录入员说明表", [
            ("案件录入", "录入案件与被告人信息", "完成案件基础数据、罪名与法条关联"),
            ("办理记录", "登记各环节办理日志", "保障状态流转记录可追溯"),
        ]),
    ]
    role_desc = {
        "系统管理员": "系统管理员负责用户账号、角色权限与系统参数的配置维护，并可查看登录日志、检索日志及全量统计报表，保障系统安全稳定运行。系统管理员说明如表 1.1 所示。",
        "法官": "法官负责刑事案件的办理与状态流转，可发起类案检索辅助裁判参考，并查看本法院案件量与审理周期等统计结果。法官说明如表 1.2 所示。",
        "律师": "律师主要使用类案检索与案件查询功能，通过罪名与法条关联查找相似案例，为代理意见提供依据。律师说明如表 1.3 所示。",
        "录入员": "录入员负责案件基础信息、被告人信息、罪名与法条关联数据的录入，并登记各环节办理记录，保证数据完整可追溯。录入员说明如表 1.4 所示。",
    }
    for rname, cap, rows in roles:
        dp = add_para(role_desc[rname])
        dp.paragraph_format.space_before = Pt(6)
        dp.paragraph_format.keep_with_next = True
        add_caption(cap, is_table=True)
        add_table(["角色权限", "角色功能", "功能描述"], rows, [Cm(2.6), Cm(5.2), Cm(8.0)])

    # ---------- 1.3 功能模块分解 ----------
    add_para("1.3  功能模块分解", size=14, bold=True, cn="黑体", indent=False)
    add_para("在明确用户角色与权限范围的基础上，按照业务职责对系统功能进行逐层分解。"
             "系统总体划分为案例管理、类案检索、统计分析和权限管理四个一级模块：案例管理负责案件基础信息、被告人信息、办理流转与超期预警；"
             "类案检索负责罪名匹配、法条关联、相似度计算与检索日志；统计分析负责案件量统计、裁判结果分析和审理周期分析；"
             "权限管理负责用户登录、角色分配与日志审计。系统功能模块分解图如图 1-1 所示。")
    add_figure(os.path.join(PIC_DIR, "功能模块分解图.png"), "图 1-1  系统功能模块分解图", width=Cm(9.8))

    # ---------- 1.4 业务需求分析 ----------
    add_para("1.4  业务需求分析", size=14, bold=True, cn="黑体", indent=False)
    add_para("业务需求分析以角色与模块的交互为主线，通过用例图描述参与者与系统功能之间的关联，"
             "并以用例描述表给出各核心用例的前置条件、后置条件与基本流程，为后续实体识别和数据库表设计提供依据。")

    uc_data = [
        ("1.4.1  案例管理模块", "录入员与法官完成案件、被告人及罪名法条录入，按受理至结案推进状态并由触发器保证一致性。用例图如图 1-2 所示。",
         "用例图_案例管理.png", "图 1-2  案例管理用例图",
         "表 1.5  案件信息录入用例描述表", [
            ("用例名称", "案件信息录入"),
            ("用例编号", "UC-CM-01"),
            ("参与者", "录入员"),
            ("用例描述", "录入刑事案件基本信息、被告人及适用罪名法条，形成完整档案"),
            ("前置条件", "录入员已登录并具有案件录入权限"),
            ("后置条件", "案件表、被告人表及关联表新增记录，状态初始化为“受理”"),
            ("基本流程", "1. 录入案名、立案日期、法院与承办人；2. 录入被告人信息；\n3. 选择适用罪名与法条条款；4. 提交保存并生成案件编号"),
            ("拓展流程", "若罪名或法条不存在，提示先维护字典；必填项不完整时拒绝保存"),
         ]),
        ("1.4.2  类案检索模块", "法官与律师输入罪名、法条及关键词，系统调用存储过程按罪名、法条重合度与关键词权重计算相似度并记录日志。用例图如图 1-3 所示。",
         "用例图_类案检索.png", "图 1-3  类案检索用例图",
         "表 1.6  类案检索用例描述表", [
            ("用例名称", "类案检索"),
            ("用例编号", "UC-CS-01"),
            ("参与者", "法官、律师"),
            ("用例描述", "按罪名、法条条款与案情关键词检索相似案例并输出相似度排序结果"),
            ("前置条件", "用户已登录，罪名、法条及案件关联数据已存在"),
            ("后置条件", "检索日志表新增记录，包含关键词、时间与命中数"),
            ("基本流程", "1. 输入罪名、法条条款与关键词；2. 调用存储过程计算相似度；\n3. 按相似度降序展示案例；4. 写入检索日志"),
            ("拓展流程", "无罪名相同案例时，放宽条件按法条重合度返回候选案例"),
         ]),
        ("1.4.3  统计分析模块", "管理员与法官按法院、罪名、年份等维度统计案件量、裁判结果与审理周期，由汇总存储过程生成报表。用例图如图 1-4 所示。",
         "用例图_统计分析.png", "图 1-4  统计分析用例图",
         "表 1.7  案件多维统计用例描述表", [
            ("用例名称", "案件多维统计"),
            ("用例编号", "UC-ST-01"),
            ("参与者", "系统管理员、法官"),
            ("用例描述", "按法院、罪名大类或时间区间统计案件量、结案率与平均审理周期"),
            ("前置条件", "用户具有统计权限，案件及办理记录表存在有效数据"),
            ("后置条件", "返回多维统计结果集，可导出为统计报表"),
            ("基本流程", "1. 选择统计维度与时间区间；2. 调用统计汇总存储过程；\n3. 展示案件量、结案数与平均审理天数并支持导出"),
            ("拓展流程", "所选区间无案件数据时返回空结果并提示调整条件"),
         ]),
        ("1.4.4  权限管理模块", "管理员维护用户账号与角色权限，登录时验证身份并记录日志，便于安全审计。用例图如图 1-5 所示。",
         "用例图_权限管理.png", "图 1-5  权限管理用例图",
         "表 1.8  用户账号管理用例描述表", [
            ("用例名称", "用户账号管理"),
            ("用例编号", "UC-AM-01"),
            ("参与者", "系统管理员"),
            ("用例描述", "创建、修改或停用用户账号，并为其分配对应角色权限"),
            ("前置条件", "系统管理员已登录并具有最高管理权限"),
            ("后置条件", "用户表更新，登录日志表记录本次管理操作"),
            ("基本流程", "1. 新增或修改用户信息；2. 选择所属角色；3. 保存并写入操作日志"),
            ("拓展流程", "用户名已存在时提示更换；停用账号后无法登录"),
         ]),
    ]
    for head, desc, pic, figcap, tabcap, ucrows in uc_data:
        add_para(head, size=14, bold=True, cn="黑体", indent=False)
        dp = add_para(desc)
        dp.paragraph_format.keep_with_next = True   # 描述与用例图、图题同页
        add_figure(os.path.join(PIC_DIR, pic), figcap, width=Cm(7.0), keep_next=False)
        add_caption(tabcap, is_table=True)
        add_table(["字段", "内容"], ucrows, [Cm(2.2), Cm(13.6)], bold_first=True)

    # ---------- 1.5 数据流分析 ----------
    add_para("1.5  数据流分析", size=14, bold=True, cn="黑体", indent=False)
    add_para("从系统整体视角出发，将系统作为一个处理过程，梳理外部实体与系统之间的数据交换关系，得到顶层数据流图如图 1-6 所示。"
             "系统用户向系统提交检索请求与案件数据，系统返回检索结果；系统管理员向系统下达管理指令并获取统计报表，"
             "系统各类业务数据分别存入案件数据库、法条罪名库与日志统计库。")
    add_figure(os.path.join(PIC_DIR, "数据流图_顶层.png"), "图 1-6  顶层数据流图", width=Cm(10.0))
    add_para("对顶层数据流图进一步细化，按业务职责将系统处理过程分解为案例管理、类案检索和统计与权限三个子过程，"
             "并明确各过程与数据存储之间的读写关系，得到一层数据流图如图 1-7 所示。")
    add_figure(os.path.join(PIC_DIR, "数据流图_一层.png"), "图 1-7  一层数据流图", width=Cm(10.5))

    # ---------- 1.6 数据字典 ----------
    add_para("1.6  数据字典", size=14, bold=True, cn="黑体", indent=False)
    add_para("数据字典是对系统中的数据项、数据流、数据存储和处理过程进行的精确定义，是需求分析阶段的重要成果，"
             "也是后续概念结构设计与逻辑结构设计的基础。本系统主要数据项、数据流、数据存储及处理过程分别如表 1.9 至表 1.12 所示。")

    dict_items = [
        ("表 1.9  主要数据项字典", ["数据项名", "含义说明", "数据类型", "长度", "取值范围"], [
            ("case_id", "案件唯一编号", "int", "—", "自增正整数"),
            ("case_name", "案件名称", "nvarchar", "100", "非空字符串"),
            ("status", "办理状态", "nvarchar", "20", "受理/指派/办理/结案"),
            ("filing_date", "立案日期", "date", "—", "合法日期"),
            ("crime_name", "罪名名称", "nvarchar", "100", "非空字符串"),
            ("article_no", "法条条款号", "nvarchar", "20", "如第264条"),
            ("user_id", "用户唯一编号", "int", "—", "自增正整数"),
            ("role_id", "角色编号", "int", "—", "外键引用角色表"),
            ("hits", "检索命中结果数", "int", "—", "非负整数"),
        ], [Cm(3.0), Cm(4.0), Cm(2.2), Cm(1.4), Cm(5.2)]),
        ("表 1.10  主要数据流字典", ["数据流名", "来源", "去向", "组成"], [
            ("检索请求", "法官 / 律师", "1.2 类案检索", "罪名 + 法条条款 + 案情关键词"),
            ("检索结果", "1.2 类案检索", "法官 / 律师", "案例列表 + 相似度得分"),
            ("案件数据", "录入员", "1.1 案例管理", "案名、被告人、罪名、法条、法院"),
            ("管理指令", "系统管理员", "1.3 统计与权限", "用户变更、角色分配、参数调整"),
            ("统计报表", "1.3 统计与权限", "系统管理员", "统计维度 + 案件量 + 审理周期"),
        ], [Cm(2.6), Cm(3.2), Cm(3.4), Cm(6.6)]),
        ("表 1.11  主要数据存储字典", ["存储名", "组成", "说明"], [
            ("D1 案件信息表", "案件、被告人、办理记录", "存储案件信息与办理流转过程"),
            ("D2 罪名法条表", "罪名、法条、罪名分类", "存储罪名与法条条款字典"),
            ("D3 案件关联表", "案件-罪名、案件-法条", "消解多对多，支撑类案检索"),
            ("D4 系统与检索日志表", "检索、登录日志与预警记录", "记录检索、登录审计与预警"),
        ], [Cm(4.6), Cm(5.4), Cm(5.8)]),
        ("表 1.12  主要处理过程字典", ["处理过程名", "输入", "输出", "处理说明"], [
            ("1.1 案例管理", "案件录入与流转数据", "案件信息表写入", "维护案件与状态流转"),
            ("1.2 类案检索", "罪名、法条、关键词", "相似案例列表", "计算相似度并记日志"),
            ("1.3 统计与权限", "管理指令、统计条件", "统计报表、权限变更", "多维统计与权限审计"),
        ], [Cm(3.4), Cm(4.2), Cm(4.2), Cm(4.0)]),
    ]
    dict_desc = {
        "表 1.9  主要数据项字典": "数据项是不可再分的数据单位，下表列出系统中主要数据项的名称、含义、类型、长度及取值范围。",
        "表 1.10  主要数据流字典": "数据流表示在系统各处理过程与数据存储之间传递的数据集合，主要数据流定义如下表所示。",
        "表 1.11  主要数据存储字典": "数据存储用于保存系统运行所需的各类业务数据，主要数据存储的定义如下表所示。",
        "表 1.12  主要处理过程字典": "处理过程描述对输入数据执行的加工逻辑，主要处理过程的定义如下表所示。",
    }
    for cap, heads, rows, widths in dict_items:
        dp = add_para(dict_desc[cap])
        dp.paragraph_format.space_before = Pt(6)
        dp.paragraph_format.keep_with_next = True
        add_caption(cap, is_table=True)
        add_table(heads, rows, widths)

    # ---------- 1.7 非功能性需求 ----------
    add_para("1.7  非功能性需求", size=14, bold=True, cn="黑体", indent=False)
    add_para("性能需求：系统应保证类案检索与统计分析的响应效率。对案件表、关联表及常用检索字段建立索引，"
             "类案检索存储过程先按罪名相同初筛，再计算法条重合度与关键词权重，避免全表扫描；"
             "统计汇总按法院、罪名与年份分组聚合，减少重复计算。")
    add_para("安全需求：系统采用基于角色的访问控制，四类角色对应不同的数据访问范围。"
             "用户登录校验账号口令并记录登录日志，检索行为写入检索日志，实现操作可追溯；"
             "案件及关联数据受主外键约束保护，删除案件前须先清理从属记录。")
    add_para("可靠性与可维护性需求：通过主码、外码及 CHECK 约束保证实体与参照完整性，"
             "办理状态限定为受理、指派、办理、结案；触发器自动维护状态流转与超期预警，"
             "预警天数阈值由系统参数表配置，便于调整而无需修改程序。")

    # ---------- 1.8 系统运行环境 ----------
    add_para("1.8  系统运行环境", size=14, bold=True, cn="黑体", indent=False)
    add_para("数据库服务器采用 Windows 操作系统与 SQL Server 2022，支持中文裁判文书内容存储；"
             "应用端以 Web 浏览器访问，后端服务与数据库分离部署，开发语言可选用 Python 或 Java，"
             "通过参数化语句调用存储过程与触发器，降低注入风险。")
    add_para("罪名与法条字典先行维护，案件录入时通过外键引用，保证类案检索与统计分析的口径一致。")


build_chapter1()

entity_cn = ["用户", "角色", "案件", "被告人", "罪名", "法条", "法院", "承办人", "办理记录", "检索日志"]
entity_desc = {
    "用户": "用户实体包括用户ID、用户名、密码、姓名、电话、邮箱和角色ID七个属性，其中用户ID与用户名须唯一，角色ID为外键，用于确定用户权限。",
    "角色": "角色实体包括角色ID、角色名和权限描述三个属性，均必须有值，角色名在字典内唯一，权限描述记录该角色可访问的模块与操作范围。",
    "案件": "案件实体包括案件编号、案名、办理状态、立案日期、结案日期、判决结果、法院ID和承办人ID八个属性，案件编号唯一，办理状态限定为受理、指派、办理、结案四种，未结案时结案日期可为空。",
    "被告人": "被告人实体包括被告人ID、姓名、性别、年龄、身份证号和案件编号六个属性，身份证号唯一，案件编号为外键，用于关联所属案件，支持共同犯罪情形。",
    "罪名": "罪名实体包括罪名ID、罪名名称和罪名描述三个属性，均必须有值，罪名名称在字典内唯一，供案件关联与类案检索匹配使用。",
    "法条": "法条实体包括法条ID、法律名称、条款号和条款内容四个属性，均必须有值，法律名称与条款号组合可唯一定位具体条款，条款内容保存原文。",
    "法院": "法院实体包括法院ID、法院名称、法院级别和所属地区四个属性，均必须有值，法院级别区分基层、中级与高级法院，所属地区用于按地域统计案件。",
    "承办人": "承办人实体包括承办人ID、姓名、职务和法院ID四个属性，其中承办人ID与姓名必须有值，法院ID为外键，表明承办人隶属于某一审理法院。",
    "办理记录": "办理记录实体包括记录ID、办理环节、办理时间、办理人、备注和案件编号六个属性，办理环节记录状态流转节点，案件编号为外键，关联所属案件。",
    "检索日志": "检索日志实体包括日志ID、检索关键词、检索时间、命中数和用户ID五个属性，关键词与时间由系统自动记录，命中数为结果数，用户ID为外键。",
}

# ============ 概念结构设计 ============
add_chapter(2, "概念结构设计", page_break=True)

add_para("2.1  实体及属性定义", size=14, bold=True, cn="黑体", indent=False)
add_para("通过对系统业务需求进行分析，确定系统涉及的主要实体包括：用户、角色、案件、被告人、罪名、法条、法院、承办人、办理记录和检索日志共 10 个实体集。"
         "各实体的属性定义如图 2-1 至图 2-10 所示。")

for i, ename in enumerate(entity_cn, 1):
    p = os.path.join(PIC_DIR, f"属性图_{ename}.png")
    dp = add_para(f"{entity_desc[ename]}{ename}实体属性图如图 2-{i} 所示。")
    dp.paragraph_format.space_before = Pt(6)
    dp.paragraph_format.keep_with_next = True   # 描述与图片、图题同页
    add_figure(p, f"图 2-{i}  {ename}实体属性图", width=Cm(7.6))

add_para("2.2  联系分析", size=14, bold=True, cn="黑体", indent=False)
add_para("确定所有实体及其属性后，进一步分析实体集之间的联系。用户归属于某一角色并产生检索日志；案件由特定法院审理并指派承办人办理，涉及一名或多名被告人，"
         "办理过程中形成多条办理记录；案件的定罪与量刑依据通过罪名和法条两个字典实体进行关联。")
add_para("对于每个关联行为确定对应关系：用户与角色为 N:1，用户与检索日志为 1:N；案件与法院、案件与承办人均为 N:1，案件与被告人、案件与办理记录为 1:N；"
         "案件与罪名、案件与法条均为 M:N，需引入中间关联表消解。系统总体 E-R 图如图 2-11 所示。")
add_figure(os.path.join(PIC_DIR, "数据库ER图.png"), "图 2-11  数据库 E-R 图", width=Cm(9.8))

add_para("2.3  实体联系汇总", size=14, bold=True, cn="黑体", indent=False)
dp = add_para("为清晰呈现各实体之间的联系类型与参照约束，将 E-R 图中的九组联系汇总如表 2.1 所示。"
              "其中 1:N 联系在 N 端关系中加入外码，M:N 联系由中间关联表消解，以保证逻辑设计阶段的关系模式满足第三范式。")
dp.paragraph_format.space_before = Pt(6)
dp.paragraph_format.keep_with_next = True
add_caption("表 2.1  实体联系汇总表", is_table=True)
add_table(["实体 A", "联系", "实体 B", "基数", "实现方式"], [
    ("用户", "拥有", "角色", "N:1", "User.role_id 外键"),
    ("用户", "产生", "检索日志", "1:N", "SearchLog.user_id 外键"),
    ("案件", "审理", "法院", "N:1", "Case.court_id 外键"),
    ("案件", "指派", "承办人", "N:1", "Case.handler_id 外键"),
    ("案件", "涉及", "被告人", "1:N", "Defendant.case_id 外键"),
    ("案件", "记录", "办理记录", "1:N", "Progress.case_id 外键"),
    ("案件", "触犯", "罪名", "M:N", "CaseCrime 关联表"),
    ("案件", "依据", "法条", "M:N", "CaseStatute 关联表"),
    ("承办人", "隶属", "法院", "N:1", "Handler.court_id 外键"),
], [Cm(2.4), Cm(2.0), Cm(2.8), Cm(1.8), Cm(6.8)], bold_first=True)
add_para("由上表可见，系统核心业务围绕案件实体展开，法院与承办人提供审理归属，罪名与法条通过关联表支撑类案检索的相似度计算，"
         "用户与日志实体则服务于权限控制与行为审计。")

# ============ 逻辑结构设计 ============
add_chapter(3, "逻辑结构设计", page_break=True)

add_para("3.1  关系模式转换", size=14, bold=True, cn="黑体", indent=False)
add_para("依据概念结构设计所得的 E-R 图，将实体及联系转换为关系模式，并遵循第三范式（3NF）进行规范化处理。"
         "转换规则为：每个实体转换为一个关系模式，实体主码即为关系主码；1:N 联系在 N 端关系中加入 1 端主码作为外码；"
         "M:N 联系单独转换为一个关系模式，其主码由两端主码共同构成。据此共设计 16 张数据表。")

add_para("3.2  数据库表设计", size=14, bold=True, cn="黑体", indent=False)
add_para("根据实体属性及实体之间的联系，共设计 16 张数据表，每张表包含序号、名称、类型、长度、是否主键和说明六个字段。"
         "主键唯一标识记录，外键维护表间参照完整性，字符型字段统一采用 nvarchar 以正确存储中文内容。各表结构如表 3.1 至表 3.16 所示。")

table_desc = {
    "用户表": "用户信息表存储系统各类用户的账号信息。user_id 唯一标识用户，username 与 password 用于登录验证，name、phone 与 email 保存身份和联系方式，role_id 为外键，用于区分用户权限。用户信息表如表 3.1 所示。",
    "角色表": "角色表定义系统的角色及权限范围。role_id 唯一标识角色，role_name 记录角色名称，description 说明该角色可访问的模块与操作，用户表通过 role_id 与之建立多对一联系。角色表如表 3.2 所示。",
    "案件表": "案件表是系统的核心业务表，记录刑事案件的基本信息与办理进度。case_id 唯一标识案件，status 记录办理状态，filing_date 与 closing_date 记录立案、结案日期，verdict 保存判决结果，court_id 与 handler_id 为外键，分别指向法院与承办人。案件表如表 3.3 所示。",
    "被告人表": "被告人表存储案件被告人信息。defendant_id 唯一标识被告人，name、gender、age 与 id_card 记录身份特征，case_id 为外键关联所属案件；一起案件可涉及多名被告人，故为一对多关系。被告人表如表 3.4 所示。",
    "罪名表": "罪名表为刑法罪名字典。crime_id 唯一标识罪名，crime_name 记录罪名名称，description 给出构成要件说明；案件通过中间表与罪名建立多对多联系，类案检索首先依据罪名相同进行初筛。罪名表如表 3.5 所示。",
    "法条表": "法条表合并存储法律名称、条款号与条款内容。statute_id 唯一标识法条，law_name 与 article_no 组合可精确定位具体条款，content 保存条款原文，是计算法条重合度、实现以案找法的基础。法条表如表 3.6 所示。",
    "法院表": "法院表记录审理法院的名称、级别与所属地区。court_id 唯一标识法院，court_name 为法院全称，level 区分基层、中级与高级法院，region 用于按地域统计案件；案件表与承办人表均通过 court_id 关联。法院表如表 3.7 所示。",
    "承办人表": "承办人表记录法官等案件承办人的信息。handler_id 唯一标识承办人，name 与 position 记录姓名和职务，court_id 为外键指明所属法院；案件表通过 handler_id 记录承办人，形成法院与承办人的一对多关系。承办人表如表 3.8 所示。",
    "办理记录表": "办理记录表记录案件从受理到结案各环节的状态流转。record_id 唯一标识记录，stage 与案件表 status 对应，op_time、operator 与 remark 记录办理时间、经办人与备注，case_id 为外键；插入结案记录时触发器同步更新案件状态。办理记录表如表 3.9 所示。",
    "检索日志表": "检索日志表记录用户的类案检索行为。log_id 唯一标识日志，keyword 保存检索关键词，search_time 记录检索时间，hits 为命中结果数，user_id 为外键关联用户表，可用于分析热点罪名与检索趋势。检索日志表如表 3.10 所示。",
    "案件-罪名关联表": "案件-罪名关联表用于消解案件与罪名的多对多联系，case_id 与 crime_id 共同构成复合主码，并分别作为外键引用案件表和罪名表，是类案检索中罪名匹配的数据来源。案件-罪名关联表如表 3.11 所示。",
    "案件-法条关联表": "案件-法条关联表用于消解案件与法条的多对多联系，case_id 与 statute_id 构成复合主码，分别外键引用案件表和法条表；类案检索存储过程据此比较法条重合度以计算相似度。案件-法条关联表如表 3.12 所示。",
    "登录日志表": "登录日志表记录用户的登录时间与登录 IP，用于安全审计。log_id 唯一标识记录，user_id 为外键关联用户表，login_time 与 ip 由登录模块自动写入，便于追踪异常登录行为。登录日志表如表 3.13 所示。",
    "超期预警记录表": "超期预警记录表存储由超期预警触发器自动生成的督办信息。alert_id 唯一标识预警，case_id 为外键关联案件表，alert_type 区分预警类型，alert_time 与 message 记录时间和内容。超期预警记录表如表 3.14 所示。",
    "罪名分类表": "罪名分类表存储罪名所属大类，如侵犯财产罪、危害公共安全罪。category_id 唯一标识分类，category_name 为分类名称，crime_id 为外键指向罪名表，用于按犯罪大类统计案件量。罪名分类表如表 3.15 所示。",
    "系统参数表": "系统参数表以键值对形式存储运行参数，如超期预警天数阈值 overdue_days。config_id 唯一标识参数，param_name 为参数名，param_value 为参数值，触发器读取该表获取阈值，便于灵活调整。系统参数表如表 3.16 所示。",
}

for idx, t in enumerate(TABLES, 1):
    title_cn = t["name"].split()[0]
    dp = add_para(table_desc.get(title_cn, t["desc"]))
    dp.paragraph_format.space_before = Pt(8)
    dp.paragraph_format.keep_with_next = True   # 描述与表题、整表同页
    tp = add_para(f"表 3.{idx}  {title_cn}", size=12, bold=True, cn="黑体",
             align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=20)
    tp.paragraph_format.keep_with_next = True
    add_three_line_table(t["fields"])

def wrap_caption_tables():
    """把每张表的『表题 + 三线表』包进一个单行单列、禁止拆分的无边框容器：
    即使预览器忽略表格行内的 keepNext，也无法把表题或表格拆到两页。"""
    body = doc.element.body
    children = list(body.iterchildren())
    total = Cm(15.8).twips
    for i, el in enumerate(children):
        if el.tag != qn('w:p') or i + 1 >= len(children):
            continue
        nxt = children[i + 1]
        if nxt.tag != qn('w:tbl'):
            continue
        txt = ''.join(n.text or '' for n in el.iter(qn('w:t'))).strip()
        if not re.match(r'^表\s*\d+\.\d+\s+', txt):
            continue
        def mk(tag, **attrs):
            e = OxmlElement('w:' + tag)
            for k, v in attrs.items():
                e.set(qn('w:' + k), str(v))
            return e
        wrapper = mk('tbl')
        tblPr = mk('tblPr')
        tblPr.append(mk('tblW', w=total, type='dxa'))
        tblPr.append(mk('tblLayout', type='fixed'))
        tblPr.append(mk('tblInd', w=0, type='dxa'))
        borders = mk('tblBorders')
        for s in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            borders.append(mk(s, val='nil'))
        tblPr.append(borders)
        mar = mk('tblCellMar')
        for s in ('top', 'left', 'bottom', 'right'):
            mar.append(mk(s, w=0, type='dxa'))
        tblPr.append(mar)
        wrapper.append(tblPr)
        grid = mk('tblGrid')
        grid.append(mk('gridCol', w=total))
        wrapper.append(grid)
        tr = mk('tr')
        trPr = mk('trPr')
        trPr.append(mk('cantSplit'))
        tr.append(trPr)
        tc = mk('tc')
        tcPr = mk('tcPr')
        tcPr.append(mk('tcW', w=total, type='dxa'))
        tcb = mk('tcBorders')
        for s in ('top', 'left', 'bottom', 'right'):
            tcb.append(mk(s, val='nil'))
        tcPr.append(tcb)
        tcm = mk('tcMar')
        for s in ('top', 'left', 'bottom', 'right'):
            tcm.append(mk(s, w=0, type='dxa'))
        tcPr.append(tcm)
        tc.append(tcPr)
        tr.append(tc)
        wrapper.append(tr)
        idx = list(body).index(el)
        body.insert(idx, wrapper)
        tc.append(el)    # 移入表题
        # 容器行已禁止拆分，表题无需再设 keepNext，否则 Word 会把容器与后续正文链成一整块造成大块留白
        pPr = el.find(qn('w:pPr'))
        if pPr is not None:
            kn = pPr.find(qn('w:keepNext'))
            if kn is not None:
                pPr.remove(kn)
        tc.append(nxt)   # 移入三线表
        # 嵌套表后必须有一个段落，压缩至 1pt 避免撑高
        tail = mk('p')
        pPr = mk('pPr')
        pPr.append(mk('spacing', before=0, after=0, line=20, lineRule='exact'))
        tail.append(pPr)
        run = mk('r')
        run.append(mk('rPr'))
        tail.append(run)
        tc.append(tail)

for _fname in ("第4章正文.py", "第5章正文.py", "附录正文.py"):
    with open(os.path.join(OUT_DIR, _fname), encoding="utf-8") as f:
        exec(compile(f.read(), _fname, "exec"))

wrap_caption_tables()

out = os.path.join(OUT_DIR, "报告正文.docx")
doc.save(out)
print("已保存:", out)
