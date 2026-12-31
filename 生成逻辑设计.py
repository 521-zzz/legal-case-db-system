# -*- coding: utf-8 -*-
"""
按示例报告风格生成《概念结构设计 + 逻辑结构设计》Word 文档：
- 实体属性图：每个实体单独一小张，图题居中在下
- E-R 图：紧凑黑白线稿，图题居中在下
- 数据库表：六列三线表（序号/名称/类型/长度/是否主键/说明），表题居中在上
- 防串页且紧凑：描述+表题+整表同页；描述+图片+图题同页；
  正文严格保持老师要求（宋体四号、固定值 22 磅、页边距 2.54/2.54/3.0/2.2cm）
"""
import sys, os
sys.path.insert(0, r"D:\数据库系统\大项目")
from 表结构数据 import TABLES

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_DIR = r"D:\数据库系统\大项目"
PIC_DIR = os.path.join(OUT_DIR, "案例图")

doc = Document()
sec = doc.sections[0]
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

def add_para(text, size=14, bold=False, cn="宋体", align=None, indent=True, spacing=22):
    """正文段落：宋体四号、固定值 22 磅、首行缩进 2 字符（老师格式硬要求）"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(spacing)
    if indent:
        pf.first_line_indent = Pt(28)
    if align:
        p.alignment = align
    r = p.add_run(text)
    set_font(r, cn=cn, size=size, bold=bold)
    return p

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

def cell_text(cell, text, bold=False, size=10.5, cn="宋体", align='center'):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align == 'center' else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(12)      # 表格内部行距收紧，不影响正文 22 磅要求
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

def add_three_line_table(fields):
    """案例六列三线表：序号 / 名称 / 类型 / 长度 / 是否主键 / 说明"""
    headers = ["序号", "名称", "类型", "长度", "是否主键", "说明"]
    table = doc.add_table(rows=len(fields) + 1, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell_text(table.cell(0, j), h, bold=True, size=10.5)
    for i, (fname, ftype, flen, ispk, note) in enumerate(fields):
        row = table.rows[i + 1]
        t = ftype.lower().replace('nvarchar', 'varchar')
        l = flen if t == 'varchar' and flen else ''
        pk = '是' if ispk in ('是', '复合') else ''
        vals = [str(i + 1), fname, t, l, pk, note]
        for j, v in enumerate(vals):
            cell_text(row.cells[j], v, size=10.5, align='left' if j == 5 else 'center')
    for row in table.rows:
        for cell in row.cells:
            set_cell_border(cell, top={'val':'nil'}, bottom={'val':'nil'})
    for c in table.rows[0].cells:
        set_cell_border(c, top={'val':'single','sz':12})
        set_cell_border(c, bottom={'val':'single','sz':6})
    for c in table.rows[-1].cells:
        set_cell_border(c, bottom={'val':'single','sz':12})
    widths = [Cm(1.2), Cm(2.8), Cm(1.8), Cm(1.2), Cm(1.9), Cm(6.9)]
    for row in table.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = w
    # 防串页：单行不拆、行行相链，保证整表不跨页
    for i, row in enumerate(table.rows):
        set_row_cant_split(row)
        set_row_keep_with_next(row, keep=(i < len(table.rows) - 1))
    return table

def add_figure(path, caption, width=Cm(8.5)):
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
    r = cap.add_run(caption)
    set_font(r, cn="宋体", size=10.5, bold=True)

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
add_para("第 2 章  概念结构设计", size=16, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=28)

add_para("2.1  实体及属性定义", size=14, bold=True, cn="黑体", indent=False)
add_para("通过对系统业务需求进行分析，确定系统涉及的主要实体包括：用户、角色、案件、被告人、罪名、法条、法院、承办人、办理记录和检索日志共 10 个实体集。"
         "各实体的属性定义如图 2.1 至图 2.10 所示。")

for i, ename in enumerate(entity_cn, 1):
    p = os.path.join(PIC_DIR, f"属性图_{ename}.png")
    dp = add_para(f"{entity_desc[ename]}{ename}实体属性图如图 2.{i} 所示。")
    dp.paragraph_format.space_before = Pt(6)
    dp.paragraph_format.keep_with_next = True   # 描述与图片、图题同页
    add_figure(p, f"图 2.{i}  {ename}实体属性图", width=Cm(8.5))

add_para("2.2  联系分析", size=14, bold=True, cn="黑体", indent=False)
add_para("确定所有实体及其属性后，进一步分析实体集之间的联系。用户归属于某一角色并产生检索日志；案件由特定法院审理并指派承办人办理，涉及一名或多名被告人，"
         "办理过程中形成多条办理记录；案件的定罪与量刑依据通过罪名和法条两个字典实体进行关联。")
add_para("对于每个关联行为确定对应关系：用户与角色为 N:1，用户与检索日志为 1:N；案件与法院、案件与承办人均为 N:1，案件与被告人、案件与办理记录为 1:N；"
         "案件与罪名、案件与法条均为 M:N，需引入中间关联表消解。系统总体 E-R 图如图 2.11 所示。")
add_figure(os.path.join(PIC_DIR, "数据库ER图.png"), "图 2.11  数据库 E-R 图", width=Cm(9.8))

# ============ 逻辑结构设计 ============
add_para("第 3 章  逻辑结构设计", size=16, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=28)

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

out = os.path.join(OUT_DIR, "概念与逻辑结构设计.docx")
doc.save(out)
print("已保存:", out)
