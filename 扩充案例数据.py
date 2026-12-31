# -*- coding: utf-8 -*-
"""扩充 LegalCaseDB 公开匿名刑事案例数据（10 条 -> 31 条），并同步更新 数据库实现.sql。
不改变 16 张表结构与既有约束，仅补充字典、案例及办理进度数据。
"""
import os, re

BASE = os.path.dirname(os.path.abspath(__file__))
SQL_PATH = os.path.join(BASE, "数据库实现.sql")
sql = open(SQL_PATH, encoding="utf-8").read()

# (case_id, 案件名称, 状态, 立案日期, 结案日期, 判决要点, court_id, handler_id, crime_id, statute_id,
#  被告人姓名, 性别, 年龄, 证件号)
OLD_CASES = [
    (1,  "张某盗窃案",         "受理", "2024-03-10", None,        None, 1, 1, 1, 1, "张某", "男", 28, "110101199601010011"),
    (2,  "李某盗窃案",         "结案", "2024-05-20", "2024-08-12", "犯盗窃罪，判处拘役六个月，并处罚金", 1, 1, 1, 1, "李某", "男", 22, "110101200203020022"),
    (3,  "王某入户盗窃案",     "结案", "2024-07-02", "2024-11-05", "犯盗窃罪，判处有期徒刑二年，并处罚金", 2, 2, 1, 1, "王某", "男", 35, "310115198905050033"),
    (4,  "赵某诈骗案",         "结案", "2024-04-15", "2024-09-20", "犯诈骗罪，判处有期徒刑三年，并处罚金", 2, 2, 2, 2, "赵某", "女", 31, "310115199308080044"),
    (5,  "陈某电信网络诈骗案", "办理", "2025-06-01", None,        None, 3, 3, 2, 2, "陈某", "男", 26, "440106199911110055"),
    (6,  "周某故意伤害案",     "结案", "2024-08-25", "2024-12-10", "犯故意伤害罪，判处有期徒刑一年六个月", 3, 3, 3, 3, "周某", "男", 40, "440106198504040066"),
    (7,  "吴某危险驾驶案",     "结案", "2025-01-12", "2025-03-08", "犯危险驾驶罪，判处拘役二个月，并处罚金", 1, 1, 4, 4, "吴某", "男", 29, "110101199707070077"),
    (8,  "郑某敲诈勒索案",     "结案", "2025-02-18", "2025-07-22", "犯敲诈勒索罪，判处有期徒刑二年，并处罚金", 4, 4, 5, 5, "郑某", "女", 33, "330100199202020088"),
    (9,  "孙某盗窃、诈骗案",   "结案", "2025-04-06", "2025-10-15", "犯盗窃罪、诈骗罪，数罪并罚判处有期徒刑三年六个月", 4, 4, 1, 1, "孙某", "男", 37, "330100198810100099"),
    (10, "钱某职务侵占案",     "受理", "2025-03-15", None,        None, 2, 2, 6, 6, "钱某", "男", 42, "310115198312120100"),
    (11, "何某盗窃超期案",     "受理", "2025-02-01", None,        None, 1, 5, 1, 1, "何某", "男", 31, "110101199411060133"),
]

NEW_CASES = [
    (12, "冯某盗窃案",           "结案", "2024-01-08", "2024-04-18", "犯盗窃罪，判处有期徒刑十个月，并处罚金",       1, 5, 1, 1, "冯某", "男", 25, "110101199904120023"),
    (13, "褚某诈骗案",           "结案", "2024-02-14", "2024-05-30", "犯诈骗罪，判处有期徒刑二年，并处罚金",         2, 6, 2, 2, "褚某", "女", 29, "310115199608210034"),
    (14, "卫某故意伤害案",       "结案", "2024-03-22", "2024-07-11", "犯故意伤害罪，判处有期徒刑一年，缓刑一年六个月", 3, 7, 3, 3, "卫某", "男", 34, "440106199102140045"),
    (15, "蒋某危险驾驶案",       "结案", "2024-05-05", "2024-07-19", "犯危险驾驶罪，判处拘役三个月，并处罚金",       1, 1, 4, 4, "蒋某", "男", 31, "110101199309030056"),
    (16, "沈某敲诈勒索案",       "结案", "2024-06-16", "2024-10-09", "犯敲诈勒索罪，判处有期徒刑二年六个月，并处罚金", 4, 4, 5, 5, "沈某", "男", 38, "330100198706150067"),
    (17, "韩某职务侵占案",       "结案", "2024-09-03", "2025-01-14", "犯职务侵占罪，判处有期徒刑三年，并处罚金",     2, 6, 6, 6, "韩某", "男", 41, "310115198402180078"),
    (18, "杨某入户盗窃案",       "结案", "2024-10-20", "2025-02-28", "犯盗窃罪，判处有期徒刑二年三个月，并处罚金",   1, 5, 1, 1, "杨某", "男", 27, "110101199806260089"),
    (19, "朱某电信网络诈骗案",   "结案", "2024-11-11", "2025-04-02", "犯诈骗罪，判处有期徒刑四年，并处罚金",         3, 7, 2, 2, "朱某", "女", 24, "440106200107110090"),
    (20, "秦某故意伤害案",       "结案", "2025-01-06", "2025-05-16", "犯故意伤害罪，判处有期徒刑一年二个月",         3, 3, 3, 3, "秦某", "男", 45, "440106198011090101"),
    (21, "尤某盗窃案",           "结案", "2025-03-04", "2025-06-20", "犯盗窃罪，判处有期徒刑八个月，并处罚金",       2, 6, 1, 1, "尤某", "男", 23, "310115200210050112"),
    (22, "许某诈骗案",           "结案", "2025-04-18", "2025-09-05", "犯诈骗罪，判处有期徒刑三年六个月，并处罚金",   4, 4, 2, 2, "许某", "女", 36, "330100198905220123"),
    (23, "何某敲诈勒索案",       "结案", "2025-05-12", "2025-10-24", "犯敲诈勒索罪，判处有期徒刑一年八个月，并处罚金", 1, 5, 5, 5, "何某", "男", 32, "110101199303140134"),
    (24, "吕某职务侵占案",       "结案", "2025-07-01", "2025-11-18", "犯职务侵占罪，判处有期徒刑二年，并处罚金",     2, 2, 6, 6, "吕某", "女", 39, "310115198612090145"),
    (25, "施某危险驾驶案",       "结案", "2025-08-19", "2025-12-05", "犯危险驾驶罪，判处拘役二个月，缓刑三个月，并处罚金", 1, 1, 4, 4, "施某", "男", 28, "110101199707220156"),
    (26, "曹某盗窃案",           "办理", "2025-11-03", None,        None, 1, 5, 1, 1, "曹某", "男", 30, "110101199502180167"),
    (27, "严某诈骗案",           "办理", "2026-01-15", None,        None, 2, 6, 2, 2, "严某", "女", 33, "310115199210110178"),
    (28, "华某故意伤害案",       "指派", "2026-03-08", None,        None, 3, 7, 3, 3, "华某", "男", 37, "440106198902050189"),
    (29, "金某职务侵占案",       "受理", "2026-05-20", None,        None, 2, 6, 6, 6, "金某", "男", 44, "310115198201280190"),
    (30, "魏某敲诈勒索案",       "办理", "2026-07-11", None,        None, 4, 7, 5, 5, "魏某", "女", 35, "330100199108170201"),
    (31, "陶某危险驾驶案",       "结案", "2026-02-02", "2026-06-15", "犯危险驾驶罪，判处拘役一个月，并处罚金",       1, 5, 4, 4, "陶某", "男", 26, "110101199912030212"),
]

ALL = OLD_CASES + NEW_CASES  # 31 条，id 11 在第六部分由超期验证脚本插入


def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "N'" + v.replace("'", "''") + "'"
    return str(v)


# 1) 追加法官账号与承办人
sql = sql.replace(
    "(N'clerk01',  N'Clerk@123', N'赵磊',   N'13800000004', N'clerk01@lawcase.cn',  4);",
    "(N'clerk01',  N'Clerk@123', N'赵磊',   N'13800000004', N'clerk01@lawcase.cn',  4),\n"
    "(N'judge02',  N'Judge@123', N'王强',   N'13800000005', N'judge02@lawcase.cn',  2),\n"
    "(N'judge03',  N'Judge@123', N'陈静',   N'13800000006', N'judge03@lawcase.cn',  2);")
sql = sql.replace(
    "(N'周审判员', N'审判员', 3), (N'吴审判长', N'审判长', 4);",
    "(N'周审判员', N'审判员', 3), (N'吴审判长', N'审判长', 4),\n"
    "(N'李明', N'审判员', 1), (N'王强', N'审判员', 2), (N'陈静', N'审判员', 3);")

# 2) 替换 Case / Defendant / CaseCrime / CaseStatute 数据段
def case_values(c):
    cid, name, status, filing, closing, verdict, court, handler, _, _, *_ = c
    return f"({cid}, {q(name)}, {q(status)}, '{filing}', {q(closing)}, {q(verdict)}, {court}, {handler})"

def def_values(c):
    cid, *_, dname, gender, age, idcard = c
    return f"({q(dname)}, {q(gender)}, {age}, '{idcard}', {cid})"

case_block = ("-- 公开刑事典型案例（当事人按裁判文书公开惯例匿名化，共 31 条，显式编号保证关联可复现）\n"
              "SET IDENTITY_INSERT dbo.[Case] ON;\n"
              "INSERT INTO dbo.[Case](case_id, case_name, status, filing_date, closing_date, verdict, court_id, handler_id) VALUES\n"
              + ",\n".join("  " + case_values(c) for c in ALL) + ";\n"
              "SET IDENTITY_INSERT dbo.[Case] OFF;\nGO\n\n"
              "INSERT INTO dbo.Defendant(name, gender, age, id_card, case_id) VALUES\n"
              + ",\n".join("  " + def_values(c) for c in ALL) + ";\n\n"
              "INSERT INTO dbo.CaseCrime(case_id, crime_id) VALUES\n"
              + ",\n".join(f"  ({c[0]},{c[8]})" for c in ALL) + ",\n  (9,2);\n\n"
              "INSERT INTO dbo.CaseStatute(case_id, statute_id) VALUES\n"
              + ",\n".join(f"  ({c[0]},{c[9]})" for c in ALL) + ",\n  (9,2);\nGO")

start = sql.index("-- 公开刑事典型案例（当事人按裁判文书公开惯例匿名化）")
end = sql.index("-- 办理记录：按“受理→指派→办理→结案”逐条插入", start)
sql = sql[:start] + case_block + "\n\n" + sql[end:]

# 3) 替换原单案办理记录段为按状态批量生成（保留 1 号案的详细节点记录）
prog_start = sql.index("-- 办理记录：按“受理→指派→办理→结案”逐条插入")
prog_end = sql.index("-- ========================= 六、增删改查与验证示例 =================", prog_start)
prog_block = """-- 办理记录：按“受理→指派→办理→结案”顺序补齐历史环节，由触发器校验流转合法性
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
VALUES (N'受理', '2024-03-10 09:00:00', N'赵磊', N'案卷材料接收并立案', 1);
GO
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
VALUES (N'指派', '2024-03-12 10:00:00', N'张宗正', N'指派承办法官', 1);
GO
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
VALUES (N'办理', '2024-04-20 14:30:00', N'李明', N'开庭审理并核实证据', 1);
GO
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
VALUES (N'结案', '2024-06-18 16:00:00', N'李明', N'宣判并归档', 1);
GO

DECLARE @p TABLE(case_id INT, target_status NVARCHAR(20), filing_date DATE, closing_date DATE, handler_name NVARCHAR(50));
INSERT INTO @p
SELECT c.case_id, c.status, c.filing_date, c.closing_date, ISNULL(h.name, N'张宗正')
FROM dbo.[Case] c LEFT JOIN dbo.Handler h ON h.handler_id = c.handler_id
WHERE NOT EXISTS (SELECT 1 FROM dbo.Progress p WHERE p.case_id = c.case_id);
-- 先回到“受理”初始态，再逐环节登记，由触发器按顺序推进状态并回填结案日期
UPDATE c SET status = N'受理', closing_date = NULL
FROM dbo.[Case] c JOIN @p p ON p.case_id = c.case_id;

INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
SELECT N'受理', DATEADD(HOUR, 9, CAST(filing_date AS DATETIME)), N'赵磊', N'案卷材料接收并立案', case_id FROM @p;
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
SELECT N'指派', DATEADD(HOUR, 10, DATEADD(DAY, 2, CAST(filing_date AS DATETIME))), N'张宗正', N'指派承办法官', case_id
FROM @p WHERE target_status IN (N'指派', N'办理', N'结案');
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
SELECT N'办理', DATEADD(HOUR, 14, DATEADD(DAY, 18, CAST(filing_date AS DATETIME))), handler_name, N'开庭审理并核实证据', case_id
FROM @p WHERE target_status IN (N'办理', N'结案');
INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
SELECT N'结案', DATEADD(HOUR, 16, CAST(ISNULL(closing_date, filing_date) AS DATETIME)), handler_name, N'宣判并归档', case_id
FROM @p WHERE target_status = N'结案';
-- 结案案件清除历史超期预警，保证督办清单只保留在办超期案件
DELETE FROM dbo.Alert WHERE case_id IN (SELECT case_id FROM dbo.[Case] WHERE status = N'结案');
GO

"""
sql = sql[:prog_start] + prog_block + sql[prog_end:]

# 4) 第六部分超期预警验证：11 号案已在样例数据中落库，此处直接核查预警结果
sql = sql.replace(
    "-- 触发器 2 验证：插入一个立案超过 90 天且未结案的案件，自动生成超期预警\n"
    "INSERT INTO dbo.[Case](case_name, status, filing_date, closing_date, verdict, court_id, handler_id)\n"
    "VALUES (N'何某盗窃超期案', N'受理', '2025-02-01', NULL, NULL, 1, 1);",
    "-- 触发器 2 验证：11 号“何某盗窃超期案”立案已超 90 天且未结案，建库时自动生成超期预警\n"
    "--（如需重复验证，可再插入一条立案超过 90 天且未结案的案件）")

# 5) 第六部分删除验证需先清理办理记录，避免 Progress 外键阻止删除案件主表
sql = sql.replace(
    "DELETE FROM dbo.Alert       WHERE case_id = 10;",
    "DELETE FROM dbo.Alert       WHERE case_id = 10;\n"
    "DELETE FROM dbo.Progress    WHERE case_id = 10;")

open(SQL_PATH, "w", encoding="utf-8").write(sql)
print("SQL updated:", len(sql.splitlines()), "lines, cases:", len(ALL) + 1)
