# -*- coding: utf-8 -*-
"""基于 main 中 网页展示/ 目录创建 gh-pages 分支并启用 GitHub Pages。"""
import json, subprocess, urllib.request, urllib.error

OWNER, REPO, API = "521-zzz", "legal-case-db-system", "https://api.github.com"
raw = subprocess.check_output(["git", "credential", "fill"], input=b"protocol=https\nhost=github.com\n\n")
TOK = dict(l.split("=", 1) for l in raw.decode().splitlines() if "=" in l)["password"]


def api(method, path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + TOK,
                                          "Accept": "application/vnd.github+json",
                                          "User-Agent": "workbuddy-pages",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError("%s %s -> %s %s" % (method, path, e.code, e.read().decode()[:400]))


ref = api("GET", "/repos/%s/%s/git/ref/heads/main" % (OWNER, REPO))
main_head = ref["object"]["sha"]
commit = api("GET", "/repos/%s/%s/git/commits/%s" % (OWNER, REPO, main_head))
tree = api("GET", "/repos/%s/%s/git/trees/%s?recursive=1" % (OWNER, REPO, commit["tree"]["sha"]))

try:
    gh_ref = api("GET", "/repos/%s/%s/git/ref/heads/gh-pages" % (OWNER, REPO))
    head = gh_ref["object"]["sha"]   # 增量提交必须接续 gh-pages 自身历史，否则非 fast-forward
except RuntimeError as e:
    if "404" not in str(e):
        raise
    head = main_head

entries = []
for e in tree["tree"]:
    if e["type"] == "blob" and e["path"].startswith("网页展示/"):
        entries.append({"path": e["path"][len("网页展示/"):], "mode": "100644",
                        "type": "blob", "sha": e["sha"]})
print("site files:", len(entries))

t = api("POST", "/repos/%s/%s/git/trees" % (OWNER, REPO), {"tree": entries})
c = api("POST", "/repos/%s/%s/git/commits" % (OWNER, REPO),
        {"message": "GitHub Pages: 公开演示网页", "tree": t["sha"], "parents": [head]})
if head == main_head:
    try:
        api("POST", "/repos/%s/%s/git/refs" % (OWNER, REPO),
            {"ref": "refs/heads/gh-pages", "sha": c["sha"]})
        print("gh-pages branch created")
    except RuntimeError as e:
        if "422" in str(e):
            api("PATCH", "/repos/%s/%s/git/refs/heads/gh-pages" % (OWNER, REPO), {"sha": c["sha"]})
            print("gh-pages branch updated")
        else:
            raise
else:
    api("PATCH", "/repos/%s/%s/git/refs/heads/gh-pages" % (OWNER, REPO), {"sha": c["sha"]})
    print("gh-pages branch updated")

try:
    req = urllib.request.Request(API + "/repos/%s/%s/pages" % (OWNER, REPO),
                                 data=json.dumps({"source": {"branch": "gh-pages", "path": "/"}}).encode(),
                                 method="PUT",
                                 headers={"Authorization": "Bearer " + TOK,
                                          "Accept": "application/vnd.github+json",
                                          "User-Agent": "workbuddy-pages",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read().decode()
    p = json.loads(body) if body.strip() else api("GET", "/repos/%s/%s/pages" % (OWNER, REPO))
    print("Pages enabled:", p.get("html_url"), "status:", p.get("status"))
except RuntimeError as e:
    print("Pages enable note:", e)
