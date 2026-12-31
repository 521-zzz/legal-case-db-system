-- =====================================================================
-- 法律案例管理与类案检索系统 —— 数据库实现脚本（SQL Server 2022 / T-SQL）
-- 数据库名：LegalCaseDB
-- 内容：建库、16 张表与完整性约束、索引、视图、
--       2 个实用存储过程（类案检索相似度、多维统计）、
--       2 个实用触发器（状态流转一致性、超期预警）、
--       公开刑事案例测试数据与增删改查验证
-- =====================================================================
USE master;
GO
IF DB_ID(N'LegalCaseDB') IS NOT NULL
    DROP DATABASE LegalCaseDB;
GO
CREATE DATABASE LegalCaseDB;
GO
USE LegalCaseDB;
GO

-- ========================= 一、建表与完整性约束 =========================
CREATE TABLE dbo.Role (
    role_id     INT           IDENTITY(1,1) PRIMARY KEY,
    role_name   NVARCHAR(50)  NOT NULL UNIQUE,
    description NVARCHAR(200) NOT NULL
);
GO

CREATE TABLE dbo.[User] (
    user_id  INT           IDENTITY(1,1) PRIMARY KEY,
    username NVARCHAR(50)  NOT NULL UNIQUE,
    password NVARCHAR(100) NOT NULL,
    name     NVARCHAR(50)  NOT NULL,
    phone    NVARCHAR(20)  NOT NULL,
    email    NVARCHAR(50)  NOT NULL,
    role_id  INT           NOT NULL FOREIGN KEY REFERENCES dbo.Role(role_id)
);
GO

CREATE TABLE dbo.Court (
    court_id   INT           IDENTITY(1,1) PRIMARY KEY,
    court_name NVARCHAR(100) NOT NULL UNIQUE,
    level      NVARCHAR(20)  NOT NULL CHECK (level IN (N'基层', N'中级', N'高级')),
    region     NVARCHAR(100) NOT NULL
);
GO

CREATE TABLE dbo.Handler (
    handler_id INT          IDENTITY(1,1) PRIMARY KEY,
    name       NVARCHAR(50) NOT NULL,
    position   NVARCHAR(50) NOT NULL,
    court_id   INT          NOT NULL FOREIGN KEY REFERENCES dbo.Court(court_id)
);
GO

CREATE TABLE dbo.[Case] (
    case_id      INT           IDENTITY(1,1) PRIMARY KEY,
    case_name    NVARCHAR(100) NOT NULL,
    status       NVARCHAR(20)  NOT NULL DEFAULT (N'受理')
                 CHECK (status IN (N'受理', N'指派', N'办理', N'结案')),
    filing_date  DATE          NOT NULL,
    closing_date DATE          NULL,
    verdict      NVARCHAR(200) NULL,
    case_fact    NVARCHAR(MAX) NULL,
    court_id     INT           NOT NULL FOREIGN KEY REFERENCES dbo.Court(court_id),
    handler_id   INT           NULL     FOREIGN KEY REFERENCES dbo.Handler(handler_id),
    CHECK (closing_date IS NULL OR closing_date >= filing_date)
);
GO

CREATE TABLE dbo.Defendant (
    defendant_id INT          IDENTITY(1,1) PRIMARY KEY,
    name         NVARCHAR(50) NOT NULL,
    gender       NVARCHAR(4)  NOT NULL CHECK (gender IN (N'男', N'女')),
    age          INT          NOT NULL CHECK (age BETWEEN 14 AND 120),
    id_card      NVARCHAR(18) NOT NULL UNIQUE,
    case_id      INT          NOT NULL FOREIGN KEY REFERENCES dbo.[Case](case_id)
);
GO

CREATE TABLE dbo.Crime (
    crime_id    INT           IDENTITY(1,1) PRIMARY KEY,
    crime_name  NVARCHAR(100) NOT NULL UNIQUE,
    description NVARCHAR(500) NOT NULL
);
GO

CREATE TABLE dbo.Statute (
    statute_id INT           IDENTITY(1,1) PRIMARY KEY,
    law_name   NVARCHAR(100) NOT NULL,
    article_no NVARCHAR(20)  NOT NULL,
    content    NVARCHAR(1000) NOT NULL,
    CONSTRAINT UQ_Statute_LawArticle UNIQUE (law_name, article_no)
);
GO

CREATE TABLE dbo.CaseCrime (
    case_id  INT NOT NULL FOREIGN KEY REFERENCES dbo.[Case](case_id),
    crime_id INT NOT NULL FOREIGN KEY REFERENCES dbo.Crime(crime_id),
    PRIMARY KEY (case_id, crime_id)
);
GO

CREATE TABLE dbo.CaseStatute (
    case_id    INT NOT NULL FOREIGN KEY REFERENCES dbo.[Case](case_id),
    statute_id INT NOT NULL FOREIGN KEY REFERENCES dbo.Statute(statute_id),
    PRIMARY KEY (case_id, statute_id)
);
GO

CREATE TABLE dbo.Progress (
    record_id INT          IDENTITY(1,1) PRIMARY KEY,
    stage     NVARCHAR(50) NOT NULL CHECK (stage IN (N'受理', N'指派', N'办理', N'结案')),
    op_time   DATETIME     NOT NULL,
    operator  NVARCHAR(50) NOT NULL,
    remark    NVARCHAR(200) NOT NULL,
    case_id   INT          NOT NULL FOREIGN KEY REFERENCES dbo.[Case](case_id)
);
GO

CREATE TABLE dbo.SearchLog (
    log_id      INT          IDENTITY(1,1) PRIMARY KEY,
    keyword     NVARCHAR(100) NOT NULL,
    search_time DATETIME     NOT NULL DEFAULT (GETDATE()),
    hits        INT          NOT NULL CHECK (hits >= 0),
    user_id     INT          NOT NULL FOREIGN KEY REFERENCES dbo.[User](user_id)
);
GO

CREATE TABLE dbo.LoginLog (
    log_id     INT          IDENTITY(1,1) PRIMARY KEY,
    user_id    INT          NOT NULL FOREIGN KEY REFERENCES dbo.[User](user_id),
    login_time DATETIME     NOT NULL DEFAULT (GETDATE()),
    ip         NVARCHAR(50) NOT NULL
);
GO

CREATE TABLE dbo.Alert (
    alert_id   INT          IDENTITY(1,1) PRIMARY KEY,
    case_id    INT          NOT NULL FOREIGN KEY REFERENCES dbo.[Case](case_id),
    alert_type NVARCHAR(50) NOT NULL,
    alert_time DATETIME     NOT NULL DEFAULT (GETDATE()),
    message    NVARCHAR(200) NOT NULL
);
GO

CREATE TABLE dbo.CrimeCategory (
    category_id   INT           IDENTITY(1,1) PRIMARY KEY,
    category_name NVARCHAR(100) NOT NULL,
    crime_id      INT           NOT NULL FOREIGN KEY REFERENCES dbo.Crime(crime_id),
    CONSTRAINT UQ_CrimeCategory UNIQUE (category_name, crime_id)
);
GO

CREATE TABLE dbo.SysConfig (
    config_id   INT          IDENTITY(1,1) PRIMARY KEY,
    param_name  NVARCHAR(50) NOT NULL UNIQUE,
    param_value NVARCHAR(100) NOT NULL
);
GO

-- ========================= 二、索引与视图 =========================
CREATE INDEX IX_Case_Status_FilingDate ON dbo.[Case](status, filing_date);
CREATE INDEX IX_Case_CourtId           ON dbo.[Case](court_id);
CREATE INDEX IX_CaseCrime_CrimeId      ON dbo.CaseCrime(crime_id);
CREATE INDEX IX_CaseStatute_StatuteId  ON dbo.CaseStatute(statute_id);
CREATE INDEX IX_Progress_CaseId        ON dbo.Progress(case_id);
CREATE INDEX IX_SearchLog_UserId       ON dbo.SearchLog(user_id);
GO

CREATE VIEW dbo.V_CaseFullInfo AS
SELECT c.case_id, c.case_name, c.status, c.filing_date, c.closing_date,
       c.verdict, c.case_fact, ct.court_name, ct.level, h.name AS handler_name,
       DATEDIFF(DAY, c.filing_date, ISNULL(c.closing_date, CAST(GETDATE() AS DATE))) AS handle_days
FROM dbo.[Case] c
JOIN dbo.Court ct ON ct.court_id = c.court_id
LEFT JOIN dbo.Handler h ON h.handler_id = c.handler_id;
GO

-- ========================= 三、存储过程 =========================
-- 存储过程 1：类案检索相似度计算（罪名 40 分 + 法条重合度 40 分 + 关键词加权 20 分）
CREATE PROCEDURE dbo.usp_SearchSimilarCases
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

-- 存储过程 2：案件多维统计（按法院 / 罪名大类 / 年份）
CREATE PROCEDURE dbo.usp_CaseStatistics
    @start_date DATE         = '2020-01-01',
    @end_date   DATE         = '2099-12-31',
    @dim        NVARCHAR(20) = N'法院'
AS
BEGIN
    SET NOCOUNT ON;
    IF @dim NOT IN (N'法院', N'罪名大类', N'年份')
    BEGIN
        RAISERROR(N'统计维度仅支持：法院、罪名大类、年份', 16, 1);
        RETURN;
    END;

    WITH Base AS (
        SELECT DISTINCT c.case_id, c.case_name, c.status, c.filing_date, c.closing_date, c.court_id
        FROM dbo.[Case] c
        WHERE c.filing_date BETWEEN @start_date AND @end_date
    ),
    Stat AS (
        SELECT b.case_id, b.status, b.filing_date, b.closing_date,
               ct.court_name AS group_name
        FROM Base b JOIN dbo.Court ct ON ct.court_id = b.court_id
        WHERE @dim = N'法院'
        UNION ALL
        SELECT b.case_id, b.status, b.filing_date, b.closing_date,
               cc.category_name AS group_name
        FROM Base b
        JOIN dbo.CaseCrime cr ON cr.case_id = b.case_id
        JOIN dbo.Crime cm ON cm.crime_id = cr.crime_id
        JOIN dbo.CrimeCategory cc ON cc.crime_id = cm.crime_id
        WHERE @dim = N'罪名大类'
        UNION ALL
        SELECT b.case_id, b.status, b.filing_date, b.closing_date,
               CAST(YEAR(b.filing_date) AS NVARCHAR(10)) AS group_name
        FROM Base b
        WHERE @dim = N'年份'
    )
    SELECT @dim AS 统计维度,
           group_name AS 分组名称,
           COUNT(*) AS 案件总数,
           SUM(CASE WHEN status = N'结案' THEN 1 ELSE 0 END) AS 结案数,
           CAST(ROUND(100.0 * SUM(CASE WHEN status = N'结案' THEN 1 ELSE 0 END) / COUNT(*), 2) AS DECIMAL(5,2)) AS 结案率,
           CAST(ROUND(AVG(CASE WHEN status = N'结案' AND closing_date IS NOT NULL
                               THEN DATEDIFF(DAY, filing_date, closing_date) END), 1) AS DECIMAL(6,1)) AS 平均审理天数
    FROM Stat
    GROUP BY group_name
    ORDER BY 案件总数 DESC, group_name;
END;
GO

-- ========================= 四、触发器 =========================
-- 触发器 1：办理记录与案件状态流转一致性（禁止回退/跳级，结案时同步更新结案日期）
CREATE TRIGGER dbo.trg_Progress_CaseStatus
ON dbo.Progress
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1
        FROM inserted i
        JOIN dbo.[Case] c ON c.case_id = i.case_id
        WHERE NOT (
            (c.status = N'受理' AND i.stage IN (N'受理', N'指派'))
            OR (c.status = N'指派' AND i.stage IN (N'指派', N'办理'))
            OR (c.status = N'办理' AND i.stage IN (N'办理', N'结案'))
            OR (c.status = N'结案' AND i.stage = N'结案')
        )
    )
    BEGIN
        RAISERROR(N'办理环节与案件当前状态不符，不允许回退或跳级流转', 16, 1);
        ROLLBACK TRANSACTION;
        RETURN;
    END;

    UPDATE c
    SET status = i.stage,
        closing_date = CASE WHEN i.stage = N'结案'
                            THEN COALESCE(c.closing_date, CAST(i.op_time AS DATE))
                            ELSE c.closing_date END
    FROM dbo.[Case] c
    JOIN inserted i ON i.case_id = c.case_id
    WHERE i.stage <> c.status;
END;
GO

-- 触发器 2：案件超期预警（读取 SysConfig.overdue_days，自动写入 Alert）
CREATE TRIGGER dbo.trg_Case_OverdueAlert
ON dbo.[Case]
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @overdue_days INT;
    SELECT @overdue_days = CAST(param_value AS INT)
    FROM dbo.SysConfig WHERE param_name = N'overdue_days';
    IF @overdue_days IS NULL RETURN;

    INSERT INTO dbo.Alert(case_id, alert_type, alert_time, message)
    SELECT i.case_id, N'超期预警', GETDATE(),
           N'案件“' + i.case_name + N'”立案已超过 '
           + CAST(DATEDIFF(DAY, i.filing_date, GETDATE()) AS NVARCHAR(10))
           + N' 天未结案，请及时督办'
    FROM inserted i
    WHERE i.status <> N'结案'
      AND DATEDIFF(DAY, i.filing_date, GETDATE()) > @overdue_days
      AND NOT EXISTS (SELECT 1 FROM dbo.Alert a
                      WHERE a.case_id = i.case_id AND a.alert_type = N'超期预警');
END;
GO

-- ========================= 五、基础字典与公开案例数据 =========================
INSERT INTO dbo.Role(role_name, description) VALUES
(N'系统管理员', N'账号管理、日志审计、系统配置与全量统计'),
(N'法官',       N'案件办理、类案检索与本法院统计'),
(N'律师',       N'类案检索与公开案件查询'),
(N'录入员',     N'案件与被告人信息录入、办理记录登记');

INSERT INTO dbo.SysConfig(param_name, param_value) VALUES
(N'overdue_days', N'90');

INSERT INTO dbo.[User](username, password, name, phone, email, role_id) VALUES
(N'admin',    N'Admin@123', N'张宗正', N'13800000001', N'admin@lawcase.cn',    1),
(N'judge01',  N'Judge@123', N'李明',   N'13800000002', N'judge01@lawcase.cn',  2),
(N'lawyer01', N'Law@123',   N'王芳',   N'13800000003', N'lawyer01@lawcase.cn', 3),
(N'clerk01',  N'Clerk@123', N'赵磊',   N'13800000004', N'clerk01@lawcase.cn',  4),
(N'judge02',  N'Judge@123', N'王强',   N'13800000005', N'judge02@lawcase.cn',  2),
(N'judge03',  N'Judge@123', N'陈静',   N'13800000006', N'judge03@lawcase.cn',  2);

INSERT INTO dbo.Court(court_name, level, region) VALUES
(N'北京市朝阳区人民法院', N'基层', N'北京市'),
(N'上海市浦东新区人民法院', N'基层', N'上海市'),
(N'广州市中级人民法院',   N'中级', N'广东省'),
(N'浙江省高级人民法院',   N'高级', N'浙江省');

INSERT INTO dbo.Handler(name, position, court_id) VALUES
(N'刘审判长', N'审判长', 1), (N'陈审判员', N'审判员', 2),
(N'周审判员', N'审判员', 3), (N'吴审判长', N'审判长', 4),
(N'李明', N'审判员', 1), (N'王强', N'审判员', 2), (N'陈静', N'审判员', 3);

INSERT INTO dbo.Crime(crime_name, description) VALUES
(N'盗窃罪',     N'以非法占有为目的，秘密窃取公私财物，数额较大或多次盗窃、入户盗窃等'),
(N'诈骗罪',     N'以非法占有为目的，用虚构事实或隐瞒真相的方法骗取公私财物'),
(N'故意伤害罪', N'故意非法损害他人身体健康的行为'),
(N'危险驾驶罪', N'在道路上醉酒驾驶机动车或追逐竞驶情节恶劣等行为'),
(N'敲诈勒索罪', N'以非法占有为目的，对被害人实施威胁或要挟索取公私财物'),
(N'职务侵占罪', N'单位工作人员利用职务便利将本单位财物非法占为己有');

-- 法条内容节选自《中华人民共和国刑法》公开条文，精确到条款
INSERT INTO dbo.Statute(law_name, article_no, content) VALUES
(N'《中华人民共和国刑法》', N'第264条',
 N'盗窃公私财物，数额较大的，或者多次盗窃、入户盗窃、携带凶器盗窃、扒窃的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金；数额巨大或者有其他严重情节的，处三年以上十年以下有期徒刑，并处罚金；数额特别巨大或者有其他特别严重情节的，处十年以上有期徒刑或者无期徒刑，并处罚金或者没收财产。'),
(N'《中华人民共和国刑法》', N'第266条',
 N'诈骗公私财物，数额较大的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金；数额巨大或者有其他严重情节的，处三年以上十年以下有期徒刑，并处罚金；数额特别巨大或者有其他特别严重情节的，处十年以上有期徒刑或者无期徒刑，并处罚金或者没收财产。本法另有规定的，依照规定。'),
(N'《中华人民共和国刑法》', N'第234条',
 N'故意伤害他人身体的，处三年以下有期徒刑、拘役或者管制。犯前款罪，致人重伤的，处三年以上十年以下有期徒刑；致人死亡或者以特别残忍手段致人重伤造成严重残疾的，处十年以上有期徒刑、无期徒刑或者死刑。本法另有规定的，依照规定。'),
(N'《中华人民共和国刑法》', N'第133条之一',
 N'在道路上驾驶机动车，有下列情形之一的，处拘役，并处罚金：（一）追逐竞驶，情节恶劣的；（二）醉酒驾驶机动车的；（三）从事校车业务或者旅客运输，严重超过额定乘员载客，或者严重超过规定时速行驶的；（四）违反危险化学品安全管理规定运输危险化学品，危及公共安全的。'),
(N'《中华人民共和国刑法》', N'第274条',
 N'敲诈勒索公私财物，数额较大或者多次敲诈勒索的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金；数额巨大或者有其他严重情节的，处三年以上十年以下有期徒刑，并处罚金；数额特别巨大或者有其他特别严重情节的，处十年以上有期徒刑，并处罚金。'),
(N'《中华人民共和国刑法》', N'第271条',
 N'公司、企业或者其他单位的工作人员，利用职务上的便利，将本单位财物非法占为己有，数额较大的，处三年以下有期徒刑或者拘役，并处罚金；数额巨大的，处三年以上十年以下有期徒刑，并处罚金；数额特别巨大的，处十年以上有期徒刑或者无期徒刑，并处罚金。');

INSERT INTO dbo.CrimeCategory(category_name, crime_id) VALUES
(N'侵犯财产罪', 1), (N'侵犯财产罪', 2), (N'侵犯公民人身权利罪', 3),
(N'危害公共安全罪', 4), (N'侵犯财产罪', 5), (N'侵犯财产罪', 6);

-- 公开刑事典型案例（当事人按裁判文书公开惯例匿名化，共 31 条，显式编号保证关联可复现）
SET IDENTITY_INSERT dbo.[Case] ON;
INSERT INTO dbo.[Case](case_id, case_name, status, filing_date, closing_date, verdict, court_id, handler_id) VALUES
  (1, N'张某盗窃案', N'受理', '2024-03-10', NULL, NULL, 1, 1),
  (2, N'李某盗窃案', N'结案', '2024-05-20', N'2024-08-12', N'犯盗窃罪，判处拘役六个月，并处罚金', 1, 1),
  (3, N'王某入户盗窃案', N'结案', '2024-07-02', N'2024-11-05', N'犯盗窃罪，判处有期徒刑二年，并处罚金', 2, 2),
  (4, N'赵某诈骗案', N'结案', '2024-04-15', N'2024-09-20', N'犯诈骗罪，判处有期徒刑三年，并处罚金', 2, 2),
  (5, N'陈某电信网络诈骗案', N'办理', '2025-06-01', NULL, NULL, 3, 3),
  (6, N'周某故意伤害案', N'结案', '2024-08-25', N'2024-12-10', N'犯故意伤害罪，判处有期徒刑一年六个月', 3, 3),
  (7, N'吴某危险驾驶案', N'结案', '2025-01-12', N'2025-03-08', N'犯危险驾驶罪，判处拘役二个月，并处罚金', 1, 1),
  (8, N'郑某敲诈勒索案', N'结案', '2025-02-18', N'2025-07-22', N'犯敲诈勒索罪，判处有期徒刑二年，并处罚金', 4, 4),
  (9, N'孙某盗窃、诈骗案', N'结案', '2025-04-06', N'2025-10-15', N'犯盗窃罪、诈骗罪，数罪并罚判处有期徒刑三年六个月', 4, 4),
  (10, N'钱某职务侵占案', N'受理', '2025-03-15', NULL, NULL, 2, 2),
  (11, N'何某盗窃超期案', N'受理', '2025-02-01', NULL, NULL, 1, 5),
  (12, N'冯某盗窃案', N'结案', '2024-01-08', N'2024-04-18', N'犯盗窃罪，判处有期徒刑十个月，并处罚金', 1, 5),
  (13, N'褚某诈骗案', N'结案', '2024-02-14', N'2024-05-30', N'犯诈骗罪，判处有期徒刑二年，并处罚金', 2, 6),
  (14, N'卫某故意伤害案', N'结案', '2024-03-22', N'2024-07-11', N'犯故意伤害罪，判处有期徒刑一年，缓刑一年六个月', 3, 7),
  (15, N'蒋某危险驾驶案', N'结案', '2024-05-05', N'2024-07-19', N'犯危险驾驶罪，判处拘役三个月，并处罚金', 1, 1),
  (16, N'沈某敲诈勒索案', N'结案', '2024-06-16', N'2024-10-09', N'犯敲诈勒索罪，判处有期徒刑二年六个月，并处罚金', 4, 4),
  (17, N'韩某职务侵占案', N'结案', '2024-09-03', N'2025-01-14', N'犯职务侵占罪，判处有期徒刑三年，并处罚金', 2, 6),
  (18, N'杨某入户盗窃案', N'结案', '2024-10-20', N'2025-02-28', N'犯盗窃罪，判处有期徒刑二年三个月，并处罚金', 1, 5),
  (19, N'朱某电信网络诈骗案', N'结案', '2024-11-11', N'2025-04-02', N'犯诈骗罪，判处有期徒刑四年，并处罚金', 3, 7),
  (20, N'秦某故意伤害案', N'结案', '2025-01-06', N'2025-05-16', N'犯故意伤害罪，判处有期徒刑一年二个月', 3, 3),
  (21, N'尤某盗窃案', N'结案', '2025-03-04', N'2025-06-20', N'犯盗窃罪，判处有期徒刑八个月，并处罚金', 2, 6),
  (22, N'许某诈骗案', N'结案', '2025-04-18', N'2025-09-05', N'犯诈骗罪，判处有期徒刑三年六个月，并处罚金', 4, 4),
  (23, N'何某敲诈勒索案', N'结案', '2025-05-12', N'2025-10-24', N'犯敲诈勒索罪，判处有期徒刑一年八个月，并处罚金', 1, 5),
  (24, N'吕某职务侵占案', N'结案', '2025-07-01', N'2025-11-18', N'犯职务侵占罪，判处有期徒刑二年，并处罚金', 2, 2),
  (25, N'施某危险驾驶案', N'结案', '2025-08-19', N'2025-12-05', N'犯危险驾驶罪，判处拘役二个月，缓刑三个月，并处罚金', 1, 1),
  (26, N'曹某盗窃案', N'办理', '2025-11-03', NULL, NULL, 1, 5),
  (27, N'严某诈骗案', N'办理', '2026-01-15', NULL, NULL, 2, 6),
  (28, N'华某故意伤害案', N'指派', '2026-03-08', NULL, NULL, 3, 7),
  (29, N'金某职务侵占案', N'受理', '2026-05-20', NULL, NULL, 2, 6),
  (30, N'魏某敲诈勒索案', N'办理', '2026-07-11', NULL, NULL, 4, 7),
  (31, N'陶某危险驾驶案', N'结案', '2026-02-02', N'2026-06-15', N'犯危险驾驶罪，判处拘役一个月，并处罚金', 1, 5);
SET IDENTITY_INSERT dbo.[Case] OFF;
GO

INSERT INTO dbo.Defendant(name, gender, age, id_card, case_id) VALUES
  (N'张某', N'男', 28, '110101199601010011', 1),
  (N'李某', N'男', 22, '110101200203020022', 2),
  (N'王某', N'男', 35, '310115198905050033', 3),
  (N'赵某', N'女', 31, '310115199308080044', 4),
  (N'陈某', N'男', 26, '440106199911110055', 5),
  (N'周某', N'男', 40, '440106198504040066', 6),
  (N'吴某', N'男', 29, '110101199707070077', 7),
  (N'郑某', N'女', 33, '330100199202020088', 8),
  (N'孙某', N'男', 37, '330100198810100099', 9),
  (N'钱某', N'男', 42, '310115198312120100', 10),
  (N'何某', N'男', 31, '110101199411060133', 11),
  (N'冯某', N'男', 25, '110101199904120023', 12),
  (N'褚某', N'女', 29, '310115199608210034', 13),
  (N'卫某', N'男', 34, '440106199102140045', 14),
  (N'蒋某', N'男', 31, '110101199309030056', 15),
  (N'沈某', N'男', 38, '330100198706150067', 16),
  (N'韩某', N'男', 41, '310115198402180078', 17),
  (N'杨某', N'男', 27, '110101199806260089', 18),
  (N'朱某', N'女', 24, '440106200107110090', 19),
  (N'秦某', N'男', 45, '440106198011090101', 20),
  (N'尤某', N'男', 23, '310115200210050112', 21),
  (N'许某', N'女', 36, '330100198905220123', 22),
  (N'何某', N'男', 32, '110101199303140134', 23),
  (N'吕某', N'女', 39, '310115198612090145', 24),
  (N'施某', N'男', 28, '110101199707220156', 25),
  (N'曹某', N'男', 30, '110101199502180167', 26),
  (N'严某', N'女', 33, '310115199210110178', 27),
  (N'华某', N'男', 37, '440106198902050189', 28),
  (N'金某', N'男', 44, '310115198201280190', 29),
  (N'魏某', N'女', 35, '330100199108170201', 30),
  (N'陶某', N'男', 26, '110101199912030212', 31);

INSERT INTO dbo.CaseCrime(case_id, crime_id) VALUES
  (1,1),
  (2,1),
  (3,1),
  (4,2),
  (5,2),
  (6,3),
  (7,4),
  (8,5),
  (9,1),
  (10,6),
  (11,1),
  (12,1),
  (13,2),
  (14,3),
  (15,4),
  (16,5),
  (17,6),
  (18,1),
  (19,2),
  (20,3),
  (21,1),
  (22,2),
  (23,5),
  (24,6),
  (25,4),
  (26,1),
  (27,2),
  (28,3),
  (29,6),
  (30,5),
  (31,4),
  (9,2);

INSERT INTO dbo.CaseStatute(case_id, statute_id) VALUES
  (1,1),
  (2,1),
  (3,1),
  (4,2),
  (5,2),
  (6,3),
  (7,4),
  (8,5),
  (9,1),
  (10,6),
  (11,1),
  (12,1),
  (13,2),
  (14,3),
  (15,4),
  (16,5),
  (17,6),
  (18,1),
  (19,2),
  (20,3),
  (21,1),
  (22,2),
  (23,5),
  (24,6),
  (25,4),
  (26,1),
  (27,2),
  (28,3),
  (29,6),
  (30,5),
  (31,4),
  (9,2);
GO


-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年3月某日，被告人张某在本市某商场趁被害人购物不备，将其置于购物车内的手机一部窃走，经价格认定价值人民币三千余元。案发后公安机关调取监控锁定张某并将其传唤到案，张某如实供述犯罪事实，退赔被害人损失并取得谅解。' WHERE case_id = 1;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年5月某日晚，被告人李某在某地铁站出口扒窃被害人随身携带的钱包一只，内有现金及证件，共计价值人民币一千八百元。李某到案后自愿认罪认罚，主动退缴全部赃款，依法从轻处罚。' WHERE case_id = 2;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年7月某日凌晨，被告人王某翻越围栏进入被害人家中，窃取卧室抽屉内现金及金饰共计价值人民币一万六千余元。入户盗窃情节恶劣，王某归案后如实供述，部分赃物被追回发还被害人。' WHERE case_id = 3;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年4月间，被告人赵某通过社交平台虚构可以帮助代办低价购车指标的事实，先后骗取三名被害人转账共计人民币十二万元，后将款项用于个人挥霍。案发后赵某被抓获，其家属代为退赔部分损失。' WHERE case_id = 4;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年5月起，被告人陈某在境外聊天群组获取话术脚本，冒充电商平台客服以「订单异常退款」为由诱导被害人提供验证码并转账，涉及被害人十余名，涉案金额待进一步核实。现案件正在审理中。' WHERE case_id = 5;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年8月某日，被告人周某与被害人因邻里停车纠纷发生口角，继而互殴，周某持随手取得的金属棍击打被害人头部及肩部，致被害人轻伤二级。经调解，周某赔偿医疗费等损失并取得被害人书面谅解。' WHERE case_id = 6;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年1月某日晚，被告人吴某饮酒后驾驶小型轿车行驶至城市主干道时被执勤民警查获，经抽血检验，其血液中乙醇含量为每百毫升一百三十六毫克，属醉酒驾驶机动车，未发生交通事故。' WHERE case_id = 7;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年2月间，被告人郑某以掌握被害人个人隐私相要挟，通过即时通讯工具多次要求被害人向其转账共计人民币四万元，否则即向外散布相关信息。被害人报警后郑某被抓获，赃款已全部追缴。' WHERE case_id = 8;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年3月至4月间，被告人孙某先在某市场窃取商户货款现金人民币八千余元，后又以虚构供货资质的方式骗取被害人预付款人民币五万元。数罪并罚，案发后追回部分赃款。' WHERE case_id = 9;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年1月某日，被告人何某在某小区地下车库将被害人未上锁电动自行车推走变卖，价值人民币二千四百元。该案立案后因证据核查与补充侦查尚未审结，已超过九十日办案期限，系统自动生成超期督办提醒。' WHERE case_id = 11;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年1月某日下午，被告人冯某在公交车上利用拥挤之机，用刀片划破被害人外衣口袋窃取现金人民币二千六百元。公交车监控完整记录作案过程，冯某到案后认罪认罚并退赔全部赃款。' WHERE case_id = 12;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年2月间，被告人褚某冒充房屋中介，以虚构的低价出租房源收取被害人定金与租金共计人民币八万元后失联。公安机关经资金流追踪将其抓获，涉案赃款部分追回。' WHERE case_id = 13;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年3月某日，被告人卫某因工作矛盾与同事发生争执，推搡中致被害人倒地并造成肋骨骨折，经鉴定构成轻伤二级。卫某主动投案并如实供述，赔偿被害人损失后取得谅解，依法适用缓刑。' WHERE case_id = 14;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年5月某日凌晨，被告人蒋某在餐馆聚餐饮酒后驾驶面包车回家，途经交叉路口时被查获，血液酒精含量达每百毫升一百六十二毫克，系醉酒驾驶，车上另载有两名同乘人员。' WHERE case_id = 15;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年6月起，被告人沈某以举报被害人经营场所消防隐患为由，多次电话威胁并约见被害人索要「封口费」共计人民币六万元，被害人分两次转账后报警。沈某到案后拒不供认部分事实，赃款被依法冻结。' WHERE case_id = 16;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年7月至9月间，被告人韩某利用担任公司采购主管的职务便利，通过虚增供应商报价、虚构采购订单的方式，将公司资金人民币二十八万元转入其实际控制的账户，用于个人消费。案发后退缴大部分赃款。' WHERE case_id = 17;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年10月某夜，被告人杨某攀爬阳台进入被害人住宅，窃得笔记本电脑、手表及现金合计价值人民币二万三千余元。案发后公安机关在销赃渠道追回笔记本电脑并发还被害人。' WHERE case_id = 18;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2024年11月起，被告人朱某组建团伙冒充证券投资顾问，以推荐「内幕股票」、承诺高额收益为名诱骗被害人缴纳会员费及投资款，涉案金额人民币三十余万元，被害人达二十余人。朱某系团伙主要获利人员。' WHERE case_id = 19;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年1月某日，被告人秦某在工地因施工安排与被害人发生争执，用拳头击打被害人面部致鼻骨骨折，经鉴定为轻伤二级。秦某如实供述并赔偿医疗费，取得被害人谅解。' WHERE case_id = 20;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年3月某日上午，被告人尤某在医院挂号窗口趁被害人排队缴费时，将其放在身侧的背包侧袋内钱包窃走，内含现金及银行卡，价值人民币一千五百元。尤某到案后主动退赔。' WHERE case_id = 21;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年4月间，被告人许某以代办养老金补缴为由，通过伪造证明材料骗取多名中老年被害人共计人民币十五万元。案发后许某家属代为退赔全部损失，被害人出具谅解书。' WHERE case_id = 22;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年5月间，被告人何某在二手车交易中故意隐瞒车辆重大事故历史，交易后以「不公开车辆问题即索赔」相威胁，要求被害人再支付人民币三万元补偿款。被害人报警后案发，款项未实际支付。' WHERE case_id = 23;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年6月至7月间，被告人吕某作为公司财务人员，利用审核报销单据的职务便利，使用虚假发票重复报销人民币十九万元并转入个人账户。审计发现异常后案发，吕某退缴全部违法所得。' WHERE case_id = 24;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年8月某晚，被告人施某参加聚会饮酒后驾驶小型客车沿滨江路行驶，被设卡检查的交警查获，血液乙醇含量每百毫升一百一十八毫克，未造成人员伤亡及财产损失，认罪认罚。' WHERE case_id = 25;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2025年11月某日，被告人曹某在一家建材市场内趁店主接待其他顾客之机，窃取柜台抽屉内现金人民币五千二百元。监控录像固定了作案过程，目前案件正在审理之中。' WHERE case_id = 26;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2026年1月起，被告人严某通过网络婚恋平台结识被害人，虚构经营周转困难，以借款为名先后骗取被害人人民币十万元后断绝联系。案件正在办理，涉案资金流向正在核查。' WHERE case_id = 27;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2026年3月某日，被告人华某与被害人因债务纠纷发生肢体冲突，致被害人面部软组织挫伤及轻微脑震荡。公安机关已立案并完成初查，现处于指派承办法官阶段。' WHERE case_id = 28;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2026年5月间，被告人金某利用担任仓储主管的职务便利，将仓库内价值人民币十二万元的耗材私自变卖并占为己有。公司盘点发现亏空后报案，本案现已受理，正在移送审查。' WHERE case_id = 29;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2026年7月间，被告人魏某以掌握被害人婚外关系证据为由，多次发送威胁信息索要人民币五万元，被害人部分转账后向公安机关报案。案件正在审理中，涉案款项正在追缴。' WHERE case_id = 30;

-- 基本案情：按裁判文书公开惯例撰写并匿名化，与罪名及判决要点对应
UPDATE dbo.[Case] SET case_fact = N'2026年2月某日晚，被告人陶某饮酒后驾驶摩托车行驶至小区门口时被民警查获，血液中乙醇含量为每百毫升九十二毫克，系醉酒驾驶机动车，认罪认罚且无前科。' WHERE case_id = 31;

GO

-- 办理记录：按“受理→指派→办理→结案”顺序补齐历史环节，由触发器校验流转合法性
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

-- ========================= 六、增删改查与验证示例 =========================
-- 查询：案件完整信息视图
SELECT TOP 5 case_id, case_name, status, filing_date, closing_date,
             court_name, handler_name, handle_days
FROM dbo.V_CaseFullInfo ORDER BY case_id;
GO

-- 修改：补充结案案件的判决结果
UPDATE dbo.[Case] SET verdict = N'犯盗窃罪，判处有期徒刑一年，并处罚金（已生效）' WHERE case_id = 1;
SELECT case_id, case_name, status, verdict FROM dbo.[Case] WHERE case_id = 1;
GO

-- 删除：先删从属关联记录，再删主表记录（体现外键参照完整性）
DELETE FROM dbo.Alert       WHERE case_id = 10;
DELETE FROM dbo.Progress    WHERE case_id = 10;
DELETE FROM dbo.Defendant   WHERE case_id = 10;
DELETE FROM dbo.CaseStatute WHERE case_id = 10;
DELETE FROM dbo.CaseCrime   WHERE case_id = 10;
DELETE FROM dbo.[Case]      WHERE case_id = 10;
GO

-- 完整性校验：非法状态插入被 CHECK 约束拒绝（可在消息窗口看到错误提示）
-- INSERT INTO dbo.[Case](case_name, status, filing_date, court_id) VALUES(N'测试案', N'待审', '2025-01-01', 1);
GO

-- 存储过程 1 验证：类案检索相似度
EXEC dbo.usp_SearchSimilarCases
     @crime_name  = N'盗窃罪',
     @article_nos = N'第264条,第266条',
     @keywords    = N'盗窃,有期徒刑,罚金',
     @user_id     = 2;
GO

-- 存储过程 2 验证：多维统计
EXEC dbo.usp_CaseStatistics @start_date = '2024-01-01', @end_date = '2025-12-31', @dim = N'法院';
EXEC dbo.usp_CaseStatistics @start_date = '2024-01-01', @end_date = '2025-12-31', @dim = N'罪名大类';
GO

-- 触发器 1 验证：非法跳级流转（从“受理”直接插入“结案”）应被拒绝
-- INSERT INTO dbo.Progress(stage, op_time, operator, remark, case_id)
-- VALUES(N'结案', GETDATE(), N'李明', N'非法跳级测试', 5);
GO

-- 触发器 2 验证：11 号“何某盗窃超期案”立案已超 90 天且未结案，建库时自动生成超期预警
--（如需重复验证，可再插入一条立案超过 90 天且未结案的案件）
SELECT a.alert_id, c.case_name, a.alert_type, a.alert_time, a.message
FROM dbo.Alert a JOIN dbo.[Case] c ON c.case_id = a.case_id
ORDER BY a.alert_id;
GO
