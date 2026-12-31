# -*- coding: utf-8 -*-
"""
按示例第 4 章风格生成数据库实现部分的黑白线稿示意图：
- 图 4-1 数据库实现架构图（分层 + 右侧竖排控制）
- 图 4-2 数据库实现功能模块图
- 图 4-3 类案检索相似度计算流程图
- 图 4-4 案件状态流转与触发器作用图
图片本身不含图题，图题由 Word 在下方居中排版
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
import os

plt.rcParams["font.sans-serif"] = ["SimSun", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = r"D:\数据库系统\大项目\第四章图"
os.makedirs(OUT, exist_ok=True)
BLACK = "#000000"


def new_canvas(w, h, xlim=(0, 12), ylim=(0, 9)):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    return fig, ax


def box(ax, x, y, w, h, text, fs=9.5, bold=False, rounded=False, ls="-", lw=1.0):
    if rounded:
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                           fill=False, edgecolor=BLACK, linewidth=lw, linestyle=ls)
    else:
        p = Rectangle((x, y), w, h, fill=False, edgecolor=BLACK,
                      linewidth=lw, linestyle=ls)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold" if bold else "normal", linespacing=1.3)
    return p


def line(ax, x1, y1, x2, y2, ls="-", lw=0.9, arrow=False):
    ax.plot([x1, x2], [y1, y2], color=BLACK, linestyle=ls, linewidth=lw, zorder=1)
    if arrow:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=BLACK, lw=lw,
                                    linestyle=ls, shrinkA=0, shrinkB=0), zorder=2)


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=220, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    print("生成:", name)


# ---------- 图 4-1 数据库实现架构图 ----------
def draw_arch():
    fig, ax = new_canvas(9.4, 6.0, (-0.8, 12.4), (0, 8.0))
    # 分层虚线外框
    layers = [
        (6.25, 1.35, "表示层", ["案件管理界面", "类案检索界面", "统计分析界面", "系统管理界面"]),
        (4.65, 1.35, "业务逻辑层", ["案件流转控制", "相似度计算", "多维统计", "超期督办"]),
        (3.05, 1.35, "数据访问层", ["参数化 SQL", "视图调用", "存储过程调用", "事务管理"]),
        (1.45, 1.35, "数据存储层", ["16 张数据表", "14 外键 / 7 CHECK", "6 索引 / 1 视图", "2 存储过程 / 2 触发器"]),
    ]
    for y, h, label, items in layers:
        box(ax, 1.05, y, 9.55, h, "", rounded=True, ls="--", lw=0.9)
        ax.text(0.52, y + h / 2, label, ha="center", va="center",
                fontsize=9.5, fontweight="bold")
        n = len(items)
        gap = 0.14
        bw = (9.55 - 0.5 - gap * (n - 1)) / n
        for k, it in enumerate(items):
            bx = 1.30 + k * (bw + gap)
            box(ax, bx, y + 0.25, bw, h - 0.5, it, fs=8.3, rounded=True, lw=0.9)
        # 层间箭头
        if y > 1.5:
            line(ax, 5.82, y, 5.82, y - 0.20, arrow=True, lw=0.9)
            line(ax, 6.28, y - 0.20, 6.28, y, arrow=True, lw=0.9)
    # 右侧竖排控制条
    box(ax, 10.92, 1.45, 0.85, 6.15, "", rounded=True, lw=1.0)
    ax.text(11.345, 4.525, "完\n整\n性\n控\n制\n与\n权\n限", ha="center", va="center",
            fontsize=9.5, fontweight="bold", linespacing=1.15)
    line(ax, 10.60, 4.525, 10.92, 4.525, ls="--", lw=0.9)
    # 底部平台条
    box(ax, 1.05, 0.30, 10.72, 0.72, "SQL Server 2022 数据库管理平台（Windows 身份验证）",
        fs=9.5, bold=True, rounded=True)
    line(ax, 5.82, 1.45, 5.82, 1.02, arrow=True, lw=0.9)
    save(fig, "图4-1_数据库实现架构图.png")


# ---------- 图 4-2 数据库实现功能模块图 ----------
def draw_modules():
    fig, ax = new_canvas(9.4, 5.8, (0, 12.4), (0, 7.6))
    box(ax, 4.15, 6.65, 4.1, 0.72, "LegalCaseDB 数据库实现", fs=10.5, bold=True, rounded=True)
    mods = [
        ("结构定义", 1.55, ["建库与 16 张表", "主键与自增列", "14 个外键约束", "7 个 CHECK 约束"]),
        ("数据操作", 4.65, ["基础字典维护", "公开案例录入", "查询与修改", "参照完整性删除"]),
        ("数据库编程", 7.75, ["类案检索存储过程", "多维统计存储过程", "状态流转触发器", "超期预警触发器"]),
        ("优化与验证", 10.85, ["6 个非聚簇索引", "案件完整信息视图", "违规操作拒绝验证", "运行实跑核验"]),
    ]
    # 顶层连线
    line(ax, 6.20, 6.65, 6.20, 6.20, lw=0.9)
    line(ax, 1.55, 6.20, 10.85, 6.20, lw=0.9)
    for name, cx, subs in mods:
        line(ax, cx, 6.20, cx, 5.68, lw=0.9)
        box(ax, cx - 1.30, 4.98, 2.60, 0.70, name, fs=9.8, bold=True, rounded=True)
        y = 4.18
        for k, s in enumerate(subs):
            box(ax, cx - 1.30, y, 2.60, 0.56, s, fs=8.4, rounded=True, lw=0.9)
            top = 4.98 if k == 0 else y + 0.56 + 0.10
            line(ax, cx, top, cx, y + 0.56, lw=0.8)
            y -= 0.66
    save(fig, "图4-2_数据库实现功能模块图.png")


# ---------- 图 4-3 类案检索相似度计算流程图 ----------
def draw_search():
    fig, ax = new_canvas(9.4, 5.2, (0, 12.4), (0, 6.8))
    box(ax, 3.30, 5.92, 5.80, 0.68, "输入：罪名、条款号集合、案情关键词、用户编号",
        fs=9.0, rounded=True)
    line(ax, 6.20, 5.92, 6.20, 5.42, arrow=True)
    box(ax, 3.90, 4.74, 4.60, 0.68, "STRING_SPLIT 拆分条款与关键词集合",
        fs=9.2, rounded=True)
    line(ax, 6.20, 4.74, 6.20, 4.28, lw=0.9)
    line(ax, 1.95, 4.28, 10.45, 4.28, lw=0.9)
    scores = [
        ("罪名匹配", "相同得 40 分", 1.95),
        ("法条重合度", "命中比例 × 40 分", 6.20),
        ("关键词加权", "命中比例 × 20 分", 10.45),
    ]
    for name, rule, cx in scores:
        line(ax, cx, 4.28, cx, 3.82, arrow=True)
        box(ax, cx - 1.70, 2.98, 3.40, 0.84, name + "\n" + rule, fs=8.8, rounded=True)
        line(ax, cx, 2.98, cx, 2.52, lw=0.9)
    line(ax, 1.95, 2.52, 10.45, 2.52, lw=0.9)
    line(ax, 6.20, 2.52, 6.20, 2.10, arrow=True)
    box(ax, 3.90, 1.32, 4.60, 0.78, "汇总相似度，按总分降序返回前 10 条",
        fs=9.2, rounded=True)
    line(ax, 6.20, 1.32, 6.20, 0.90, arrow=True)
    box(ax, 3.90, 0.20, 4.60, 0.70, "写入 SearchLog 检索日志", fs=9.2, rounded=True)
    save(fig, "图4-3_类案检索相似度计算流程图.png")


# ---------- 图 4-4 案件状态流转与触发器作用图 ----------
def draw_status():
    fig, ax = new_canvas(9.4, 4.6, (0, 12.4), (0, 6.0))
    states = [("受理", 1.65), ("指派", 4.65), ("办理", 7.65), ("结案", 10.65)]
    for i, (st, cx) in enumerate(states):
        box(ax, cx - 1.05, 2.65, 2.10, 0.90, st, fs=11, bold=True, rounded=True, lw=1.2)
        if i < len(states) - 1:
            line(ax, cx + 1.05, 3.10, cx + 2.00, 3.10, arrow=True, lw=1.1)
    # 上方：状态流转一致性触发器
    box(ax, 2.30, 4.65, 7.80, 1.00,
        "trg_Progress_CaseStatus\n校验流转合法性，禁止跳级与回退，同步更新案件状态",
        fs=8.8, rounded=True)
    line(ax, 6.20, 4.65, 6.20, 3.55, arrow=True, ls="--", lw=0.9)
    # 下方：超期预警触发器
    box(ax, 2.30, 0.45, 7.80, 1.00,
        "trg_Case_OverdueAlert\n未结案且立案超过 90 天自动生成超期督办预警",
        fs=8.8, rounded=True)
    line(ax, 2.65, 2.65, 2.65, 1.45, arrow=True, ls="--", lw=0.9)
    line(ax, 7.65, 2.65, 7.65, 1.45, arrow=True, ls="--", lw=0.9)
    save(fig, "图4-4_案件状态流转与触发器作用图.png")


if __name__ == "__main__":
    draw_arch()
    draw_modules()
    draw_search()
    draw_status()
