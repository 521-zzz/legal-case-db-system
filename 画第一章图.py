# -*- coding: utf-8 -*-
"""
按示例报告风格生成第 1 章需求分析所需的小板块黑白线稿图：
- 功能模块分解图
- 4 张用例图（案例管理 / 类案检索 / 统计分析 / 权限管理）
- 顶层数据流图、一层数据流图
图片本身不含图题，图题由 Word 在下方居中排版
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Circle, FancyBboxPatch
import os

plt.rcParams["font.sans-serif"] = ["SimSun", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = r"D:\数据库系统\大项目\案例图"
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


def rect(ax, x, y, w, h, text, fs=10, bold=False):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor=BLACK, linewidth=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold" if bold else "normal")


def ellipse(ax, x, y, w, h, text, fs=9.5):
    ax.add_patch(Ellipse((x, y), w, h, fill=False, edgecolor=BLACK, linewidth=1.0))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs)


def line(ax, x1, y1, x2, y2, ls="-", lw=1.0, arrow=False):
    ax.plot([x1, x2], [y1, y2], color=BLACK, linestyle=ls, linewidth=lw, zorder=1)
    if arrow:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=BLACK, lw=lw,
                                    linestyle=ls, shrinkA=0, shrinkB=0), zorder=2)


def actor(ax, x, y, label, fs=10):
    """UML 小人：头 + 身 + 两臂 + 两腿"""
    ax.add_patch(Circle((x, y + 1.05), 0.24, fill=False, edgecolor=BLACK, linewidth=1.1))
    line(ax, x, y + 0.81, x, y + 0.10, lw=1.1)
    line(ax, x - 0.38, y + 0.55, x + 0.38, y + 0.55, lw=1.1)
    line(ax, x, y + 0.10, x - 0.35, y - 0.40, lw=1.1)
    line(ax, x, y + 0.10, x + 0.35, y - 0.40, lw=1.1)
    ax.text(x, y - 0.68, label, ha="center", va="center", fontsize=fs)


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=220, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    print("生成:", name)


# ---------- 图 1.1 功能模块分解图 ----------
def draw_module_tree():
    fig, ax = new_canvas(8.6, 5.8, (0, 12), (0, 8.2))
    rect(ax, 4.1, 7.0, 3.8, 0.85, "法律案例管理与类案检索系统", fs=10.5, bold=True)
    mods = [
        ("案例管理", 1.0, ["案件录入", "被告人管理", "办理流转", "超期预警"]),
        ("类案检索", 4.0, ["罪名匹配", "法条关联", "相似度计算", "检索日志"]),
        ("统计分析", 7.0, ["案件量统计", "裁判结果分析", "审理周期分析"]),
        ("权限管理", 10.0, ["用户登录", "角色分配", "日志审计"]),
    ]
    for name, cx, subs in mods:
        rect(ax, cx - 1.0, 5.3, 2.0, 0.7, name, fs=9.5, bold=True)
        line(ax, 6.0, 7.0, 6.0, 6.55, lw=0.9)
        line(ax, cx, 6.55, cx, 6.0, lw=0.9)
        line(ax, min(6.0, cx), 6.55, max(6.0, cx), 6.55, lw=0.9)
        for k, s in enumerate(subs):
            sy = 4.4 - k * 0.95
            rect(ax, cx - 0.95, sy, 1.9, 0.62, s, fs=8.8)
            top = 5.3 if k == 0 else (4.4 - (k - 1) * 0.95)
            line(ax, cx, top, cx, sy + 0.62, lw=0.8)
    save(fig, "功能模块分解图.png")


# ---------- 用例图 1：案例管理 ----------
def draw_uc_case():
    fig, ax = new_canvas(7.0, 3.6, (0, 10), (0, 5.2))
    actor(ax, 1.3, 2.1, "录入员 / 法官")
    ellipse(ax, 4.0, 3.7, 2.6, 0.85, "案件信息录入", fs=9.5)
    ellipse(ax, 4.0, 2.2, 2.6, 0.85, "办理状态流转", fs=9.5)
    ellipse(ax, 4.0, 0.7, 2.6, 0.85, "被告人信息维护", fs=9.5)
    ellipse(ax, 7.9, 3.7, 3.0, 0.85, "关联罪名与法条", fs=9.5)
    ellipse(ax, 7.9, 1.4, 3.0, 0.85, "超期预警处理", fs=9.5)
    for cy in (3.7, 2.2, 0.7):
        line(ax, 1.85, 2.5, 2.7, cy, lw=0.9)
    line(ax, 5.3, 3.7, 6.4, 3.7, ls="--", lw=0.9, arrow=True)
    ax.text(5.85, 3.92, "<<include>>", fontsize=8, ha="center")
    line(ax, 5.3, 2.2, 6.4, 1.4, ls="--", lw=0.9, arrow=True)
    ax.text(6.15, 2.22, "<<extend>>", fontsize=8, ha="center")
    save(fig, "用例图_案例管理.png")


# ---------- 用例图 2：类案检索 ----------
def draw_uc_search():
    fig, ax = new_canvas(7.0, 3.4, (0, 10), (0, 4.8))
    actor(ax, 1.3, 2.0, "法官 / 律师")
    ellipse(ax, 4.2, 2.4, 2.6, 0.9, "类案检索", fs=9.5)
    ellipse(ax, 8.0, 3.6, 3.0, 0.85, "相似度计算", fs=9.5)
    ellipse(ax, 8.0, 2.1, 3.0, 0.85, "法条关联查询", fs=9.5)
    ellipse(ax, 8.0, 0.6, 3.0, 0.85, "导出检索结果", fs=9.5)
    line(ax, 1.85, 2.35, 2.9, 2.4, lw=0.9)
    for ty in (3.6, 2.1):
        line(ax, 5.5, 2.4, 6.5, ty, ls="--", lw=0.9, arrow=True)
    ax.text(6.1, 3.25, "<<include>>", fontsize=8, ha="center")
    line(ax, 5.5, 2.4, 6.5, 0.6, ls="--", lw=0.9, arrow=True)
    ax.text(6.0, 1.25, "<<extend>>", fontsize=8, ha="center")
    save(fig, "用例图_类案检索.png")


# ---------- 用例图 3：统计分析 ----------
def draw_uc_stat():
    fig, ax = new_canvas(7.0, 3.2, (0, 10), (0, 4.4))
    actor(ax, 1.3, 1.9, "管理员 / 法官")
    ellipse(ax, 4.2, 2.8, 2.8, 0.85, "案件多维统计", fs=9.5)
    ellipse(ax, 4.2, 1.2, 2.8, 0.85, "裁判趋势分析", fs=9.5)
    ellipse(ax, 8.2, 2.0, 3.0, 0.85, "生成统计报表", fs=9.5)
    line(ax, 1.85, 2.2, 2.8, 2.8, lw=0.9)
    line(ax, 1.85, 2.2, 2.8, 1.2, lw=0.9)
    line(ax, 5.6, 2.8, 6.7, 2.0, ls="--", lw=0.9, arrow=True)
    line(ax, 5.6, 1.2, 6.7, 2.0, ls="--", lw=0.9, arrow=True)
    ax.text(6.15, 2.6, "<<include>>", fontsize=8, ha="center")
    save(fig, "用例图_统计分析.png")


# ---------- 用例图 4：权限管理 ----------
def draw_uc_auth():
    fig, ax = new_canvas(7.0, 3.4, (0, 10), (0, 4.8))
    actor(ax, 1.3, 2.0, "系统管理员")
    ellipse(ax, 4.2, 3.5, 2.6, 0.85, "用户账号管理", fs=9.5)
    ellipse(ax, 4.2, 2.0, 2.6, 0.85, "角色权限分配", fs=9.5)
    ellipse(ax, 4.2, 0.5, 2.6, 0.85, "登录与操作审计", fs=9.5)
    ellipse(ax, 8.1, 3.5, 3.0, 0.85, "登录身份验证", fs=9.5)
    for cy in (3.5, 2.0, 0.5):
        line(ax, 1.85, 2.35, 2.9, cy, lw=0.9)
    line(ax, 5.5, 3.5, 6.6, 3.5, ls="--", lw=0.9, arrow=True)
    ax.text(6.05, 3.72, "<<include>>", fontsize=8, ha="center")
    save(fig, "用例图_权限管理.png")


# ---------- 数据存储符号 ----------
def datastore(ax, x, y, w, h, text, fs=9):
    ax.plot([x, x + w], [y + h, y + h], color=BLACK, lw=1.1)
    ax.plot([x, x + w], [y, y], color=BLACK, lw=1.1)
    ax.plot([x, x], [y, y + h], color=BLACK, lw=1.1)
    ax.plot([x + 0.18, x + 0.18], [y, y + h], color=BLACK, lw=0.9)
    ax.text(x + w / 2 + 0.08, y + h / 2, text, ha="center", va="center", fontsize=fs)


# ---------- 图 1.6 顶层数据流图 ----------
def draw_dfd_top():
    fig, ax = new_canvas(8.6, 4.0, (0, 13), (0, 6))
    rect(ax, 0.4, 4.2, 2.1, 0.95, "系统用户", fs=10)
    rect(ax, 0.4, 0.9, 2.1, 0.95, "系统管理员", fs=10)
    rect(ax, 5.0, 2.4, 3.0, 1.5, "法律案例管理\n与类案检索系统", fs=10.5, bold=True)
    datastore(ax, 10.2, 4.5, 2.4, 0.85, "D1 案件数据库", fs=9)
    datastore(ax, 10.2, 2.6, 2.4, 0.85, "D2 法条罪名库", fs=9)
    datastore(ax, 10.2, 0.7, 2.4, 0.85, "D3 日志统计库", fs=9)
    line(ax, 2.5, 4.65, 5.0, 3.55, lw=1.0, arrow=True)
    ax.text(3.75, 4.45, "检索请求 / 案件数据", fontsize=8.5, ha="center")
    line(ax, 2.5, 1.35, 5.0, 2.75, lw=1.0, arrow=True)
    ax.text(3.75, 1.30, "管理指令 / 统计报表", fontsize=8.5, ha="center")
    line(ax, 8.0, 3.5, 10.2, 4.92, lw=0.9, arrow=True)
    line(ax, 8.0, 3.15, 10.2, 3.02, lw=0.9, arrow=True)
    line(ax, 8.0, 2.8, 10.2, 1.12, lw=0.9, arrow=True)
    save(fig, "数据流图_顶层.png")


# ---------- 图 1.7 一层数据流图 ----------
def draw_dfd_level1():
    fig, ax = new_canvas(9.4, 5.0, (0, 14), (0, 7.5))
    rect(ax, 0.2, 5.5, 1.9, 0.9, "法官 / 律师", fs=9.5)
    rect(ax, 0.2, 1.0, 1.9, 0.9, "系统管理员", fs=9.5)
    procs = [
        ("1.1\n案例管理", 3.5, 5.6),
        ("1.2\n类案检索", 3.5, 3.3),
        ("1.3\n统计与权限", 3.5, 1.0),
    ]
    for text, x, y in procs:
        ax.add_patch(FancyBboxPatch((x, y), 2.0, 1.0,
                     boxstyle="round,pad=0.05,rounding_size=0.12",
                     fill=False, edgecolor=BLACK, linewidth=1.0))
        ax.text(x + 1.0, y + 0.5, text, ha="center", va="center", fontsize=9.5)
    stores = [
        ("D1 案件信息表", 8.6, 5.9),
        ("D2 罪名法条表", 8.6, 4.2),
        ("D3 案件关联表", 8.6, 2.5),
        ("D4 系统与检索日志表", 8.6, 0.8),
    ]
    for text, x, y in stores:
        datastore(ax, x, y, 4.4, 0.85, text, fs=9)
    line(ax, 2.1, 5.95, 3.5, 6.1, lw=0.9, arrow=True)
    line(ax, 2.1, 5.65, 3.5, 3.9, lw=0.9, arrow=True)
    line(ax, 2.1, 1.45, 3.5, 1.5, lw=0.9, arrow=True)
    line(ax, 5.5, 6.1, 8.6, 6.3, lw=0.9, arrow=True)
    line(ax, 5.5, 5.9, 8.6, 4.6, lw=0.9, arrow=True)
    line(ax, 5.5, 4.0, 8.6, 4.55, lw=0.9, arrow=True)
    line(ax, 5.5, 3.7, 8.6, 2.9, lw=0.9, arrow=True)
    line(ax, 5.5, 3.6, 8.6, 1.5, lw=0.9, arrow=True)
    line(ax, 5.5, 1.6, 8.6, 1.25, lw=0.9, arrow=True)
    save(fig, "数据流图_一层.png")


if __name__ == "__main__":
    draw_module_tree()
    draw_uc_case()
    draw_uc_search()
    draw_uc_stat()
    draw_uc_auth()
    draw_dfd_top()
    draw_dfd_level1()
