# -*- coding: utf-8 -*-
"""
数据库关系图（乌鸦脚记法）—— 无穿表自动布线版
A* 网格寻路：所有表卡片为障碍，连线自动绕开表卡片走空白通道
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import heapq

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

tables = {
    "User":      {"pos": (0.03, 0.94), "fields": [("user_id","PK"),("username",""),("role_id","FK")]},
    "Role":      {"pos": (0.03, 0.66), "fields": [("role_id","PK"),("role_name","")]},
    "SearchLog": {"pos": (0.03, 0.40), "fields": [("log_id","PK"),("keyword",""),("user_id","FK")]},
    "LoginLog":  {"pos": (0.03, 0.16), "fields": [("log_id","PK"),("user_id","FK")]},

    "Case":      {"pos": (0.30, 0.94), "fields": [("case_id","PK"),("case_name",""),("court_id","FK"),("handler_id","FK")]},
    "Defendant": {"pos": (0.30, 0.62), "fields": [("defendant_id","PK"),("name",""),("case_id","FK")]},
    "Progress":  {"pos": (0.30, 0.38), "fields": [("record_id","PK"),("stage",""),("case_id","FK")]},
    "Alert":     {"pos": (0.30, 0.14), "fields": [("alert_id","PK"),("case_id","FK")]},

    "Crime":       {"pos": (0.57, 0.94), "fields": [("crime_id","PK"),("crime_name","")]},
    "Statute":     {"pos": (0.57, 0.70), "fields": [("statute_id","PK"),("law_name",""),("article_no","")]},
    "CaseCrime":   {"pos": (0.57, 0.44), "fields": [("case_id","PK"),("crime_id","PK")]},
    "CaseStatute": {"pos": (0.57, 0.18), "fields": [("case_id","PK"),("statute_id","PK")]},

    "Court":         {"pos": (0.84, 0.94), "fields": [("court_id","PK"),("court_name","")]},
    "Handler":       {"pos": (0.84, 0.70), "fields": [("handler_id","PK"),("name",""),("court_id","FK")]},
    "CrimeCategory": {"pos": (0.84, 0.44), "fields": [("category_id","PK"),("crime_id","FK")]},
    "SysConfig":     {"pos": (0.84, 0.18), "fields": [("config_id","PK"),("param_name","")]},
}

group_color = {
    "User":"#4f46e5","Role":"#4f46e5","SearchLog":"#4f46e5","LoginLog":"#4f46e5",
    "Case":"#ea580c","Defendant":"#ea580c","Progress":"#ea580c","Alert":"#ea580c",
    "Crime":"#059669","Statute":"#059669","CaseCrime":"#059669","CaseStatute":"#059669",
    "Court":"#9333ea","Handler":"#9333ea","CrimeCategory":"#9333ea","SysConfig":"#9333ea",
}

relations = [
    ("User",      "role_id",  "Role"),
    ("SearchLog", "user_id",  "User"),
    ("LoginLog",  "user_id",  "User"),
    ("Defendant", "case_id",  "Case"),
    ("Progress",  "case_id",  "Case"),
    ("Alert",     "case_id",  "Case"),
    ("Case",      "court_id", "Court"),
    ("Case",      "handler_id","Handler"),
    ("CaseCrime",   "case_id",  "Case"),
    ("CaseCrime",   "crime_id", "Crime"),
    ("CaseStatute", "case_id",  "Case"),
    ("CaseStatute", "statute_id","Statute"),
    ("Handler",       "court_id","Court"),
    ("CrimeCategory", "crime_id","Crime"),
]

TW, RH = 0.20, 0.027
XMIN, XMAX, YMIN, YMAX = 0.0, 1.20, 0.0, 1.07
STEP = 0.005
NX = int((XMAX - XMIN) / STEP) + 1
NY = int((YMAX - YMIN) / STEP) + 1

def geom(name):
    x, y = tables[name]["pos"]
    return x, y, RH * (len(tables[name]["fields"]) + 1)

def rect(name, pad=0.006):
    x, y, h = geom(name)
    return (x - pad, y - h - pad, x + TW + pad, y + pad)

def field_y(name, fname):
    x, y, h = geom(name)
    fields = tables[name]["fields"]
    idx = [i for i, (f, t) in enumerate(fields) if f == fname][0]
    return y - RH * (idx + 1) - RH / 2

obstacles = [rect(n) for n in tables]

def to_grid(x, y):
    return (int(round((x - XMIN) / STEP)), int(round((y - YMIN) / STEP)))

def to_xy(ix, iy):
    return (XMIN + ix * STEP, YMIN + iy * STEP)

cache = {}
def is_blocked(ix, iy):
    if ix < 0 or ix >= NX or iy < 0 or iy >= NY:
        return True
    k = (ix, iy)
    if k not in cache:
        x, y = to_xy(ix, iy)
        cache[k] = any(x1 <= x <= x2 and y1 <= y <= y2 for (x1, y1, x2, y2) in obstacles)
    return cache[k]

def astar(start, goal, used_edges):
    sx, sy = start
    gx, gy = goal
    h0 = lambda x, y: abs(x - gx) + abs(y - gy)
    openq = [(h0(sx, sy), 0, sx, sy)]
    came = {}
    gscore = {(sx, sy): 0}
    dirs = [(1,0),(-1,0),(0,1),(0,-1)]
    while openq:
        _, g, x, y = heapq.heappop(openq)
        if g > gscore.get((x, y), 1e9):
            continue
        if (x, y) == (gx, gy):
            path = [(x, y)]
            while (x, y) in came:
                x, y = came[(x, y)]
                path.append((x, y))
            return path[::-1]
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if is_blocked(nx, ny):
                continue
            prev = came.get((x, y))
            turn = 0.4 if (prev and (x - prev[0], y - prev[1]) != (dx, dy)) else 0
            overlap = used_edges.get((nx, ny), 0) * 0.15
            ng = g + 1 + turn + overlap
            if ng < gscore.get((nx, ny), 1e9):
                gscore[(nx, ny)] = ng
                came[(nx, ny)] = (x, y)
                heapq.heappush(openq, (ng + h0(nx, ny), ng, nx, ny))
    return None

def simplify(path):
    if len(path) <= 2:
        return path
    out = [path[0]]
    for i in range(1, len(path) - 1):
        a, b, c = path[i-1], path[i], path[i+1]
        if (b[0]-a[0], b[1]-a[1]) != (c[0]-b[0], c[1]-b[1]):
            out.append(b)
    out.append(path[-1])
    return out

fig, ax = plt.subplots(figsize=(26, 15))
ax.set_xlim(0, 1.20)
ax.set_ylim(0, 1.07)
ax.axis("off")
fig.patch.set_facecolor("#f8fafc")
ax.set_facecolor("#f8fafc")

used_edges = {}
for src, fk, dst in relations:
    sx, sy0, sh = geom(src)
    dx, dy0, dh = geom(dst)
    fy = field_y(src, fk)
    ty = dy0 - RH/2
    right = dx >= sx
    x_out = sx + TW + 0.009 if right else sx - 0.009
    x_in  = dx - 0.009 if right else dx + TW + 0.009
    x_edge = dx if right else dx + TW
    s = to_grid(x_out, fy)
    t = to_grid(x_in, ty)
    path = astar(s, t, used_edges)
    if path is None:
        print("寻路失败:", src, fk, dst)
        continue
    pts = [to_xy(ix, iy) for ix, iy in simplify(path)]
    # 把起终点以直角方式延伸到表边缘，箭头紧贴表卡片
    edge_out = (sx + TW if right else sx, fy)
    if abs(edge_out[0] - pts[0][0]) > 1e-9 and abs(edge_out[1] - pts[0][1]) > 1e-9:
        pts.insert(0, (edge_out[0], pts[0][1]))
    pts.insert(0, edge_out)
    edge_in = (x_edge, ty)
    if abs(edge_in[0] - pts[-1][0]) > 1e-9 and abs(edge_in[1] - pts[-1][1]) > 1e-9:
        pts.append((pts[-1][0], edge_in[1]))
    pts.append(edge_in)
    ax.plot([p[0] for p in pts], [p[1] for p in pts],
            color="#94a3b8", linewidth=1.1, zorder=3)
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>", color="#94a3b8", lw=1.2), zorder=4)
    for ix, iy in path:
        used_edges[(ix, iy)] = used_edges.get((ix, iy), 0) + 1

def draw_table(name):
    x, y, h = geom(name)
    ec = group_color[name]
    fields = tables[name]["fields"]
    ax.add_patch(FancyBboxPatch((x, y - h), TW, h,
                 boxstyle="round,pad=0.002,rounding_size=0.008",
                 facecolor="#ffffff", edgecolor=ec, linewidth=1.8, zorder=5))
    ax.add_patch(FancyBboxPatch((x, y - RH), TW, RH,
                 boxstyle="round,pad=0.002,rounding_size=0.008",
                 facecolor=ec, edgecolor=ec, linewidth=1.0, zorder=6))
    ax.text(x + TW/2, y - RH/2, name, ha="center", va="center",
            fontsize=10, fontweight="bold", color="#ffffff", zorder=7)
    for i, (fname, tag) in enumerate(fields):
        fy = y - RH * (i + 1) - RH/2
        ax.plot([x, x + TW], [y - RH*(i+1), y - RH*(i+1)],
                color="#e2e8f0", linewidth=0.7, zorder=5)
        color = "#dc2626" if tag == "PK" else ("#2563eb" if tag == "FK" else "#334155")
        weight = "bold" if tag == "PK" else "normal"
        ax.text(x + 0.015, fy, fname, ha="left", va="center",
                fontsize=8.5, fontweight=weight, color=color, zorder=7)

for name in tables:
    draw_table(name)

ax.text(0.60, 1.045, "法律案例管理与类案检索系统 · 数据库关系图",
        ha="center", va="center", fontsize=17, fontweight="bold",
        fontfamily="SimHei", color="#111111")
ax.text(0.60, 0.006, "红色加粗 = 主键　　蓝色 = 外键　　箭头 = 外键引用关系",
        ha="center", va="center", fontsize=10.5, color="#64748b")

out = r"D:\数据库系统\大项目\数据库关系图.png"
plt.savefig(out, dpi=160, bbox_inches="tight", facecolor="#f8fafc", pad_inches=0.3)
print("已保存:", out)
