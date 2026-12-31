# -*- coding: utf-8 -*-
"""
法律案例管理与类案检索系统 —— 逻辑结构设计 · 16 张表字段定义
字段: (字段名, 类型, 长度, 是否主键[是/否/复合], 说明)
"""

TABLES = [
    {
        "name": "用户表 User",
        "desc": "存储系统各类用户（管理员、法官、律师、录入员）的账号信息，是权限控制的入口。",
        "fields": [
            ("user_id",   "INT",         "", "是",   "用户ID，自增主键"),
            ("username",  "NVARCHAR",    "50", "否",  "登录用户名，唯一"),
            ("password",  "NVARCHAR",    "100", "否", "登录密码（加密存储）"),
            ("name",      "NVARCHAR",    "50", "否",  "用户真实姓名"),
            ("phone",     "NVARCHAR",    "20", "否",  "联系电话"),
            ("email",     "NVARCHAR",    "50", "否",  "电子邮箱"),
            ("role_id",   "INT",         "", "否",   "所属角色ID，外键→Role.role_id"),
        ],
    },
    {
        "name": "角色表 Role",
        "desc": "定义系统角色及权限，配合用户表实现多角色权限控制。",
        "fields": [
            ("role_id",     "INT",      "",   "是",  "角色ID，自增主键"),
            ("role_name",   "NVARCHAR", "50", "否",  "角色名称（四类角色）"),
            ("description", "NVARCHAR", "200","否",  "权限描述"),
        ],
    },
    {
        "name": "案件表 Case",
        "desc": "刑事案件的业务主表，记录案件基本信息与办理状态，是系统核心。",
        "fields": [
            ("case_id",      "INT",      "",    "是",  "案件编号，自增主键"),
            ("case_name",    "NVARCHAR", "100", "否",  "案件名称"),
            ("status",       "NVARCHAR", "20",  "否",  "办理状态（受理/指派/办理/结案）"),
            ("filing_date",  "DATE",     "",    "否",  "立案日期"),
            ("closing_date", "DATE",     "",    "否",  "结案日期（可为空）"),
            ("verdict",      "NVARCHAR", "200", "否",  "判决结果"),
            ("case_fact",    "NVARCHAR", "MAX", "否",  "基本案情（裁判文书摘要）"),
            ("court_id",     "INT",      "",    "否",  "审理法院ID，外键→Court.court_id"),
            ("handler_id",   "INT",      "",    "否",  "外键→Handler.handler_id"),
        ],
    },
    {
        "name": "被告人表 Defendant",
        "desc": "案件的被告人信息，一个案件可有多名被告人（1:N）。",
        "fields": [
            ("defendant_id", "INT",      "",   "是",  "被告人ID，自增主键"),
            ("name",         "NVARCHAR", "50", "否",  "姓名"),
            ("gender",       "NVARCHAR", "4",  "否",  "性别"),
            ("age",          "INT",      "",   "否",  "年龄"),
            ("id_card",      "NVARCHAR", "18", "否",  "身份证号"),
            ("case_id",      "INT",      "",   "否",  "所属案件编号，外键→Case.case_id"),
        ],
    },
    {
        "name": "罪名表 Crime",
        "desc": "刑法罪名字典表，供案件关联与类案检索使用。",
        "fields": [
            ("crime_id",    "INT",      "",    "是",  "罪名ID，自增主键"),
            ("crime_name",  "NVARCHAR", "100", "否",  "罪名名称（如盗窃罪）"),
            ("description", "NVARCHAR", "500", "否",  "罪名描述"),
        ],
    },
    {
        "name": "法条表 Statute",
        "desc": "法条字典表，合并存储法律名称、条款号与条款内容。",
        "fields": [
            ("statute_id", "INT",      "",     "是",  "法条ID，自增主键"),
            ("law_name",   "NVARCHAR", "100",  "否",  "法律名称（如《刑法》）"),
            ("article_no", "NVARCHAR", "20",   "否",  "条款号（如第264条）"),
            ("content",    "NVARCHAR", "1000", "否",  "条款内容"),
        ],
    },
    {
        "name": "法院表 Court",
        "desc": "审理法院信息字典。",
        "fields": [
            ("court_id",    "INT",      "",   "是",  "法院ID，自增主键"),
            ("court_name",  "NVARCHAR", "100","否",  "法院名称"),
            ("level",       "NVARCHAR", "20", "否",  "法院级别（基层/中级/高级）"),
            ("region",      "NVARCHAR", "100","否",  "所属地区"),
        ],
    },
    {
        "name": "承办人表 Handler",
        "desc": "案件承办人（法官）信息，隶属某个法院。",
        "fields": [
            ("handler_id", "INT",      "",   "是",  "承办人ID，自增主键"),
            ("name",       "NVARCHAR", "50", "否",  "姓名"),
            ("position",   "NVARCHAR", "50", "否",  "职务（审判员/审判长等）"),
            ("court_id",   "INT",      "",   "否",  "所属法院ID，外键→Court.court_id"),
        ],
    },
    {
        "name": "办理记录表 Progress",
        "desc": "记录案件状态流转的每个环节，配合触发器实现状态一致性与超期预警。",
        "fields": [
            ("record_id", "INT",      "",    "是",  "记录ID，自增主键"),
            ("stage",     "NVARCHAR", "50",  "否",  "办理环节（受理至结案）"),
            ("op_time",   "DATETIME", "",    "否",  "办理时间"),
            ("operator",  "NVARCHAR", "50",  "否",  "办理人"),
            ("remark",    "NVARCHAR", "200", "否",  "备注"),
            ("case_id",   "INT",      "",    "否",  "所属案件编号，外键→Case.case_id"),
        ],
    },
    {
        "name": "检索日志表 SearchLog",
        "desc": "记录用户的类案检索行为，用于统计分析热门案由与检索趋势。",
        "fields": [
            ("log_id",      "INT",      "",    "是",  "日志ID，自增主键"),
            ("keyword",     "NVARCHAR", "100", "否",  "检索关键词"),
            ("search_time", "DATETIME", "",    "否",  "检索时间"),
            ("hits",        "INT",      "",    "否",  "命中结果数"),
            ("user_id",     "INT",      "",    "否",  "用户ID，外键→User.user_id"),
        ],
    },
    {
        "name": "案件-罪名关联表 CaseCrime",
        "desc": "消解案件与罪名 M:N 联系的中间表。",
        "fields": [
            ("case_id",  "INT", "", "复合",  "案件编号，外键→Case.case_id"),
            ("crime_id", "INT", "", "复合",  "罪名ID，外键→Crime.crime_id"),
        ],
    },
    {
        "name": "案件-法条关联表 CaseStatute",
        "desc": "消解案件与法条 M:N 联系的中间表，是类案检索的匹配依据。",
        "fields": [
            ("case_id",    "INT", "", "复合",  "案件编号，外键→Case.case_id"),
            ("statute_id", "INT", "", "复合",  "法条ID，外键→Statute.statute_id"),
        ],
    },
    {
        "name": "登录日志表 LoginLog",
        "desc": "记录用户登录行为，用于安全审计（加分项）。",
        "fields": [
            ("log_id",     "INT",      "",   "是",  "日志ID，自增主键"),
            ("user_id",    "INT",      "",   "否",  "用户ID，外键→User.user_id"),
            ("login_time", "DATETIME", "",   "否",  "登录时间"),
            ("ip",         "NVARCHAR", "50", "否",  "登录IP"),
        ],
    },
    {
        "name": "超期预警记录表 Alert",
        "desc": "存储触发器产生的超期预警，配合超期预警触发器使用（加分项）。",
        "fields": [
            ("alert_id",   "INT",      "",    "是",  "预警ID，自增主键"),
            ("case_id",    "INT",      "",    "否",  "案件编号，外键→Case.case_id"),
            ("alert_type", "NVARCHAR", "50",  "否",  "预警类型"),
            ("alert_time", "DATETIME", "",    "否",  "预警时间"),
            ("message",    "NVARCHAR", "200","否",  "预警内容"),
        ],
    },
    {
        "name": "罪名分类表 CrimeCategory",
        "desc": "罪名的大类分类字典（如侵犯财产罪、危害公共安全罪），用于统计分析。",
        "fields": [
            ("category_id", "INT",      "",    "是",  "分类ID，自增主键"),
            ("category_name","NVARCHAR","100", "否",  "分类名称"),
            ("crime_id",    "INT",      "",    "否",  "所属罪名ID，外键→Crime.crime_id"),
        ],
    },
    {
        "name": "系统参数表 SysConfig",
        "desc": "存储系统运行参数（如超期预警阈值天数），便于灵活配置。",
        "fields": [
            ("config_id",  "INT",      "",    "是",  "参数ID，自增主键"),
            ("param_name", "NVARCHAR", "50",  "否",  "参数名（如overdue_days）"),
            ("param_value","NVARCHAR", "100", "否",  "参数值"),
        ],
    },
]
