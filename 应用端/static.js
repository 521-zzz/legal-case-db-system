/* 公开只读演示页：模拟登录、退出与角色可见范围控制（数据快照来自 LegalCaseDB 实跑结果） */
(function () {
  var ACCTS = {
    admin:    { name: "张宗正", role: "系统管理员", pw: "Admin@123" },
    judge01:  { name: "李明",   role: "法官",       pw: "Judge@123" },
    judge02:  { name: "王强",   role: "法官",       pw: "Judge@123" },
    judge03:  { name: "陈静",   role: "法官",       pw: "Judge@123" },
    lawyer01: { name: "王芳",   role: "律师",       pw: "Law@123" },
    clerk01:  { name: "赵磊",   role: "录入员",     pw: "Clerk@123" }
  };
  var LOGIN = "login.html";
  function getUser() {
    try { return JSON.parse(sessionStorage.getItem("lcUser") || "null"); } catch (e) { return null; }
  }
  function setUser(u) { sessionStorage.setItem("lcUser", JSON.stringify(u)); }
  function logout() { sessionStorage.removeItem("lcUser"); location.href = LOGIN; }
  window.logout = logout;

  if (document.body.classList.contains("login-body")) {
    var form = document.querySelector("form");
    if (form) form.addEventListener("submit", function (e) {
      e.preventDefault();
      var un = document.getElementById("u").value.trim();
      var pw = document.getElementById("p").value.trim();
      var a = ACCTS[un];
      if (a && a.pw === pw) {
        setUser({ username: un, name: a.name, role: a.role });
        location.href = "dashboard.html";
      } else {
        var sub = document.querySelector(".login-right .sub");
        if (sub) sub.textContent = "账号或密码错误，请重新输入";
      }
    });
    return;
  }

  // 支持 ?user=admin / judge01 等参数直接以指定角色进入（便于演示与截图）
  var qm = /[?&]user=([a-z0-9]+)/.exec(location.search);
  if (qm && ACCTS[qm[1]]) {
    setUser({ username: qm[1], name: ACCTS[qm[1]].name, role: ACCTS[qm[1]].role });
  }
  var u = getUser();
  if (!u) { location.href = LOGIN; return; }

  var role = document.getElementById("curRole"), name = document.getElementById("curName"),
      av = document.getElementById("curAvatar");
  if (role) role.textContent = u.role;
  if (name) name.textContent = u.name;
  if (av) av.textContent = u.name[0];
  var lo = document.getElementById("logoutLink");
  if (lo) { lo.href = LOGIN; lo.onclick = function (e) { e.preventDefault(); logout(); }; }

  var adminLinks = document.querySelectorAll(".admin-only");
  for (var i = 0; i < adminLinks.length; i++)
    adminLinks[i].style.display = u.role === "系统管理员" ? "" : "none";
  var ao = document.getElementById("adminOnly");
  if (ao && u.role !== "系统管理员") {
    ao.innerHTML = '<div class="card"><div class="card-t">仅系统管理员可查看账号权限管理</div>'
      + '<div class="notice-d" style="margin-top:10px">当前身份：' + u.name + '（' + u.role + '），如需调整账号请联系系统管理员。</div></div>';
  }

  function visible(el) {
    if (u.role === "系统管理员") return true;
    var st = el.getAttribute("data-status") || "";
    var hd = el.getAttribute("data-handler") || "";
    if (st === "结案") return true;
    if (u.role === "律师") return false;
    if (u.role === "法官") return hd === u.name;
    return true;
  }
  var rows = document.querySelectorAll("tbody tr[data-handler], .notice-row[data-handler]");
  var shown = 0;
  for (var j = 0; j < rows.length; j++) {
    var ok = visible(rows[j]);
    rows[j].style.display = ok ? "" : "none";
    if (ok) shown++;
  }
  var cardT = document.querySelector(".card-t");
  if (cardT && /案件卷宗列表（共 \d+ 件）/.test(cardT.textContent))
    cardT.textContent = "案件卷宗列表（共 " + shown + " 件）";
  var tip = document.querySelector(".scope-tip");
  if (tip) {
    var rule = u.role === "系统管理员" ? "全部案件（含在办与已结案公开卷宗）"
      : u.role === "律师" ? "仅已结案公开卷宗"
      : u.role === "法官" ? "本人承办的在办案件 + 全部已结案公开卷宗"
      : "全部在办案件（办理记录登记）+ 全部已结案公开卷宗";
    tip.innerHTML = "当前身份：<b>" + u.name + "</b>（" + u.role + "）｜可见范围：" + rule
      + '　|　<a href="login.html" onclick="event.preventDefault();logout()">切换账号 / 退出</a>';
  }
  var dh = document.getElementById("dossierHead");
  if (dh && !visible(dh)) {
    document.querySelector(".main").innerHTML = '<div class="card"><div class="card-t">当前账号无权查看此在办案件</div>'
      + '<div class="notice-d" style="margin-top:10px">在办案件仅限承办法官、录入员与系统管理员查阅；案件结案并公开后，所有登录用户均可查阅卷宗。</div>'
      + '<a class="btn btn-primary" style="display:inline-block;margin-top:16px;line-height:32px" href="cases.html">返回案件列表</a></div>';
  }

  // 静态演示页的案件筛选（与权限过滤叠加）
  var form = document.querySelector("form.toolbar");
  if (form && location.pathname.endsWith("cases.html")) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var kw = (form.querySelector('input[name="kw"]') || {}).value || "";
      var st = (form.querySelector('select[name="status"]') || {}).value || "";
      var cr = (form.querySelector('select[name="crime"]') || {}).value || "";
      var trs = document.querySelectorAll("tbody tr[data-handler]"), n = 0;
      for (var k = 0; k < trs.length; k++) {
        var tr = trs[k], txt = tr.textContent;
        var ok = visible(tr)
          && (!kw || txt.indexOf(kw) >= 0)
          && (!st || st === "全部状态" || tr.getAttribute("data-status") === st)
          && (!cr || cr === "全部罪名" || txt.indexOf(cr) >= 0);
        tr.style.display = ok ? "" : "none";
        if (ok) n++;
      }
      var ct = document.querySelector(".card-t");
      if (ct) ct.textContent = "案件卷宗列表（共 " + n + " 件）";
    });
  }
})();
