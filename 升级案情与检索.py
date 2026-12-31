# -*- coding: utf-8 -*-
"""为 LegalCaseDB 增加「基本案情」字段与 30 件卷宗案情，并升级类案检索存储过程。
基于当前已扩充至 30 件案件的 数据库实现.sql 做增量升级，不破坏既有表结构与约束。
"""
import os

BASE = os.path.dirname(os.path.abspath(__file__))
SQL_PATH = os.path.join(BASE, "数据库实现.sql")
sql = open(SQL_PATH, encoding="utf-8").read()

FACTS = {
    1: "2024年3月某日，被告人张某在本市某商场趁被害人购物不备，将其置于购物车内的手机一部窃走，经价格认定价值人民币三千余元。案发后公安机关调取监控锁定张某并将其传唤到案，张某如实供述犯罪事实，退赔被害人损失并取得谅解。",
    2: "2024年5月某日晚，被告人李某在某地铁站出口扒窃被害人随身携带的钱包一只，内有现金及证件，共计价值人民币一千八百元。李某到案后自愿认罪认罚，主动退缴全部赃款，依法从轻处罚。",
    3: "2024年7月某日凌晨，被告人王某翻越围栏进入被害人家中，窃取卧室抽屉内现金及金饰共计价值人民币一万六千余元。入户盗窃情节恶劣，王某归案后如实供述，部分赃物被追回发还被害人。",
    4: "2024年4月间，被告人赵某通过社交平台虚构可以帮助代办低价购车指标的事实，先后骗取三名被害人转账共计人民币十二万元，后将款项用于个人挥霍。案发后赵某被抓获，其家属代为退赔部分损失。",
    5: "2025年5月起，被告人陈某在境外聊天群组获取话术脚本，冒充电商平台客服以「订单异常退款」为由诱导被害人提供验证码并转账，涉及被害人十余名，涉案金额待进一步核实。现案件正在审理中。",
    6: "2024年8月某日，被告人周某与被害人因邻里停车纠纷发生口角，继而互殴，周某持随手取得的金属棍击打被害人头部及肩部，致被害人轻伤二级。经调解，周某赔偿医疗费等损失并取得被害人书面谅解。",
    7: "2025年1月某日晚，被告人吴某饮酒后驾驶小型轿车行驶至城市主干道时被执勤民警查获，经抽血检验，其血液中乙醇含量为每百毫升一百三十六毫克，属醉酒驾驶机动车，未发生交通事故。",
    8: "2025年2月间，被告人郑某以掌握被害人个人隐私相要挟，通过即时通讯工具多次要求被害人向其转账共计人民币四万元，否则即向外散布相关信息。被害人报警后郑某被抓获，赃款已全部追缴。",
    9: "2025年3月至4月间，被告人孙某先在某市场窃取商户货款现金人民币八千余元，后又以虚构供货资质的方式骗取被害人预付款人民币五万元。数罪并罚，案发后追回部分赃款。",
    11: "2025年1月某日，被告人何某在某小区地下车库将被害人未上锁电动自行车推走变卖，价值人民币二千四百元。该案立案后因证据核查与补充侦查尚未审结，已超过九十日办案期限，系统自动生成超期督办提醒。",
    12: "2024年1月某日下午，被告人冯某在公交车上利用拥挤之机，用刀片划破被害人外衣口袋窃取现金人民币二千六百元。公交车监控完整记录作案过程，冯某到案后认罪认罚并退赔全部赃款。",
    13: "2024年2月间，被告人褚某冒充房屋中介，以虚构的低价出租房源收取被害人定金与租金共计人民币八万元后失联。公安机关经资金流追踪将其抓获，涉案赃款部分追回。",
    14: "2024年3月某日，被告人卫某因工作矛盾与同事发生争执，推搡中致被害人倒地并造成肋骨骨折，经鉴定构成轻伤二级。卫某主动投案并如实供述，赔偿被害人损失后取得谅解，依法适用缓刑。",
    15: "2024年5月某日凌晨，被告人蒋某在餐馆聚餐饮酒后驾驶面包车回家，途经交叉路口时被查获，血液酒精含量达每百毫升一百六十二毫克，系醉酒驾驶，车上另载有两名同乘人员。",
    16: "2024年6月起，被告人沈某以举报被害人经营场所消防隐患为由，多次电话威胁并约见被害人索要「封口费」共计人民币六万元，被害人分两次转账后报警。沈某到案后拒不供认部分事实，赃款被依法冻结。",
    17: "2024年7月至9月间，被告人韩某利用担任公司采购主管的职务便利，通过虚增供应商报价、虚构采购订单的方式，将公司资金人民币二十八万元转入其实际控制的账户，用于个人消费。案发后退缴大部分赃款。",
    18: "2024年10月某夜，被告人杨某攀爬阳台进入被害人住宅，窃得笔记本电脑、手表及现金合计价值人民币二万三千余元。案发后公安机关在销赃渠道追回笔记本电脑并发还被害人。",
    19: "2024年11月起，被告人朱某组建团伙冒充证券投资顾问，以推荐「内幕股票」、承诺高额收益为名诱骗被害人缴纳会员费及投资款，涉案金额人民币三十余万元，被害人达二十余人。朱某系团伙主要获利人员。",
    20: "2025年1月某日，被告人秦某在工地因施工安排与被害人发生争执，用拳头击打被害人面部致鼻骨骨折，经鉴定为轻伤二级。秦某如实供述并赔偿医疗费，取得被害人谅解。",
    21: "2025年3月某日上午，被告人尤某在医院挂号窗口趁被害人排队缴费时，将其放在身侧的背包侧袋内钱包窃走，内含现金及银行卡，价值人民币一千五百元。尤某到案后主动退赔。",
    22: "2025年4月间，被告人许某以代办养老金补缴为由，通过伪造证明材料骗取多名中老年被害人共计人民币十五万元。案发后许某家属代为退赔全部损失，被害人出具谅解书。",
    23: "2025年5月间，被告人何某在二手车交易中故意隐瞒车辆重大事故历史，交易后以「不公开车辆问题即索赔」相威胁，要求被害人再支付人民币三万元补偿款。被害人报警后案发，款项未实际支付。",
    24: "2025年6月至7月间，被告人吕某作为公司财务人员，利用审核报销单据的职务便利，使用虚假发票重复报销人民币十九万元并转入个人账户。审计发现异常后案发，吕某退缴全部违法所得。",
    25: "2025年8月某晚，被告人施某参加聚会饮酒后驾驶小型客车沿滨江路行驶，被设卡检查的交警查获，血液乙醇含量每百毫升一百一十八毫克，未造成人员伤亡及财产损失，认罪认罚。",
    26: "2025年11月某日，被告人曹某在一家建材市场内趁店主接待其他顾客之机，窃取柜台抽屉内现金人民币五千二百元。监控录像固定了作案过程，目前案件正在审理之中。",
    27: "2026年1月起，被告人严某通过网络婚恋平台结识被害人，虚构经营周转困难，以借款为名先后骗取被害人人民币十万元后断绝联系。案件正在办理，涉案资金流向正在核查。",
    28: "2026年3月某日，被告人华某与被害人因债务纠纷发生肢体冲突，致被害人面部软组织挫伤及轻微脑震荡。公安机关已立案并完成初查，现处于指派承办法官阶段。",
    29: "2026年5月间，被告人金某利用担任仓储主管的职务便利，将仓库内价值人民币十二万元的耗材私自变卖并占为己有。公司盘点发现亏空后报案，本案现已受理，正在移送审查。",
    30: "2026年7月间，被告人魏某以掌握被害人婚外关系证据为由，多次发送威胁信息索要人民币五万元，被害人部分转账后向公安机关报案。案件正在审理中，涉案款项正在追缴。",
    31: "2026年2月某日晚，被告人陶某饮酒后驾驶摩托车行驶至小区门口时被民警查获，血液中乙醇含量为每百毫升九十二毫克，系醉酒驾驶机动车，认罪认罚且无前科。",
}

# 1) Case 表新增 case_fact 字段
assert "case_fact" not in sql
sql = sql.replace(
    "    verdict      NVARCHAR(200) NULL,\n",
    "    verdict      NVARCHAR(200) NULL,\n    case_fact    NVARCHAR(MAX) NULL,\n", 1)

# 2) 视图同步暴露 case_fact
sql = sql.replace(
    "       c.verdict, ct.court_name, ct.level, h.name AS handler_name,",
    "       c.verdict, c.case_fact, ct.court_name, ct.level, h.name AS handler_name,", 1)

# 3) 替换类案检索存储过程
proc_start = sql.index("CREATE PROCEDURE dbo.usp_SearchSimilarCases")
proc_end = sql.index("-- 存储过程 2：案件多维统计", proc_start)
NEW_PROC = """CREATE PROCEDURE dbo.usp_SearchSimilarCases
    @crime_name  NVARCHAR(100) = NULL,   -- 支持罪名全称或简称（如「盗窃」「盗窃罪」）
    @article_nos NVARCHAR(200) = NULL,   -- 多个条款号以逗号/顿号分隔，如 '第264条,第266条'
    @keywords    NVARCHAR(200) = NULL,   -- 多个案情关键词以逗号/顿号/空格分隔
    @user_id     INT           = NULL
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @cn NVARCHAR(100) = REPLACE(LTRIM(RTRIM(ISNULL(@crime_name, N''))), N' ', N'');
    DECLARE @cn_core NVARCHAR(100) = REPLACE(REPLACE(@cn, N'罪', N''), N'案', N'');
    DECLARE @exact_crime NVARCHAR(100) = NULL;
    -- 罪名规范化与别名兼容：全称、去「罪」简称、双向包含匹配
    IF @cn_core <> N''
        SELECT TOP 1 @exact_crime = crime_name FROM dbo.Crime
        WHERE crime_name = @cn
           OR REPLACE(crime_name, N'罪', N'') = @cn_core
           OR @cn_core LIKE N'%' + REPLACE(crime_name, N'罪', N'') + N'%'
           OR REPLACE(crime_name, N'罪', N'') LIKE N'%' + @cn_core + N'%'
        ORDER BY CASE WHEN crime_name = @cn THEN 0 ELSE 1 END;

    DECLARE @Arts TABLE (article_no NVARCHAR(30));
    INSERT INTO @Arts(article_no)
    SELECT DISTINCT LTRIM(RTRIM(value))
    FROM STRING_SPLIT(REPLACE(REPLACE(REPLACE(ISNULL(@article_nos, N''), N'，', N','), N'、', N','), N' ', N''), N',')
    WHERE LTRIM(RTRIM(value)) <> N'';
    DECLARE @art_cnt INT = (SELECT COUNT(*) FROM @Arts);

    DECLARE @Kws TABLE (kw NVARCHAR(50));
    INSERT INTO @Kws(kw)
    SELECT DISTINCT LTRIM(RTRIM(value))
    FROM STRING_SPLIT(REPLACE(REPLACE(REPLACE(REPLACE(ISNULL(@keywords, N''), N'，', N','), N'、', N','), N' ', N','), N';', N','), N',')
    WHERE LTRIM(RTRIM(value)) <> N'';
    DECLARE @kw_cnt INT = (SELECT COUNT(*) FROM @Kws);

    ;WITH Candidate AS (
        SELECT c.case_id, c.case_name, c.status, c.filing_date, c.verdict, c.case_fact,
               c.case_name + N' ' + ISNULL(c.verdict, N'') + N' ' + ISNULL(c.case_fact, N'')
               + N' ' + ISNULL(STUFF((SELECT N' ' + d.name FROM dbo.Defendant d
                                       WHERE d.case_id = c.case_id FOR XML PATH('')), 1, 1, N''), N'') AS case_text
        FROM dbo.[Case] c
    ),
    ArtScore AS (
        SELECT c.case_id, COUNT(DISTINCT s.article_no) AS hit_articles
        FROM Candidate c
        JOIN dbo.CaseStatute cs ON cs.case_id = c.case_id
        JOIN dbo.Statute s ON s.statute_id = cs.statute_id
        JOIN @Arts a ON a.article_no = s.article_no
        GROUP BY c.case_id
    ),
    KwScore AS (
        SELECT c.case_id, COUNT(DISTINCT k.kw) AS hit_keywords
        FROM Candidate c
        CROSS JOIN @Kws k
        WHERE c.case_text LIKE N'%' + k.kw + N'%'
        GROUP BY c.case_id
    )
    SELECT TOP 10
        c.case_id,
        c.case_name,
        c.status,
        c.filing_date,
        c.verdict,
        c.case_fact,
        ISNULL(@exact_crime, @cn) AS matched_crime,
        CASE WHEN @exact_crime IS NOT NULL AND EXISTS (
                 SELECT 1 FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id = cc.crime_id
                 WHERE cc.case_id = c.case_id AND cr.crime_name = @exact_crime)
             THEN 40.0 ELSE 0.0 END AS crime_score,
        CAST(ROUND(40.0 * ISNULL(a.hit_articles, 0) / CASE WHEN @art_cnt > 0 THEN @art_cnt ELSE 1 END, 2) AS DECIMAL(5,2)) AS article_score,
        CAST(ROUND(20.0 * ISNULL(k.hit_keywords, 0) / CASE WHEN @kw_cnt > 0 THEN @kw_cnt ELSE 1 END, 2) AS DECIMAL(5,2)) AS keyword_score,
        CAST(ROUND(
            CASE WHEN @exact_crime IS NOT NULL AND EXISTS (
                     SELECT 1 FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id = cc.crime_id
                     WHERE cc.case_id = c.case_id AND cr.crime_name = @exact_crime)
                 THEN 40.0 ELSE 0.0 END
            + 40.0 * ISNULL(a.hit_articles, 0) / CASE WHEN @art_cnt > 0 THEN @art_cnt ELSE 1 END
            + 20.0 * ISNULL(k.hit_keywords, 0) / CASE WHEN @kw_cnt > 0 THEN @kw_cnt ELSE 1 END, 2) AS DECIMAL(5,2)) AS similarity
    FROM Candidate c
    LEFT JOIN ArtScore a ON a.case_id = c.case_id
    LEFT JOIN KwScore  k ON k.case_id = c.case_id
    -- 输入了罪名但案例库无此罪名时直接返回空集，前端引导选择候选罪名
    WHERE (@cn = N'' OR @exact_crime IS NOT NULL)
      AND (@exact_crime IS NULL OR EXISTS (
              SELECT 1 FROM dbo.CaseCrime cc JOIN dbo.Crime cr ON cr.crime_id = cc.crime_id
              WHERE cc.case_id = c.case_id AND cr.crime_name = @exact_crime))
      AND (@art_cnt = 0 OR ISNULL(a.hit_articles, 0) > 0)
      AND (@kw_cnt = 0 OR ISNULL(k.hit_keywords, 0) > 0)
      AND (@cn <> N'' OR @art_cnt > 0 OR @kw_cnt > 0)
    ORDER BY similarity DESC, c.case_id;
    DECLARE @hits INT = @@ROWCOUNT;

    IF @user_id IS NOT NULL
        INSERT INTO dbo.SearchLog(keyword, search_time, hits, user_id)
        VALUES (ISNULL(@cn + N' | ' + @keywords, N''), GETDATE(), @hits, @user_id);
END;
GO

"""
sql = sql[:proc_start] + NEW_PROC + sql[proc_end:]

# 4) 在案例数据段之后追加基本案情 UPDATE
anchor = "-- 办理记录：按“受理→指派→办理→结案”顺序补齐历史环节"
assert anchor in sql
fact_updates = "\n-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应\n" \
               "UPDATE dbo.[Case] SET case_fact = N'{}' WHERE case_id = {};\n"
block = ""
for cid, text in FACTS.items():
    block += fact_updates.format(text.replace("'", "''"), cid)
sql = sql.replace(anchor, block + "\nGO\n\n" + anchor, 1)

open(SQL_PATH, "w", encoding="utf-8").write(sql)
print("SQL upgraded:", len(sql.splitlines()), "lines, facts:", len(FACTS))
