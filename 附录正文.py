# -*- coding: utf-8 -*-
"""附录：LegalCaseDB 核心实现代码（带注释），由主脚本 exec 注入"""

add_para("附  录", size=16, bold=True, cn="黑体",
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, spacing=28, page_break=True)
add_para("本附录摘录 LegalCaseDB 最关键的实现语句并附注释，包括案件主表、类案检索与多维统计存储过程、"
         "状态流转与超期预警触发器；完整对象定义与公开案例数据见工程文件 数据库实现.sql。")

add_para("A  核心表结构", size=14, bold=True, cn="黑体", indent=False)
add_appendix_code("""-- 案件主表：状态四态约束、立案与结案日期一致性校验
CREATE TABLE dbo.[Case] (
    case_id      INT IDENTITY(1,1) PRIMARY KEY,
    case_name    NVARCHAR(100) NOT NULL,
    status       NVARCHAR(20) NOT NULL DEFAULT (N'受理')
                 CHECK (status IN (N'受理',N'指派',N'办理',N'结案')),
    filing_date  DATE NOT NULL,
    closing_date DATE NULL,
    verdict      NVARCHAR(200) NULL,
    case_fact    NVARCHAR(MAX) NULL,
    court_id     INT NOT NULL FOREIGN KEY REFERENCES dbo.Court(court_id),
    handler_id   INT NULL FOREIGN KEY REFERENCES dbo.Handler(handler_id),
    CHECK (closing_date IS NULL OR closing_date >= filing_date)
);
GO
-- 案件与罪名、法条通过 CaseCrime、CaseStatute 中间表消解多对多关系""")

add_para("B  类案检索相似度存储过程（核心语句）", size=14, bold=True, cn="黑体", indent=False)
add_appendix_code("""-- usp_SearchSimilarCases：罪名规范化（兼容简称）后按加权相似度检索
-- 罪名 40 分 + 法条重合 40 分 + 案情关键词 20 分
SELECT TOP 10 c.case_id, c.case_name, c.status, c.verdict,
       CASE WHEN @exact_crime IS NOT NULL AND EXISTS (
                SELECT 1 FROM dbo.CaseCrime cc JOIN dbo.Crime cr
                ON cr.crime_id = cc.crime_id
                WHERE cc.case_id = c.case_id
                  AND cr.crime_name = @exact_crime)
            THEN 40.0 ELSE 0.0 END AS crime_score,
       CAST(ROUND(40.0 * ISNULL(a.hit_articles, 0) /
            CASE WHEN @art_cnt > 0 THEN @art_cnt ELSE 1 END, 2)
            AS DECIMAL(5,2)) AS article_score,
       CAST(ROUND(20.0 * ISNULL(k.hit_keywords, 0) /
            CASE WHEN @kw_cnt > 0 THEN @kw_cnt ELSE 1 END, 2)
            AS DECIMAL(5,2)) AS keyword_score
FROM Candidate c
LEFT JOIN ArtScore a ON a.case_id = c.case_id
LEFT JOIN KwScore  k ON k.case_id = c.case_id
WHERE (@cn = N'' OR @exact_crime IS NOT NULL)
  AND (@art_cnt = 0 OR ISNULL(a.hit_articles, 0) > 0)
  AND (@kw_cnt = 0 OR ISNULL(k.hit_keywords, 0) > 0)
  AND (@cn <> N'' OR @art_cnt > 0 OR @kw_cnt > 0)
ORDER BY similarity DESC, c.case_id;
-- 检索行为写入 SearchLog 供审计
INSERT INTO dbo.SearchLog(keyword, search_time, hits, user_id)
VALUES (@cn + N' | ' + @keywords, GETDATE(), @@ROWCOUNT, @user_id);""")

add_para("C  多维统计存储过程（核心语句）", size=14, bold=True, cn="黑体", indent=False)
add_appendix_code("""-- usp_CaseStatistics：按法院、罪名大类、年份聚合统计
SELECT @dim AS 统计维度, group_name AS 分组名称, COUNT(*) AS 案件总数,
       SUM(CASE WHEN status = N'结案' THEN 1 ELSE 0 END) AS 结案数,
       CAST(ROUND(100.0 * SUM(CASE WHEN status = N'结案'
            THEN 1 ELSE 0 END) / COUNT(*), 2) AS DECIMAL(5,2)) AS 结案率,
       CAST(ROUND(AVG(CASE WHEN status = N'结案' AND closing_date IS NOT NULL
            THEN DATEDIFF(DAY, filing_date, closing_date) END), 1)
            AS DECIMAL(6,1)) AS 平均审理天数
FROM Stat GROUP BY group_name
ORDER BY 案件总数 DESC, group_name;""")

add_para("D  业务触发器（核心语句）", size=14, bold=True, cn="黑体", indent=False)
add_appendix_code("""-- trg_Progress_CaseStatus：状态流转合法性校验，禁止回退与跳级
IF EXISTS (SELECT 1 FROM inserted i JOIN dbo.[Case] c ON c.case_id = i.case_id
    WHERE NOT (
        (c.status = N'受理' AND i.stage IN (N'受理', N'指派'))
        OR (c.status = N'指派' AND i.stage IN (N'指派', N'办理'))
        OR (c.status = N'办理' AND i.stage IN (N'办理', N'结案'))
        OR (c.status = N'结案' AND i.stage = N'结案')))
BEGIN
    RAISERROR(N'办理环节与案件当前状态不符，不允许回退或跳级流转', 16, 1);
    ROLLBACK TRANSACTION;
    RETURN;
END;
-- 校验通过后同步案件状态与结案日期
UPDATE c SET status = i.stage,
    closing_date = CASE WHEN i.stage = N'结案'
                        THEN COALESCE(c.closing_date, CAST(i.op_time AS DATE))
                        ELSE c.closing_date END
FROM dbo.[Case] c JOIN inserted i ON i.case_id = c.case_id
WHERE i.stage <> c.status;
-- trg_Case_OverdueAlert：立案满阈值未结案自动预警，同案只提醒一次
DECLARE @overdue_days INT;
SELECT @overdue_days = CAST(param_value AS INT)
FROM dbo.SysConfig WHERE param_name = N'overdue_days';
INSERT INTO dbo.Alert(case_id, alert_type, alert_time, message)
SELECT i.case_id, N'超期预警', GETDATE(),
       N'案件“' + i.case_name + N'”立案已超过 '
       + CAST(DATEDIFF(DAY, i.filing_date, GETDATE()) AS NVARCHAR(10))
       + N' 天未结案，请及时督办'
FROM inserted i
WHERE i.status <> N'结案'
  AND DATEDIFF(DAY, i.filing_date, GETDATE()) > @overdue_days
  AND NOT EXISTS (SELECT 1 FROM dbo.Alert a
                  WHERE a.case_id = i.case_id
                    AND a.alert_type = N'超期预警');""")
