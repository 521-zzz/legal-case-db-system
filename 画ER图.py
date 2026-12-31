# -*- coding: utf-8 -*-
"""
法律案例管理与类案检索系统 —— 概念结构设计 E-R 图（美化终版 v2）
布局：关联实体相邻，关系线全部短直连，不穿屏
  顶行：检索日志 - 用户 - 角色        被告人
  中行：法院     - 案件 - 办理记录
  底行：承办人   - 罪名 - 法条
实体：圆角卡片 + 投影，按业务域配色；属性：椭圆胶囊，主码红下划线；联系：菱形 + 基数
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Ellipse
import math

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

# ================= 数据 =================
entities = {
    "用户":     {"pk": ["用户ID"],    "attrs": ["用户名", "密码", "姓名", "联系方式", "角色ID"]},
    "角色":     {"pk": ["角色ID"],    "attrs": ["角色名", "权限描述"]},
    "案件":     {"pk": ["案件编号"],  "attrs": ["案名", "立案日期", "结案日期", "审判结果", "办理状态", "法院ID", "承办人ID"]},
    "被告人":   {"pk": ["被告人ID"],  "attrs": ["姓名", "性别", "年龄", "身份证号", "案件编号"]},
    "罪名":     {"pk": ["罪名ID"],    "attrs": ["罪名名称", "罪名描述"]},
    "法条":     {"pk": ["法条ID"],    "attrs": ["法律名称", "条款号", "条款内容"]},
    "法院":     {"pk": ["法院ID"],    "attrs": ["法院名称", "法院级别", "所属地区"]},
    "承办人":   {"pk": ["承办人ID"],  "attrs": ["姓名", "职务", "法院ID"]},
    "办理记录": {"pk": ["记录ID"],    "attrs": ["办理环节", "办理时间", "办理人", "备注", "案件编号"]},
    "检索日志": {"pk": ["日志ID"],    "attrs": ["检索关键词", "检索时间", "命中数", "用户ID"]},
}

entity_pos = {
    "检索日志": (0.12, 0.85),
    "用户":     (0.40, 0.85),
    "角色":     (0.68, 0.85),
    "被告人":   (0.94, 0.85),
    "法院":     (0.12, 0.50),
    "案件":     (0.40, 0.50),
    "办理记录": (0.68, 0.50),
    "承办人":   (0.12, 0.15),
    "罪名":     (0.40, 0.15),
    "法条":     (0.68, 0.15),
}

# 每个实体的属性摆放角度（度），已避开关系线出射方向
attr_angles = {
    "用户":     [90, 60, 120, 270, 240, 300],        # 关系: 0°(拥有) 180°(产生)
    "角色":     [90, 210, 330],                       # 关系: 180°(拥有)
    "检索日志": [90, 150, 210, 270, 330],             # 关系: 0°(产生)
    "被告人":   [120, 180, 240, 300, 0, 60],          # 关系: ~213°(涉及)
    "法院":     [45, 135, 225, 315],                  # 关系: 0°(审理) 270°(任职)
    "案件":     [60, 95, 125, 155, 210, 250, 300, 335], # 关系: 180°/270°/~231°/0°/~33°
    "罪名":     [150, 210, 270],                      # 关系: 90°(触犯) 0°(依据)
    "法条":     [45, 90, 270, 315],                   # 关系: 180°(依据)
    "承办人":   [180, 240, 300, 0],                   # 关系: ~51°(承办) 90°(任职)
    "办理记录": [45, 90, 135, 225, 270, 315],         # 关系: 180°(记录)
}

# 业务域配色
domain_style = {
    "用户":     {"fill": "#eef2ff", "edge": "#4f46e5", "text": "#3730a3"},
    "角色":     {"fill": "#eef2ff", "edge": "#4f46e5", "text": "#3730a3"},
    "检索日志": {"fill": "#eef2ff", "edge": "#4f46e5", "text": "#3730a3"},
    "案件":     {"fill": "#fff7ed", "edge": "#ea580c", "text": "#9a3412"},
    "被告人":   {"fill": "#fff7ed", "edge": "#ea580c", "text": "#9a3412"},
    "办理记录": {"fill": "#fff7ed", "edge": "#ea580c", "text": "#9a3412"},
    "罪名":     {"fill": "#ecfdf5", "edge": "#059669", "text": "#065f46"},
    "法条":     {"fill": "#ecfdf5", "edge": "#059669", "text": "#065f46"},
    "法院":     {"fill": "#faf5ff", "edge": "#9333ea", "text": "#6b21a8"},
    "承办人":   {"fill": "#faf5ff", "edge": "#9333ea", "text": "#6b21a8"},
}

# 联系：名称 / 菱形中心 / 端点1 / 端点2 / 基数1 / 基数2
relations = [
    ("产生", (0.26, 0.85),  "用户", "检索日志", "1", "N"),
    ("拥有", (0.54, 0.85),  "用户", "角色",     "N", "1"),
    ("审理", (0.26, 0.50),  "案件", "法院",     "N", "1"),
    ("触犯", (0.40, 0.325), "案件", "罪名",     "M", "N"),
    ("记录", (0.54, 0.50),  "案件", "办理记录", "1", "N"),
    ("承办", (0.26, 0.325), "案件", "承办人",   "1", "N"),
    ("涉及", (0.67, 0.675), "案件", "被告人",   "1", "N"),
    ("任职", (0.12, 0.325), "承办人", "法院",   "N", "1"),
    ("依据", (0.54, 0.15),  "罪名", "法条",     "M", "N"),
]

# ================= 画布 =================
fig, ax = plt.subplots(figsize=(30, 21))
ax.set_xlim(-0.05, 1.10)
ax.set_ylim(-0.06, 1.06)
ax.axis("off")
fig.patch.set_facecolor("#fbfcfe")
ax.set_facecolor("#fbfcfe")

ENTITY_W = 0.056
ENTITY_H = 0.036
ATTR_RX = 0.037
ATTR_RY = 0.019
ATTR_DIST = 0.098


def draw_entity(name, x, y):
    st = domain_style[name]
    sh = FancyBboxPatch((x - ENTITY_W/2 + 0.004, y - ENTITY_H/2 - 0.006), ENTITY_W, ENTITY_H,
                        boxstyle="round,pad=0.004,rounding_size=0.012",
                        facecolor="#00000018", edgecolor="none", zorder=5)
    ax.add_patch(sh)
    box = FancyBboxPatch((x - ENTITY_W/2, y - ENTITY_H/2), ENTITY_W, ENTITY_H,
                         boxstyle="round,pad=0.004,rounding_size=0.012",
                         facecolor=st["fill"], edgecolor=st["edge"], linewidth=2.2, zorder=6)
    ax.add_patch(box)
    ax.text(x, y, name, ha="center", va="center", fontsize=13,
            fontweight="bold", color=st["text"], zorder=7)


def draw_attr(name, x, y, is_pk=False):
    if is_pk:
        fc, ec, tc = "#fef2f2", "#ef4444", "#b91c1c"
    else:
        fc, ec, tc = "#ffffff", "#94a3b8", "#334155"
    ax.add_patch(Ellipse((x, y), 2*ATTR_RX, 2*ATTR_RY,
                 facecolor=fc, edgecolor=ec, linewidth=1.2, zorder=5))
    ax.text(x, y + 0.001, name, ha="center", va="center",
            fontsize=8.5, color=tc, zorder=6)


# ---- 属性连线 + 属性 ----
for ename, (ex, ey) in entity_pos.items():
    info = entities[ename]
    all_attrs = info["pk"] + info["attrs"]
    angs = [math.radians(a) for a in attr_angles[ename]]
    for i, attr in enumerate(all_attrs):
        a = angs[i]
        axp = ex + ATTR_DIST * math.cos(a)
        ayp = ey + ATTR_DIST * math.sin(a)
        sx = ex + (ENTITY_W / 2 + 0.004) * math.cos(a)
        sy = ey + (ENTITY_H / 2 + 0.004) * math.sin(a)
        tx = axp - ATTR_RX * math.cos(a)
        ty = ayp - ATTR_RY * math.sin(a)
        ax.plot([sx, tx], [sy, ty], color="#94a3b8", linewidth=1.1, zorder=3)
        draw_attr(attr, axp, ayp, attr in info["pk"])

# ---- 实体 ----
for ename, (ex, ey) in entity_pos.items():
    draw_entity(ename, ex, ey)


# ---- 联系菱形 + 连线 + 基数 ----
def draw_relation(label, rx, ry, e1, e2, c1, c2):
    pts = [[rx - 0.034, ry], [rx, ry + 0.026], [rx + 0.034, ry], [rx, ry - 0.026]]
    sh = [[px + 0.004, py - 0.005] for px, py in pts]
    ax.add_patch(Polygon(sh, closed=True, facecolor="#00000018", edgecolor="none", zorder=5))
    ax.add_patch(Polygon(pts, closed=True, facecolor="#fffbeb",
                 edgecolor="#d97706", linewidth=1.8, zorder=6))
    ax.text(rx, ry, label, ha="center", va="center",
            fontsize=10, fontweight="bold", color="#b45309", zorder=7)
    for e, card in ((e1, c1), (e2, c2)):
        ex, ey = entity_pos[e]
        dx, dy = ex - rx, ey - ry
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        sx, sy = rx + ux * 0.038, ry + uy * 0.030
        tx = ex - ux * (ENTITY_W / 2 + 0.004)
        ty = ey - uy * (ENTITY_H / 2 + 0.004)
        ax.plot([sx, tx], [sy, ty], color="#d97706", linewidth=1.6, zorder=4)
        lx, ly = tx - ux * 0.020, ty - uy * 0.020
        ax.text(lx, ly, card, ha="center", va="center", fontsize=11,
                fontweight="bold", color="#b45309", zorder=8,
                bbox=dict(boxstyle="circle,pad=0.15", fc="#fffbeb", ec="none"))


for label, (rx, ry), e1, e2, c1, c2 in relations:
    draw_relation(label, rx, ry, e1, e2, c1, c2)

# ================= 标题与图例 =================
ax.text(0.525, 1.017, "法律案例管理与类案检索系统 · 概念结构设计 E-R 图",
        ha="center", va="center", fontsize=21, fontweight="bold",
        fontfamily="SimHei", color="#111111", zorder=7)

ly = -0.035
items = [
    ("#eef2ff", "#4f46e5", "实体（圆角矩形）"),
    ("#ffffff", "#94a3b8", "属性（椭圆）"),
    ("#fef2f2", "#ef4444", "主码（红色标识）"),
    ("#fffbeb", "#d97706", "联系（菱形）"),
]
xs = [0.27, 0.43, 0.59, 0.77]
for (fc, ec, txt), x in zip(items, xs):
    ax.add_patch(FancyBboxPatch((x - 0.012, ly - 0.008), 0.024, 0.016,
                 boxstyle="round,pad=0.002,rounding_size=0.004",
                 facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=6))
    ax.text(x + 0.018, ly, txt, ha="left", va="center",
            fontsize=10.5, color="#475569", zorder=6)

out = r"D:\数据库系统\大项目\ER图.png"
plt.savefig(out, dpi=160, bbox_inches="tight", facecolor="#fbfcfe", pad_inches=0.35)
print("已保存:", out)
