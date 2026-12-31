# -*- coding: utf-8 -*-
"""通过 GitHub Data API 将当前目录已暂存的成果推送到远端（含二进制文件）。"""
import os, base64, json, subprocess, urllib.request, urllib.error

OWNER = "521-zzz"
REPO = "legal-case-db-system"
BRANCH = "main"
API = "https://api.github.com"

raw = subprocess.check_output(["git", "credential", "fill"], input=b"protocol=https\nhost=github.com\n\n")
TOK = dict(l.split("=", 1) for l in raw.decode().splitlines() if "=" in l)["password"]
BASE = os.path.dirname(os.path.abspath(__file__))


def api(method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + TOK,
                                          "Accept": "application/vnd.github+json",
                                          "User-Agent": "workbuddy-push",
                                          "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504) and attempt < 2:
                continue
            raise RuntimeError("%s %s -> %s %s" % (method, path, e.code, e.read().decode()[:400]))
    raise RuntimeError("retry failed")


def tracked_files():
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=BASE)
    return [p.decode("utf-8") for p in out.split(b"\0") if p]


files = tracked_files()
print("tracked files:", len(files))

# 获取远端分支头；空仓库需先用 Contents API 建立首个提交
try:
    ref = api("GET", "/repos/%s/%s/git/ref/heads/%s" % (OWNER, REPO, BRANCH))
except RuntimeError as e:
    if "404" not in str(e) and "409" not in str(e):
        raise
    readme = base64.b64encode(open(os.path.join(BASE, "README.md"), "rb").read()).decode("ascii")
    api("PUT", "/repos/%s/%s/contents/README.md" % (OWNER, REPO),
        {"message": "init README", "content": readme})
    print("empty repo -> bootstrapped with README.md")
    ref = api("GET", "/repos/%s/%s/git/ref/heads/%s" % (OWNER, REPO, BRANCH))

head = ref["object"]["sha"]
commit = api("GET", "/repos/%s/%s/git/commits/%s" % (OWNER, REPO, head))
base_tree = commit["tree"]["sha"]
print("head:", head, "base_tree:", base_tree)

tree = []
for i, path in enumerate(files, 1):
    full = os.path.join(BASE, path)
    with open(full, "rb") as fp:
        content = base64.b64encode(fp.read()).decode("ascii")
    blob = api("POST", "/repos/%s/%s/git/blobs" % (OWNER, REPO),
               {"content": content, "encoding": "base64"})
    tree.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    if i % 25 == 0 or i == len(files):
        print("blobs", i, "/", len(files))

t = api("POST", "/repos/%s/%s/git/trees" % (OWNER, REPO),
        {"base_tree": base_tree, "tree": tree})
c = api("POST", "/repos/%s/%s/git/commits" % (OWNER, REPO),
        {"message": "法律案例管理与类案检索系统：完整报告、SQL 脚本、应用端与截图",
         "tree": t["sha"], "parents": [head]})
api("PATCH", "/repos/%s/%s/git/refs/heads/%s" % (OWNER, REPO, BRANCH), {"sha": c["sha"]})
print("PUSHED commit", c["sha"], "->", "https://github.com/%s/%s" % (OWNER, REPO))
