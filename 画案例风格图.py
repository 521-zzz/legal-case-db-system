# -*- coding: utf-8 -*-
"""
按示例报告风格生成图：
1) 每个实体一张小尺寸「实体属性图」（矩形 + 椭圆，黑白线稿），共 10 张
2) 一张紧凑「数据库 E-R 图」（矩形实体 + 菱形联系 + 1/N/M 基数，黑白线稿）
图片本身不含图题，图题由 Word 在图片下方居中排版
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Polygon
import os, math

plt.rcParams["font.sans-serif"] = ["SimSun", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = r"D:\数据库系统\大项目\案例图"
os.makedirs(OUT, exist_ok=True)

# 实体属性定义（与 16 张表一致，中文属性名）
entity_attrs = {
    "用户":     ["用户ID", "用户名", "密码", "姓名", "电话", "邮箱", "角色ID"],
    "角色":     ["角色ID", "角色名", "权限描述"],
    "案件":     ["案件编号", "案名", "办理状态", "立案日期", "结案日期", "判决结果", "法院ID", "承办人ID"],
    "被告人":   ["被告人ID", "姓名", "性别", "年龄", "身份证号", "案件编号"],
    "罪名":     ["罪名ID", "罪名名称", "罪名描述"],
    "法条":     ["法条ID", "法律名称", "条款号", "条款内容"],
    "法院":     ["法院ID", "法院名称", "法院级别", "所属地区"],
    "承办人":   ["承办人ID", "姓名", "职务", "法院ID"],
    "办理记录": ["记录ID", "办理环节", "办理时间", "办理人", "备注", "案件编号"],
    "检索日志": ["日志ID", "检索关键词", "检索时间", "命中数", "用户ID"],
}

def draw_entity_attribute(name, attrs):
    """单实体属性图：矩形居中 + 左右椭圆属性，紧凑板块"""
    n = len(attrs)
    half = (n + 1) // 2
    left = attrs[:half]
    right = attrs[half:]
    fig, ax = plt.subplots(figsize=(7.2, max(2.2, 0.9 * max(len(left), len(right)))))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, max(3, 1.15 * max(len(left), len(right))))
    ax.axis("off")
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    H = max(3, 1.15 * max(len(left), len(right)))
    cy = H / 2
    EW, EH = 1.7, 0.62
    ARX, ARY = 0.85, 0.30

    # 实体矩形
    ax.add_patch(Rectangle((5 - EW/2, cy - EH/2), EW, EH,
                 facecolor="white", edgecolor="black", linewidth=1.0))
    ax.text(5, cy, name, ha="center", va="center", fontsize=12, fontfamily="SimSun")

    def place(items, side):
        m = len(items)
        gap = H / (m + 1)
        for i, attr in enumerate(items):
            y = gap * (i + 1)
            x = 2.6 if side == "left" else 7.4
            ax.add_patch(Ellipse((x, y), 2*ARX, 2*ARY,
                         facecolor="white", edgecolor="black", linewidth=0.9))
            ax.text(x, y, attr, ha="center", va="center", fontsize=10, fontfamily="SimSun")
            ex = 5 - EW/2 if side == "left" else 5 + EW/2
            ax.plot([ex, x + (ARX if side == "left" else -ARX)], [cy, y],
                    color="black", linewidth=0.8)

    place(left, "left")
    place(right, "right")

    path = os.path.join(OUT, f"属性图_{name}.png")
    plt.savefig(path, dpi=200, bbox_inches="tight", facecolor="white", pad_inches=0.18)
    plt.close(fig)
    return path

for ename, attrs in entity_attrs.items():
    draw_entity_attribute(ename, attrs)

# ============ 数据库 E-R 图（案例风格：中等紧凑板块） ============
entities = {
    "检索日志": (0.15, 0.92),
    "用户":     (0.15, 0.72),
    "角色":     (0.15, 0.48),
    "法院":     (0.15, 0.18),
    "罪名":     (0.45, 0.90),
    "案件":     (0.45, 0.58),
    "承办人":   (0.45, 0.18),
    "法条":     (0.76, 0.90),
    "被告人":   (0.76, 0.62),
    "办理记录": (0.76, 0.28),
}
relations = [
    ("产生", (0.15, 0.82),  "用户", "检索日志", "1", "N"),
    ("拥有", (0.15, 0.60),  "用户", "角色",     "N", "1"),
    ("触犯", (0.45, 0.74),  "案件", "罪名",     "M", "N"),
    ("依据", (0.605, 0.90), "罪名", "法条",     "M", "N"),
    ("涉及", (0.605, 0.60), "案件", "被告人",   "1", "N"),
    ("记录", (0.605, 0.43), "案件", "办理记录", "1", "N"),
    ("审理", (0.30, 0.38),  "案件", "法院",     "N", "1"),
    ("承办", (0.45, 0.38),  "案件", "承办人",   "1", "N"),
    ("任职", (0.30, 0.18),  "法院", "承办人",   "1", "N"),
]

EW, EH = 0.105, 0.045
RW, RH = 0.065, 0.038

def edge_point(cx, cy, tx, ty, w, h):
    dx, dy = tx - cx, ty - cy
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return cx, cy
    sx = (w/2)/abs(dx) if abs(dx) > 1e-9 else 1e9
    sy = (h/2)/abs(dy) if abs(dy) > 1e-9 else 1e9
    t = min(sx, sy)
    return cx + dx*t, cy + dy*t

fig, ax = plt.subplots(figsize=(7.5, 7.0))
ax.set_xlim(0.03, 0.88)
ax.set_ylim(0.06, 0.99)
ax.axis("off")
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

for name, (x, y) in entities.items():
    ax.add_patch(Rectangle((x - EW/2, y - EH/2), EW, EH,
                 facecolor="white", edgecolor="black", linewidth=1.0, zorder=5))
    ax.text(x, y, name, ha="center", va="center", fontsize=10.5, fontfamily="SimSun", zorder=6)

for label, (rx, ry), e1, e2, c1, c2 in relations:
    pts = [(rx - RW/2, ry), (rx, ry + RH/2), (rx + RW/2, ry), (rx, ry - RH/2)]
    ax.add_patch(Polygon(pts, closed=True, facecolor="white",
                 edgecolor="black", linewidth=1.0, zorder=5))
    ax.text(rx, ry, label, ha="center", va="center", fontsize=9.5, fontfamily="SimSun", zorder=6)
    for ename, card in ((e1, c1), (e2, c2)):
        ex, ey = entities[ename]
        px, py = edge_point(rx, ry, ex, ey, RW, RH)
        qx, qy = edge_point(ex, ey, rx, ry, EW, EH)
        ax.plot([px, qx], [py, qy], color="black", linewidth=0.9, zorder=3)
        lx = qx + (px - qx) * 0.34
        ly = qy + (py - qy) * 0.34
        ax.text(lx, ly, card, ha="center", va="center", fontsize=9.5,
                fontfamily="Times New Roman", color="black", zorder=7,
                bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"))

er_path = os.path.join(OUT, "数据库ER图.png")
plt.savefig(er_path, dpi=200, bbox_inches="tight", facecolor="white", pad_inches=0.2)
plt.close(fig)
print("已生成:", er_path)
print("属性图:", len(entity_attrs), "张")
