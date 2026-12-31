# -*- coding: utf-8 -*-
"""第 4 章 数据库实现正文（示例第 4 章风格：分层架构图 + 功能模块图 + 充实文字 + 三线表）"""

PIC4 = os.path.join(OUT_DIR, "第四章图")
add_para("第 4 章  数据库实现", size=16, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=28, page_break=True)

# ---------- 4.1 数据库实现总体架构 ----------
add_para("4.1  数据库实现总体架构", size=14, bold=True, cn="黑体", indent=False)
add_para("在逻辑结构设计的基础上，本系统采用 SQL Server 2022 作为数据库管理平台，"
         "使用 Windows 身份验证连接本地实例，建立数据库 LegalCaseDB。数据库实现并非孤立地执行建表语句，"
         "而是围绕应用端访问路径，将表结构、完整性约束、索引视图、数据操作与数据库编程对象组织为统一整体，"
         "使案件录入、办理流转、类案检索、统计分析与预警督办等业务需求都能在数据库层得到直接支撑。")
add_para("系统按表示层、业务逻辑层、数据访问层与数据存储层四层组织实现关系，"
         "各层之间通过标准接口逐层调用，上层只关心下层的服务结果而不依赖其内部实现。"
         "完整性控制与用户权限贯穿四层，保证各类操作在到达数据表之前已经过合法性检查。"
         "数据库实现总体架构如图 4-1 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC4, "图4-1_数据库实现架构图.png"), "图 4-1  数据库实现架构图", width=Cm(12.2))

add_para("表示层面向系统管理员、法官、律师与录入员四类角色，提供案件管理、类案检索、统计分析与系统管理界面，"
         "负责采集用户输入并展示查询结果。业务逻辑层承载案件流转控制、相似度计算、多维统计与超期督办等规则，"
         "其中办理环节的顺序校验与超期判定交由数据库触发器完成，避免不同应用端重复实现造成规则不一致。")
add_para("数据访问层负责参数化 SQL 语句、视图与存储过程的调用，并通过事务管理保证多表写入的原子性，"
         "例如删除案件时须先清理预警、被告人与关联表记录，全部成功后再删除案件主表记录。"
         "数据存储层是实现的主体，包含 16 张数据表、14 个外键约束、7 个 CHECK 约束、6 个非聚簇索引、"
         "1 个案件完整信息视图、2 个实用存储过程与 2 个实用触发器，底层由 SQL Server 2022 统一托管。")

# ---------- 4.2 数据库实现功能模块与对象统计 ----------
add_para("4.2  数据库实现功能模块与对象统计", size=14, bold=True, cn="黑体", indent=False)
add_para("按照上述架构，将数据库实现划分为结构定义、数据操作、数据库编程以及优化与验证四个模块。"
         "结构定义模块完成建库、建表与主键外键约束；数据操作模块完成基础字典维护、公开案例录入与增删改查；"
         "数据库编程模块实现存储过程与触发器；优化与验证模块通过索引、视图和违规操作测试确认对象有效。"
         "功能模块划分如图 4-2 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC4, "图4-2_数据库实现功能模块图.png"), "图 4-2  数据库实现功能模块图", width=Cm(12.2))

add_para("各模块涉及的数据库对象数量与说明如表 4.1 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.1  数据库对象统计表", is_table=True)
add_table(["对象类型", "数量", "说明"], [
    ("数据表", "16", "含 2 张多对多关联表与 4 张辅助表"),
    ("外键约束", "14", "维护表间参照完整性"),
    ("CHECK 约束", "7", "限定状态、性别、年龄与日期等取值"),
    ("非聚簇索引", "6", "覆盖状态、法院、罪名、法条与日志字段"),
    ("视图", "1", "汇总案件、法院与承办人信息"),
    ("存储过程", "2", "类案检索相似度、案件多维统计"),
    ("触发器", "2", "状态流转一致性、案件超期预警"),
], [Cm(3.2), Cm(1.8), Cm(10.8)], bold_first=True)

# ---------- 4.3 索引与视图设计 ----------
add_para("4.3  索引与视图设计", size=14, bold=True, cn="黑体", indent=False)
add_para("为提升类案检索与多维统计的响应速度，在高频筛选字段和外键列上建立 6 个非聚簇索引。"
         "类案检索以罪名和法条条款为初筛条件，故在 CaseCrime.crime_id 与 CaseStatute.statute_id 上建立索引；"
         "状态流转与按法院统计分别使用 Case(status, filing_date) 与 Case(court_id) 索引，索引设计如表 4.2 所示。"
         "同时建立视图 V_CaseFullInfo，将案件表与法院表、承办人表连接并计算自立案至结案（或当前日期）的审理天数，"
         "供案件查询与分析页面直接调用，避免重复编写多表连接语句。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.2  索引设计表", is_table=True)
add_table(["索引名", "所属表", "索引列", "作用"], [
    ("IX_Case_Status_FilingDate", "Case", "status, filing_date", "按状态与立案日期筛选"),
    ("IX_Case_CourtId", "Case", "court_id", "按法院统计与表连接"),
    ("IX_CaseCrime_CrimeId", "CaseCrime", "crime_id", "按罪名反查案件"),
    ("IX_CaseStatute_StatuteId", "CaseStatute", "statute_id", "按法条反查案件"),
    ("IX_Progress_CaseId", "Progress", "case_id", "查询案件办理流转记录"),
    ("IX_SearchLog_UserId", "SearchLog", "user_id", "按用户统计检索行为"),
], [Cm(5.3), Cm(2.3), Cm(3.7), Cm(4.5)], bold_first=True)

# ---------- 4.4 数据操作实现 ----------
add_para("4.4  数据操作实现", size=14, bold=True, cn="黑体", indent=False)
add_para("数据操作包括插入、查询、修改与删除四类。系统先维护角色、罪名与法条等基础字典，"
         "其中法条依据《中华人民共和国刑法》公开条文精确到条款录入第 264 条、第 266 条、第 234 条等常用条款；"
         "随后插入 32 条公开刑事典型案例（其中 1 条用于删除完整性验证，库中最终保留 30 条卷宗），"
         "当事人按裁判文书公开惯例作匿名化处理，形成可复现的验证数据集。"
         "查询操作通过 SELECT 与视图按法院、状态和立案日期检索案件；修改操作用于补充判决结果；"
         "删除操作须遵循外键参照完整性，先删除 Alert、Progress、Defendant、CaseStatute、CaseCrime 等从属记录，"
         "再删除案件主表记录，否则数据库将拒绝删除并报错，相关语句见附录。")

# ---------- 4.5 存储过程实现 ----------
add_para("4.5  存储过程实现", size=14, bold=True, cn="黑体", indent=False)
add_para("按照模板要求，针对系统核心业务建立 2 个具有实用作用的存储过程，分别服务于类案检索与统计分析，"
         "两个过程均已在 SQL Server 中实跑并核验结果。")

add_para("4.5.1  类案检索相似度存储过程", size=14, bold=True, cn="黑体", indent=False)
add_para("类案检索存储过程 usp_SearchSimilarCases 接收罪名、条款号集合、案情关键词与用户编号等参数，"
         "先对罪名作规范化与简称兼容，再利用 STRING_SPLIT 拆分条款与关键词集合，"
         "按罪名匹配、法条条款重合度与案情关键词加权三项指标计算相似度，满分 100 分，"
         "按总分降序返回前 10 条相似案例，同时将检索关键词、时间与命中数写入检索日志表；"
         "当输入案例库未收录的罪名时直接返回空集，避免输出无关结果。处理流程如图 4-3 所示。"
         "实跑中以“盗窃罪、第 264 条、盗窃/窃取/现金”为条件检索，命中罪名、条款与全部关键词的案件"
         "相似度达 100 分并排在前，结果符合预期。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC4, "图4-3_类案检索相似度计算流程图.png"), "图 4-3  类案检索相似度计算流程图", width=Cm(11.5))

add_para("各项指标的评分规则如表 4.3 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.3  类案检索相似度评分规则表", is_table=True)
add_table(["评分维度", "权重", "计算规则"], [
    ("罪名匹配", "40 分", "候选案罪名与输入罪名相同得 40 分，否则 0 分"),
    ("法条重合度", "40 分", "命中条款数 ÷ 输入条款数 × 40 分"),
    ("关键词加权", "20 分", "命中关键词数 ÷ 输入关键词数 × 20 分"),
], [Cm(2.8), Cm(1.8), Cm(11.2)], bold_first=True)

add_para("4.5.2  案件多维统计存储过程", size=14, bold=True, cn="黑体", indent=False)
add_para("案件多维统计存储过程 usp_CaseStatistics 接收起止日期与统计维度参数，"
         "维度限定为法院、罪名大类与年份，非法维度由 RAISERROR 提示并返回。"
         "过程先按时间区间筛选案件集合，再按所选维度连接法院表、罪名分类表或提取立案年份分组，"
         "统一输出案件总数、结案数、结案率与平均审理天数，统计维度与输出指标如表 4.4 所示。"
         "实跑中按法院维度得到四个法院的案件量、结案率与平均审理天数，按罪名大类维度统计的结果与案例数据一致。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.4  多维统计维度与指标表", is_table=True)
add_table(["统计维度", "分组依据", "输出指标"], [
    ("法院", "Court.court_name", "案件总数、结案数、结案率、平均审理天数"),
    ("罪名大类", "CrimeCategory.category_name", "案件总数、结案数、结案率、平均审理天数"),
    ("年份", "YEAR(Case.filing_date)", "案件总数、结案数、结案率、平均审理天数"),
], [Cm(2.2), Cm(5.8), Cm(7.8)], bold_first=True)

# ---------- 4.6 触发器实现 ----------
add_para("4.6  触发器实现", size=14, bold=True, cn="黑体", indent=False)
add_para("针对案件办理流程与督办管理建立 2 个 AFTER 触发器，分别保证办理状态与办理记录的一致性、"
         "按系统参数自动生成超期预警，两者与案件状态的关系如图 4-4 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_figure(os.path.join(PIC4, "图4-4_案件状态流转与触发器作用图.png"), "图 4-4  案件状态流转与触发器作用图", width=Cm(11.2))

add_para("两个触发器的基本信息如表 4.5 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.5  触发器清单表", is_table=True)
add_table(["触发器名", "触发事件", "作用"], [
    ("trg_Progress_CaseStatus", "Progress 插入后", "校验流转合法性并同步案件状态"),
    ("trg_Case_OverdueAlert", "Case 插入或更新后", "按阈值自动生成超期预警记录"),
], [Cm(5.2), Cm(3.6), Cm(7.0)], bold_first=True)

add_para("4.6.1  状态流转一致性触发器", size=14, bold=True, cn="黑体", indent=False)
add_para("案件办理状态按受理、指派、办理、结案的顺序推进。向办理记录表插入新环节时，"
         "触发器读取案件当前状态并判断该环节是否属于允许的下一状态；若出现跳级或回退，"
         "则通过 RAISERROR 抛出级别 16 错误并执行 ROLLBACK TRANSACTION 回滚事务，"
         "合法流转则同步更新 Case.status，插入结案记录时一并写入 closing_date。"
         "状态流转规则如表 4.6 所示。实跑中对受理状态案件直接插入结案记录被拒绝并回滚，"
         "表明状态一致性约束真实生效。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.6  状态流转规则表", is_table=True)
add_table(["当前状态", "允许下一环节", "触发器同步动作"], [
    ("受理", "受理、指派", "指派时更新案件状态为“指派”"),
    ("指派", "指派、办理", "办理时更新案件状态为“办理”"),
    ("办理", "办理、结案", "结案时更新状态并写入结案日期"),
    ("结案", "结案", "仅允许补录结案记录，禁止回退"),
], [Cm(2.4), Cm(3.8), Cm(9.6)], bold_first=True)

add_para("4.6.2  案件超期预警触发器", size=14, bold=True, cn="黑体", indent=False)
add_para("为避免案件长期搁置，超期预警触发器在案件表插入或更新后读取系统参数表的 overdue_days 阈值"
         "（当前配置为 90 天）。当案件状态不为“结案”且立案天数超过阈值，且预警表中尚无该案的超期预警记录时，"
         "自动生成包含案件名称与超期天数的督办信息；同一案件不重复预警，结案后不再新增。"
         "阈值集中存放于参数表，调整时无需修改触发器代码。实跑中超期未结案件均按预期生成督办记录。")

# ---------- 4.7 完整性约束验证与本章小结 ----------
add_para("4.7  完整性约束验证与本章小结", size=14, bold=True, cn="黑体", indent=False)
add_para("为确认各类约束在真实环境中生效，分别针对主键、唯一、外键、CHECK 约束与两个触发器"
         "设计违规操作进行验证，所有违规语句均被 SQL Server 拒绝或回滚，验证结果如表 4.7 所示。")
doc.paragraphs[-1].paragraph_format.keep_with_next = True
add_caption("表 4.7  数据库完整性约束验证表", is_table=True)
add_table(["验证项", "测试方法", "运行结果"], [
    ("主键约束", "重复插入已存在的 case_id", "拒绝插入，保证主键唯一"),
    ("唯一约束", "重复插入已存在的 username", "拒绝插入，用户名唯一"),
    ("外键约束", "直接删除存在办理记录的案件", "拒绝删除，须先清理从属记录"),
    ("CHECK 约束", "插入 status 为“待审”的案件", "拒绝插入，状态仅限四种"),
    ("状态流转触发器", "受理案件直接插入结案记录", "回滚事务并提示禁止跳级"),
    ("超期预警触发器", "立案超过 90 天且未结案", "自动生成超期督办预警"),
], [Cm(3.3), Cm(6.1), Cm(6.4)], bold_first=True)

add_para("综上，本章在 SQL Server 2022 中完成了 LegalCaseDB 的建库、16 张表与完整性约束、6 个索引、1 个视图、"
         "数据增删改查、2 个实用存储过程与 2 个实用触发器的实现与实跑核验，核心 SQL 代码见附录。"
         "类案检索存储过程将罪名、法条条款与案情关键词量化为可比较的相似度，多维统计存储过程支持按法院、"
         "罪名大类与年份汇总案件指标，两个触发器分别保障办理状态一致性与超期督办，"
         "为第 5 章应用端功能实现提供了完整、可靠的数据基础。")
