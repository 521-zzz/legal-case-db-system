# -*- coding: utf-8 -*-
"""附录：LegalCaseDB 完整 SQL 实现脚本（带注释），由主脚本 exec 注入"""

add_para("附  录", size=16, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=28, page_break=True)
add_para("本附录给出 LegalCaseDB 的完整实现脚本，包含建库与表结构定义、索引与视图、存储过程、触发器、"
         "基础字典与公开案例数据以及数据操作与验证示例，所有语句均已在 SQL Server 2022 中实际执行通过。")

_sql_path = os.path.join(OUT_DIR, "数据库实现.sql")
_sql = open(_sql_path, encoding="utf-8").read()
_parts = re.split(r"(?=^-- ========================= [一二三四五六]、)", _sql, flags=re.M)
_titles = [
    "A  建表与完整性约束",
    "B  索引与视图",
    "C  存储过程",
    "D  触发器",
    "E  基础字典与公开案例数据",
    "F  数据操作与完整性验证",
]
_head = _sql.split("-- ========================= 一、")[0]
_prefix = _head.split("-- =====================================================================")[-1].strip()
_idx = 0
for _part in _parts:
    _body = _part.strip()
    if not re.match(r"^-- ========================= [一二三四五六]、", _body):
        continue  # 跳过文件头说明与建库语句（建库语句并入 A 节）
    if _idx >= len(_titles):
        break
    add_para(_titles[_idx], size=14, bold=True, cn="黑体", indent=False, spacing=22)
    if _idx == 0 and _prefix:
        add_appendix_code(_prefix)
    add_appendix_code(_body)
    _idx += 1
