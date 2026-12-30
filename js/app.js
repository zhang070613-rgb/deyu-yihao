/* 德语一号 · 主应用（无构建、原生 JS SPA） */
(function () {
  "use strict";
  var D = window.DEYU;
  var S = D.state;
  var AM = window.AudioMgr;
  var app = document.getElementById("app");
  var modalRoot = document.getElementById("modal-root");
  var toastEl = document.getElementById("toast");

  var App = window.App = {
    memo: null,
    practice: null,
    lastPractice: null,
    exam: null,
    lastExam: null,
    gQuiz: null,
    wrongTab: "memo",
    sheetOpen: false,
    modal: null,
    toastTimer: null,
    calSelected: null,
    currentDay: null,
    practiceMoreOpen: false,
    auth: null,
    authForm: null,
    syncing: false,
    syncConflict: null,
    syncState: { status: "off", lastSyncAt: 0, error: "", dirty: false }
  };

  /* ---------------- 图标 ---------------- */
  var ICONS = {
    home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/>',
    cards: '<rect x="7" y="3" width="12" height="15" rx="2"/><path d="M4 7v11a3 3 0 0 0 3 3h9"/>',
    headphones: '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.6"/><rect x="17" y="14" width="4" height="6" rx="1.6"/>',
    exam: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 3h6v3H9z"/><path d="M9 12h6M9 16h4"/>',
    book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19a2 2 0 0 0 2 2h13"/>',
    wrong: '<path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z"/>',
    chart: '<path d="M4 20V11M10 20V4M16 20v-6M2 20h20"/>',
    flame: '<path d="M12 3c1 3 5 5 5 9a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-5 1-8z"/>',
    volume: '<path d="M4 9v6h4l5 4V5L8 9H4z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/>',
    ear: '<path d="M6 9a6 6 0 1 1 12 0c0 3-2 4-3 6s-1 4-4 4a3 3 0 0 1-3-3"/><path d="M9.5 9a2.5 2.5 0 0 1 5 0"/>',
    keyboard: '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10"/>',
    shuffle: '<path d="M16 3h5v5M4 20 21 3M21 16v5h-5M15 15l6 6M4 4l5 5"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    chevron: '<path d="m9 6 6 6-6 6"/>',
    chevronL: '<path d="m15 6-6 6 6 6"/>',
    play: '<path d="M8 5v14l11-7z" fill="currentColor" stroke="none"/>',
    tap: '<path d="M9 11V5a2 2 0 1 1 4 0v6"/><path d="M13 11l4 1 3 3v3a4 4 0 0 1-4 4h-4a4 4 0 0 1-3-1.3L5 16a2 2 0 0 1 3-2.6l1 1.1"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
    download: '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>',
    upload: '<path d="M12 16V4M7 9l5-5 5 5M5 21h14"/>',
    refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
    grid: '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
    spark: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    star: '<path d="M12 3.2l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.5l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'
  };
  function icon(name, size) {
    var s = size || 20;
    return '<svg class="ic" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONS[name] || "") + "</svg>";
  }
  function esc(s) { return D.esc(s); }
  function bar(pct, cls) {
    pct = Math.max(0, Math.min(100, pct || 0));
    return '<div class="bar ' + (cls || "") + '"><i style="width:' + pct + '%"></i></div>';
  }
  function pctOf(a, b) { return b ? Math.round(a / b * 100) : 0; }

  /* ---------------- Toast / Modal ---------------- */
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    clearTimeout(App.toastTimer);
    App.toastTimer = setTimeout(function () { toastEl.classList.remove("show"); }, 1900);
  }
  function showConfirm(opts) {
    App.modal = opts;
    modalRoot.innerHTML =
      '<div class="modal-mask" id="modal-mask">' +
        '<div class="modal" role="dialog" aria-modal="true">' +
          '<h3 class="modal-title">' + esc(opts.title || "请确认") + "</h3>" +
          '<p class="modal-text">' + esc(opts.text || "") + "</p>" +
          '<div class="modal-actions">' +
            '<button class="btn btn-secondary" data-action="modal-cancel">取消</button>' +
            '<button class="btn ' + (opts.danger ? "btn-danger" : "btn-primary") + '" data-action="modal-ok">' + esc(opts.ok || "确定") + "</button>" +
          "</div>" +
        "</div>" +
      "</div>";
  }
  function closeModal() {
    App.modal = null;
    modalRoot.innerHTML = "";
  }

  /* ---------------- 通用片段 ---------------- */
  function topbar(route) {
    var stats = D.getStats();
    var links = [
      { k: "home", to: "#/", label: "首页" },
      { k: "memorize", to: "#/memorize", label: "墨墨背词" },
      { k: "practice", to: "#/practice", label: "听写练习" },
      { k: "exam", to: "#/exam", label: "模拟考试" },
      { k: "grammar", to: "#/grammar", label: "语法 13 章" },
      { k: "wrong", to: "#/wrong", label: "错题本" },
      { k: "calendar", to: "#/calendar", label: "打卡" },
      { k: "stats", to: "#/stats", label: "统计" }
    ];
    var active = route.name;
    if (active === "home") active = "home";
    return '<header class="topbar"><div class="topbar-in">' +
      '<a class="brand" href="#/"><span class="brand-mark">1</span><span class="brand-name">德语一号</span></a>' +
      '<nav class="topnav" aria-label="主导航">' +
        links.map(function (l) {
          return '<a class="topnav-link ' + (active === l.k ? "on" : "") + '" href="' + l.to + '">' + l.label + "</a>";
        }).join("") +
      "</nav>" +
      '<div class="topbar-right">' + accountChip() + '<a class="streak-chip" href="#/stats" title="连续学习天数">' + icon("flame", 16) + "<b>" + stats.streak + "</b></a></div>" +
      "</div></header>";
  }
  function bottomnav(route) {
    var items = [
      { k: "home", to: "#/", label: "首页", ic: "home" },
      { k: "memorize", to: "#/memorize", label: "背词", ic: "cards" },
      { k: "practice", to: "#/practice", label: "听写", ic: "headphones" },
      { k: "grammar", to: "#/grammar", label: "语法", ic: "book" },
      { k: "stats", to: "#/stats", label: "统计", ic: "chart" }
    ];
    var active = route.name;
    if (active === "exam" || active === "wrong") active = "";
    if (active === "calendar") active = "stats";
    return '<nav class="bottomnav" aria-label="底部导航">' +
      items.map(function (it) {
        return '<a class="bn-item ' + (active === it.k ? "on" : "") + '" href="' + it.to + '">' + icon(it.ic, 22) + "<span>" + it.label + "</span></a>";
      }).join("") +
      "</nav>";
  }
  function pageHead(eyebrow, title, sub, right) {
    return '<div class="page-head"><div>' +
      (eyebrow ? '<p class="eyebrow">' + eyebrow + "</p>" : "") +
      '<h1 class="page-title">' + title + "</h1>" +
      (sub ? '<p class="page-sub">' + sub + "</p>" : "") +
      "</div>" + (right || "") + "</div>";
  }
  function sessionTop(closeAction, pct, idx, total, extra, countPrefix) {
    return '<div class="session-top">' +
      '<button class="icon-btn" data-action="' + closeAction + '" aria-label="退出">' + icon("x", 22) + "</button>" +
      '<div class="session-bar">' + bar(pct) + "</div>" +
      '<div class="session-count">' + (countPrefix || "") + idx + " / " + total + "</div>" +
      (extra || "") +
      "</div>";
  }
  function scopePills() {
    var cur = S.settings.scope || "all";
    var items = [{ v: "all", label: "全部单元" }].concat(D.units.map(function (u) {
      return { v: "u" + u.unit, label: unitShortLabel(u) };
    }));
    return '<div class="pill-row">' + items.map(function (it) {
      return '<button class="pill ' + (cur === it.v ? "on" : "") + '" data-action="set-scope" data-val="' + it.v + '">' + it.label + "</button>";
    }).join("") + "</div>";
  }
  function countPills(action, opts, current) {
    return '<div class="pill-row">' + opts.map(function (n) {
      return '<button class="pill ' + (Number(current) === n ? "on" : "") + '" data-action="' + action + '" data-val="' + n + '">' + n + " 题</button>";
    }).join("") + "</div>";
  }
  function umlautBar(action) {
    var items = [
      { v: "ä", label: "ä", key: "Alt+A" },
      { v: "ö", label: "ö", key: "Alt+O" },
      { v: "ü", label: "ü", key: "Alt+U" },
      { v: "ß", label: "ß", key: "Alt+S" },
      { v: "-\u0308", label: "-\u0308", key: "Alt+2", cls: " umlaut-plural" }
    ];
    return '<div class="umlaut-bar" aria-label="变音符号快捷输入">' +
      items.map(function (it) {
        return '<button type="button" class="umlaut-btn' + (it.cls || "") + '" data-action="' + action + '" data-val="' + it.v + '" title="快捷键 ' + it.key + '">' + it.label + "</button>";
      }).join("") +
      '<span class="umlaut-tip">Alt+A/O/U/S 变音 · Alt+2 复数两点（-̈）· 也可写 ae / oe / ue / ss</span></div>';
  }
  function insertPluralDots(tid, onSet) {
    var inp = document.getElementById(tid);
    if (!inp || inp.disabled) return;
    var s = inp.selectionStart == null ? inp.value.length : inp.selectionStart;
    var e = inp.selectionEnd == null ? s : inp.selectionEnd;
    var val = inp.value, before = val.slice(0, s), after = val.slice(e), insert = "";
    var m = before.match(/([aouAOU])$/);
    if (m) {
      var map = { a: "ä", o: "ö", u: "ü", A: "Ä", O: "Ö", U: "Ü" };
      before = before.slice(0, -1) + map[m[1]];
    } else if (before.slice(-1) === "-") {
      insert = "\u0308";
    } else {
      insert = "-\u0308";
    }
    inp.value = before + insert + after;
    var pos = before.length + insert.length;
    try { inp.focus(); inp.setSelectionRange(pos, pos); } catch (err) {}
    if (onSet) onSet(inp.value);
  }
  function feedbackIcon(ok) { return ok ? icon("check", 18) : icon("x", 18); }

  var MODES = {
    "listen-de": { label: "听音写词", desc: "听德语发音，写出单词或词组", ic: "volume", color: "green" },
    "listen-zh": { label: "听音写中文", desc: "听德语发音，写出中文意思", ic: "ear", color: "blue" },
    "zh-de": { label: "看中文写德语", desc: "看中文，写出德语（名词带冠词）", ic: "keyboard", color: "orange" },
    "mixed": { label: "混合模式", desc: "三种题型随机穿插，更接近实战", ic: "shuffle", color: "purple" }
  };
  function modeLabel(m) { return (MODES[m] || {}).label || m; }

  /* ---------------- ⭐ 错题本加星（墨墨背词 / 听写练习 / 语法 13 章 / 模拟考试 各收各的） ---------------- */
  function starBookName(kind) {
    if (kind === "memo") return "墨墨背词错题本";
    if (kind === "practice") return "听写练习错题本";
    if (kind === "grammar") return "语法 13 章错题本";
    return "模拟考试错题本";
  }
  function starBtnHTML(kind, id, cls) {
    var on = kind === "exam" ? D.isExamStarred(id) : D.isStarred(kind, id);
    var name = starBookName(kind);
    return '<button type="button" class="star-btn' + (cls ? " " + cls : "") + (on ? " on" : "") + '" data-action="toggle-star" data-kind="' + kind + '" data-id="' + esc(id) + '" aria-label="' + (on ? "移出" : "加入") + name + '" aria-pressed="' + (on ? "true" : "false") + '" title="' + (on ? "已加入" + name + "，点击移出" : "点星加入" + name) + '">' + icon("star", 20) + "</button>";
  }
  function starAddedFeedback(kind) {
    if (AM.playBuzz) { try { AM.playBuzz(); } catch (e) {} }
    toast("★ 已加入" + starBookName(kind));
  }
  function toggleStar(kind, id) {
    if (kind === "grammar") { if (!D.gQById[id]) return; }
    else if (!D.byId[id]) return;
    var on = D.toggleStar(kind, id);
    if (on) starAddedFeedback(kind);
    else toast("已移出" + starBookName(kind));
    render();
  }
  // 模拟考试错题本：在考试结果页错题旁点星（从当前结果里找到这道错题的 wordId/qid/mode 存进去）
  function toggleExamStar(key) {
    if (D.isExamStarred(key)) {
      D.removeExamStar(key);
      toast("已移出模拟考试错题本");
      render();
      return;
    }
    var wrongs = (App.exam && App.exam.result && App.exam.result.wrongs) || [];
    var it = null;
    for (var i = 0; i < wrongs.length; i++) {
      if (wrongs[i].wordId != null || wrongs[i].qid != null) {
        if (D.examWrongKey(wrongs[i]) === key) { it = wrongs[i]; break; }
      }
    }
    if (!it) return;
    D.setExamStar(key, { kind: it.kind, wordId: it.wordId, qid: it.qid, mode: it.mode });
    starAddedFeedback("exam");
    render();
  }

  /* ---------------- 账号登录 & 云端进度同步 ---------------- */
  // 后端：Oracle 东京 VPS（https://168.110.62.13:5443，Let's Encrypt IP 证书）；本机测试走 127.0.0.1:8787
  var API_BASE = (location.hostname === "127.0.0.1" || location.hostname === "localhost")
    ? "http://127.0.0.1:8787"
    : "https://168.110.62.13:5443";
  var AUTH_KEY = "deyu1_auth_v1";
  var SYNC_KEY = "deyu1_sync_v1";
  function loadLS(key) { try { var r = localStorage.getItem(key); return r ? JSON.parse(r) : null; } catch (e) { return null; } }
  function saveLS(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {} }
  function delLS(key) { try { localStorage.removeItem(key); } catch (e) {} }
  App.auth = loadLS(AUTH_KEY) || null;
  var syncMeta = loadLS(SYNC_KEY) || { version: 0, lastSyncAt: 0, localChanged: false, email: "" };
  if (typeof syncMeta.version !== "number") syncMeta.version = 0;
  App.syncState = { status: App.auth ? "idle" : "off", lastSyncAt: syncMeta.lastSyncAt || 0, error: "", dirty: !!syncMeta.localChanged };
  var pushTimer = null;
  var adoptGuard = false; // 应用云端进度时不要反过来触发上传

  function apiCall(method, path, body, token) {
    var opt = { method: method, headers: {} };
    if (body !== undefined) { opt.headers["Content-Type"] = "application/json"; opt.body = JSON.stringify(body); }
    if (token) opt.headers["Authorization"] = "Bearer " + token;
    return fetch(API_BASE + path, opt).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (data) {
        return { status: res.status, data: data || {} };
      });
    });
  }
  function fmtAgo(ts) {
    if (!ts) return "";
    var diff = Date.now() - ts;
    if (diff < 60 * 1000) return "刚刚";
    if (diff < 3600 * 1000) return Math.floor(diff / 60000) + " 分钟前";
    if (diff < 86400 * 1000) return Math.floor(diff / 3600000) + " 小时前";
    var d = new Date(ts);
    return (d.getMonth() + 1) + "月" + d.getDate() + "日";
  }
  function syncStatusHTML() {
    var st = App.syncState;
    var txt = {
      ok: "☁️ 已同步", syncing: "☁️ 同步中…", offline: "📴 离线（稍后自动重试）",
      error: "⚠️ " + (st.error || "同步失败"), conflict: "⚠️ 云端有更新，待你选择", idle: "☁️ 等待同步", off: ""
    }[st.status] || "";
    var when = (st.status === "ok" && st.lastSyncAt) ? " · " + fmtAgo(st.lastSyncAt) : "";
    return '<span class="sync-text sync-' + st.status + '">' + esc(txt) + when + "</span>";
  }
  function patchSyncUI() {
    var el = document.getElementById("sync-status");
    if (el) el.innerHTML = syncStatusHTML();
    var dot = document.getElementById("account-sync-dot");
    if (dot) dot.className = "sync-dot sync-" + App.syncState.status;
  }
  function avatarHTML(size) {
    var p = S.profile || {};
    var label = String(p.name || p.nickname || (App.auth && App.auth.email) || "我").trim() || "我";
    if (p.avatar) return '<span class="avatar" style="width:' + size + "px;height:" + size + 'px"><img src="' + esc(p.avatar) + '" alt="头像"></span>';
    return '<span class="avatar avatar-fallback" style="width:' + size + "px;height:" + size + "px;font-size:" + Math.max(11, Math.round(size * 0.42)) + 'px">' + esc(label.charAt(0).toUpperCase()) + "</span>";
  }
  function accountChip() {
    if (!App.auth) {
      return '<a class="account-chip login-chip" href="#/account" title="登录 / 注册">' + icon("user", 16) + "<span>登录</span></a>";
    }
    var p = S.profile || {};
    var disp = String(p.nickname || p.name || App.auth.email.split("@")[0]);
    return '<a class="account-chip" id="account-chip" href="#/account" title="' + esc(App.auth.email) + '">' +
      avatarHTML(26) + '<span class="account-chip-name">' + esc(disp) + "</span>" +
      '<span class="sync-dot sync-' + App.syncState.status + '" id="account-sync-dot" title="' + esc((App.syncState.status === "ok" ? "已同步" : (App.syncState.status === "syncing" ? "同步中" : (App.syncState.status === "offline" ? "离线" : "")))) + '"></span></a>';
  }
  // 本机进度是不是"空的"（新设备默认状态）——登录时用来决定直接采用云端进度
  function isLocalStatePristine() {
    var st = D.state || {};
    if (Object.keys(st.vocab || {}).length) return false;
    if (Object.keys(st.practiceDaily || {}).length) return false;
    if (Object.keys(st.starMemo || {}).length || Object.keys(st.starPractice || {}).length || Object.keys(st.starGrammar || {}).length || Object.keys(st.starExam || {}).length) return false;
    if (Object.keys(st.grammar || {}).length || Object.keys(st.grammarQ || {}).length) return false;
    if (Object.keys(st.checkins || {}).length || Object.keys(st.exams || {}).length) return false;
    if (Object.keys(st.mainDaily || {}).length || Object.keys(st.dayDone || {}).length) return false;
    if (st.settings && st.settings.practicePos) return false;
    var pr = st.profile || {};
    if (pr.name || pr.nickname || pr.avatar) return false;
    return true;
  }
  function setSyncMeta(patch) {
    Object.keys(patch).forEach(function (k) { syncMeta[k] = patch[k]; });
    saveLS(SYNC_KEY, syncMeta);
  }
  function applyRemoteState(stateObj, version) {
    clearTimeout(pushTimer);
    adoptGuard = true;
    try {
      D.state = D.normalizeState(stateObj);
      S = D.state;
      D.save(); // adoptGuard 下不会触发上传
    } finally { adoptGuard = false; }
    setSyncMeta({ version: version, lastSyncAt: Date.now(), localChanged: false, email: App.auth ? App.auth.email : syncMeta.email });
    App.syncState.status = "ok"; App.syncState.lastSyncAt = syncMeta.lastSyncAt; App.syncState.dirty = false; App.syncState.error = "";
    App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null; clearExamTimer();
    AM.setRate(Number(S.settings.rate) || 0.9);
    render();
  }
  function pushState() {
    if (!App.auth || App.syncing || adoptGuard) return;
    App.syncing = true;
    App.syncState.status = "syncing"; patchSyncUI();
    var snapshot = JSON.stringify(D.state);
    var sentVersion = syncMeta.version || 0;
    apiCall("PUT", "/api/state", { state: D.state, baseVersion: sentVersion }, App.auth.token).then(function (r) {
      App.syncing = false;
      if (r.status === 200) {
        setSyncMeta({ version: r.data.version, lastSyncAt: r.data.updated_at || Date.now(), localChanged: false, email: App.auth.email });
        App.syncState.status = "ok"; App.syncState.lastSyncAt = syncMeta.lastSyncAt; App.syncState.dirty = false; App.syncState.error = "";
        patchSyncUI();
        if (JSON.stringify(D.state) !== snapshot) schedulePush(); // 上传期间又有新改动 → 再传一次
      } else if (r.status === 409) {
        App.syncState.status = "conflict"; patchSyncUI();
        openSyncConflict(r.data.state, r.data.version, "push");
      } else if (r.status === 401) {
        App.syncState.status = "error"; App.syncState.error = "登录已过期，请重新登录"; patchSyncUI();
      } else {
        App.syncState.status = "error"; App.syncState.error = r.data.message || "同步失败"; App.syncState.dirty = true; patchSyncUI();
      }
    }).catch(function () {
      App.syncing = false;
      App.syncState.status = "offline"; App.syncState.dirty = true; patchSyncUI();
    });
  }
  function schedulePush() {
    if (!App.auth || adoptGuard) return;
    App.syncState.dirty = true;
    setSyncMeta({ localChanged: true });
    clearTimeout(pushTimer);
    pushTimer = setTimeout(function () { pushState(); }, 1200);
  }
  function pullState(opts) {
    opts = opts || {};
    if (!App.auth) return;
    App.syncState.status = "syncing"; patchSyncUI();
    apiCall("GET", "/api/state", undefined, App.auth.token).then(function (r) {
      if (r.status === 401) {
        App.auth = null; delLS(AUTH_KEY);
        App.syncState.status = "off"; patchSyncUI();
        if (getRoute().name === "account") render();
        return;
      }
      if (r.status !== 200) { App.syncState.status = "error"; App.syncState.error = r.data.message || "同步失败"; patchSyncUI(); return; }
      var remote = r.data || {};
      if (remote.state == null) {
        // 云端还没有进度 → 把本机这份传上去
        setSyncMeta({ version: 0 });
        pushState();
        return;
      }
      if (opts.firstLogin) {
        if (isLocalStatePristine()) { applyRemoteState(remote.state, remote.version); toast("已拉取云端进度"); }
        else { App.syncState.status = "conflict"; patchSyncUI(); openSyncConflict(remote.state, remote.version, "pull"); }
        return;
      }
      if (remote.version === syncMeta.version) {
        App.syncState.status = "ok"; App.syncState.lastSyncAt = remote.updated_at || Date.now(); App.syncState.error = ""; patchSyncUI();
        if (syncMeta.localChanged) pushState();
        return;
      }
      if (remote.version > syncMeta.version) {
        if (!syncMeta.localChanged) applyRemoteState(remote.state, remote.version);
        else { App.syncState.status = "conflict"; patchSyncUI(); openSyncConflict(remote.state, remote.version, "pull"); }
        return;
      }
      pushState(); // 本机版本反而更新（少见情况）→ 上传
    }).catch(function () {
      App.syncState.status = "offline"; patchSyncUI();
    });
  }
  function openSyncConflict(serverState, serverVersion, source) {
    App.syncConflict = { state: serverState, version: serverVersion, source: source };
    modalRoot.innerHTML =
      '<div class="modal-mask" id="modal-mask"><div class="modal" role="dialog" aria-modal="true">' +
        '<h3 class="modal-title">云端和本机进度不一致</h3>' +
        '<p class="modal-text">云端已有一份进度（v' + serverVersion + "），本机也有自己的进度。要保留哪一份？</p>" +
        '<div class="modal-actions modal-actions-col">' +
          '<button class="btn btn-primary btn-lg btn-block" data-action="sync-use-cloud">用云端进度（覆盖本机）</button>' +
          '<button class="btn btn-secondary btn-lg btn-block" data-action="sync-use-local">用本机进度（覆盖云端）</button>' +
        "</div></div></div>";
  }
  function submitAuthForm() {
    var af = App.authForm || (App.authForm = { mode: "login", email: "", error: "", busy: false });
    var email = ((document.getElementById("auth-email") || {}).value || "").trim().toLowerCase();
    var password = (document.getElementById("auth-password") || {}).value || "";
    af.email = email; af.error = "";
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { af.error = "请填写正确的邮箱"; render(); return; }
    if (password.length < 6) { af.error = "密码至少 6 位"; render(); return; }
    if (af.busy) return;
    af.busy = true;
    var isReg = af.mode === "register";
    var payload = isReg ? { email: email, password: password, state: D.state } : { email: email, password: password };
    render();
    apiCall("POST", isReg ? "/api/register" : "/api/login", payload).then(function (r) {
      af.busy = false;
      if (r.status !== 200) { af.error = r.data.message || "操作失败，请稍后再试"; render(); return; }
      App.auth = { token: r.data.token, email: r.data.user.email, userId: r.data.user.id };
      saveLS(AUTH_KEY, App.auth);
      App.authForm = null;
      App.syncState.error = "";
      if (isReg) {
        setSyncMeta({ version: 1, lastSyncAt: Date.now(), localChanged: false, email: App.auth.email });
        App.syncState.status = "ok"; App.syncState.lastSyncAt = syncMeta.lastSyncAt; App.syncState.dirty = false;
        toast("注册成功，进度已上传并开始同步");
        render();
      } else {
        var sameAcct = syncMeta.email === App.auth.email && !syncMeta.localChanged;
        App.syncState.status = "syncing";
        toast("登录成功，正在同步进度…");
        render();
        pullState({ firstLogin: !sameAcct });
      }
    }).catch(function () {
      af.busy = false;
      af.error = "连不上同步服务器，请检查网络后重试";
      render();
    });
  }
  function doLogout() {
    showConfirm({
      title: "退出登录？",
      text: "退出后本机进度还在；以后用同一个邮箱登录会继续同步。",
      ok: "退出登录",
      onOk: function () {
        var t = App.auth && App.auth.token;
        if (t) { try { apiCall("POST", "/api/logout", undefined, t).catch(function () {}); } catch (e) {} }
        clearTimeout(pushTimer);
        App.auth = null; delLS(AUTH_KEY);
        setSyncMeta({ version: 0, lastSyncAt: 0, localChanged: false });
        App.syncState.status = "off"; App.syncState.dirty = false; App.syncState.error = "";
        App.syncConflict = null;
        toast("已退出登录");
        render();
      }
    });
  }
  function saveProfileForm() {
    var name = ((document.getElementById("profile-name") || {}).value || "").trim().slice(0, 24);
    var nickname = ((document.getElementById("profile-nickname") || {}).value || "").trim().slice(0, 24);
    if (!S.profile) S.profile = { name: "", nickname: "", avatar: "" };
    S.profile.name = name;
    S.profile.nickname = nickname;
    D.save();
    toast("资料已保存" + (App.auth ? "，正在同步" : ""));
    render();
  }
  function handleAvatarFile(file) {
    if (!file) return;
    if (!/^image\//.test(file.type)) { toast("请选择图片文件"); return; }
    if (file.size > 8 * 1024 * 1024) { toast("图片太大了，请选 8MB 以内的"); return; }
    var reader = new FileReader();
    reader.onload = function () {
      var img = new Image();
      img.onload = function () {
        var size = 192;
        var c = document.createElement("canvas"); c.width = size; c.height = size;
        var ctx = c.getContext("2d");
        var s = Math.min(img.width, img.height);
        ctx.drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, size, size);
        var dataUrl;
        try { dataUrl = c.toDataURL("image/jpeg", 0.85); } catch (e) { toast("图片处理失败"); return; }
        if (!S.profile) S.profile = { name: "", nickname: "", avatar: "" };
        S.profile.avatar = dataUrl;
        D.save();
        toast("头像已更新" + (App.auth ? "，正在同步" : ""));
        render();
      };
      img.onerror = function () { toast("图片读取失败"); };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }
  function renderAuthPage() {
    var af = App.authForm || (App.authForm = { mode: "login", email: "", error: "", busy: false });
    var isReg = af.mode === "register";
    return pageHead("ACCOUNT", "登录 / 注册", "用邮箱登录后，学习进度会自动同步到所有设备（电脑 ⇄ 手机）。") +
      '<div class="account-layout">' +
        '<div class="panel auth-card">' +
          '<div class="seg auth-seg">' +
            '<button class="seg-btn ' + (!isReg ? "on" : "") + '" data-action="auth-mode" data-val="login">登录</button>' +
            '<button class="seg-btn ' + (isReg ? "on" : "") + '" data-action="auth-mode" data-val="register">注册</button>' +
          "</div>" +
          '<label class="panel-label" for="auth-email">邮箱</label>' +
          '<input id="auth-email" class="big-input profile-input" type="email" inputmode="email" autocomplete="email" spellcheck="false" placeholder="you@example.com" value="' + esc(af.email || "") + '">' +
          '<label class="panel-label" for="auth-password" style="margin-top:16px">密码</label>' +
          '<input id="auth-password" class="big-input profile-input" type="password" autocomplete="' + (isReg ? "new-password" : "current-password") + '" placeholder="至少 6 位">' +
          (af.error ? '<div class="auth-error">' + esc(af.error) + "</div>" : "") +
          '<button class="btn btn-primary btn-lg btn-block" data-action="auth-submit" style="margin-top:18px" ' + (af.busy ? "disabled" : "") + ">" + (af.busy ? "请稍候…" : (isReg ? "注册并开始同步" : "登录并同步进度")) + "</button>" +
          '<p class="hint-line" style="text-align:center;margin-top:14px">' + (isReg ? "注册后，本机当前进度会作为你的初始进度上传到云端。" : "登录后会自动拉取云端最新进度。") + "</p>" +
        "</div>" +
        '<aside class="panel auth-note">' +
          '<div class="panel-label">为什么登录？</div>' +
          '<p>不登录也能用，进度只存在这台设备的浏览器里。</p>' +
          '<p>登录后：本机进度自动存到云端，换手机 / 电脑用同一个邮箱登录，进度完全一致——墨墨背词、听写进度、⭐错题本、语法进度、打卡、设置、头像资料都会同步。</p>' +
          '<p>目前只支持邮箱注册登录，不需要手机号；密码至少 6 位。</p>' +
        "</aside>" +
      "</div>";
  }
  function renderAccountPage() {
    if (!App.auth) return renderAuthPage();
    var p = S.profile || { name: "", nickname: "", avatar: "" };
    var disp = p.name || p.nickname || App.auth.email;
    return pageHead("ACCOUNT", "我的", "设置你的头像、名称和称谓；登录后所有进度自动同步到云端。") +
      '<div class="account-layout">' +
        '<div class="panel account-profile">' +
          '<div class="account-avatar-row">' +
            '<div class="account-avatar">' + avatarHTML(88) + "</div>" +
            '<div class="account-avatar-info">' +
              "<b>" + esc(disp) + "</b>" +
              "<span>" + esc(App.auth.email) + "</span>" +
              '<div class="account-avatar-actions">' +
                '<button class="btn btn-secondary" data-action="avatar-pick">' + icon("upload", 16) + " 上传头像</button>" +
                (p.avatar ? '<button class="btn btn-ghost danger" data-action="avatar-clear">移除头像</button>' : "") +
                '<input type="file" id="avatar-file" accept="image/*" hidden>' +
              "</div>" +
            "</div>" +
          "</div>" +
          '<label class="panel-label" for="profile-name" style="margin-top:22px">用户名称</label>' +
          '<input id="profile-name" class="big-input profile-input" type="text" maxlength="24" placeholder="例如：张家瑞" value="' + esc(p.name || "") + '">' +
          '<label class="panel-label" for="profile-nickname" style="margin-top:16px">称谓（希望怎么称呼你）</label>' +
          '<input id="profile-nickname" class="big-input profile-input" type="text" maxlength="24" placeholder="例如：小瑞同学 / 瑞瑞" value="' + esc(p.nickname || "") + '">' +
          '<button class="btn btn-primary btn-lg btn-block" data-action="save-profile" style="margin-top:18px">保存资料</button>' +
        "</div>" +
        '<aside class="panel account-sync">' +
          '<div class="panel-label">账号与同步</div>' +
          '<div class="account-sync-row"><span>登录邮箱</span><b>' + esc(App.auth.email) + "</b></div>" +
          '<div class="account-sync-row"><span>同步状态</span><span id="sync-status">' + syncStatusHTML() + "</span></div>" +
          '<button class="btn btn-secondary btn-block" data-action="sync-now" style="margin-top:12px">' + icon("refresh", 16) + " 立即同步</button>" +
          '<p class="hint-line" style="text-align:left">会自动同步：墨墨背词、听写进度、⭐错题本、语法进度、打卡日历、设置、头像 / 名称 / 称谓。</p>' +
          '<button class="btn btn-ghost danger btn-block" data-action="logout" style="margin-top:12px">退出登录</button>' +
        "</aside>" +
      "</div>";
  }
  D.afterSave = function () { schedulePush(); };

  /* ---------------- 路由 ---------------- */
  function getRoute() {
    var h = (location.hash || "#/").replace(/^#\/?/, "");
    var parts = h.split("?")[0].split("/").filter(Boolean);
    return { name: parts[0] || "home", param: parts[1] || null };
  }
  function isFocus(route) {
    if (route.name === "memorize" && App.memo) return true;
    if (route.name === "practice" && App.practice) return true;
    if (route.name === "exam" && App.exam) return true;
    if (route.name === "grammar" && App.gQuiz && App.gQuiz.context === "chapter" && App.gQuiz.chapterId === route.param) return true;
    if (route.name === "wrong" && App.gQuiz && App.gQuiz.context === "wrong") return true;
    return false;
  }
  function routeView(route) {
    switch (route.name) {
      case "home": return renderHome();
      case "memorize": return App.memo ? renderMemoSession() : renderMemoSetup();
      case "practice": return App.practice ? renderPracticeSession() : renderPracticeSetup();
      case "exam": return App.exam ? (App.exam.result ? renderExamResult() : renderExamRunner()) : renderExamSetup();
      case "grammar":
        if (route.param) {
          if (App.gQuiz && App.gQuiz.context === "chapter" && App.gQuiz.chapterId === route.param) return renderGQuiz();
          return renderGrammarDetail(route.param);
        }
        return renderGrammarList();
      case "wrong":
        if (App.gQuiz && App.gQuiz.context === "wrong") return renderGQuiz();
        return renderWrong();
      case "stats": return renderStats();
      case "calendar": return renderCalendar();
      case "account": return renderAccountPage();
      default: return renderHome();
    }
  }
  function autoPracticeCheckinAndGo() {
    // #/autocheckin/practice：帮用户完成今天的听写默写打卡并跳到打卡日历
    var today = D.todayKey();
    var pd = D.practiceToday();
    if (!D.isPracticeChecked(today)) {
      if (!pd.doneFlag) {
        toast("今天的默写还没完成，先做完再来打卡（还差 " + pd.remaining + " 题）");
      } else {
        var rec = S.checkins[today] || (S.checkins[today] = {});
        rec.practice = true; rec.practiceTs = Date.now(); rec.practiceCount = pd.done; rec.practiceCorrect = pd.correct;
        S.checkins[today] = rec;
        D.save();
        if (AM.playDing) { try { AM.playDing(); } catch (e) {} }
        toast("默写打卡成功！叮～");
      }
    }
    App.calState = { memo: { year: false, offset: 0, sel: today }, practice: { year: false, offset: 0, sel: today } };
    App.calSelected = today;
    App.currentDay = today;
    if (location.hash === "#/calendar") render(); else location.hash = "#/calendar";
  }
  function autoCheckinAndGo() {
    // 仅用于 #/autocheckin：直接帮用户完成今天的墨墨背词打卡并跳到打卡日历
    var today = D.todayKey();
    if (!D.isMemoChecked(today)) {
      var mc = D.memoCounts();
      var rec = S.checkins[today] || (S.checkins[today] = {});
      rec.memo = true; rec.ts = Date.now();
      rec.words = mc.mainDone; rec.done = mc.mainDone; rec.newWords = mc.newDone;
      rec.answers = (S.daily[today] || {}).a || 0; rec.scope = "all"; rec.auto = true;
      S.checkins[today] = rec;
      D.save();
      if (AM.playDing) { try { AM.playDing(); } catch (e) {} }
      toast("打卡成功！叮～");
    }
    App.calSelected = today;
    App.currentDay = today;
    if (location.hash === "#/calendar") render(); else location.hash = "#/calendar";
  }
  function render() {
    var route = getRoute();
    if (route.name === "autocheckin") { if (route.param === "practice") autoPracticeCheckinAndGo(); else autoCheckinAndGo(); return; }
    var focus = isFocus(route);
    var view = routeView(route);
    if (focus) {
      app.innerHTML = '<div class="focus-shell">' + view + "</div>";
    } else {
      app.innerHTML = topbar(route) + '<main class="main">' + view + "</main>" + bottomnav(route);
    }
    afterRender(route);
  }
  function afterRender(route) {
    // 听写：自动播放 + 聚焦输入
    if (route.name === "practice" && App.practice && !App.practice.done && !App.practice.checked) {
      var pq = App.practice.qs[App.practice.idx];
      if (pq && (pq.mode === "listen-de" || pq.mode === "listen-zh") && App.practice.playedIdx !== App.practice.idx) {
        App.practice.playedIdx = App.practice.idx;
        setTimeout(function () { AM.playWord(pq.wordId); }, 180);
      }
      var pi = document.getElementById("practice-input");
      if (pi) setTimeout(function () { try { pi.focus(); } catch (e) {} }, 60);
    }
    // 语法题：聚焦填空
    if (App.gQuiz && !App.gQuiz.done && !App.gQuiz.checked) {
      var gi = document.getElementById("gq-input");
      if (gi) setTimeout(function () { try { gi.focus(); } catch (e) {} }, 60);
    }
    // 考试：计时器 & 聚焦
    if (route.name === "exam" && App.exam && !App.exam.result) {
      startExamTimer();
      var ei = document.getElementById("exam-input");
      if (ei) setTimeout(function () { try { ei.focus(); } catch (e) {} }, 60);
    }
  }

  /* ---------------- 首页 ---------------- */
  function unitColors(n) {
    return ["#58cc02", "#0071e3", "#ff9500", "#8e6cf4", "#00b8a9", "#ff2d55"][(n - 1) % 6];
  }
  // 单元分两段：预备单元（Vorkurs 1–6，unit 1–6）+ 正式单元（Lektion 1–8，unit 7–14）
  function unitStage(u) { return u.stage || (u.unit > 6 ? "lektion" : "vorkurs"); }
  function unitBadge(u) { return unitStage(u) === "lektion" ? "L" + (u.unit - 6) : "0" + u.unit; }
  function unitShortLabel(u) { return unitStage(u) === "lektion" ? "L" + (u.unit - 6) : u.name.replace("预备单元", "预备"); }
  function unitTitle(u) { return unitStage(u) === "lektion" ? u.name : u.name.replace("预备单元", "预备"); }
  function renderHome() {
    var stats = D.getStats();
    var todayA = (S.daily[D.todayKey()] || {}).a || 0;
    var total = D.words.length;
    var learned = D.learnedCount();
    var dl = D.dailyLearn();
    var mainDone = D.mainDoneToday();
    var mc = D.memoCounts();
    var todayChecked = D.isMemoChecked();
    var todayDone = D.isDayDone();
    var nextPos = D.nextPos();
    var dueN = D.dueCount();
    var startLabel = todayDone ? (nextPos ? "去背词" : "复习巩固") : (mainDone > 0 ? "继续今日背词" : "开始今日背词");
    var todayNumHTML = (!nextPos && dl > 0 && mainDone < dl)
      ? '<b>' + learned + '</b><span>/ ' + total + " 词（全部背完）</span>"
      : '<b>' + mainDone + '</b><span>/ ' + dl + " 词（今日目标）</span>";
    var todayBarPct = todayDone ? 100 : (dl > 0 ? pctOf(Math.min(mainDone, dl), dl) : 0);
    var todayPendingTip = (!todayDone && mc.repeatPending > 0)
      ? '<div class="today-tip">还有 ' + mc.repeatPending + ' 个词今天点过「模糊 / 忘记」，还欠「认识」没补完；点「继续今日背词」会先把它们补完。</div>'
      : "";
    var whereText = nextPos ? ("现在背到 " + esc(nextPos.unitName) + " · 第 " + nextPos.idxInUnit + " 词") : "全部背完";
    var todayActionsHTML;
    if (todayDone) {
      todayActionsHTML = todayChecked
        ? '<span class="checked-chip">' + icon("check", 15) + " 今日已打卡</span>" +
          '<a class="btn btn-secondary" href="#/memorize">去背词页</a>'
        : '<button class="btn btn-checkin" data-action="check-in" data-scope="all">' + icon("spark", 16) + " 打卡</button>";
    } else {
      todayActionsHTML = '<button class="btn btn-primary" data-action="start-memo">' + (mainDone > 0 ? "继续今日背词" : "开始今日背词") + "</button>";
    }
    todayActionsHTML += '<a class="btn btn-secondary" href="#/calendar">' + icon("check", 16) + " 打卡日历</a>";
    var sampleWord = D.words.filter(function (w) { return w.bare === "Tag"; })[0];
    var sample = sampleWord ? sampleWord.bare : "Tag";

    var vorkUnits = D.units.filter(function (u) { return unitStage(u) === "vorkurs"; });
    var lekUnits = D.units.filter(function (u) { return unitStage(u) === "lektion"; });
    function unitCardsHTML(list) {
      return list.map(function (u) {
        var st = D.unitLearnStats(u.unit);
        var mastered = 0;
        u.words.forEach(function (w) { if (D.isMastered(S.vocab[w.id])) mastered++; });
        var pct = pctOf(st.learned, u.count);
        return '<button type="button" class="unit-card unit-card-btn" data-action="start-unit-memo" data-val="' + u.unit + '" style="--uc:' + unitColors(u.unit) + '">' +
          '<div class="unit-badge">' + unitBadge(u) + "</div>" +
          '<div class="unit-body">' +
            '<div class="unit-name">' + u.name + "</div>" +
            '<div class="unit-de">' + u.de + " · " + u.count + " 词</div>" +
            bar(pct, "bar-thin") +
            '<div class="unit-meta"><span>已背 ' + st.learned + " / " + u.count + "</span><span>掌握 " + mastered + "</span></div>" +
          "</div>" +
          '<span class="unit-chev">' + icon("chevron", 18) + "</span></button>";
      }).join("");
    }
    function sumUnitCount(list) { return list.reduce(function (a, u) { return a + u.count; }, 0); }
    var unitsHTML = unitCardsHTML(vorkUnits);
    var lekUnitsHTML = unitCardsHTML(lekUnits);
    var heroLeadText = "预备 " + vorkUnits.length + " 单元 + 正式 " + lekUnits.length + " 单元 · 共 " + total + " 词，一点一点拿下。";

    var quickHTML =
      '<a class="quick-card" href="#/practice" data-action="quick-practice" data-val="listen-de"><span class="qc-ic green">' + icon("volume", 22) + "</span><span class=\"qc-title\">听音写词</span><span class=\"qc-sub\">听发音 · 打德语</span></a>" +
      '<a class="quick-card" href="#/practice" data-action="quick-practice" data-val="listen-zh"><span class="qc-ic blue">' + icon("ear", 22) + "</span><span class=\"qc-title\">听音写中文</span><span class=\"qc-sub\">听发音 · 写意思</span></a>" +
      '<a class="quick-card" href="#/practice" data-action="quick-practice" data-val="zh-de"><span class="qc-ic orange">' + icon("keyboard", 22) + "</span><span class=\"qc-title\">看中文写德语</span><span class=\"qc-sub\">中 → 德 · 拼写</span></a>" +
      '<a class="quick-card" href="#/exam"><span class="qc-ic purple">' + icon("exam", 22) + "</span><span class=\"qc-title\">模拟考试</span><span class=\"qc-sub\">混合题型 · 计时</span></a>" +
      '<a class="quick-card" href="#/practice" data-action="quick-practice" data-val="mixed"><span class="qc-ic teal">' + icon("shuffle", 22) + "</span><span class=\"qc-title\">混合听写</span><span class=\"qc-sub\">三种题型穿插</span></a>" +
      '<a class="quick-card" href="#/wrong"><span class="qc-ic red">' + icon("wrong", 22) + "</span><span class=\"qc-title\">错题本</span><span class=\"qc-sub\">" + (stats.wrongVocab + stats.wrongGrammar + stats.wrongExam) + " 道待复习</span></a>";

    var gMini = D.grammar.map(function (ch) {
      var g = S.grammar[ch.id];
      var done = g && g.done > 0;
      return '<a class="g-mini ' + (done ? "done" : "") + '" href="#/grammar/' + ch.id + '">' +
        '<span class="g-mini-no">' + ch.no + "</span>" +
        '<span class="g-mini-title">' + esc(ch.title) + "</span>" +
        (done ? '<span class="g-mini-tick">' + icon("check", 12) + "</span>" : "") +
        "</a>";
    }).join("");

    return '<section class="hero">' +
        '<div class="hero-copy">' +
          '<p class="eyebrow">DEUTSCH EINS · 当代大学德语 1</p>' +
          '<h1 class="hero-title">德语一号<span class="dot">.</span></h1>' +
          '<p class="hero-lead">' + heroLeadText + '<br>按单元顺序背单词、听音写词、模拟机考，都在这。</p>' +
          '<div class="hero-cta">' +
            (todayDone
              ? '<a class="btn btn-primary btn-lg" href="#/memorize">' + startLabel + "</a>"
              : '<button class="btn btn-primary btn-lg" data-action="start-memo">' + startLabel + "</button>") +
            '<a class="btn btn-ghost btn-lg" href="#/practice">听写练习 ' + icon("arrow", 18) + "</a>" +
          "</div>" +
        "</div>" +
        '<div class="hero-visual" aria-hidden="true">' +
          '<div class="flash-stack">' +
            '<div class="fcard g1"></div><div class="fcard g2"></div>' +
            '<div class="fcard main"><span class="fc-label">HEUTE</span><span class="fc-word">' + esc(sample) + '</span><span class="fc-hint">轻点卡片显示答案</span></div>' +
          "</div>" +
        "</div>" +
      "</section>" +

      '<section class="today-card">' +
        '<div class="today-left">' +
          '<div class="today-eyebrow">' + icon("clock", 15) + " 今日计划 · 墨墨式背词</div>" +
          '<div class="today-num">' + todayNumHTML + "</div>" +
          bar(todayBarPct, "bar-green") +
          '<div class="today-meta">今日分配：复习 ' + mc.reviewPlan + " + 新词 " + mc.newPlan + " 个（目标 " + dl + " 词/天）· 总进度已背 " + learned + " / " + total + " 词 · " + whereText + " · 已掌握 " + stats.mastered + " 个</div>" +
          todayPendingTip +
        "</div>" +
        '<div class="today-actions">' + todayActionsHTML + "</div>" +
      "</section>" +

      '<section class="stat-grid">' +
        '<a class="stat-tile" href="#/stats"><span class="stat-ic green">' + icon("cards", 18) + '</span><b class="stat-num">' + stats.seen + '<i>/' + stats.totalWords + "</i></b><span class=\"stat-label\">已学单词</span></a>" +
        '<a class="stat-tile" href="#/stats"><span class="stat-ic purple">' + icon("spark", 18) + '</span><b class="stat-num">' + stats.mastered + "</b><span class=\"stat-label\">已掌握</span></a>" +
        '<a class="stat-tile" href="#/stats"><span class="stat-ic blue">' + icon("check", 18) + '</span><b class="stat-num">' + stats.accuracy + '<i>%</i></b><span class=\"stat-label\">正确率</span></a>' +
        '<a class="stat-tile" href="#/stats"><span class="stat-ic orange">' + icon("flame", 18) + '</span><b class="stat-num">' + stats.streak + '<i>天</i></b><span class=\"stat-label\">连续学习</span></a>' +
      "</section>" +

      '<section class="section">' +
        '<div class="section-head"><div><h2>预备单元</h2><p>' + vorkUnits.length + " 个单元 · " + sumUnitCount(vorkUnits) + " 词 · 点一个单元直接单独背；按顺序背去「墨墨背词」</p></div></div>" +
        '<div class="unit-grid">' + unitsHTML + "</div>" +
      "</section>" +
      (lekUnits.length ? '<section class="section">' +
        '<div class="section-head"><div><h2>正式单元</h2><p>Lektion 1–' + lekUnits.length + " · " + lekUnits.length + " 个单元 · " + sumUnitCount(lekUnits) + " 词 · 课本正式单元，接着预备单元往下背</p></div></div>" +
        '<div class="unit-grid">' + lekUnitsHTML + "</div>" +
      "</section>" : "") +

      '<section class="section">' +
        '<div class="section-head"><div><h2>专项练习</h2><p>听、写、考，全部改成主动输出</p></div></div>' +
        '<div class="quick-grid">' + quickHTML + "</div>" +
      "</section>" +

      '<section class="section">' +
        '<div class="section-head"><div><h2>语法 13 章</h2><p>从人称到代副词，按《当代大学德语1》骨架排好</p></div>' +
        '<a class="link-more" href="#/grammar">全部章节 ' + icon("arrow", 16) + "</a></div>" +
        '<div class="g-mini-grid">' + gMini + "</div>" +
        '<div class="g-home-progress">' + bar(pctOf(stats.grammarDone, 13), "bar-thin") + "<span>已练 " + stats.grammarDone + " / 13 章</span></div>" +
      "</section>";
  }

  /* ---------------- 墨墨背词 ---------------- */
  function goRoute(hash) {
    if (location.hash === hash || (hash === "#/" && (location.hash === "" || location.hash === "#"))) render();
    else location.hash = hash;
  }
  function openMemoSession(kind, unitNo, ids) {
    var planSet = {}, retry = {}, reviewSet = {};
    var today = D.todayKey();
    ids.forEach(function (id) {
      planSet[id] = true;
      var p = D.getProg(id);
      // 以前背过（learned）的词 → 复习词；否则是新词
      if (p && p.learned) reviewSet[id] = true;
      // 今天已经点过模糊/忘记、还欠「认识」的词 → 标记为本单元巩固
      if (p && !p.suspended && p.repeatToday && p.lastDay === today) retry[id] = true;
    });
    App.memo = {
      kind: kind, unit: unitNo, scope: "all",
      queue: ids.slice(), idx: 0, flipped: false,
      results: { know: 0, fuzzy: 0, forget: 0, suspend: 0 },
      free: false, done: false, planSet: planSet, planTotal: ids.length, doneSet: {}, retry: retry, reviewSet: reviewSet
    };
    goRoute("#/memorize");
  }
  function startMemo() {
    var plan = D.planToday();
    if (plan.dl <= 0) { toast("今日目标是 0：先把目标调到 1 以上，再点开始背"); return; }
    if (!plan.queue.length) {
      if (!D.nextPos()) toast("今天的到期复习都做完了，新词也全部背完了");
      else toast("今天的背词目标已经完成啦，想多背可以单独背某个单元（也计入总进度）");
      return;
    }
    openMemoSession("main", null, plan.queue);
  }
  function startUnitMemo(unitNo) {
    unitNo = Number(unitNo);
    var q = D.buildUnitQueue(unitNo);
    if (!q.ids.length) { toast("这个单元没有可背的词"); return; }
    openMemoSession("unit", unitNo, q.ids);
  }
  function startReviewMemo() {
    var q = D.buildReviewQueue();
    if (!q.ids.length) { toast("现在没有到期要复习的词"); return; }
    openMemoSession("review", null, q.ids);
  }
  // 墨墨背词错题本重练：按单元顺序把加星的词做成背词卡片，欠账清零（认识/熟知）移出错题本
  function startStarMemo() {
    var ids = D.starIds("memo");
    if (!ids.length) { toast("墨墨背词错题本是空的：在背词卡片上点 ⭐ 加星就会收进来"); return; }
    openMemoSession("star", null, ids);
  }
  function dailyLearnInput() {
    return '<span class="num-field"><input type="number" class="num-input" data-setting="dailyLearn" min="0" max="500" step="1" inputmode="numeric" value="' + D.dailyLearn() + '"><span>词 / 天</span></span>';
  }
  function renderMemoSetup() {
    var total = D.words.length;
    var learned = D.learnedCount();
    var dl = D.dailyLearn();
    var mainDone = D.mainDoneToday();
    var todayChecked = D.isMemoChecked();
    var dayDone = D.isDayDone();
    var nextPos = D.nextPos();
    var plan = D.planToday();
    var dueN = plan.dueN;          // 复习（含今天欠账待巩固）
    var newN = plan.newPlanned;    // 自动分配给新词的名额
    var learnPct = pctOf(learned, total);
    var whereHTML = nextPos
      ? "现在背到：<b>" + esc(nextPos.unitName) + " · 第 " + nextPos.idxInUnit + " / " + nextPos.unitCount + " 词</b>"
      : "全部 " + total + " 个单词都背完啦 🎉";

    var totalCard = '<div class="memo-hero-card">' +
        '<div class="memo-hero-row">' +
          "<div>" +
            '<div class="memo-hero-label">总进度</div>' +
            '<div class="memo-hero-num"><b>' + learned + '</b><span>/ ' + total + " 词 已背</span></div>" +
          "</div>" +
          '<div class="memo-hero-pct">' + learnPct + "%</div>" +
        "</div>" +
        bar(learnPct, "bar-green bar-bold") +
        '<div class="memo-hero-where">' + icon("cards", 15) + "<span>" + whereHTML + "</span></div>" +
      "</div>";

    var goalPct = dl > 0 ? pctOf(Math.min(mainDone, dl), dl) : 0;
    var goalSub = '<div class="memo-goal-line"><b>' + mainDone + "</b><span>/ " + dl + " 词 · 今日已背</span></div>" + bar(goalPct, "bar-green");
    var allocHTML = '<div class="memo-alloc">' +
        '<span class="memo-alloc-title">今日分配</span>' +
        '<span class="alloc-chip review">' + icon("shuffle", 13) + "复习 " + dueN + "</span>" +
        '<span class="alloc-plus">+</span>' +
        '<span class="alloc-chip newword">' + icon("cards", 13) + "新词 " + newN + "</span>" +
        '<span class="memo-alloc-eq">共 ' + (dueN + newN) + " 词 · 目标 " + dl + " 词/天</span>" +
      "</div>";
    var primary, hint = "";
    if (dayDone) {
      if (todayChecked) {
        primary = '<span class="checked-chip">' + icon("check", 15) + " 今日已打卡</span>";
        hint = nextPos ? "今天的目标完成了，想多背可以在旁边单独背某个单元（也会计入总进度）。" : "今天的到期复习清完了，新词也全部背完了。";
      } else {
        primary = '<button class="btn btn-checkin btn-lg btn-block" data-action="check-in">' + icon("spark", 18) + " 打卡（叮～）</button>";
        hint = "今天的背词目标完成了！点开打卡，响一声“叮”并跳到打卡日历。";
      }
    } else if (plan.queue.length > 0) {
      primary = '<button class="btn btn-primary btn-lg btn-block" data-action="start-memo">' + (mainDone > 0 ? "继续背" : "开始背") + "</button>";
      hint = "先清到期复习 " + dueN + " 个，剩下的 " + newN + " 个名额安排新词（复习优先：复习多，新词自动变少）。";
    } else {
      primary = '<span class="checked-chip">' + icon("check", 15) + " 全部单词已背完</span>";
    }
    var goalCard = '<div class="panel memo-goal-card">' +
        '<div class="memo-goal-head">' +
          '<div class="panel-label" style="margin:0">今日目标</div>' +
          dailyLearnInput() +
        "</div>" +
        goalSub + allocHTML +
        '<div class="memo-goal-actions">' + primary + "</div>" +
        (hint ? '<p class="hint-line memo-goal-hint">' + hint + "</p>" : "") +
      "</div>";

    var unitsHTML = D.units.map(function (u) {
      var st = D.unitLearnStats(u.unit);
      var done = st.learned >= st.total;
      var cur = nextPos && nextPos.unit === u.unit;
      var cls = "mu-card" + (done ? " done" : "") + (cur ? " cur" : "");
      return '<button type="button" class="' + cls + '" data-action="start-unit-memo" data-val="' + u.unit + '">' +
          '<span class="mu-badge" style="background:' + unitColors(u.unit) + '">' + unitBadge(u) + "</span>" +
          '<span class="mu-body">' +
            '<span class="mu-top"><b>' + esc(unitTitle(u)) + '</b><span class="mu-num">' + st.learned + " / " + st.total + "</span></span>" +
            bar(pctOf(st.learned, st.total), "bar-thin") +
            '<span class="mu-sub">' + (done ? "已背完 · 点进去复习" : (cur ? "顺序背词正在背这里" : (st.learned > 0 ? "背了 " + st.learned + " 个" : "还没开始"))) + "</span>" +
          "</span>" +
          '<span class="mu-go">' + (done ? "复习" : "单独背") + "</span>" +
        "</button>";
    }).join("");

    var rules = '<details class="memo-rules">' +
        "<summary>背词规则说明</summary>" +
        "<ul class='rule-list'>" +
        "<li><b>今日目标 = 复习 + 新词</b>：到期复习优先占名额，剩下的名额自动给新词（比如目标 100、到期复习 7 → 复习 7 + 新词 93）。</li>" +
        "<li><b>复习时间按认识程度排</b>：新词第一次反馈——<b>认识 → 7 天后</b>复习；<b>模糊 / 忘记 → 第二天</b>复习。到期复习的词：<b>认识</b> → 下次间隔由 FSRS 自动拉长；<b>模糊 / 忘记 → 明天</b>再复习；<b>熟知</b> → 以后永远不再复习。</li>" +
        "<li><b>当天规则</b>：点「认识」当天就算背完；点「模糊」欠 2 次「认识」、点「忘记」欠 3 次「认识」，每点一次「认识」还 1 次，欠账清零才算完成。欠账的词排在本单元最后——本单元其它词背完马上巩固，不拖到后面单元。</li>" +
        "<li><b>卡片标记</b>：卡片上橙色「复习词」= 以前背过、今天到期要复习的词；蓝色「新词」= 第一次背的词。</li>" +
        "<li><b>总进度</b>：欠账清零 = 背过这个词，计入总进度 X / " + total + "（主流程和单元单独背都算，每个词只算一次）。</li>" +
        "<li><b>单元单独背</b>：点旁边单元直接背这一课，也计入总进度，但不占今日目标。</li>" +
        "<li>每天凌晨 4 点刷新学习日（0:00–3:59 还算前一天）；进度只存在本机浏览器，换设备前请先导出备份。</li>" +
        "</ul></details>";

    return pageHead("MEMORIZE", "墨墨背词", "设置今日目标 → 点「开始背」→ 先复习到期的词，再按单元顺序背新词；想单独背哪一课，点旁边的小列表。") +
      '<div class="memo-layout">' +
        '<div class="memo-main">' + totalCard + goalCard + "</div>" +
        '<aside class="memo-side">' +
          '<div class="memo-side-head"><b>单元 · 单独背</b><span>单独背也计入总进度，不占今日目标</span></div>' +
          '<div class="mu-list">' + unitsHTML + "</div>" +
        "</aside>" +
      "</div>" + rules;
  }
  function memoCtxLine(m, w) {
    var pos = D.posInUnit(w.id);
    var parts = [];
    if (pos) {
      parts.push('<span class="memo-ctx-unit" style="background:' + unitColors(pos.unit) + '">' + esc(pos.unitName) + "</span>");
      parts.push('<span class="memo-ctx-pos">第 ' + pos.idxInUnit + " / " + pos.unitCount + " 词</span>");
    }
    if (m.kind === "unit") parts.push('<span class="memo-ctx-kind unit">单独背 · 计入总进度</span>');
    else if (m.kind === "review") parts.push('<span class="memo-ctx-kind review">到期复习</span>');
    else if (m.kind === "star") parts.push('<span class="memo-ctx-kind review">⭐ 墨墨错题重练 · 认识后移出</span>');
    else {
      var pw = D.getProg(w.id);
      var isRev = !!(pw && pw.learned);
      parts.push('<span class="memo-ctx-kind ' + (isRev ? "review" : "new") + '">' + (isRev ? "复习" : "新词") + "</span>");
      parts.push('<span class="memo-ctx-kind">今日目标 ' + D.mainDoneToday() + " / " + D.dailyLearn() + "</span>");
    }
    if (m.retry && m.retry[w.id]) {
      var pr = D.getProg(w.id);
      var debt = (pr && pr.debtDay === D.todayKey() && !pr.suspended) ? (pr.debt || 0) : 0;
      parts.push('<span class="memo-ctx-kind retry">本单元巩固' + (debt > 0 ? " · 还欠 " + debt + " 次「认识」" : "") + "</span>");
    }
    return '<div class="memo-ctx">' + parts.join("") + "</div>";
  }
  function renderMemoSession() {
    var m = App.memo;
    if (m.done) return renderMemoSummary();
    var w = D.byId[m.queue[m.idx]];
    if (!w) { m.done = true; return renderMemoSummary(); }
    var doneCount = Object.keys(m.doneSet || {}).length;
    var pct = pctOf(Math.min(doneCount, m.planTotal), m.planTotal);
    var progNow = D.getProg(w.id);
    var debtNow = (progNow && progNow.debtDay === D.todayKey() && !progNow.suspended && progNow.repeatToday) ? (progNow.debt || 0) : 0;
    var isRevWord = !!(progNow && progNow.learned);
    var cardTag = '<span class="memo-card-tag ' + (isRevWord ? "review" : "new") + '">' + (isRevWord ? "复习词" : "新词") + "</span>";
    return sessionTop("close-memo", pct, doneCount, m.planTotal, "", "已完成 ") +
      '<div class="memo-wrap">' +
        memoCtxLine(m, w) +
        '<div class="memo-card-shell">' +
        '<button class="memo-card ' + (m.flipped ? "is-flipped" : "") + '" data-action="flip-card" aria-label="翻面">' +
          cardTag +
          (m.flipped
            ? '<div class="memo-back">' +
                (w.de !== w.bare ? '<div class="memo-label">完整形式</div><div class="memo-full">' + esc(w.de) + "</div>" : "") +
                (w.pluralFull ? '<div class="memo-plural">复数 ' + esc(w.pluralFull) + (w.pluralRaw ? "（" + esc(w.pluralRaw) + "）" : "") + "</div>" : "") +
                '<div class="memo-zh">' + esc(w.zh) + "</div>" +
                '<div class="memo-meta">' + esc(w.pos) + (w.gender ? " · " + esc(w.gender) : "") + (w.article ? " · " + esc(w.article) : "") + "</div>" +
                (debtNow > 0 ? '<div class="memo-debt">还欠 ' + debtNow + ' 次「认识」才能完成</div>' : "") +
                '<div class="memo-audio-hint">' + icon("volume", 14) + " 再点卡片可重听</div>" +
              "</div>"
            : '<span class="memo-bare">' + esc(w.bare) + '</span><span class="memo-tap">' + icon("tap", 16) + " 轻点显示答案</span>") +
        "</button>" +
        starBtnHTML("memo", w.id, "star-card") +
        "</div>" +
        (m.flipped
          ? '<div class="rate-row">' +
              '<button class="rate-btn unknown" data-action="rate-word" data-val="forget"><span class="rate-key">1</span>忘记</button>' +
              '<button class="rate-btn fuzzy" data-action="rate-word" data-val="fuzzy"><span class="rate-key">2</span>模糊</button>' +
              '<button class="rate-btn know" data-action="rate-word" data-val="know"><span class="rate-key">3</span>认识</button>' +
            "</div>" +
            '<button class="rate-suspend" data-action="rate-word" data-val="suspend"><span class="rate-key">4</span><b>熟知</b> · 已完全掌握，以后不再复习</button>'
          : '<p class="memo-tip">先在心里回想，再点卡片核对 · 欠账清零（认识 / 熟知）才计入总进度</p>' +
            '<p class="memo-keys">键盘：空格 / Enter 翻面 · 翻面后 Enter 或 3 = 认识 · 2 模糊 · 1 忘记 · 4 熟知 · L 听发音</p>') +
        (m.undo ? '<button type="button" class="memo-undo" data-action="undo-memo">' + icon("chevronL", 15) + " 返回上一张（点错了可重选一次）</button>" : "") +
      "</div>";
  }
  function flipMemo() {
    var m = App.memo; if (!m || m.done) return;
    var id = m.queue[m.idx];
    if (!m.flipped) { m.flipped = true; AM.playWord(id); }
    else { AM.playWord(id); }
    render();
  }
  function rateMemo(rating) {
    var m = App.memo; if (!m || m.done || !m.flipped) return;
    var id = m.queue[m.idx];
    var prevWasRetry = !!(m.retry && m.retry[id]);
    // 返回上一张用的快照（整份进度 + 会话状态），只保留最近一次
    var undoSnap = {
      state: JSON.stringify(D.state),
      queue: m.queue.slice(), idx: m.idx,
      results: JSON.parse(JSON.stringify(m.results)),
      doneSet: JSON.parse(JSON.stringify(m.doneSet || {})),
      retry: JSON.parse(JSON.stringify(m.retry || {}))
    };
    var res = D.rateWord(id, rating);
    m.results[rating] = (m.results[rating] || 0) + 1;
    if (res.completed) {
      // 欠账清零（认识 / 熟知）才推进进度，同一个词只算一次；主流程完成的词计入今日目标
      if (m.kind === "main") D.markMainDone(id);
      // 墨墨背词错题本重练：欠账清零（认识/熟知）就移出错题本
      if (m.kind === "star") D.removeStar("memo", id);
      if (m.planSet[id] && !m.doneSet[id]) m.doneSet[id] = true;
      D.save();
    } else {
      // 还有欠账：进度不加，排到「本单元」队尾（趁热打铁：本单元剩余词背完立刻巩固，不拖到后面单元）
      m.retry = m.retry || {};
      m.retry[id] = true;
      var pending = {};
      for (var j = m.idx + 1; j < m.queue.length; j++) pending[m.queue[j]] = true;
      if (!pending[id]) {
        var unitOf = function (wid) { var x = D.byId[wid]; return x ? x.unit : 0; };
        var myUnit = unitOf(id);
        var at = -1;
        for (var k = m.queue.length - 1; k > m.idx; k--) {
          if (unitOf(m.queue[k]) === myUnit) { at = k + 1; break; }
        }
        if (at < 0) at = m.idx + 1; // 本单元没有别的词了 → 紧接着再背
        m.queue.splice(at, 0, id);
      }
      if (rating === "know") toast("还欠 " + res.debt + " 次「认识」才能完成，本单元最后再背");
      else if (rating === "fuzzy") toast("模糊：欠 2 次「认识」，本单元最后再背");
      else if (rating === "forget") toast("忘记：欠 3 次「认识」，本单元最后再背");
    }
    m.idx++;
    m.flipped = false;
    if (m.idx >= m.queue.length) m.done = true;
    // 本单元新词背完 → 进入本单元巩固，提示一下
    if (!m.done && res.completed && !prevWasRetry && m.retry && m.retry[m.queue[m.idx]]) {
      var nx = D.byId[m.queue[m.idx]];
      var nxPos = nx ? D.posInUnit(nx.id) : null;
      toast("「" + (nxPos ? nxPos.unitName : "本单元") + "」新词背完了，接着巩固还欠「认识」的词");
    }
    m.undo = undoSnap;
    render();
  }
  // 返回上一张（只允许往回倒一次）：恢复上一次评分前的进度和卡片，让用户重新选一次
  function undoMemo() {
    var m = App.memo; if (!m || !m.undo) return;
    var u = m.undo;
    try { D.state = D.normalizeState(JSON.parse(u.state)); }
    catch (e) { toast("返回失败，请重试"); return; }
    S = D.state; D.save();
    m.queue = u.queue; m.idx = u.idx; m.results = u.results;
    m.doneSet = u.doneSet; m.retry = u.retry;
    m.done = false; m.flipped = true; m.undo = null; // 只能倒一次，倒完就不能再倒
    render();
    toast("已返回上一张，重新选一次吧");
  }
  function requestSuspend() {
    var m = App.memo; if (!m || m.done || !m.flipped) return;
    var w = D.byId[m.queue[m.idx]]; if (!w) return;
    showConfirm({
      title: "把「" + w.bare + "」标为熟知？",
      text: "熟知 = 以后永远不再安排这个单词的复习（仍保留在已学记录里）。",
      ok: "熟知",
      onOk: function () { if (App.memo === m && !m.done && m.flipped) rateMemo("suspend"); }
    });
  }
  function doneSplitText(m) {
    var rev = 0, nw = 0;
    Object.keys(m.doneSet || {}).forEach(function (id) {
      if (m.reviewSet && m.reviewSet[id]) rev++; else nw++;
    });
    if (!rev && !nw) return "";
    return " 本次完成：复习 " + rev + " 个 + 新词 " + nw + " 个。";
  }
  function renderMemoSummary() {
    var m = App.memo;
    var r = m.results;
    var totalAns = (r.know || 0) + (r.fuzzy || 0) + (r.forget || 0) + (r.suspend || 0);
    var todayChecked = D.isMemoChecked();
    var dayDone = D.isDayDone();
    var learned = D.learnedCount();
    var totalWords = D.words.length;
    var mainDone = D.mainDoneToday();
    var dl = D.dailyLearn();
    var title, scoreLine = "", note = "";
    if (m.kind === "main") {
      title = dayDone ? "今日目标完成！" : "这一组背完了";
      if (dayDone && mainDone < dl && !D.nextPos()) {
        scoreLine = '<div class="result-score-line"><b>' + learned + "</b><span>/ " + totalWords + " 词 · 全部背完</span></div>";
      } else {
        scoreLine = dayDone
          ? '<div class="result-score-line"><b>' + mainDone + "</b><span>/ " + dl + " 词 · 今日目标</span></div>"
          : "";
      }
      note = "总进度：已背 " + learned + " / " + totalWords + " 词。" + (dayDone ? "" : "今日目标还差 " + Math.max(0, dl - mainDone) + " 个词。") + doneSplitText(m);
    } else if (m.kind === "unit") {
      title = "单独背完成";
      scoreLine = '<div class="result-score-line"><b>' + learned + "</b><span>/ " + totalWords + " 词 · 总进度</span></div>";
      note = "单元单独背也计入总进度，但不占今日目标。" + doneSplitText(m);
    } else if (m.kind === "star") {
      title = "墨墨错题重练完成";
      note = "欠账清零（认识 / 熟知）的词已从墨墨背词错题本移出；点错还能用「返回上一张」重选。";
    } else {
      title = "到期复习完成";
      note = "到期复习不改总进度，只按 FSRS 更新下次复习时间。";
    }
    var nums = '<div class="memo-summary-nums four">' +
        "<div><b>" + (r.know || 0) + "</b><span>认识</span></div>" +
        "<div><b>" + (r.fuzzy || 0) + "</b><span>模糊</span></div>" +
        "<div><b>" + (r.forget || 0) + "</b><span>忘记</span></div>" +
        "<div><b>" + (r.suspend || 0) + "</b><span>熟知</span></div>" +
      "</div>";
    var checkinCard = "";
    var actions = "";
    if (dayDone && m.kind !== "star") {
      checkinCard = '<div class="checkin-card ' + (todayChecked ? "done" : "") + '">' +
        '<div class="checkin-ic">' + icon("check", 26) + "</div>" +
        '<div class="checkin-copy"><b>' + (todayChecked ? "今日已打卡" : "今天的背词目标完成了！") + "</b><span>" +
          (todayChecked ? "打卡日历里已点亮 · 每天凌晨 4 点刷新学习日" : "点一下打卡，响一声“叮”，今天会点亮在打卡日历上") +
        "</span></div>" +
        (todayChecked
          ? '<a class="btn btn-secondary btn-lg" href="#/calendar">查看打卡日历</a>'
          : '<button class="btn btn-checkin btn-lg" data-action="check-in" data-scope="all">' + icon("spark", 18) + " 打卡（叮～）</button>") +
        "</div>";
      actions = '<div class="result-actions">' +
        '<button class="btn btn-primary btn-lg" data-action="close-memo">回到背词页</button>' +
        '<a class="btn btn-secondary btn-lg" href="#/calendar">打卡日历</a>' +
        '<button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>' +
        "</div>";
    } else if (m.kind === "main") {
      actions = '<div class="result-actions">' +
        '<button class="btn btn-primary btn-lg" data-action="memo-again">继续今日目标</button>' +
        '<button class="btn btn-ghost btn-lg" data-action="close-memo">回到背词页</button>' +
        "</div>";
    } else if (m.kind === "star") {
      actions = '<div class="result-actions">' +
        '<button class="btn btn-primary btn-lg" data-action="back-to-wrong">回到错题本</button>' +
        '<button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>' +
        "</div>";
    } else {
      var again = m.kind === "unit"
        ? '<button class="btn btn-primary btn-lg" data-action="start-unit-memo" data-val="' + m.unit + '">再背一遍本单元</button>'
        : '<button class="btn btn-primary btn-lg" data-action="start-review-memo">再复习一组</button>';
      actions = '<div class="result-actions">' + again +
        '<button class="btn btn-secondary btn-lg" data-action="close-memo">回到背词页</button>' +
        '<button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>' +
        "</div>";
    }
    return '<div class="result-wrap">' +
      '<div class="result-badge good">' + icon("spark", 30) + "</div>" +
      "<h2>" + title + "</h2>" + scoreLine + nums +
      '<p class="result-note">共作答 ' + totalAns + " 次。" + note + "</p>" +
      checkinCard + actions +
      (m.undo ? '<div class="result-actions"><button class="btn btn-ghost" data-action="undo-memo">' + icon("chevronL", 15) + " 返回上一张重选</button></div>" : "") +
      "</div>";
  }

  /* ---------------- 听写练习 ---------------- */
  // 今日默写进度 hero（对齐墨墨背词的总进度卡风格）
  function practiceHeroCard(pd, mode, pos) {
    var target = pd.target;
    var pct = target > 0 ? pctOf(Math.min(pd.done, target), target) : (pd.done > 0 ? 100 : 0);
    var acc = pd.done ? Math.round(pd.correct / Math.max(1, pd.done) * 100) : 0;
    var whereHTML = "现在默写到：<b>" + esc(pos.unitName) + " · 第 " + pos.idxInUnit + " / " + pos.unitCount + " 词</b>";
    return '<div class="memo-hero-card">' +
        '<div class="memo-hero-row">' +
          "<div>" +
            '<div class="memo-hero-label">今日默写进度（听写 / 默写）</div>' +
            '<div class="memo-hero-num"><b>' + pd.done + '</b><span>/ ' + target + " 题</span></div>" +
          "</div>" +
          '<div class="memo-hero-pct">' + pct + "%</div>" +
        "</div>" +
        bar(pct, "bar-green bar-bold") +
        '<div class="memo-hero-where">' + icon("headphones", 15) + "<span>" + whereHTML + " · 题型：" + esc(modeLabel(mode)) + (pd.done ? " · 正确率 " + acc + "%" : "") + "</span></div>" +
      "</div>";
  }
  // 题量总览：全部词库按单元顺序排好，高亮当前默写到的单元
  function practiceOrderOverview() {
    var us = D.unitStats("all");
    var pos = D.practicePosInfo();
    var chain = D.units.map(function (u) {
      return '<span class="us-chain-item' + (pos.unit === u.unit ? " cur" : "") + '">' + esc(unitShortLabel(u)) + " " + u.count + "</span>";
    }).join('<span class="us-chain-arrow">→</span>');
    var firstUnit = D.units[0], lastUnit = D.units[D.units.length - 1];
    var chainRange = firstUnit && lastUnit ? (unitShortLabel(firstUnit) + " → " + unitShortLabel(lastUnit)) : "";
    return '<div class="unit-stats">' +
      '<div class="us-title">全部词库 ' + us.total + " 题 · 按单元顺序排好（接着上次位置往下排）</div>" +
      '<div class="us-nums">' +
        '<div><b>' + us.total + '</b><span>共多少题</span></div>' +
        '<div><b>' + us.words + '</b><span>单词</span></div>' +
        '<div><b>' + us.sentences + '</b><span>句子 / 短语</span></div>' +
        '<div class="ok"><b>' + us.usable + '</b><span>全部可默写</span></div>' +
      "</div>" +
      '<div class="us-chain">' + chain + "</div>" +
      '<div class="us-note">默写永远从「现在默写到」的位置接着往下排（不用选范围、也不会重置位置）：按 ' + esc(chainRange) + ' 的单元顺序连续出题，一个单元出完自动接着下一单元，输入多少题就连续出多少题（全部 ' + us.total + " 词排完一圈再从 " + esc(firstUnit ? unitShortLabel(firstUnit) : "") + " 接着排）。</div>" +
      "</div>";
  }
  function practiceStartPlan() {
    var mode = S.settings.mode || "listen-de";
    var pd = D.practiceToday();
    var pos = D.practicePosInfo();
    var pool = D.words.length;
    var want = pd.remaining > 0 ? pd.remaining : (pd.target > 0 ? pd.target : 10);
    var useCnt = Math.max(0, Math.min(want, pool));
    var extraRound = pd.remaining <= 0;
    return { mode: mode, pd: pd, pos: pos, pool: pool, want: want, useCnt: useCnt, extraRound: extraRound };
  }
  function renderPracticeSetup() {
    var mode = S.settings.mode || "listen-de";
    var pd = D.practiceToday();
    var practiceChecked = D.isPracticeChecked();
    var plan = practiceStartPlan();
    var pos = plan.pos;
    var useCnt = plan.useCnt;
    var done = pd.doneFlag;
    var cards = Object.keys(MODES).map(function (k) {
      var m = MODES[k];
      return '<button class="mode-card ' + (mode === k ? "on" : "") + '" data-action="set-practice-mode" data-val="' + k + '">' +
        '<span class="mode-ic ' + m.color + '">' + icon(m.ic, 22) + "</span>" +
        '<span class="mode-body"><b>' + m.label + "</b><span>" + m.desc + "</span></span>" +
        '<span class="mode-radio">' + (mode === k ? icon("check", 14) : "") + "</span>" +
      "</button>";
    }).join("");
    var startBtn;
    if (done) startBtn = '<span class="checked-chip">' + icon("check", 15) + " 今日已练完</span>";
    else if (useCnt <= 0) startBtn = '<span class="checked-chip">' + icon("check", 15) + " 词库暂时没有可练的词</span>";
    else startBtn = '<button class="btn btn-primary btn-lg btn-block" data-action="start-practice">' + (pd.done > 0 ? "继续练当天（还剩 " + useCnt + " 题）" : "练当天（" + useCnt + " 题）") + "</button>";
    var planNote = "";
    if (!done && useCnt > 0 && useCnt < pd.remaining) {
      planNote = '<p class="hint-line" style="text-align:left">今日还差 ' + pd.remaining + " 题；全部词库共 " + plan.pool + " 个词，这轮先出 " + useCnt + " 题（排完一圈自动从头接着排）。</p>";
    }
    var statusText = done
      ? "今日已练完 " + pd.done + " / " + pd.target + " 题，收工！"
      : (pd.target > 0 ? "今天还差 " + pd.remaining + " 题" : "还没设每日题量：先在下面设个题量");
    var statusSub = "从「现在默写到」的位置按单元顺序连续出题" + (pd.done ? " · 正确率 " + Math.round(pd.correct / Math.max(1, pd.done) * 100) + "%" : "");
    var checkinHTML = "";
    if (pd.doneFlag) {
      checkinHTML = practiceChecked
        ? '<div class="checkin-card done"><div class="checkin-ic">' + icon("check", 26) + '</div><div class="checkin-copy"><b>今日默写已打卡</b><span>打卡日历里已点亮 · 每天凌晨 4 点刷新学习日</span></div><a class="btn btn-secondary btn-lg" href="#/calendar">查看打卡日历</a></div>'
        : '<div class="checkin-card"><div class="checkin-ic">' + icon("check", 26) + '</div><div class="checkin-copy"><b>今天的默写题量完成了！</b><span>点一下打卡，响一声“叮”，然后自动跳到打卡日历</span></div><button class="btn btn-checkin btn-lg" data-action="practice-check-in">' + icon("spark", 18) + " 打卡（叮～）</button></div>";
    }
    // 右侧单元列表：和墨墨背词一样，想单独练哪一课就点哪一课（单独练不计入今日题量和总进度）
    var unitCards = D.units.map(function (u) {
      var ws = D.getScopeWords("u" + u.unit);
      var cur = pos.unit === u.unit;
      return '<button type="button" class="mu-card' + (cur ? " cur" : "") + '" data-action="start-unit-practice" data-val="' + u.unit + '">' +
          '<span class="mu-badge" style="background:' + unitColors(u.unit) + '">' + unitBadge(u) + "</span>" +
          '<span class="mu-body">' +
            '<span class="mu-top"><b>' + esc(unitTitle(u)) + '</b><span class="mu-num">' + ws.length + " 题</span></span>" +
            '<span class="mu-sub">' + esc(u.de || "") + (cur ? " · 顺序默写正在这里" : " · 单独练这一课") + "</span>" +
          "</span>" +
          '<span class="mu-go">单独练</span>' +
        "</button>";
    }).join("");
    return pageHead("DICTATION", "听写 · 默写", "设好每天的题量，点「练当天」按单元顺序连续出题；想单独练哪一课，点右边单元列表（单独练不计入进度）。") +
      '<div class="memo-layout">' +
        '<div class="memo-main">' +
          practiceHeroCard(pd, mode, pos) +
          '<div class="panel memo-goal-card practice-go">' +
            '<div class="memo-goal-head">' +
              '<div class="panel-label" style="margin:0">每日默写题量（可自己输入）</div>' +
              '<span class="num-field"><input type="number" class="num-input" data-setting="dailyPractice" min="0" max="500" step="1" inputmode="numeric" value="' + pd.target + '"><span>题 / 天</span></span>' +
            "</div>" +
            '<div class="practice-go-row">' +
              '<div class="practice-go-info"><b>' + statusText + "</b><span>" + statusSub + "</span></div>" +
              '<div class="practice-go-cta">' + startBtn + "</div>" +
            "</div>" +
            planNote +
            (done ? '<p class="hint-line" style="text-align:left;margin-top:10px">明天的量明天再来练；想多练可以在右边单独练任意单元（不计入今日题量和总进度）。</p>' : "") +
            checkinHTML +
          "</div>" +
          '<details class="practice-more panel"' + (App.practiceMoreOpen ? " open" : "") + ">" +
            "<summary>调整题型 / 看默写顺序（可选）</summary>" +
            practiceOrderOverview() +
            '<div class="panel-label" style="margin-top:14px">选择题型</div>' +
            '<div class="mode-grid" style="margin-bottom:0">' + cards + "</div>" +
            '<div class="memo-limit-note" style="margin-top:16px">' + icon("cards", 16) + "<div><b>错题规则：</b>写错 / 跳过一次 = 欠 <b>3 次正确</b>；该词排在<b>本单元</b>最后一题后面再练，写对 3 次才抵消、进度 +1；再错再加 3 次。想收进错题本就在卡片上点 ⭐（不会自动收）。</div></div>" +
          "</details>" +
        "</div>" +
        '<aside class="memo-side">' +
          '<div class="memo-side-head"><b>单元 · 单独练</b><span>想单独练哪一课就点哪一课 · 不计入今日题量和总进度</span></div>' +
          '<div class="mu-list">' + unitCards + "</div>" +
        "</aside>" +
      "</div>" +
      '<div class="info-strip">' + icon("keyboard", 18) + "<div><b>判分规则：</b>大小写、标点、<b>词与词之间的空格</b>都不敏感（<b>derMann = der Mann</b>）；但把空格插进单词中间（如 <b>Gu ten</b>）会判错并提示。ä/ö/ü/ß 可写 ae/oe/ue/ss，或按 Alt+A/O/U/S；复数两点 <b>-̈</b> 按 Alt+2。</div></div>";
  }
  function practiceKey(q) { return q.wordId + "|" + q.mode; }
  // 答错 / 跳过的词排到「本单元」后面再练（和墨墨背词一样：预备二错的 5 个直接排在预备二第 39 题后，不拖到预备三之后）
  function requeuePractice(st, q) {
    var key = practiceKey(q);
    for (var j = st.idx + 1; j < st.qs.length; j++) {
      if (practiceKey(st.qs[j]) === key) return;
    }
    var w = D.byId[q.wordId];
    var myUnit = w ? w.unit : 0;
    var at = -1;
    for (var k = st.qs.length - 1; k > st.idx; k--) {
      var x = D.byId[st.qs[k].wordId];
      if (x && x.unit === myUnit) { at = k + 1; break; }
    }
    if (at < 0) at = st.idx + 1; // 本单元后面没有别的题了 → 紧接着下一题再练
    st.qs.splice(at, 0, { wordId: q.wordId, mode: q.mode });
  }
  function startPracticeSession(cfg) {
    // cfg: {mode, count, ids, wrongOnly}（错题本重练 / 旧入口用）
    var ids = cfg.ids || D.getScopeWords(cfg.scope || S.settings.scope).map(function (w) { return w.id; });
    var qs = D.buildPracticeQuestions(ids, cfg.mode, cfg.count || 10);
    if (!qs.length) { toast("这个范围暂时没有适合这种题型的词"); return; }
    App.lastPractice = { mode: cfg.mode, count: cfg.count || 10, ids: ids, wrongOnly: !!cfg.wrongOnly };
    App.practice = {
      qs: qs.slice(), idx: 0, input: "", checked: null, correct: 0, attempts: 0,
      wrongList: [], wrongOnly: !!cfg.wrongOnly, startTime: Date.now(), hint: false,
      playedIdx: -1, done: false, planTotal: qs.length, doneSet: {}, debt: {},
      attempted: {}, wrongSeen: {}, daily: false
    };
    goRoute("#/practice");
  }
  // 每日默写（练当天）：和墨墨背词同规则——全部词库按单元顺序排好，从上次默写到的位置连续出题，跨单元自动接着排
  function startPracticeDaily() {
    var plan = practiceStartPlan();
    if (plan.useCnt <= 0) { toast("词库暂时没有可默写的题"); return; }
    var startIdx = plan.pos.index;
    var qs = D.buildPracticeDailyQuestions(plan.mode, plan.useCnt, startIdx);
    if (!qs.length) { toast("词库暂时没有可默写的题"); return; }
    App.lastPractice = { mode: plan.mode, count: plan.useCnt, daily: true };
    App.practice = {
      qs: qs.slice(), idx: 0, input: "", checked: null, correct: 0, attempts: 0,
      wrongList: [], wrongOnly: false, startTime: Date.now(), hint: false,
      playedIdx: -1, done: false, planTotal: qs.length, doneSet: {}, debt: {},
      attempted: {}, wrongSeen: {},
      daily: true, startIdx: startIdx, offsetOf: {}, maxOffset: -1
    };
    qs.forEach(function (q, i) { App.practice.offsetOf[q.wordId] = i; });
    goRoute("#/practice");
  }
  // 单元单独练：跟墨墨背词的单元列表一样，只练这一个单元；不计入今日默写题量，也不推进「现在默写到」的总进度
  function startUnitPractice(unitNo) {
    unitNo = Number(unitNo);
    var ws = D.getScopeWords("u" + unitNo);
    if (!ws.length) { toast("这个单元没有可默写的词"); return; }
    var mode = S.settings.mode || "listen-de";
    var qs = ws.map(function (w) {
      return { wordId: w.id, mode: mode === "mixed" ? D.pickModeForWord(w, "mixed") : mode };
    });
    App.lastPractice = { unit: unitNo, mode: mode };
    App.practice = {
      qs: qs, idx: 0, input: "", checked: null, correct: 0, attempts: 0,
      wrongList: [], wrongOnly: false, startTime: Date.now(), hint: false,
      playedIdx: -1, done: false, planTotal: qs.length, doneSet: {}, debt: {},
      attempted: {}, wrongSeen: {}, daily: false, unitPractice: unitNo
    };
    goRoute("#/practice");
  }
  // 一道题欠账清零才算完成 → 把默写进度往前推（跨天接着上次的位置排）
  function advancePracticePos(st, wordId) {
    if (!st || !st.daily || !st.offsetOf) return;
    var off = st.offsetOf[wordId];
    if (off == null) return;
    if (off > (st.maxOffset == null ? -1 : st.maxOffset)) {
      st.maxOffset = off;
      D.setPracticePosIndex(st.startIdx + off + 1);
    }
  }
  function startPracticeWrong() {
    var ids = D.starIds("practice");
    if (!ids.length) { toast("听写练习错题本是空的：在听写卡片上点 ⭐ 加星就会收进来"); return; }
    startPracticeSession({ mode: "mixed", count: ids.length, ids: ids, wrongOnly: true });
  }
  function renderPracticeSession() {
    var st = App.practice;
    if (st.done) return renderPracticeSummary();
    var q = st.qs[st.idx];
    var w = D.byId[q.wordId];
    if (!w) { st.done = true; return renderPracticeSummary(); }
    var meta = MODES[q.mode];
    var pos = D.posInUnit(w.id);
    var isZhInput = q.mode === "listen-zh";
    var doneCount = Object.keys(st.doneSet || {}).length;
    var pct = pctOf(Math.min(doneCount, st.planTotal), st.planTotal);
    var prompt;
    if (q.mode === "zh-de") {
      prompt = '<div class="prompt-zh">' + esc(w.zh) + '</div><div class="prompt-hint">写出德语 · 名词请带冠词</div>';
    } else {
      prompt = '<button class="audio-orb" data-action="play-word" data-id="' + w.id + '" aria-label="播放发音">' + icon("volume", 34) + "</button>" +
        '<div class="prompt-hint">' + (q.mode === "listen-de" ? "听发音，写出德语" : "听发音，写出中文意思") + "</div>";
    }
    var hintHTML = "";
    if (st.hint) {
      if (isZhInput) {
        var zh = (w.zh || "").replace(/^[（(]/, "");
        hintHTML = '<div class="hint-box">首字「' + esc(zh.charAt(0)) + "」· 共 " + zh.length + " 个字符</div>";
      } else if (w.kind === "noun") {
        hintHTML = '<div class="hint-box">首字母「' + esc(w.bare.charAt(0)) + "」· 共 " + w.bare.length + " 个字母 · 名词（" + esc(w.gender || "") + "，" + esc(w.article || "") + "）</div>";
      } else {
        var parts = w.bare.split(/\s+/);
        hintHTML = parts.length > 1
          ? '<div class="hint-box">共 ' + parts.length + " 个词 · 以「" + esc(w.bare.charAt(0)) + "」开头</div>"
          : '<div class="hint-box">首字母「' + esc(w.bare.charAt(0)) + "」· 共 " + w.bare.length + " 个字母 · " + esc(w.pos) + "</div>";
      }
    }
    var inputArea = '<div class="input-wrap">' +
        '<input id="practice-input" class="big-input" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" ' +
          'lang="' + (isZhInput ? "zh-CN" : "de") + '" placeholder="' + (isZhInput ? "输入中文意思…" : "输入德语…") + '" value="' + esc(st.input) + '" ' + (st.checked ? "disabled" : "") + ">" +
        (isZhInput ? "" : umlautBar("umlaut-practice")) +
      "</div>" +
      '<div class="hint-row">' +
        '<button class="link-btn" data-action="show-hint" ' + (st.hint ? "disabled" : "") + ">" + (st.hint ? "已显示提示" : "给点提示") + "</button>" +
        "<span class=\"hint-mode\">" + meta.label + "</span>" +
      "</div>" + hintHTML;

    var actions;
    if (!st.checked) {
      actions = '<div class="quiz-actions">' +
        '<button class="btn btn-ghost" data-action="skip-practice">不会，看答案</button>' +
        '<button class="btn btn-primary btn-lg" data-action="check-practice">检查</button>' +
      "</div>";
    } else {
      var fb = st.checked;
      var your = fb.your || "（空）";
      var mainAnswer = q.mode === "listen-zh" ? w.zh : w.de;
      var subLine = q.mode === "listen-zh" ? w.de + (w.pluralFull ? " · " + w.pluralFull : "") : w.zh + (w.pluralFull ? " · 复数 " + w.pluralFull : "");
      actions = '<div class="feedback ' + (fb.ok ? "ok" : "bad") + '">' +
          '<div class="fb-head">' + feedbackIcon(fb.ok) + "<b>" + (fb.ok ? "答对了！" : (fb.skipped ? "跳过 · 记住它" : "答错了")) + "</b></div>" +
          (fb.ok ? "" : '<div class="fb-row"><span>你的答案</span><b class="fb-your">' + esc(your) + "</b></div>") +
          '<div class="fb-row"><span>正确答案</span><b class="fb-answer">' + esc(mainAnswer) + "</b></div>" +
          '<div class="fb-row"><span>释义 / 形式</span><b>' + esc(subLine) + "</b></div>" +
          (fb.note ? '<div class="fb-note">' + esc(fb.note) + "</div>" : "") +
          (fb.ok && !fb.completed ? '<div class="fb-note">答对了！但这道题还欠 <b>' + fb.debtLeft + "</b> 次正确，已排到队尾，继续写。</div>" : "") +
          (!fb.ok ? '<div class="fb-note">错一次欠 3 次正确，已排到队尾；这道题现在共欠 <b>' + (fb.debtLeft || 0) + "</b> 次正确。</div>" : "") +
          (fb.ok && fb.completed && fb.repaid ? '<div class="fb-note">欠账清零，这题完成。</div>' : "") +
          '<div class="fb-note">词性：' + esc(w.pos) + (w.gender ? " · " + esc(w.gender) : "") + (w.article ? " · 冠词 " + esc(w.article) : "") + "</div>" +
        "</div>" +
        '<div class="quiz-actions"><button class="btn btn-primary btn-lg btn-block" data-action="next-practice">' + (st.idx + 1 >= st.qs.length ? "查看结果" : "下一题") + " " + icon("arrow", 18) + "</button></div>";
    }
    var pdNow = D.practiceToday();
    var kickerInfo = esc(pos.unitName) + " · 第 " + pos.idxInUnit + " / " + pos.unitCount + " 词" + (st.unitPractice ? " · 单独练" : " · 今日 " + pdNow.done + "/" + pdNow.target);
    return sessionTop("close-practice", pct, doneCount, st.planTotal, '<button class="icon-btn" data-action="toggle-rate" title="语速">' + (AM.getRate() < 0.88 ? "0.8×" : "1×") + "</button>", "已完成 ") +
      '<div class="quiz-wrap">' +
        '<div class="quiz-card">' +
          '<div class="quiz-kicker"><span class="chip chip-' + meta.color + '">' + meta.label + "</span>" +
            (st.unitPractice ? '<span class="chip chip-blue">单独练 · 不计入进度</span>' : "") +
            '<span class="quiz-unit">' + kickerInfo + "</span>" + starBtnHTML("practice", w.id, "star-inline") + "</div>" +
          '<div class="quiz-prompt">' + prompt + "</div>" +
          inputArea +
          actions +
        "</div>" +
      "</div>";
  }
  function checkPractice() {
    var st = App.practice; if (!st || st.checked || st.done) return;
    var q = st.qs[st.idx]; var w = D.byId[q.wordId];
    var res = q.mode === "listen-zh" ? D.gradeZh(w, st.input) : D.gradeGerman(w, st.input);
    if (res.empty) { toast("先写点什么吧"); return; }
    var key = practiceKey(q);
    var wasAttempted = !!st.attempted[key];
    st.attempted[key] = true;
    st.attempts = (st.attempts || 0) + 1;
    var ok = !!res.ok, completed = false, debtLeft = 0, firstTry = false, repaid = false;
    if (ok) {
      // 听写练习错题本重练：写对就移出错题本
      if (st.wrongOnly) D.removeStar("practice", w.id);
      if ((st.debt[key] || 0) > 0) {
        st.debt[key] -= 1;
        debtLeft = st.debt[key];
        repaid = true;
        if (debtLeft === 0) completed = true;
      } else {
        completed = true;
      }
      if (completed) {
        if (!st.doneSet[key]) {
          st.doneSet[key] = true;
          if (!wasAttempted) { st.correct++; firstTry = true; }
          // 单元单独练不计入今日默写题量
          if (!st.unitPractice) D.recordPractice(firstTry);
        }
        advancePracticePos(st, w.id);
      } else {
        requeuePractice(st, q);
      }
    } else {
      st.debt[key] = (st.debt[key] || 0) + 3;
      debtLeft = st.debt[key];
      // 不再自动收进错题本：只有卡片上点 ⭐ 加星的词才进
      if (!st.wrongSeen[key]) { st.wrongSeen[key] = true; st.wrongList.push({ wordId: w.id, mode: q.mode, your: st.input, skipped: false }); }
      requeuePractice(st, q);
    }
    st.checked = { ok: ok, note: res.note || "", your: st.input, completed: completed, debtLeft: debtLeft, repaid: repaid };
    D.recordDaily(ok);
    render();
  }
  function skipPractice() {
    var st = App.practice; if (!st || st.checked || st.done) return;
    var q = st.qs[st.idx]; var w = D.byId[q.wordId];
    var key = practiceKey(q);
    st.attempted[key] = true;
    st.attempts = (st.attempts || 0) + 1;
    st.debt[key] = (st.debt[key] || 0) + 3;
    var debtLeft = st.debt[key];
    if (!st.wrongSeen[key]) { st.wrongSeen[key] = true; st.wrongList.push({ wordId: w.id, mode: q.mode, your: "", skipped: true }); }
    requeuePractice(st, q);
    st.checked = { ok: false, skipped: true, note: "先记住完整形式，排到本单元后面要写对 3 次才算完成。", your: "", completed: false, debtLeft: debtLeft };
    D.recordDaily(false);
    render();
  }
  function nextPractice() {
    var st = App.practice; if (!st) return;
    if (st.idx + 1 >= st.qs.length) { st.done = true; render(); return; }
    st.idx++; st.input = ""; st.checked = null; st.hint = false;
    render();
  }
  function renderPracticeSummary() {
    var st = App.practice;
    var total = st.planTotal || st.qs.length;
    var acc = pctOf(st.correct, total);
    var sec = (Date.now() - st.startTime) / 1000;
    var wrongItems = st.wrongList.map(function (it) {
      var w = D.byId[it.wordId];
      return '<div class="review-row bad">' +
        '<div class="review-main"><div class="review-de">' + esc(w.de) + '</div><div class="review-zh">' + esc(w.zh) + "</div></div>" +
        '<div class="review-side"><span class="chip chip-gray">' + modeLabel(it.mode) + "</span>" +
        (it.skipped ? '<span class="review-your">跳过</span>' : (it.your ? '<span class="review-your">你写：' + esc(it.your) + "</span>" : "")) + "</div></div>";
    }).join("");
    var canWrong = st.wrongList.length > 0;
    // 单元单独练：单独结算，不计入今日默写题量 / 总进度
    if (st.unitPractice) {
      var uName = D.scopeLabel("u" + st.unitPractice);
      return '<div class="result-wrap">' +
        '<div class="result-badge ' + (acc >= 80 ? "good" : "") + '">' + icon("spark", 30) + "</div>" +
        "<h2>单独练习完成</h2>" +
        '<div class="result-score-line"><b>' + st.correct + "</b><span>/ " + total + " 题一次答对</span></div>" +
        '<div class="result-meta">' + esc(uName) + " · 一次答对率 " + acc + "% · 共作答 " + (st.attempts || total) + " 次 · 用时 " + D.fmtTime(sec) + "</div>" +
        (canWrong ? '<div class="review-list"><div class="review-title">这次错的（' + st.wrongList.length + "）</div>" + wrongItems + "</div>" : '<p class="result-note">全对，太强了！</p>') +
        '<div class="memo-limit-note" style="text-align:left">' + icon("cards", 16) + "<div><b>单独练习不计入</b>今日默写题量和「现在默写到」的总进度；想收进错题本就在卡片上点 ⭐。</div></div>" +
        '<div class="result-actions">' +
          '<button class="btn btn-primary btn-lg" data-action="start-unit-practice" data-val="' + st.unitPractice + '">再练一遍本单元</button>' +
          '<button class="btn btn-secondary btn-lg" data-action="close-practice">回到听写页</button>' +
          '<button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>' +
        "</div></div>";
    }
    var pd = D.practiceToday();
    var pChecked = D.isPracticeChecked();
    var todayCard = "";
    if (!st.wrongOnly) {
      if (pd.doneFlag) {
        todayCard = pChecked
          ? '<div class="checkin-card done"><div class="checkin-ic">' + icon("check", 26) + '</div><div class="checkin-copy"><b>今日默写已打卡</b><span>打卡日历里已点亮 · 今天默写 ' + pd.done + " / " + pd.target + ' 题</span></div><a class="btn btn-secondary btn-lg" href="#/calendar">查看打卡日历</a></div>'
          : '<div class="checkin-card"><div class="checkin-ic">' + icon("check", 26) + '</div><div class="checkin-copy"><b>今天的默写题量完成了！</b><span>今天默写 ' + pd.done + " / " + pd.target + ' 题 · 点一下打卡，响一声“叮”并跳到打卡日历</span></div><button class="btn btn-checkin btn-lg" data-action="practice-check-in">' + icon("spark", 18) + " 打卡（叮～）</button></div>";
      } else {
        todayCard = '<div class="memo-limit-note">' + icon("cards", 16) + "<div><b>今日默写进度：" + pd.done + " / " + pd.target + " 题</b>还差 " + pd.remaining + " 题，点「继续练当天」接着练。</div></div>";
      }
    }
    var actionsHTML;
    if (st.wrongOnly) {
      actionsHTML = '<button class="btn btn-primary btn-lg" data-action="back-to-wrong">回到错题本</button><button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>';
    } else if (pd.doneFlag) {
      actionsHTML = '<button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>';
    } else {
      actionsHTML = '<button class="btn btn-primary btn-lg" data-action="close-practice">继续练当天（还差 ' + pd.remaining + ' 题）</button><button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>';
    }
    return '<div class="result-wrap">' +
      '<div class="result-badge ' + (acc >= 80 ? "good" : "") + '">' + icon("spark", 30) + "</div>" +
      "<h2>" + (st.wrongOnly ? "听写错题重练完成" : "听写完成") + "</h2>" +
      '<div class="result-score-line"><b>' + st.correct + "</b><span>/ " + total + " 题一次答对</span></div>" +
      '<div class="result-meta">一次答对率 ' + acc + "% · 共作答 " + (st.attempts || total) + " 次 · 用时 " + D.fmtTime(sec) + (st.wrongOnly ? " · 写对即移出听写练习错题本" : " · 今日默写 " + pd.done + " / " + pd.target + " 题") + "</div>" +
      (canWrong ? '<div class="review-list"><div class="review-title">这次错的（' + st.wrongList.length + "）</div>" + wrongItems + "</div>" : '<p class="result-note">全对，太强了！</p>') +
      todayCard +
      '<div class="result-actions">' + actionsHTML + "</div></div>";
  }

  /* ---------------- 模拟考试 ---------------- */
  var EXAM_TYPES = {
    vocab: { label: "词汇考察", desc: "只考词汇，不考语法", ic: "keyboard", color: "green" },
    mixed: { label: "混合考察", desc: "50% 词汇 + 50% 语法", ic: "shuffle", color: "purple" },
    grammar: { label: "语法考察", desc: "只考语法，不分单元，全部 13 章一起考", ic: "book", color: "blue" }
  };
  function examTypeOf(t) { return EXAM_TYPES[t] ? t : "mixed"; }
  function examTypeLabel(t) { return EXAM_TYPES[examTypeOf(t)].label; }
  function renderExamSetup() {
    var cnt = S.settings.examCount || 20;
    var scope = S.settings.scope || "all";
    var type = examTypeOf(S.settings.examType);
    var words = D.getScopeWords(scope);
    var gIds = D.getScopeGrammar(scope);
    var gPoolScope = D.getScopeGrammarQuestions(scope);
    var allG = D.gQuestions;
    var maxQ = type === "vocab" ? words.length : (type === "grammar" ? allG.length : words.length + gPoolScope.length);
    var gNames = gIds.map(function (id) { var ch = D.gById[id]; return ch ? ch.no + " " + esc(ch.title) : id; }).join(" · ");
    var typeCards = Object.keys(EXAM_TYPES).map(function (k) {
      var t = EXAM_TYPES[k];
      return '<button class="mode-card type-card ' + (type === k ? "on" : "") + '" data-action="set-exam-type" data-val="' + k + '">' +
        '<span class="mode-ic ' + t.color + '">' + icon(t.ic, 22) + "</span>" +
        '<span class="mode-body"><b>' + t.label + "</b><span>" + t.desc + "</span></span>" +
        '<span class="mode-radio">' + (type === k ? icon("check", 14) : "") + "</span>" +
      "</button>";
    }).join("");

    var scopeBlock = "";
    var mixBlock = "";
    if (type === "grammar") {
      scopeBlock = '<div class="exam-scope-note">' + icon("book", 16) + "<div><b>语法考察不分单元：</b>全部单元、全部 13 章一起考（共 " + allG.length + " 道语法题可抽），选哪个单元都不影响。</div></div>";
      mixBlock = '<div class="exam-mix">' +
        '<div class="mix-item"><span class="mix-dot purple"></span><b>100%</b> 语法题（选择 / 填空，来自全部 13 章、共 ' + allG.length + " 题）</div>" +
      "</div>";
    } else if (type === "vocab") {
      scopeBlock = '<div class="panel-label">考试范围（词汇）</div>' + scopePills() +
        '<div class="exam-scope-note">' + icon("keyboard", 16) + "<div><b>词汇范围：</b>" + esc(D.scopeLabel(scope)) + " → 共 " + words.length + " 个词（全部可考，不出语法题）</div></div>";
      mixBlock = '<div class="exam-mix">' +
        '<div class="mix-item"><span class="mix-dot green"></span><b>100%</b> 词汇听写（听音写词 / 听音写中文 / 看中文写德语，来自' + esc(D.scopeLabel(scope)) + " 共 " + words.length + " 词）</div>" +
      "</div>";
    } else {
      var scopeNote = scope === "all"
        ? "全部单元 → 语法题来自 <b>13 章全部语法</b>（共 " + gPoolScope.length + " 道可抽）"
        : esc(D.scopeLabel(scope)) + " → 语法题<b>只来自本单元关联的 " + gIds.length + " 个语法点</b>（共 " + gPoolScope.length + " 道可抽）：" + gNames;
      scopeBlock = '<div class="panel-label">考试范围（词汇 + 语法）</div>' + scopePills() +
        '<div class="exam-scope-note">' + icon("book", 16) + "<div><b>词汇/语法范围：</b>词汇来自 " + esc(D.scopeLabel(scope)) + "（" + words.length + " 词）；" + scopeNote + "</div></div>";
      mixBlock = '<div class="exam-mix">' +
        '<div class="mix-item"><span class="mix-dot green"></span><b>50%</b> 词汇听写（来自' + esc(D.scopeLabel(scope)) + " 共 " + words.length + " 词）</div>" +
        '<div class="mix-item"><span class="mix-dot purple"></span><b>50%</b> 语法题（来自' + (scope === "all" ? "13 章语法" : "本单元的 " + gIds.length + " 个语法点") + "）</div>" +
      "</div>";
    }
    return pageHead("MOCK EXAM", "模拟考试", "三种试卷：词汇考察 / 混合考察（50%+50%）/ 语法考察（全部 13 章）。") +
      '<div class="panel">' +
        '<div class="panel-label">试卷类型</div>' +
        '<div class="exam-type-grid">' + typeCards + "</div>" +
        scopeBlock +
        '<div class="panel-label">题量</div>' + countPills("set-exam-count", [20, 40, 60], cnt) +
        mixBlock +
        '<button class="btn btn-primary btn-lg btn-block" data-action="start-exam">开始' + EXAM_TYPES[type].label + "（" + Math.min(cnt, maxQ) + " 题）</button>" +
      "</div>" +
      '<div class="info-strip">' + icon("clock", 18) + "<div><b>考试规则：</b>作答时看不到对错；可随时切题、看答题卡；交卷后立刻出分、逐题解析，错题自动进错题本。</div></div>";
  }
  function startExam(scope, count, type) {
    scope = scope || S.settings.scope || "all";
    count = count || S.settings.examCount || 20;
    type = examTypeOf(type || S.settings.examType);
    var qs = D.buildExamQuestions(scope, count, type);
    if (!qs.length) { toast("没有可考的题目"); return; }
    App.lastExam = { scope: scope, count: count, type: type };
    App.exam = { qs: qs, idx: 0, answers: new Array(qs.length).fill(null), startTime: Date.now(), timerId: null, submitted: false, result: null, scope: scope, type: type };
    App.sheetOpen = false;
    goRoute("#/exam");
  }
  // 模拟考试错题本重考：把错题（词汇 + 语法混合）用考试界面再考一遍，答对就移出错题本
  // keys：只重考其中几题（错题本单题重做传 1 个 key）；不传 = 一键重考整个错题本
  function startExamStarRetry(keys) {
    var wanted = null;
    if (keys && keys.length) { wanted = {}; keys.forEach(function (k) { wanted[k] = true; }); }
    var entries = D.examStarEntries();
    var qs = [];
    function pick(list) {
      list.forEach(function (e) {
        if (e.kind === "vocab" && D.byId[e.wordId]) qs.push({ kind: "vocab", wordId: e.wordId, mode: e.mode || "listen-de" });
        else if (e.kind === "grammar" && D.gQById[e.qid]) qs.push({ kind: "grammar", qid: e.qid });
      });
    }
    if (wanted) pick(entries.filter(function (e) { return wanted[e.key]; }));
    if (!qs.length) { qs = []; pick(entries); wanted = null; }   // 单题已移出 → 退回到整个错题本
    if (!qs.length) { toast("模拟考试错题本是空的：考试答错会自动收进来，也可以点 ⭐ 加星"); render(); return; }
    App.lastExam = { retryStar: true, keys: wanted ? Object.keys(wanted) : null };
    App.exam = { qs: qs, idx: 0, answers: new Array(qs.length).fill(null), startTime: Date.now(), timerId: null, submitted: false, result: null, scope: "all", type: "mixed", retryStar: true, single: !!(wanted && keys && keys.length) };
    App.sheetOpen = false;
    goRoute("#/exam");
  }
  function clearExamTimer() {
    if (App.exam && App.exam.timerId) { clearInterval(App.exam.timerId); App.exam.timerId = null; }
  }
  function startExamTimer() {
    if (!App.exam || App.exam.timerId) return;
    App.exam.timerId = setInterval(function () {
      if (!App.exam || App.exam.result) { clearExamTimer(); return; }
      var el = document.getElementById("exam-timer");
      if (el) el.textContent = D.fmtTime((Date.now() - App.exam.startTime) / 1000);
    }, 500);
  }
  function examQuestionHTML() {
    var ex = App.exam; var q = ex.qs[ex.idx]; var ans = ex.answers[ex.idx];
    if (q.kind === "vocab") {
      var w = D.byId[q.wordId];
      var isZh = q.mode === "listen-zh";
      var prompt = q.mode === "zh-de"
        ? '<div class="prompt-zh">' + esc(w.zh) + "</div>"
        : '<button class="audio-orb" data-action="play-word" data-id="' + w.id + '" aria-label="播放发音">' + icon("volume", 32) + "</button>";
      var hint = q.mode === "zh-de" ? "写出德语 · 名词请带冠词" : (q.mode === "listen-de" ? "听发音，写出德语" : "听发音，写出中文意思");
      return '<div class="quiz-kicker"><span class="chip chip-' + MODES[q.mode].color + '">' + modeLabel(q.mode) + '</span><span class="quiz-unit">词汇 · ' + esc(w.unitName) + "</span></div>" +
        '<div class="exam-prompt">' + prompt + '<div class="prompt-hint">' + hint + "</div></div>" +
        '<input id="exam-input" class="big-input" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" lang="' + (isZh ? "zh-CN" : "de") + '" placeholder="' + (isZh ? "输入中文意思…" : "输入德语…") + '" value="' + esc(ans == null ? "" : ans) + '">' +
        (isZh ? "" : umlautBar("umlaut-exam"));
    }
    var gq = D.gQById[q.qid];
    var ch = D.gById[gq.chapterId];
    var kicker = '<div class="quiz-kicker"><span class="chip chip-purple">语法 · ' + ch.no + " " + esc(ch.title) + "</span></div>";
    if (gq.type === "choice") {
      return kicker + '<div class="exam-q-text">' + esc(gq.q) + "</div>" +
        '<div class="options">' + gq.options.map(function (o, i) {
          return '<button class="option ' + (ans === i ? "selected" : "") + '" data-action="exam-option" data-val="' + i + '"><span class="opt-key">' + "ABCD"[i] + "</span><span>" + esc(o) + "</span></button>";
        }).join("") + "</div>";
    }
    return kicker + '<div class="exam-q-text">' + esc(gq.q) + "</div>" +
      '<input id="exam-input" class="big-input" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" lang="de" placeholder="填入正确的词…" value="' + esc(ans == null ? "" : ans) + '">' +
      umlautBar("umlaut-exam");
  }
  function renderExamRunner() {
    var ex = App.exam;
    var total = ex.qs.length;
    var answered = ex.answers.filter(function (a) { return a !== null && a !== "" && a !== undefined; }).length;
    var sheet = ex.qs.map(function (q, i) {
      var cls = i === ex.idx ? "current" : ((ex.answers[i] !== null && ex.answers[i] !== "") ? "answered" : "");
      return '<button class="sheet-num ' + cls + '" data-action="exam-jump" data-val="' + i + '">' + (i + 1) + "</button>";
    }).join("");
    return '<div class="session-top">' +
        '<button class="icon-btn" data-action="close-exam" aria-label="退出考试">' + icon("x", 22) + "</button>" +
        '<div class="session-bar">' + bar(pctOf(ex.idx, total)) + "</div>" +
        '<div class="exam-top-right"><span class="exam-timer" id="exam-timer">' + D.fmtTime((Date.now() - ex.startTime) / 1000) + "</span>" +
        '<button class="icon-btn only-mobile" data-action="toggle-sheet" aria-label="答题卡">' + icon("grid", 20) + "</button></div>" +
      "</div>" +
      '<div class="exam-layout">' +
        '<div class="exam-main">' +
          '<div class="exam-progress-line"><span>' + (ex.retryStar ? (ex.single ? "错题重做" : "错题重练") : examTypeLabel(ex.type)) + " · 第 " + (ex.idx + 1) + " / " + total + " 题</span><span>已答 " + answered + " 题</span></div>" +
          '<div class="card exam-card">' + examQuestionHTML() + "</div>" +
          '<div class="exam-nav">' +
            '<button class="btn btn-secondary" data-action="exam-prev" ' + (ex.idx === 0 ? "disabled" : "") + ">" + icon("chevronL", 16) + " 上一题</button>" +
            (ex.idx + 1 < total
              ? '<button class="btn btn-primary" data-action="exam-next">下一题 ' + icon("chevron", 16) + "</button>"
              : '<button class="btn btn-primary" data-action="exam-submit">检查并交卷</button>') +
          "</div>" +
        "</div>" +
        '<aside class="exam-sheet ' + (App.sheetOpen ? "open" : "") + '">' +
          '<div class="sheet-head"><b>答题卡</b><span>' + answered + " / " + total + "</span></div>" +
          '<div class="sheet-grid">' + sheet + "</div>" +
          '<div class="sheet-legend"><span><i class="lg answered"></i>已答</span><span><i class="lg current"></i>当前</span><span><i class="lg"></i>未答</span></div>' +
          '<button class="btn btn-primary btn-block" data-action="exam-submit">交卷</button>' +
        "</aside>" +
      "</div>";
  }
  function finishExam() {
    var ex = App.exam; if (!ex || ex.result) return;
    clearExamTimer();
    var correct = 0, wrongs = [], vTotal = 0, vCorrect = 0, gTotal = 0, gCorrect = 0, autoAdded = 0;
    ex.qs.forEach(function (q, i) {
      var ans = ex.answers[i];
      if (q.kind === "vocab") {
        vTotal++;
        var w = D.byId[q.wordId];
        var res = q.mode === "listen-zh" ? D.gradeZh(w, ans || "") : D.gradeGerman(w, ans || "");
        var ok = !!res.ok;
        if (ok) {
          vCorrect++; correct++;
          // 模拟考试错题本重练：答对就移出
          if (ex.retryStar) D.removeExamStar(D.examWrongKey({ kind: "vocab", wordId: w.id }));
        } else {
          // 答错自动收进模拟考试错题本（⭐ 加星机制保留，两种方式都进同一个错题本）
          if (!ex.retryStar) {
            var vkey = D.examWrongKey({ kind: "vocab", wordId: w.id });
            if (!D.isExamStarred(vkey)) { D.setExamStar(vkey, { kind: "vocab", wordId: w.id, mode: q.mode }); autoAdded++; }
          }
          wrongs.push({ kind: "vocab", wordId: w.id, mode: q.mode, label: modeLabel(q.mode) + " · " + w.de, q: q.mode === "listen-zh" ? "听音写中文（" + w.speak + "）" : (q.mode === "zh-de" ? w.zh : "听音写词"), your: ans || "（未答）", answer: q.mode === "listen-zh" ? w.zh : w.de, extra: w.zh + (w.pluralFull ? " · 复数 " + w.pluralFull : ""), exp: res.note || "" });
        }
        D.recordDaily(ok);
      } else {
        gTotal++;
        var gq = D.gQById[q.qid];
        var ok2, your, answerText;
        if (gq.type === "choice") {
          ok2 = ans === gq.a;
          your = (ans == null) ? "（未答）" : gq.options[ans];
          answerText = gq.options[gq.a];
        } else {
          ok2 = D.gradeFill(ans || "", gq.a);
          your = ans || "（未答）";
          answerText = gq.a.join(" / ");
        }
        if (ok2) {
          gCorrect++; correct++;
          if (ex.retryStar) D.removeExamStar(D.examWrongKey({ kind: "grammar", qid: gq.id }));
        } else {
          // 答错自动收进模拟考试错题本（⚠️ 按题号 qid 收；同一道语法题在语法 13 章错题本里另有一份）
          if (!ex.retryStar) {
            var gkey = D.examWrongKey({ kind: "grammar", qid: gq.id });
            if (!D.isExamStarred(gkey)) { D.setExamStar(gkey, { kind: "grammar", qid: gq.id }); autoAdded++; }
          }
          wrongs.push({ kind: "grammar", qid: gq.id, label: "语法 · " + gq.chapterNo + " " + gq.chapterTitle, q: gq.q, your: your, answer: answerText, exp: gq.exp });
        }
        D.recordDaily(ok2);
      }
    });
    var total = ex.qs.length;
    var score = Math.round(correct / total * 100);
    ex.result = { correct: correct, total: total, score: score, wrongs: wrongs, vTotal: vTotal, vCorrect: vCorrect, gTotal: gTotal, gCorrect: gCorrect, autoAdded: autoAdded, time: (Date.now() - ex.startTime) / 1000 };
    if (!ex.retryStar) {
      S.exams.unshift({ date: Date.now(), score: score, correct: correct, total: total, scope: ex.scope, type: ex.type || "mixed" });
      S.exams = S.exams.slice(0, 12);
    }
    D.save();
    if (autoAdded > 0) toast("答错的 " + autoAdded + " 题已自动收进模拟考试错题本");
    render();
  }
  function renderExamResult() {
    var ex = App.exam; var r = ex.result;
    var wrongHTML = r.wrongs.map(function (it) {
      var key = D.examWrongKey(it);
      return '<div class="review-row bad">' +
        '<div class="review-top"><span class="chip ' + (it.kind === "vocab" ? "chip-green" : "chip-purple") + '">' + esc(it.label) + "</span>" + starBtnHTML("exam", key, "star-inline review-star") + "</div>" +
        '<div class="review-q">' + esc(it.q) + "</div>" +
        '<div class="fb-row"><span>你的答案</span><b class="fb-your">' + esc(it.your) + "</b></div>" +
        '<div class="fb-row"><span>正确答案</span><b class="fb-answer">' + esc(it.answer) + "</b></div>" +
        (it.extra ? '<div class="fb-note">' + esc(it.extra) + "</div>" : "") +
        (it.exp ? '<div class="fb-note">解析：' + esc(it.exp) + "</div>" : "") +
      "</div>";
    }).join("");
    var actionsHTML = ex.retryStar
      ? '<button class="btn btn-primary btn-lg" data-action="exam-again">再练一次</button>' +
        '<button class="btn btn-secondary btn-lg" data-action="back-to-wrong">回到错题本</button>' +
        '<button class="btn btn-ghost btn-lg" data-action="exit-home">回首页</button>'
      : '<button class="btn btn-primary btn-lg" data-action="exam-again">再考一次</button>' +
        '<button class="btn btn-secondary btn-lg" data-action="exit-home">回首页</button>';
    return '<div class="result-wrap wide">' +
      '<div class="result-badge ' + (r.score >= 60 ? "good" : "") + '">' + icon("spark", 30) + "</div>" +
      "<h2>" + (ex.retryStar ? (ex.single ? "错题重做结束" : "错题重练结束") : "考试结束") + "</h2>" +
      '<div class="result-score"><b>' + r.score + "</b><span>分</span></div>" +
      '<div class="result-meta">' + (ex.retryStar ? (ex.single ? "模拟考试错题重做" : "模拟考试错题重练") : examTypeLabel(ex.type)) + " · 答对 " + r.correct + " / " + r.total + " · 用时 " + D.fmtTime(r.time) + (ex.retryStar ? " · 答对即移出模拟考试错题本" : " · " + (r.score >= 60 ? "及格" : "未及格")) + "</div>" +
      (function () {
        var bd = "";
        if (r.vTotal > 0) bd += '<div class="bd-item"><span>词汇听写</span><b>' + r.vCorrect + " / " + r.vTotal + "</b>" + bar(pctOf(r.vCorrect, r.vTotal), "bar-thin") + "</div>";
        if (r.gTotal > 0) bd += '<div class="bd-item"><span>语法题</span><b>' + r.gCorrect + " / " + r.gTotal + "</b>" + bar(pctOf(r.gCorrect, r.gTotal), "bar-thin") + "</div>";
        return bd ? '<div class="breakdown ' + (r.vTotal > 0 && r.gTotal > 0 ? "" : "single") + '">' + bd + "</div>" : "";
      })() +
      (r.wrongs.length ? '<div class="review-list"><div class="review-title">' + (ex.retryStar ? "还错的（" : "错题回顾（") + r.wrongs.length + "）" + (ex.retryStar ? " · 答对的已移出，还错的留在模拟考试错题本" : " · 已自动收进模拟考试错题本（点 ⭐ 可移出）") + "</div>" + wrongHTML + "</div>" : '<p class="result-note">' + (ex.retryStar ? (ex.single ? "全对！这道题已移出模拟考试错题本。" : "全对！模拟考试错题本已清空。") : "满分！这一套卷子没有错题。") + "</p>") +
      '<div class="result-actions">' + actionsHTML + "</div></div>";
  }

  /* ---------------- 语法 ---------------- */
  function renderGrammarList() {
    var stats = D.getStats();
    var cards = D.grammar.map(function (ch, i) {
      var g = S.grammar[ch.id];
      var done = g && g.done > 0;
      var color = unitColors(i + 1);
      return '<a class="g-card" href="#/grammar/' + ch.id + '" style="--gc:' + color + '">' +
        '<span class="g-card-no">' + ch.no + "</span>" +
        '<div class="g-card-body"><div class="g-card-title">' + esc(ch.title) + '</div><div class="g-card-de">' + esc(ch.de) + "</div><p>" + esc(ch.summary) + "</p>" +
        '<div class="g-card-foot">' + (function () {
          var gp = D.grammarProgress(ch.id);
          return (done ? '<span class="g-best">' + icon("check", 13) + " 最佳 " + g.best + " / " + g.bestTotal + "</span>" : "") +
            '<span class="g-todo">已练 ' + gp.done + " / " + gp.total + " 题" + (gp.todayDone ? " · 今日 " + gp.todayDone : "") + "</span>";
        })() + "</div></div>" +
      "</a>";
    }).join("");
    return pageHead("GRAMMAR", "语法 13 章", "按《当代大学德语1》的语法骨架排好，每章先讲后练。", '<div class="head-progress"><b>' + stats.grammarDone + " / 13</b><span>章已练</span></div>") +
      '<div class="g-grid">' + cards + "</div>";
  }
  function renderSections(ch) {
    return (ch.sections || []).map(function (s) {
      if (s.type === "p") return '<p class="g-p">' + s.html + "</p>";
      if (s.type === "list") return '<ul class="g-list">' + (s.items || []).map(function (it) { return "<li>" + it + "</li>"; }).join("") + "</ul>";
      if (s.type === "table") {
        return '<div class="g-table-wrap">' + (s.title ? '<div class="g-table-title">' + esc(s.title) + "</div>" : "") +
          '<div class="table-scroll"><table class="g-table"><thead><tr>' + s.head.map(function (h) { return "<th>" + h + "</th>"; }).join("") + "</tr></thead><tbody>" +
          s.rows.map(function (r) { return "<tr>" + r.map(function (c) { return "<td>" + c + "</td>"; }).join("") + "</tr>"; }).join("") +
          "</tbody></table></div></div>";
      }
      if (s.type === "examples") {
        return '<div class="g-examples"><div class="g-ex-title">' + icon("volume", 16) + " 例句（点喇叭听发音）</div>" +
          s.items.map(function (it, i) {
            return '<div class="g-ex">' +
              '<button class="play-btn" data-action="play-example" data-chapter="' + ch.id + '" data-idx="' + i + '" data-text="' + esc(it.de) + '" aria-label="播放">' + icon("volume", 18) + "</button>" +
              '<div class="g-ex-text"><div class="g-ex-de">' + esc(it.de) + '</div><div class="g-ex-zh">' + esc(it.zh) + "</div></div></div>";
          }).join("") + "</div>";
      }
      if (s.type === "tip") {
        return '<div class="g-tip"><div class="g-tip-title">' + icon("spark", 16) + " " + esc(s.title || "易错提醒") + '</div><div class="g-tip-body">' + s.html + "</div></div>";
      }
      return "";
    }).join("");
  }
  function grammarCount() {
    var c = Number(S.settings.grammarCount);
    if (!isFinite(c) || c < 0) c = 20;
    return Math.round(c);
  }
  function renderGrammarDetail(id) {
    var ch = D.gById[id];
    if (!ch) return pageHead("GRAMMAR", "没找到这一章", "") + '<a class="btn btn-secondary" href="#/grammar">返回语法目录</a>';
    var g = S.grammar[ch.id];
    var done = g && g.done > 0;
    var gp = D.grammarProgress(ch.id);
    return '<a class="back-link" href="#/grammar">' + icon("chevronL", 16) + " 语法目录</a>" +
      '<div class="g-hero" style="--gc:' + unitColors(parseInt(ch.no, 10)) + '">' +
        '<div class="g-hero-no">' + ch.no + "</div>" +
        '<div><h1>' + esc(ch.title) + '</h1><div class="g-hero-de">' + esc(ch.de) + "</div><p>" + esc(ch.summary) + "</p></div>" +
      "</div>" +
      '<article class="g-article">' + renderSections(ch) + "</article>" +
      '<div class="g-practice-cta">' +
        "<div><b>专项练习 · 题库共 " + ch.questions.length + " 题（AI 按知识点出题）</b><span>" + (done ? "上次最佳 " + g.best + " / " + g.bestTotal + " · 已练 " + g.done + " 次" : "选择题 + 填空题，做完立刻出解析") + " · 答错自动收进语法 13 章错题本</span>" +
          '<div class="g-prog-line">已练过 <b>' + gp.done + "</b> / " + gp.total + " 题 · 今日已练 <b>" + gp.todayDone + "</b> 题" + (gp.todayDone >= gp.total ? " · 今天全部练完了，明天再来" : "") + "</div>" +
          bar(pctOf(gp.done, gp.total), "bar-thin") +
        "</div>" +
        '<div class="g-count-field"><label>本次题量</label><input type="number" class="num-input" data-setting="grammarCount" min="0" max="500" step="1" inputmode="numeric" value="' + grammarCount() + '"><span>题（0 = 全部）</span></div>' +
        '<button class="btn btn-primary btn-lg" data-action="start-g-quiz" data-id="' + ch.id + '">开始练习</button>' +
      "</div>" +
      '<div class="g-pager">' + pagerLinks(ch) + "</div>";
  }
  function pagerLinks(ch) {
    var idx = D.grammar.indexOf(ch);
    var prev = D.grammar[idx - 1], next = D.grammar[idx + 1];
    return (prev ? '<a class="btn btn-secondary" href="#/grammar/' + prev.id + '">' + icon("chevronL", 16) + " " + prev.no + " " + esc(prev.title) + "</a>" : "<span></span>") +
      (next ? '<a class="btn btn-secondary" href="#/grammar/' + next.id + '">' + next.no + " " + esc(next.title) + " " + icon("chevron", 16) + "</a>" : "<span></span>");
  }

  function startGQuiz(context, chapterId, questions, title) {
    var qs;
    if (context === "chapter") {
      var want = grammarCount();
      if (questions) {
        qs = D.shuffle(questions.slice());
        if (want > 0 && want < qs.length) qs = qs.slice(0, want);
      } else {
        // 今天做过的今天不再出；没练过的先出，练过的排后面
        qs = D.pickGrammarQuestions(chapterId, want);
        if (!qs.length) { toast("这一章的题今天已经全部练过了，明天再来吧"); render(); return; }
      }
    } else {
      var ids = Object.keys(S.starGrammar || {});
      // 错题本单题重做：直接用传进来的这一题；否则把错题本里的题一键喂给你
      qs = (questions && questions.length) ? questions.slice() : D.shuffle(ids.map(function (id) { return D.gQById[id]; }).filter(Boolean));
      if (!qs.length) { toast("语法 13 章错题本是空的：答错会自动收进来，也可以点 ⭐ 加星"); render(); return; }
    }
    App.gQuiz = { context: context, chapterId: chapterId, title: title || "", questions: qs, idx: 0, selected: null, input: "", checked: null, correct: 0, wrongList: [], done: false, single: context !== "chapter" && !!(questions && questions.length) && qs.length === 1, startTime: Date.now() };
    goRoute(context === "chapter" ? "#/grammar/" + chapterId : "#/wrong");
  }
  function renderGQuiz() {
    var g = App.gQuiz;
    if (g.done) return renderGQuizSummary();
    var q = g.questions[g.idx];
    if (!q) { g.done = true; return renderGQuizSummary(); }
    var ch = D.gById[q.chapterId];
    var gTitle = g.context === "chapter" ? ch.no + " " + ch.title : (g.single ? "语法错题重做" : "语法错题重练");
    var pct = pctOf(g.idx, g.questions.length);
    var inputHTML;
    if (q.type === "choice") {
      inputHTML = '<div class="options">' + q.options.map(function (o, i) {
        var cls = g.checked ? (i === q.a ? "correct" : (g.selected === i ? "wrong" : "")) : (g.selected === i ? "selected" : "");
        return '<button class="option ' + cls + '" data-action="gq-option" data-val="' + i + '" ' + (g.checked ? "disabled" : "") + '><span class="opt-key">' + "ABCD"[i] + "</span><span>" + esc(o) + "</span>" + (g.checked && i === q.a ? '<span class="opt-mark">' + icon("check", 16) + "</span>" : "") + "</button>";
      }).join("") + "</div>";
    } else {
      inputHTML = '<div class="input-wrap"><input id="gq-input" class="big-input" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" lang="de" placeholder="填入正确的词…" value="' + esc(g.input) + '" ' + (g.checked ? "disabled" : "") + ">" + umlautBar("umlaut-gq") + "</div>";
    }
    var actions;
    if (!g.checked) {
      actions = '<div class="quiz-actions"><button class="btn btn-primary btn-lg btn-block" data-action="gq-check" ' + (q.type === "choice" && g.selected == null ? "disabled" : "") + ">检查答案</button></div>";
    } else {
      var c = g.checked;
      var wrongNote = "";
      if (!c.ok) {
        // 正常做题（语法 13 章）：答错就收进错题本；点「重做」再练也不移出
        if (g.context === "chapter") wrongNote = '<div class="fb-note fb-auto-add">已自动收进「语法 13 章错题本」——可以点「重做」再练一遍，但重做答对也照样留在错题本（到错题本里重练答对才移出）。</div>';
        else wrongNote = '<div class="fb-note fb-auto-add">这道题还在「语法 13 章错题本」里——答对才移出。</div>';
      }
      actions = '<div class="feedback ' + (c.ok ? "ok" : "bad") + '">' +
          '<div class="fb-head">' + feedbackIcon(c.ok) + "<b>" + (c.ok ? "答对了！" : "答错了") + "</b></div>" +
          (c.ok ? "" : '<div class="fb-row"><span>你的答案</span><b class="fb-your">' + esc(c.your) + "</b></div>") +
          '<div class="fb-row"><span>正确答案</span><b class="fb-answer">' + esc(c.answer) + "</b></div>" +
          '<div class="fb-note">解析：' + esc(q.exp) + "</div>" +
          wrongNote +
          (c.removed ? '<div class="fb-note fb-auto-add">已移出「语法 13 章错题本」。</div>' : "") +
        "</div>" +
        '<div class="quiz-actions">' +
          (c.ok ? "" : '<button class="btn btn-secondary btn-lg" data-action="gq-redo">' + icon("refresh", 16) + " 重做</button>") +
          '<button class="btn btn-primary btn-lg btn-block" data-action="gq-next">' + (g.idx + 1 >= g.questions.length ? "查看结果" : "下一题") + " " + icon("arrow", 18) + "</button>" +
        "</div>";
    }
    return sessionTop("gq-close", pct, g.idx + 1, g.questions.length, '<span class="quiz-chapter-tag">' + esc(gTitle) + "</span>") +
      '<div class="quiz-wrap"><div class="quiz-card">' +
        '<div class="quiz-kicker"><span class="chip chip-purple">' + (g.context === "chapter" ? ch.no + " " + esc(ch.title) : "错题重练") + '</span><span class="quiz-unit">' + (q.type === "choice" ? "选择题" : "填空题") + "</span>" + starBtnHTML("grammar", q.id, "star-inline") + "</div>" +
        '<div class="quiz-q-text">' + esc(q.q) + "</div>" +
        inputHTML + actions +
      "</div></div>";
  }
  function checkGQuiz() {
    var g = App.gQuiz; if (!g || g.checked || g.done) return;
    var q = g.questions[g.idx];
    var ok, your, answer;
    if (q.type === "choice") {
      if (g.selected == null) { toast("先选一个选项"); return; }
      ok = g.selected === q.a;
      your = q.options[g.selected];
      answer = q.options[q.a];
    } else {
      if (!D.foldDe(g.input)) { toast("先填写答案"); return; }
      ok = D.gradeFill(g.input, q.a);
      your = g.input;
      answer = q.a.join(" / ");
    }
    var removed = false, autoAdded = false, wasRedo = !!g.redo;
    if (ok) {
      g.correct++;
      // 语法 13 章错题本重练：答对就移出（正常做题里点「重做」答对不移出，该收就收）
      if (g.context === "wrong" && D.isStarred("grammar", q.id)) { D.removeStar("grammar", q.id); removed = true; }
      // 同题前面答错过（重做）：错题回顾里标记「重做答对」，但不从错题本移出
      if (wasRedo) g.wrongList.forEach(function (it) { if (it.q.id === q.id) it.redoOk = true; });
    } else {
      // 答错自动收进语法 13 章错题本（⭐ 加星机制保留，两种方式都进同一个错题本）
      if (!D.isStarred("grammar", q.id)) { D.setStar("grammar", q.id, true); autoAdded = true; }
      var ex = null;
      g.wrongList.forEach(function (it) { if (it.q.id === q.id) ex = it; });
      if (ex) { ex.your = your; ex.answer = answer; ex.redoOk = false; }   // 重做又错：更新答案，不重复记
      else g.wrongList.push({ q: q, your: your, answer: answer });
    }
    g.redo = false;
    g.checked = { ok: ok, your: your, answer: answer, autoAdded: autoAdded, removed: removed, wasRedo: wasRedo };
    D.recordGrammarQ(q.id, ok);
    D.recordDaily(ok);
    render();
  }
  function nextGQuiz() {
    var g = App.gQuiz; if (!g) return;
    if (g.idx + 1 >= g.questions.length) {
      g.done = true;
      if (g.context === "chapter") D.recordGrammar(g.chapterId, g.correct, g.questions.length);
      render();
      return;
    }
    g.idx++; g.selected = null; g.input = ""; g.checked = null;
    render();
  }
  function renderGQuizSummary() {
    var g = App.gQuiz;
    var total = g.questions.length;
    var acc = pctOf(g.correct, total);
    var ch = g.context === "chapter" ? D.gById[g.chapterId] : null;
    var wrongHTML = g.wrongList.map(function (it) {
      return '<div class="review-row bad">' +
        '<div class="review-q">' + esc(it.q.q) + "</div>" +
        '<div class="fb-row"><span>你的答案</span><b class="fb-your">' + esc(it.your) + "</b></div>" +
        '<div class="fb-row"><span>正确答案</span><b class="fb-answer">' + esc(it.answer) + "</b></div>" +
        '<div class="fb-note">解析：' + esc(it.q.exp) + "</div>" +
        (it.redoOk ? '<div class="fb-note fb-auto-add">' + (g.context === "chapter" ? "重做答对 · 题仍留在语法 13 章错题本里（到错题本里重练答对才移出）" : "重做答对 · 已移出语法 13 章错题本") + "</div>" : "") +
        "</div>";
    }).join("");
    var nextBtn = "";
    if (ch) {
      var idx = D.grammar.indexOf(ch);
      var next = D.grammar[idx + 1];
      if (next) nextBtn = '<a class="btn btn-primary btn-lg" href="#/grammar/' + next.id + '" data-action="gq-close-to" data-to="#/grammar/' + next.id + '">下一章：' + next.no + " " + esc(next.title) + "</a>";
    }
    return '<div class="result-wrap">' +
      '<div class="result-badge ' + (acc >= 80 ? "good" : "") + '">' + icon("spark", 30) + "</div>" +
      "<h2>" + (g.context === "chapter" ? "本章练习完成" : (g.single ? "错题重做完成" : "语法错题重练完成")) + "</h2>" +
      '<div class="result-score-line"><b>' + g.correct + "</b><span>/ " + total + " 题正确</span></div>" +
      '<div class="result-meta">正确率 ' + acc + "%" + (ch ? " · 最佳成绩会记录在语法页" : (g.context === "wrong" ? " · 答对已移出语法 13 章错题本" : "")) + "</div>" +
      (wrongHTML ? '<div class="review-list"><div class="review-title">错题回顾（' + g.wrongList.length + "）" + (g.context === "chapter" ? " · 都已在语法 13 章错题本里，到错题本里重练答对才移出" : "") + "</div>" + wrongHTML + "</div>" : '<p class="result-note">' + (g.context === "chapter" ? "全对！这一章稳了。" : "全对！错的题已移出语法 13 章错题本。") + "</p>") +
      '<div class="result-actions">' +
        '<button class="btn btn-primary btn-lg" data-action="gq-again">再练一次</button>' +
        nextBtn +
        '<button class="btn btn-secondary btn-lg" data-action="gq-close">' + (g.context === "chapter" ? "返回本章" : "返回错题本") + "</button>" +
      "</div></div>";
  }

  /* ---------------- 错题本（⭐ 加星收藏：墨墨背词错题本 / 听写练习错题本 / 语法错题本） ---------------- */
  function starDateText(ts) {
    if (!ts) return "";
    var d = new Date(ts);
    return (d.getMonth() + 1) + "月" + d.getDate() + "日";
  }
  function starWrongHTML(kind) {
    var map = (kind === "memo" ? S.starMemo : S.starPractice) || {};
    var ids = Object.keys(map);
    if (!ids.length) {
      return kind === "memo"
        ? emptyState("墨墨背词错题本是空的", "在墨墨背词卡片上点 ⭐ 加星，这个词就会收进这里；不加星不收入。")
        : emptyState("听写练习错题本是空的", "在听写卡片上点 ⭐ 加星，这个词就会收进这里；不加星不收入。");
    }
    ids.sort(function (a, b) { return (map[b] || 0) - (map[a] || 0); });
    var retryAction = kind === "memo" ? "start-star-memo" : "start-practice-wrong";
    var retryLabel = kind === "memo" ? "重练墨墨背词错词（" + ids.length + "）" : "重练听写练习错词（" + ids.length + "）";
    var tip = kind === "memo"
      ? "从墨墨背词卡片点 ⭐ 加星的词。重练时点「认识 / 熟知」（欠账清零）就移出。"
      : "从听写卡片点 ⭐ 加星的词。重练时写对就移出。";
    return '<div class="wrong-toolbar"><button class="btn btn-primary" data-action="' + retryAction + '">' + retryLabel + "</button>" +
      '<button class="btn btn-ghost danger" data-action="clear-star" data-kind="' + kind + '">清空</button></div>' +
      '<p class="hint-line" style="text-align:left;margin:0 0 12px">' + tip + "</p>" +
      '<div class="wrong-list">' + ids.map(function (id) {
        var w = D.byId[id];
        if (!w) return "";
        return '<div class="wrong-row">' +
          '<div class="wrong-main"><div class="wrong-de">' + esc(w.de) + '</div><div class="wrong-zh">' + esc(w.zh) + "</div></div>" +
          '<div class="wrong-side"><span class="wrong-count star">' + icon("star", 12) + " 加星 " + starDateText(map[id]) + "</span>" +
          '<button class="icon-btn sm" data-action="remove-star" data-kind="' + kind + '" data-id="' + id + '" aria-label="移出">' + icon("trash", 16) + "</button></div></div>";
      }).join("") + "</div>";
  }
  function grammarWrongHTML() {
    var map = S.starGrammar || {};
    var ids = Object.keys(map);
    if (!ids.length) return emptyState("语法 13 章错题本是空的", "语法 13 章练习答错会自动收进来，也可以点 ⭐ 加星；重做答对就移出。");
    ids.sort(function (a, b) { return (map[b] || 0) - (map[a] || 0); });
    return '<div class="wrong-toolbar"><button class="btn btn-primary" data-action="start-wrong-grammar">' + icon("shuffle", 16) + " 一键重考全部（" + ids.length + " 题）</button>" +
      '<button class="btn btn-ghost danger" data-action="clear-star" data-kind="grammar">清空</button></div>' +
      '<p class="hint-line" style="text-align:left;margin:0 0 12px">语法 13 章练习答错自动收进来（点 ⭐ 加星也会收）。点某一题 = 单独重做这题；点「一键重考全部」= 把这里的题整套喂给你依次重做。答对就移出。</p>' +
      '<div class="wrong-list">' + ids.map(function (qid) {
        var q = D.gQById[qid];
        if (!q) return "";
        var ch = D.gById[q.chapterId];
        return '<div class="wrong-row">' +
          '<button type="button" class="wrong-main wrong-redo" data-action="redo-wrong-grammar" data-id="' + qid + '">' +
            '<div class="wrong-tag"><span class="chip chip-purple">' + ch.no + " " + esc(ch.title) + '</span></div>' +
            '<div class="wrong-de small">' + esc(q.q) + "</div>" +
            '<div class="wrong-redo-hint">重做这题 ' + icon("chevron", 13) + "</div>" +
          "</button>" +
          '<div class="wrong-side"><span class="wrong-count star">' + icon("star", 12) + " 收录 " + starDateText(map[qid]) + "</span>" +
          '<button class="icon-btn sm" data-action="remove-star" data-kind="grammar" data-id="' + qid + '" aria-label="移出">' + icon("trash", 16) + "</button></div></div>";
      }).join("") + "</div>";
  }
  function examWrongHTML() {
    var entries = D.examStarEntries();
    if (!entries.length) return emptyState("模拟考试错题本是空的", "模拟考试交卷后答错的题会自动收进来，也可以点 ⭐ 加星；重做答对就移出。");
    return '<div class="wrong-toolbar"><button class="btn btn-primary" data-action="start-exam-star">' + icon("shuffle", 16) + " 一键重考全部（" + entries.length + " 题）</button>" +
      '<button class="btn btn-ghost danger" data-action="clear-star" data-kind="exam">清空</button></div>' +
      '<p class="hint-line" style="text-align:left;margin:0 0 12px">模拟考试交卷后，答错的题（词汇 + 语法）自动收进来（点 ⭐ 加星也会收）。点某一题 = 单独重做这题；点「一键重考全部」= 把这里的题整套喂给你依次重考。答对就移出。</p>' +
      '<div class="wrong-list">' + entries.map(function (e) {
        if (e.kind === "vocab") {
          var w = D.byId[e.wordId];
          if (!w) return "";
          return '<div class="wrong-row">' +
            '<button type="button" class="wrong-main wrong-redo" data-action="redo-wrong-exam" data-id="' + esc(e.key) + '">' +
              '<div class="wrong-tag"><span class="chip chip-green">词汇 · ' + esc(modeLabel(e.mode)) + '</span></div>' +
              '<div class="wrong-de">' + esc(w.de) + '</div><div class="wrong-zh">' + esc(w.zh) + "</div>" +
              '<div class="wrong-redo-hint">重做这题 ' + icon("chevron", 13) + "</div>" +
            "</button>" +
            '<div class="wrong-side"><span class="wrong-count star">' + icon("star", 12) + " 收录 " + starDateText(e.ts) + "</span>" +
            '<button class="icon-btn sm" data-action="remove-star" data-kind="exam" data-id="' + esc(e.key) + '" aria-label="移出">' + icon("trash", 16) + "</button></div></div>";
        }
        var q = D.gQById[e.qid];
        if (!q) return "";
        var ch = D.gById[q.chapterId];
        return '<div class="wrong-row">' +
          '<button type="button" class="wrong-main wrong-redo" data-action="redo-wrong-exam" data-id="' + esc(e.key) + '">' +
            '<div class="wrong-tag"><span class="chip chip-purple">' + ch.no + " " + esc(ch.title) + '</span></div>' +
            '<div class="wrong-de small">' + esc(q.q) + "</div>" +
            '<div class="wrong-redo-hint">重做这题 ' + icon("chevron", 13) + "</div>" +
          "</button>" +
          '<div class="wrong-side"><span class="wrong-count star">' + icon("star", 12) + " 收录 " + starDateText(e.ts) + "</span>" +
          '<button class="icon-btn sm" data-action="remove-star" data-kind="exam" data-id="' + esc(e.key) + '" aria-label="移出">' + icon("trash", 16) + "</button></div></div>";
      }).join("") + "</div>";
  }
  function renderWrong() {
    var tab = App.wrongTab || "memo";
    if (tab === "vocab") tab = "memo"; // 兼容旧值
    var memoIds = Object.keys(S.starMemo || {});
    var pracIds = Object.keys(S.starPractice || {});
    var gramIds = Object.keys(S.starGrammar || {});
    var examN = D.examStarEntries().length;
    var content;
    if (tab === "grammar") content = grammarWrongHTML();
    else if (tab === "exam") content = examWrongHTML();
    else content = starWrongHTML(tab === "practice" ? "practice" : "memo");
    return pageHead("MISTAKES", "错题本", "语法 13 章、模拟考试答错自动进错题本（也能点 ⭐ 加星）；墨墨背词、听写练习只在点 ⭐ 时收入。四类分开收。") +
      '<div class="seg">' +
        '<button class="seg-btn ' + (tab === "memo" ? "on" : "") + '" data-action="wrong-tab" data-val="memo">墨墨背词错题本 <i>' + memoIds.length + "</i></button>" +
        '<button class="seg-btn ' + (tab === "practice" ? "on" : "") + '" data-action="wrong-tab" data-val="practice">听写练习错题本 <i>' + pracIds.length + "</i></button>" +
        '<button class="seg-btn ' + (tab === "grammar" ? "on" : "") + '" data-action="wrong-tab" data-val="grammar">语法 13 章错题本 <i>' + gramIds.length + "</i></button>" +
        '<button class="seg-btn ' + (tab === "exam" ? "on" : "") + '" data-action="wrong-tab" data-val="exam">模拟考试题错题本 <i>' + examN + "</i></button>" +
      "</div>" + content;
  }
  function emptyState(title, sub) {
    return '<div class="empty-state"><div class="empty-ic">' + icon("spark", 26) + "</div><b>" + title + "</b><p>" + sub + "</p></div>";
  }

  /* ---------------- 打卡 / 日历 ---------------- */
  function goCalendar(today) {
    today = today || D.todayKey();
    App.calSelected = today;
    // 打完卡跳到日历：两个日历都回到「本月」视图并选中今天
    App.calState = { memo: { year: false, offset: 0, sel: today }, practice: { year: false, offset: 0, sel: today } };
    App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null; clearExamTimer();
    if (location.hash === "#/calendar") render(); else location.hash = "#/calendar";
  }
  function doCheckIn(scope) {
    var today = D.todayKey();
    if (D.isMemoChecked(today)) { toast("今天已经打过卡啦"); goCalendar(today); return; }
    if (!D.isDayDone()) { toast("先把今天的背词目标完成，再来打卡"); return; }
    var mc = D.memoCounts();
    var rec = S.checkins[today] || (S.checkins[today] = {});
    rec.memo = true; rec.ts = Date.now();
    rec.words = mc.mainDone; rec.done = mc.mainDone; rec.newWords = mc.newDone;
    rec.answers = (S.daily[today] || {}).a || 0; rec.scope = "all";
    S.checkins[today] = rec;
    D.save();
    if (AM.playDing) AM.playDing();
    toast("打卡成功！叮～");
    goCalendar(today);
  }
  function doPracticeCheckIn() {
    var today = D.todayKey();
    var pd = D.practiceToday();
    if (D.isPracticeChecked(today)) { toast("今天的默写已经打过卡啦"); goCalendar(today); return; }
    if (!pd.doneFlag) { toast("先把今天的默写题量做完，再来打卡（还差 " + pd.remaining + " 题）"); return; }
    var rec = S.checkins[today] || (S.checkins[today] = {});
    rec.practice = true; rec.practiceTs = Date.now(); rec.practiceCount = pd.done; rec.practiceCorrect = pd.correct;
    S.checkins[today] = rec;
    D.save();
    if (AM.playDing) AM.playDing();
    toast("默写打卡成功！叮～");
    goCalendar(today);
  }
  var CAL_META = {
    memo: { title: "墨墨背词 · 打卡日历", ic: "cards" },
    practice: { title: "听写默写 · 打卡日历", ic: "headphones" }
  };
  function calState(kind) {
    if (!App.calState) App.calState = {};
    if (!App.calState[kind]) App.calState[kind] = { year: false, offset: 0, sel: D.todayKey() };
    return App.calState[kind];
  }
  function calRecords(kind) {
    var checkins = S.checkins || {}, out = {};
    Object.keys(checkins).forEach(function (k) {
      if (kind === "memo" ? D.isMemoChecked(k) : D.isPracticeChecked(k)) out[k] = checkins[k];
    });
    return out;
  }
  function calStudied(kind, key) {
    if (kind === "memo") {
      var dd = S.dayDone && S.dayDone[key];
      return !!(dd && Object.keys(dd).length);
    }
    var pd = S.practiceDaily && S.practiceDaily[key];
    return !!(pd && (pd.done || 0) > 0);
  }
  function calCount(recs, year, monthIdx) {
    var n = 0, prefix = year + "-" + pad2(monthIdx + 1) + "-";
    Object.keys(recs).forEach(function (k) { if (k.indexOf(prefix) === 0) n++; });
    return n;
  }
  function calMonthCard(year, monthIdx, kind, recs, st, today) {
    var weekdays = ["一", "二", "三", "四", "五", "六", "日"];
    var first = new Date(year, monthIdx, 1);
    var offset = (first.getDay() + 6) % 7;
    var days = new Date(year, monthIdx + 1, 0).getDate();
    var monthCount = 0, cells = [];
    for (var b = 0; b < offset; b++) cells.push('<span class="cal-blank"></span>');
    for (var d = 1; d <= days; d++) {
      var key = year + "-" + pad2(monthIdx + 1) + "-" + pad2(d);
      var rec = recs[key];
      var studied = calStudied(kind, key);
      var cls = "cal-day";
      if (rec) { cls += " checked"; monthCount++; }
      else if (studied) cls += " studied";
      if (key === today) cls += " today";
      if (key > today) cls += " future";
      if (st.sel === key) cls += " selected";
      var tip = key + (rec ? " · 已打卡" : (studied ? " · 有练习记录" : ""));
      cells.push('<button class="' + cls + '" data-action="cal-day" data-kind="' + kind + '" data-val="' + key + '" title="' + esc(tip) + '">' + d + "</button>");
    }
    return '<div class="cal-month ' + (monthCount ? "has" : "") + '">' +
      '<div class="cal-month-head"><b>' + (monthIdx + 1) + " 月</b><span>" + (monthCount ? "打卡 " + monthCount + " 天" : "—") + "</span></div>" +
      '<div class="cal-week">' + weekdays.map(function (w) { return "<span>" + w + "</span>"; }).join("") + "</div>" +
      '<div class="cal-grid">' + cells.join("") + "</div></div>";
  }
  function calDetailHTML(kind, st, recs, today) {
    var sel = st.sel || today;
    var rec = recs[sel];
    var studied = calStudied(kind, sel);
    var lines = [];
    if (kind === "memo") {
      if (rec && rec.ts) lines.push("<span>打卡时间：<b>" + new Date(rec.ts).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" }) + "</b></span>");
      if (rec) lines.push("<span>背词完成 <b>" + (rec.words || 0) + "</b> 词（新词 <b>" + (rec.newWords || 0) + "</b> 个）</span>");
      var dd = (S.dayDone && S.dayDone[sel]) || {};
      var n = Object.keys(dd).length;
      if (n) lines.push("<span>当天完成 <b>" + n + "</b> 个词</span>");
      if (!rec && !studied) lines.push("<span>这一天没有背词记录</span>");
    } else {
      var pd = (S.practiceDaily && S.practiceDaily[sel]) || {};
      if (rec && rec.practiceTs) lines.push("<span>打卡时间：<b>" + new Date(rec.practiceTs).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" }) + "</b></span>");
      if (rec) lines.push("<span>默写完成 <b>" + (rec.practiceCount || 0) + "</b> 题" + (rec.practiceCorrect != null ? "（正确率 <b>" + Math.round((rec.practiceCorrect || 0) / Math.max(1, rec.practiceCount || 0) * 100) + "%</b>）" : "") + "</span>");
      if (!rec && pd.done) lines.push("<span>当天默写 <b>" + pd.done + "</b> 题（未打卡）</span>");
      if (!rec && !(pd.done > 0)) lines.push("<span>这一天没有听写记录</span>");
    }
    return '<div class="cal-detail">' +
      '<div class="cal-detail-date">' + sel.replace(/-/g, " / ") + "</div>" +
      (rec ? '<span class="chip ' + "chip-green" + '">已打卡</span>' : '<span class="chip chip-gray">未打卡</span>') +
      (studied && !rec ? '<span class="chip chip-blue">有练习记录</span>' : "") +
      '<div class="cal-detail-lines">' + lines.join("") + "</div></div>";
  }
  function calSection(kind) {
    var today = D.todayKey();
    var st = calState(kind);
    var recs = calRecords(kind);
    var ty = parseInt(today.slice(0, 4), 10), tmo = parseInt(today.slice(5, 7), 10) - 1;
    var yearCount = 0;
    Object.keys(recs).forEach(function (k) { if (String(k).slice(0, 4) === String(ty)) yearCount++; });
    var meta = CAL_META[kind];
    var gridHTML, subtitle;
    if (st.year) {
      var cards = [];
      for (var m = 0; m < 12; m++) cards.push(calMonthCard(ty, m, kind, recs, st, today));
      gridHTML = '<div class="cal-year-grid">' + cards.join("") + "</div>";
      subtitle = ty + " 年全年 · 已打卡 " + yearCount + " 天";
    } else {
      var base = new Date(ty, tmo + st.offset, 1);
      var vy = base.getFullYear(), vm = base.getMonth();
      var mc = calCount(recs, vy, vm);
      gridHTML = '<div class="cal-year-grid single">' + calMonthCard(vy, vm, kind, recs, st, today) + "</div>";
      subtitle = vy + " 年 " + (vm + 1) + " 月 · 已打卡 " + mc + " 天 · 今年共 " + yearCount + " 天";
    }
    var tools = st.year
      ? '<button class="btn btn-secondary cal-tool" data-action="cal-show-month" data-kind="' + kind + '">只看本月</button>'
      : '<button class="btn btn-secondary cal-tool" data-action="cal-nav-month" data-kind="' + kind + '" data-val="-1">‹ 上月</button>' +
        '<button class="btn btn-ghost cal-tool" data-action="cal-this-month" data-kind="' + kind + '">回到本月</button>' +
        '<button class="btn btn-secondary cal-tool" data-action="cal-nav-month" data-kind="' + kind + '" data-val="1">下月 ›</button>' +
        '<button class="btn btn-secondary cal-tool" data-action="cal-show-year" data-kind="' + kind + '">查看全年</button>';
    return '<div class="cal-block k-' + kind + '">' +
      '<div class="cal-block-head">' +
        '<div class="cal-block-title"><span class="cal-block-ic ' + kind + '">' + icon(meta.ic, 18) + '</span><div><b>' + meta.title + "</b><span>" + subtitle + "</span></div></div>" +
        '<div class="cal-tools">' + tools + "</div>" +
      "</div>" +
      calDetailHTML(kind, st, recs, today) +
      gridHTML +
      '<div class="cal-legend"><span><i class="lg checked"></i>已打卡</span><span><i class="lg studied"></i>有练习记录</span><span><i class="lg today"></i>今天</span><span>点任意日期查看当天记录</span></div>' +
      "</div>";
  }
  function renderCalendar() {
    return pageHead("CHECK-IN", "打卡日历", "墨墨背词和听写默写各有自己的打卡日历。默认显示本月记录，点「查看全年」看整年。") +
      calSection("memo") + calSection("practice");
  }

  /* ---------------- 统计与设置 ---------------- */
  function renderStats() {
    var st = D.getStats();
    var days = D.lastNDays(14);
    var maxA = 1;
    days.forEach(function (d) { maxA = Math.max(maxA, (S.daily[d.key] || {}).a || 0); });
    var chart = days.map(function (d) {
      var a = (S.daily[d.key] || {}).a || 0;
      var h = a ? Math.max(8, Math.round(a / maxA * 100)) : 3;
      return '<div class="act-col" title="' + d.key + "：答 " + a + ' 题"><div class="act-wrap"><div class="act-bar ' + (a ? "has" : "") + '" style="height:' + h + '%"></div></div><span class="act-label">' + d.date.getDate() + "</span></div>";
    }).join("");
    var units = D.units.map(function (u) {
      var seen = 0, mastered = 0;
      u.words.forEach(function (w) { var p = S.vocab[w.id]; if (p && p.seen) { seen++; if (D.isMastered(p)) mastered++; } });
      return '<div class="stat-unit-row" style="--uc:' + unitColors(u.unit) + '">' +
        '<span class="sur-name">' + u.name + '</span><div class="sur-bar">' + bar(pctOf(seen, u.count), "bar-thin") + '</div><span class="sur-num">' + seen + " / " + u.count + "</span></div>";
    }).join("");
    var gRows = D.grammar.map(function (ch) {
      var g = S.grammar[ch.id];
      var done = g && g.done > 0;
      return '<a class="stat-g-row" href="#/grammar/' + ch.id + '"><span class="sg-no">' + ch.no + '</span><span class="sg-title">' + esc(ch.title) + '</span><span class="sg-score">' + (done ? g.best + " / " + g.bestTotal : "—") + "</span></a>";
    }).join("");
    var exams = (S.exams || []).length ? '<div class="panel"><div class="panel-label">模拟考试记录</div><div class="exam-history">' + S.exams.map(function (e) {
      var d = new Date(e.date);
      var etype = e.type || "mixed";
      var elabel = examTypeLabel(etype) + (etype === "grammar" ? "" : " · " + D.scopeLabel(e.scope));
      return '<div class="eh-row"><span>' + (d.getMonth() + 1) + "/" + d.getDate() + " " + pad2(d.getHours()) + ":" + pad2(d.getMinutes()) + "</span><span>" + elabel + '</span><b class="' + (e.score >= 60 ? "ok" : "bad") + '">' + e.score + " 分</b></div>";
    }).join("") + "</div></div>" : "";
    var accLabel = st.totalAnswered ? st.accuracy + "%" : "—";
    return pageHead("STATS", "统计与设置", "进度只存在这个浏览器里，记得偶尔导出备份。", '<a class="btn btn-secondary" href="#/calendar">' + icon("check", 16) + " 打卡日历</a>") +
      '<div class="stat-grid">' +
        '<div class="stat-tile"><span class="stat-ic green">' + icon("check", 18) + '</span><b class="stat-num">' + st.totalAnswered + '</b><span class="stat-label">累计答题</span></div>' +
        '<div class="stat-tile"><span class="stat-ic blue">' + icon("spark", 18) + '</span><b class="stat-num">' + accLabel + '</b><span class="stat-label">总正确率</span></div>' +
        '<div class="stat-tile"><span class="stat-ic orange">' + icon("flame", 18) + '</span><b class="stat-num">' + st.streak + '<i>天</i></b><span class="stat-label">连续学习</span></div>' +
        '<div class="stat-tile"><span class="stat-ic purple">' + icon("clock", 18) + '</span><b class="stat-num">' + st.studyDays + '<i>天</i></b><span class="stat-label">学习天数</span></div>' +
      "</div>" +
      '<div class="panel"><div class="panel-label">最近 14 天答题量</div><div class="act-chart">' + chart + "</div></div>" +
      '<div class="panel"><div class="panel-label">各单元进度</div><div class="stat-units">' + units + "</div></div>" +
      '<div class="panel"><div class="panel-label">打卡日历</div>' +
        '<p class="cal-stats-note">墨墨背词和听写默写各有自己的打卡日历；默认看本月，点「查看全年」看整年。</p>' +
        calSection("memo") + calSection("practice") +
      "</div>" +
      '<div class="panel"><div class="panel-label">语法 13 章最佳成绩</div><div class="stat-g-list">' + gRows + "</div></div>" +
      exams +
      '<div class="panel"><div class="panel-label">学习设置</div>' +
        '<div class="setting-row"><label>今日背词目标（可自己输入 0–500 词）</label>' + dailyLearnInput() + "</div>" +
        '<div class="setting-row"><label>每日默写题量（0–500）</label><span class="num-field"><input type="number" class="num-input" data-setting="dailyPractice" min="0" max="500" step="1" inputmode="numeric" value="' + D.practiceToday().target + '"><span>题 / 天</span></span></div>' +
        '<div class="setting-row"><label>听写默认题量</label><select data-setting="practiceCount">' + [10, 20, 30].map(function (n) { return '<option value="' + n + '" ' + (S.settings.practiceCount === n ? "selected" : "") + ">" + n + " 题</option>"; }).join("") + "</select></div>" +
        '<div class="setting-row"><label>默认语速</label><select data-setting="rate">' +
          '<option value="0.8" ' + (S.settings.rate == 0.8 ? "selected" : "") + ">0.8× 慢速</option>" +
          '<option value="0.9" ' + (S.settings.rate == 0.9 ? "selected" : "") + ">0.9× 适中</option>" +
          '<option value="1" ' + (S.settings.rate == 1 ? "selected" : "") + ">1.0× 正常</option>" +
        "</select></div>" +
      "</div>" +
      '<div class="panel"><div class="panel-label">数据备份</div>' +
        '<div class="backup-row">' +
          '<button class="btn btn-secondary" data-action="export-data">' + icon("download", 16) + " 导出备份</button>" +
          '<button class="btn btn-secondary" data-action="import-data">' + icon("upload", 16) + " 导入备份</button>" +
          '<button class="btn btn-ghost danger" data-action="reset-data">重置全部进度</button>' +
        "</div>" +
        '<input type="file" id="import-file" accept="application/json,.json" hidden>' +
        '<p class="hint-line">导出文件包含全部学习进度与错题；换设备时导入即可恢复。</p>' +
      "</div>";
  }
  function pad2(n) { return n < 10 ? "0" + n : "" + n; }

  /* ---------------- 交互：输入与翻面 ---------------- */
  function insertChar(inputId, ch, onSet) {
    var inp = document.getElementById(inputId);
    if (!inp || inp.disabled) return;
    var s = inp.selectionStart == null ? inp.value.length : inp.selectionStart;
    var e = inp.selectionEnd == null ? s : inp.selectionEnd;
    inp.value = inp.value.slice(0, s) + ch + inp.value.slice(e);
    try { inp.focus(); inp.setSelectionRange(s + ch.length, s + ch.length); } catch (err) {}
    if (onSet) onSet(inp.value);
  }
  function exportData() {
    var blob = new Blob([JSON.stringify(S, null, 1)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = "deyu1-backup-" + D.todayKey() + ".json";
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    toast("已导出备份");
  }
  function handleImportFile(file) {
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function () {
      try {
        var obj = JSON.parse(String(reader.result));
        if (!obj || obj.v !== 1) throw new Error("bad");
        D.state = D.normalizeState(obj); S = D.state; D.save();
        AM.setRate(Number(S.settings.rate) || 0.9);
        App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null;
        clearExamTimer();
        render();
        toast("备份已导入");
      } catch (e) { toast("文件格式不对，导入失败"); }
    };
    reader.readAsText(file);
  }

  /* ---------------- 点击事件代理 ---------------- */
  function handleAction(action, el) {
    var val = el.getAttribute("data-val");
    var id = el.getAttribute("data-id");
    switch (action) {
      case "check-in": doCheckIn(el.getAttribute("data-scope") || "all"); return;
      case "cal-day": {
        var kindD = el.getAttribute("data-kind") || "memo";
        calState(kindD).sel = val; App.calSelected = val; render();
        (function () { var det = document.querySelector(".cal-block.k-" + kindD + " .cal-detail"); if (det && det.scrollIntoView) { try { det.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (e) {} } })();
        return;
      }
      case "cal-nav-month": {
        var stM = calState(el.getAttribute("data-kind") || "memo");
        stM.offset = Math.max(-120, Math.min(12, stM.offset + Number(val || 0)));
        render(); return;
      }
      case "cal-this-month": { calState(el.getAttribute("data-kind") || "memo").offset = 0; render(); return; }
      case "cal-show-year": { calState(el.getAttribute("data-kind") || "memo").year = true; render(); return; }
      case "cal-show-month": {
        var ssm = calState(el.getAttribute("data-kind") || "memo");
        ssm.year = false; ssm.offset = 0; render(); return;
      }
      case "open-unit":
        S.settings.scope = val; D.save(); return;
      case "quick-practice":
        S.settings.mode = val; D.save(); return;
      case "set-scope":
        S.settings.scope = val; D.save(); render(); return;
      case "set-practice-mode":
        S.settings.mode = val; D.save(); render(); return;
      case "set-practice-count":
        S.settings.practiceCount = Number(val); D.save(); render(); return;
      case "set-exam-count":
        S.settings.examCount = Number(val); D.save(); render(); return;
      case "set-exam-type":
        S.settings.examType = examTypeOf(val); D.save(); render(); return;

      case "start-memo": startMemo(); return;
      case "start-unit-memo": startUnitMemo(val); return;
      case "start-review-memo": startReviewMemo(); return;
      case "flip-card": flipMemo(); return;
      case "rate-word": if (val === "suspend") requestSuspend(); else rateMemo(val); return;
      case "close-memo": App.memo = null; render(); return;
      case "undo-memo": undoMemo(); return;
      case "memo-again": App.memo = null; startMemo(); return;

      case "start-practice": startPracticeDaily(); return;
      case "start-unit-practice": startUnitPractice(Number(val)); return;
      case "practice-check-in": doPracticeCheckIn(); return;
      case "start-practice-wrong": startPracticeWrong(); return;
      case "close-practice": App.practice = null; render(); return;
      case "practice-again":
        if (App.lastPractice && App.lastPractice.daily) startPracticeDaily();
        else if (App.lastPractice && !App.lastPractice.wrongOnly) startPracticeSession({ mode: App.lastPractice.mode, count: App.lastPractice.count, ids: App.lastPractice.ids });
        else startPracticeDaily();
        return;
      case "show-hint": if (App.practice) { App.practice.hint = true; render(); } return;
      case "check-practice": checkPractice(); return;
      case "skip-practice": skipPractice(); return;
      case "next-practice": nextPractice(); return;
      case "toggle-rate":
        var nr = AM.getRate() < 0.88 ? 0.9 : 0.8; AM.setRate(nr); render(); return;
      case "umlaut-practice":
        insertChar("practice-input", val, function (v) { if (App.practice) App.practice.input = v; });
        return;
      case "umlaut-gq":
        insertChar("gq-input", val, function (v) { if (App.gQuiz) App.gQuiz.input = v; });
        return;
      case "umlaut-exam":
        insertChar("exam-input", val, function (v) { if (App.exam) App.exam.answers[App.exam.idx] = v; });
        return;
      case "play-word": AM.playWord(id); return;
      case "play-example": AM.playExample(el.getAttribute("data-chapter"), Number(el.getAttribute("data-idx")), el.getAttribute("data-text")); return;

      case "start-exam": startExam(S.settings.scope || "all", S.settings.examCount || 20, S.settings.examType || "mixed"); return;
      case "close-exam": clearExamTimer(); App.exam = null; render(); return;
      case "exam-again":
        if (App.lastExam && App.lastExam.retryStar) { clearExamTimer(); startExamStarRetry(App.lastExam.keys); }
        else if (App.lastExam) { clearExamTimer(); startExam(App.lastExam.scope, App.lastExam.count, App.lastExam.type); }
        return;
      case "exam-option":
        if (App.exam) { App.exam.answers[App.exam.idx] = Number(val); render(); }
        return;
      case "exam-prev": if (App.exam && App.exam.idx > 0) { App.exam.idx--; render(); } return;
      case "exam-next": if (App.exam && App.exam.idx + 1 < App.exam.qs.length) { App.exam.idx++; render(); } return;
      case "exam-jump": if (App.exam) { App.exam.idx = Number(val); App.sheetOpen = false; render(); } return;
      case "toggle-sheet": App.sheetOpen = !App.sheetOpen; render(); return;
      case "exam-submit": {
        if (!App.exam) return;
        var unanswered = App.exam.answers.filter(function (a) { return a === null || a === "" || a === undefined; }).length;
        if (unanswered > 0) {
          showConfirm({ title: "还有 " + unanswered + " 题没答", text: "确定现在交卷吗？未答的题会算错。", ok: "交卷", danger: true, onOk: finishExam });
        } else finishExam();
        return;
      }

      case "start-g-quiz": startGQuiz("chapter", id); return;
      case "gq-option":
        if (App.gQuiz && !App.gQuiz.checked) { App.gQuiz.selected = Number(val); render(); }
        return;
      case "gq-check": checkGQuiz(); return;
      case "gq-redo": {
        var gr = App.gQuiz;
        if (!gr || gr.done || !gr.checked || gr.checked.ok) return;
        gr.selected = null; gr.input = ""; gr.checked = null; gr.redo = true;
        render();
        return;
      }
      case "gq-next": nextGQuiz(); return;
      case "gq-close": App.gQuiz = null; render(); return;
      case "gq-close-to": App.gQuiz = null; location.hash = el.getAttribute("data-to"); return;
      case "gq-again": {
        if (!App.gQuiz) return;
        var ctx = App.gQuiz.context, cid = App.gQuiz.chapterId, same = App.gQuiz.single ? App.gQuiz.questions.slice() : null;
        App.gQuiz = null;
        startGQuiz(ctx, cid, same);
        return;
      }

      case "start-wrong-grammar": startGQuiz("wrong", null); return;
      case "redo-wrong-grammar": {
        var rq = D.gQById[id];
        if (!rq) { toast("没找到这道题"); return; }
        startGQuiz("wrong", null, [rq], "语法错题重做");
        return;
      }
      case "redo-wrong-exam": {
        clearExamTimer();
        startExamStarRetry([id]);
        return;
      }
      case "start-star-memo": startStarMemo(); return;
      case "start-exam-star": startExamStarRetry(); return;
      case "wrong-tab": App.wrongTab = val; render(); return;
      case "toggle-star": {
        var tk = el.getAttribute("data-kind");
        if (tk === "exam") toggleExamStar(id); else toggleStar(tk, id);
        return;
      }
      case "remove-star": {
        var rk = el.getAttribute("data-kind");
        if (rk === "exam") D.removeExamStar(id); else D.removeStar(rk, id);
        render(); return;
      }
      case "clear-star": {
        var ck = el.getAttribute("data-kind") || "memo";
        showConfirm({
          title: "清空" + starBookName(ck) + "？",
          text: "清空后无法恢复（学习进度和背词记录不受影响）。",
          ok: "清空", danger: true,
          onOk: function () {
            if (ck === "memo") S.starMemo = {};
            else if (ck === "practice") S.starPractice = {};
            else if (ck === "grammar") S.starGrammar = {};
            else S.starExam = {};
            D.save(); render();
          }
        });
        return;
      }
      case "back-to-wrong":
        App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null; clearExamTimer();
        if (location.hash === "#/wrong") render(); else location.hash = "#/wrong";
        return;

      /* ---- 账号 / 同步 / 我的 ---- */
      case "auth-mode":
        App.authForm = App.authForm || { mode: "login", email: "", error: "", busy: false };
        App.authForm.mode = val === "register" ? "register" : "login";
        App.authForm.error = "";
        render(); return;
      case "auth-submit": submitAuthForm(); return;
      case "logout": doLogout(); return;
      case "save-profile": saveProfileForm(); return;
      case "avatar-pick": { var af = document.getElementById("avatar-file"); if (af) af.click(); return; }
      case "avatar-clear":
        if (S.profile) { S.profile.avatar = ""; D.save(); render(); toast("头像已移除"); }
        return;
      case "sync-now":
        if (!App.auth) return;
        if (App.syncState.dirty) pushState(); else pullState();
        toast("正在同步…");
        return;
      case "sync-use-cloud": {
        var cf = App.syncConflict;
        closeModal();
        if (cf) { App.syncConflict = null; applyRemoteState(cf.state, cf.version); toast("已采用云端进度"); }
        return;
      }
      case "sync-use-local": {
        var cf2 = App.syncConflict;
        closeModal();
        if (cf2) { App.syncConflict = null; setSyncMeta({ version: cf2.version }); toast("正在用本机进度覆盖云端…"); pushState(); }
        return;
      }

      case "export-data": exportData(); return;
      case "import-data": { var fi = document.getElementById("import-file"); if (fi) fi.click(); return; }
      case "reset-data":
        showConfirm({ title: "重置全部进度？", text: "所有背词记录、错题、语法成绩都会被清空，且无法恢复。", ok: "重置", danger: true, onOk: function () {
          D.resetState(); S = D.state; D.save();
          App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null; clearExamTimer();
          AM.setRate(Number(S.settings.rate) || 0.9);
          render(); toast("已重置");
        } });
        return;

      case "exit-home":
        App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null; clearExamTimer();
        if (location.hash === "#/" || location.hash === "") render(); else location.hash = "#/";
        return;
      case "modal-cancel": closeModal(); return;
      case "modal-ok": {
        var m = App.modal; closeModal();
        if (m && typeof m.onOk === "function") m.onOk();
        return;
      }
    }
  }

  app.addEventListener("click", function (e) {
    var el = e.target.closest("[data-action]");
    if (!el) return;
    var action = el.getAttribute("data-action");
    // 链接类动作不阻止默认跳转
    if (action === "open-unit" || action === "quick-practice") {
      handleAction(action, el);
      return;
    }
    e.preventDefault();
    handleAction(action, el);
  });
  modalRoot.addEventListener("click", function (e) {
    if (e.target && e.target.id === "modal-mask") { closeModal(); return; }
    var el = e.target.closest("[data-action]");
    if (el) handleAction(el.getAttribute("data-action"), el);
  });
  app.addEventListener("input", function (e) {
    var t = e.target;
    if (!t || !t.id) return;
    if (t.id === "practice-input" && App.practice) App.practice.input = t.value;
    else if (t.id === "gq-input" && App.gQuiz) App.gQuiz.input = t.value;
    else if (t.id === "exam-input" && App.exam) App.exam.answers[App.exam.idx] = t.value;
  });
  // 「调整范围 / 题型」展开状态记住：选单元 / 切题型触发重渲染后不折叠（toggle 不冒泡，用捕获）
  app.addEventListener("toggle", function (e) {
    var t = e.target;
    if (t && t.classList && t.classList.contains("practice-more")) App.practiceMoreOpen = !!t.open;
  }, true);
  app.addEventListener("change", function (e) {
    var t = e.target;
    if (!t) return;
    if (t.id === "import-file") { handleImportFile(t.files && t.files[0]); return; }
    if (t.id === "avatar-file") { handleAvatarFile(t.files && t.files[0]); return; }
    var key = t.getAttribute("data-setting");
    if (!key) return;
    var v = t.value;
    if (key === "dailyLearn") {
      var n = parseInt(v, 10);
      if (!isFinite(n)) n = D.dailyLearn();
      n = Math.max(0, Math.min(500, n));
      S.settings.dailyLearn = n;
      S.settings.dailyNew = n;
      D.save();
      toast("今日背词目标已保存：" + n + " 词 / 天");
      render();
      return;
    }
    if (key === "practiceCount") {
      var n3 = parseInt(v, 10);
      if (!isFinite(n3) || n3 < 1) n3 = 10;
      n3 = Math.min(500, n3);
      S.settings.practiceCount = n3;
      D.save();
      toast("本轮默写题数已保存：" + n3 + " 题");
      render();
      return;
    }
    if (key === "grammarCount") {
      var ngc = parseInt(v, 10);
      if (!isFinite(ngc) || ngc < 0) ngc = 20;
      ngc = Math.max(0, Math.min(500, ngc));
      S.settings.grammarCount = ngc;
      D.save();
      toast("语法练习题量已保存：" + (ngc === 0 ? "全部题库" : ngc + " 题"));
      render();
      return;
    }
    if (key === "dailyPractice") {
      var n2 = parseInt(v, 10);
      if (!isFinite(n2)) n2 = 20;
      n2 = Math.max(0, Math.min(500, n2));
      S.settings.dailyPractice = n2;
      D.save();
      toast("每日默写题量已保存：" + n2 + " 题 / 天");
      render();
      return;
    }
    if (key === "dailyNew" || key === "sessionSize" || key === "practiceCount" || key === "examCount") v = Number(v);
    if (key === "rate") { v = Number(v); AM.setRate(v); }
    S.settings[key] = v;
    D.save();
    toast("已保存");
    if (key !== "rate") render();
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { if (App.modal) { closeModal(); return; } }
    // 变音字母快捷键：Alt+A/O/U/S → ä/ö/ü/ß；加 Shift → 大写 Ä/Ö/Ü
    if (e.altKey && !e.ctrlKey && !e.metaKey && e.target && e.target.id) {
      var tid = e.target.id;
      if (tid === "practice-input" || tid === "gq-input" || tid === "exam-input") {
        // Alt+2：给横杠上方加两点 → -̈（复数标记）；若光标前是 a/o/u 则直接变 ä/ö/ü
        if (e.code === "Digit2" || e.code === "Numpad2" || e.key === "2") {
          e.preventDefault();
          if (tid === "practice-input") insertPluralDots(tid, function (v) { if (App.practice) App.practice.input = v; });
          else if (tid === "gq-input") insertPluralDots(tid, function (v) { if (App.gQuiz) App.gQuiz.input = v; });
          else insertPluralDots(tid, function (v) { if (App.exam) App.exam.answers[App.exam.idx] = v; });
          return;
        }
        var codeMap = { KeyA: "a", KeyO: "o", KeyU: "u", KeyS: "s" };
        var keyMap = { a: "a", o: "o", u: "u", s: "s" };
        var k = (e.code && codeMap[e.code]) || keyMap[(e.key || "").toLowerCase()];
        if (k) {
          e.preventDefault();
          var ch = { a: "ä", o: "ö", u: "ü", s: "ß" }[k];
          if (e.shiftKey && ch !== "ß") ch = ch.toUpperCase();
          if (tid === "practice-input") insertChar("practice-input", ch, function (v) { if (App.practice) App.practice.input = v; });
          else if (tid === "gq-input") insertChar("gq-input", ch, function (v) { if (App.gQuiz) App.gQuiz.input = v; });
          else insertChar("exam-input", ch, function (v) { if (App.exam) App.exam.answers[App.exam.idx] = v; });
          return;
        }
      }
    }
    var tag = (e.target && e.target.tagName) || "";
    var inField = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    // 登录 / 资料表单：回车提交
    var fid = (e.target && e.target.id) || "";
    if (e.key === "Enter" && (fid === "auth-email" || fid === "auth-password")) { e.preventDefault(); submitAuthForm(); return; }
    if (e.key === "Enter" && (fid === "profile-name" || fid === "profile-nickname")) { e.preventDefault(); saveProfileForm(); return; }
    // 墨墨背词快捷键（弹窗打开时不响应）
    if (!App.modal && App.memo && getRoute().name === "memorize" && !App.memo.done) {
      if (e.key === "Enter" && !inField) {
        // Enter：没翻面先翻面，翻面后 = 认识
        e.preventDefault();
        if (!App.memo.flipped) flipMemo(); else rateMemo("know");
        return;
      }
      if (e.key === " " && !inField) { e.preventDefault(); if (!App.memo.flipped) flipMemo(); else AM.playWord(App.memo.queue[App.memo.idx]); return; }
      if (App.memo.flipped && (e.key === "1" || e.key === "2" || e.key === "3" || e.key === "4") && !inField) {
        e.preventDefault();
        if (e.key === "4") requestSuspend();
        else rateMemo(e.key === "1" ? "forget" : (e.key === "2" ? "fuzzy" : "know"));
        return;
      }
      if ((e.key === "l" || e.key === "L") && !inField) { AM.playWord(App.memo.queue[App.memo.idx]); return; }
    }
    // 听写：回车 检查 / 下一题
    if (App.practice && getRoute().name === "practice" && !App.practice.done) {
      if (e.key === "Enter") {
        e.preventDefault();
        if (!App.practice.checked) checkPractice(); else nextPractice();
        return;
      }
    }
    // 语法题：回车
    if (App.gQuiz && !App.gQuiz.done && (getRoute().name === "grammar" || getRoute().name === "wrong")) {
      if (e.key === "Enter") {
        e.preventDefault();
        if (!App.gQuiz.checked) checkGQuiz(); else nextGQuiz();
        return;
      }
    }
  });

  // 多标签页同步：另一个标签页背完/打卡后，这个标签页自动更新进度
  function syncFromStorage() {
    try {
      var raw = localStorage.getItem("deyu1_state_v1");
      if (!raw) return;
      var obj = JSON.parse(raw);
      if (!obj || obj.v !== 1) return;
      if (JSON.stringify(obj) === JSON.stringify(D.state)) return;
      D.state = D.normalizeState(obj); S = D.state;
      if (!isFocus(getRoute())) render();
    } catch (e) {}
  }
  window.addEventListener("storage", function (e) { if (e.key === "deyu1_state_v1") syncFromStorage(); });

  window.addEventListener("hashchange", function () {
    if (getRoute().name !== "exam" && App.exam && App.exam.timerId) clearExamTimer();
    render();
    window.scrollTo(0, 0);
  });

  // 初始化
  AM.setRate(Number(S.settings.rate) || 0.9);
  if (!location.hash) location.replace("#/");
  App.currentDay = D.todayKey();
  render();

  // 云端同步：登录后启动拉一次；回到页面时拉；有未上传改动时定时补传
  function maybePull() {
    if (!App.auth || App.modal) return;
    if (App.memo || App.practice || App.exam || App.gQuiz) return; // 做练习/考试中不打断
    pullState();
  }
  if (App.auth) setTimeout(function () { if (App.auth) pullState(); }, 400);
  setInterval(function () {
    if (App.auth && App.syncState.dirty && !App.syncing && App.syncState.status !== "conflict") pushState();
  }, 15000);
  window.addEventListener("online", function () {
    if (!App.auth) return;
    if (App.syncState.dirty) pushState(); else pullState();
  });

  // 每天凌晨 4 点自动刷新学习日（墨墨规则）：到期自动重置今天的状态并重新渲染
  function checkDayRollover() {
    var k = D.todayKey();
    if (!App.currentDay) { App.currentDay = k; return; }
    if (k !== App.currentDay) {
      App.currentDay = k;
      App.memo = null; App.practice = null; App.exam = null; App.gQuiz = null; App.sheetOpen = false; App.calSelected = null; App.calState = null;
      clearExamTimer();
      if (App.modal) closeModal();
      render();
      window.scrollTo(0, 0);
      toast("新的一天开始啦（凌晨 4 点已刷新）");
    }
  }
  function msToNextRollover() {
    var now = new Date();
    var t = new Date(now.getTime());
    t.setHours(4, 0, 0, 0);
    if (t.getTime() <= now.getTime()) t.setDate(t.getDate() + 1);
    return t.getTime() - now.getTime() + 800;
  }
  function armRolloverTimer() {
    setTimeout(function () { checkDayRollover(); armRolloverTimer(); }, msToNextRollover());
  }
  App.checkDayRollover = checkDayRollover;
  setInterval(checkDayRollover, 30000);
  armRolloverTimer();
  document.addEventListener("visibilitychange", function () { if (!document.hidden) { syncFromStorage(); checkDayRollover(); maybePull(); } });
  window.addEventListener("focus", function () { syncFromStorage(); checkDayRollover(); maybePull(); });
})();
