/* 德语一号 · 数据整理、进度存储、判分、队列生成 */
(function () {
  "use strict";
  var NS = window.DEYU = {};

  NS.meta = window.DEYU_META || { total: 0 };
  NS.units = window.DEYU_UNITS || [];
  NS.words = [];
  NS.byId = {};
  NS.units.forEach(function (u) {
    u.words.forEach(function (w) {
      w.unitNo = u.unit;
      NS.words.push(w);
      NS.byId[w.id] = w;
    });
  });

  // 合并 AI 按知识点批量出的练习题（js/data/grammar_ai.js，tools/build_grammar_ai.py 生成）
  var AI_Q = window.GRAMMAR_AI_QUESTIONS || {};
  NS.grammar = (window.GRAMMAR_CHAPTERS || []).map(function (ch) {
    var extra = AI_Q[ch.id] || [];
    if (extra.length) {
      ch.questions = (ch.questions || []).concat(extra.map(function (q, i) {
        var x = Object.assign({}, q);
        x.id = x.id || (ch.id + "ai" + (i + 1));
        x.ai = true;
        return x;
      }));
    }
    return ch;
  });
  NS.gById = {};
  NS.gQuestions = [];
  NS.gQById = {};
  NS.grammar.forEach(function (ch) {
    NS.gById[ch.id] = ch;
    (ch.questions || []).forEach(function (q, i) {
      q.chapterId = ch.id;
      q.chapterNo = ch.no;
      q.chapterTitle = ch.title;
      q.order = i;
      NS.gQuestions.push(q);
      NS.gQById[q.id] = q;
    });
  });

  /* ---------- 工具 ---------- */
  var DAY = 86400000;
  NS.DAY = DAY;
  // —— FSRS 自适应间隔算法（ts-fsrs 6.x，源自墨墨 DHP 模型，Anki 同款思路）——
  NS.FSRS_RETENTION = 0.9;   // 目标记忆率 90%
  NS.FSRS_MAX_DAYS = 365;    // 最长间隔 1 年（对齐墨墨）
  NS.fsrsScheduler = null;
  (function initFsrs() {
    var L = window.FSRS;
    if (!L || !L.fsrs || !L.generatorParameters) return;
    var params = L.generatorParameters({ request_retention: NS.FSRS_RETENTION, maximum_interval: NS.FSRS_MAX_DAYS, enable_short_term: false });
    NS.fsrsScheduler = L.fsrs(params);
  })();
  function fsrsCardToStore(c) {
    return {
      due: new Date(c.due).getTime(), stability: c.stability, difficulty: c.difficulty,
      scheduled_days: c.scheduled_days, reps: c.reps, lapses: c.lapses,
      learning_steps: c.learning_steps || 0, state: c.state,
      last_review: c.last_review ? new Date(c.last_review).getTime() : null
    };
  }
  function fsrsCardFromStore(s) {
    return {
      due: new Date(s.due), stability: s.stability, difficulty: s.difficulty,
      scheduled_days: s.scheduled_days, reps: s.reps, lapses: s.lapses,
      learning_steps: s.learning_steps || 0, state: s.state,
      last_review: s.last_review ? new Date(s.last_review) : undefined
    };
  }
  NS.makeEmptyFsrs = function (now) {
    var L = window.FSRS;
    if (L && L.createEmptyCard) return fsrsCardToStore(L.createEmptyCard(new Date(now || Date.now())));
    return { due: (now || Date.now()) + DAY, stability: 0, difficulty: 0, scheduled_days: 0, reps: 0, lapses: 0, learning_steps: 0, state: 0, last_review: null };
  };
  // 只有「当天第一次反馈」才调用：决定长期间隔（墨墨规则）
  NS.scheduleFsrs = function (p, rating, now) {
    var L = window.FSRS;
    if (!p.fsrs) p.fsrs = NS.makeEmptyFsrs(now);
    if (!NS.fsrsScheduler || !L) {
      var fallbackDays = rating === "forget" ? 1 : rating === "fuzzy" ? 2 : rating === "know" ? 3 : 8;
      p.fsrs.due = now + fallbackDays * DAY;
      p.fsrs.scheduled_days = fallbackDays;
      p.fsrs.state = 2;
      p.fsrs.reps = (p.fsrs.reps || 0) + 1;
      p.fsrs.last_review = now;
      p.due = p.fsrs.due;
      return p.fsrs;
    }
    var ratingMap = { forget: L.Rating.Again, fuzzy: L.Rating.Hard, know: L.Rating.Good, easy: L.Rating.Easy };
    var r = ratingMap[rating] || L.Rating.Good;
    var card = fsrsCardFromStore(p.fsrs);
    var out = NS.fsrsScheduler.next(card, new Date(now), r);
    var c = out && out.card ? out.card : out;
    // 认识后当天不再出现：保证下次到期至少在下一个学习日（凌晨 4 点）之后
    var nextDay = new Date(now); nextDay.setHours(4, 0, 0, 0);
    if (nextDay.getTime() <= now) nextDay.setDate(nextDay.getDate() + 1);
    if (new Date(c.due).getTime() < nextDay.getTime()) c.due = new Date(nextDay.getTime());
    p.fsrs = fsrsCardToStore(c);
    p.due = p.fsrs.due;
    return p.fsrs;
  };
  // 「已掌握」：标了熟知，或 FSRS 记忆稳定性 ≥ 7 天
  NS.isMastered = function (p) { return !!(p && p.seen && (p.suspended || (p.fsrs && p.fsrs.stability >= 7))); };

  function pad(n) { return n < 10 ? "0" + n : "" + n; }
  NS.dateKey = function (d) {
    d = d || new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  };
  // 学习日：每天凌晨 4 点刷新（00:00–03:59 仍算前一天，和墨墨一致）
  NS.dayKey = function (d) {
    var x = new Date((d || new Date()).getTime());
    if (x.getHours() < 4) x.setDate(x.getDate() - 1);
    return NS.dateKey(x);
  };
  NS.todayKey = function () { return NS.dayKey(new Date()); };
  NS.lastNDays = function (n) {
    var out = [];
    var t = NS.todayKey().split("-");
    var base = new Date(+t[0], +t[1] - 1, +t[2], 12, 0, 0, 0);
    for (var i = n - 1; i >= 0; i--) {
      var d = new Date(base.getTime());
      d.setDate(d.getDate() - i);
      out.push({ key: NS.dayKey(d), date: d });
    }
    return out;
  };
  NS.esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  };
  NS.shuffle = function (arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  };
  NS.sample = function (arr, n) { return NS.shuffle(arr).slice(0, Math.min(n, arr.length)); };
  NS.fmtTime = function (sec) {
    sec = Math.max(0, Math.round(sec));
    var m = Math.floor(sec / 60), s = sec % 60;
    return m + ":" + pad(s);
  };

  /* ---------- 状态 ---------- */
  var STORE_KEY = "deyu1_state_v1";
  function defaultState() {
    return {
      v: 1,
      vocab: {},
      wrongVocab: {},
      wrongGrammar: {},
      starMemo: {},
      starPractice: {},
      starGrammar: {},
      starExam: {},
      grammar: {},
      grammarQ: {},
      daily: {},
      exams: [],
      checkins: {},
      dayDone: {},
      mainDaily: {},
      practiceDaily: {},
      profile: { name: "", nickname: "", avatar: "" },
      settings: {
        dailyLearn: 20,
        dailyNew: 20,
        dailyPractice: 20,
        grammarCount: 20,
        practiceCount: 10,
        examCount: 20,
        examType: "mixed",
        scope: "all",
        mode: "listen-de",
        practicePos: null,
        rate: 0.9
      }
    };
  }
  function clampLearn(v) {
    var n = Number(v);
    if (!isFinite(n)) n = 20;
    n = Math.round(n);
    return Math.max(0, Math.min(500, n));
  }
  // 兼容旧版缓存：box / 固定阶梯 stage → FSRS 卡片；旧 dailyNew → dailyLearn
  function normalizeState(s) {
    var base = defaultState();
    var out = Object.assign(base, s || {});
    out.settings = Object.assign(base.settings, (s && s.settings) || {});
    out.vocab = (s && s.vocab) || {};
    // 旧版答错自动收词的 wrongVocab / wrongGrammar 已弃用：现在只有点 ⭐ 加星的词 / 题才进错题本
    out.wrongVocab = {};
    out.starMemo = (s && s.starMemo) || {};
    out.starPractice = (s && s.starPractice) || {};
    out.starGrammar = (s && s.starGrammar) || {};
    out.starExam = (s && s.starExam) || {};
    out.wrongGrammar = {};
    out.grammar = (s && s.grammar) || {};
    out.grammarQ = (s && s.grammarQ) || {};
    out.daily = (s && s.daily) || {};
    out.exams = (s && s.exams) || [];
    out.checkins = (s && s.checkins) || {};
    out.dayDone = (s && s.dayDone) || {};
    out.mainDaily = (s && s.mainDaily) || {};
    out.practiceDaily = (s && s.practiceDaily) || {};
    // 个人资料（头像 dataURL / 用户名称 / 称谓）跟着进度一起云同步
    var pr = (s && s.profile) || {};
    out.profile = { name: String(pr.name || ""), nickname: String(pr.nickname || ""), avatar: String(pr.avatar || "") };
    // 旧数据迁移：以前「背完了」的词 → learned（计入总进度）。优先按 dayDone 账本/熟知/当天已清欠账判断。
    var doneEver = {};
    Object.keys(out.dayDone).forEach(function (d) {
      var rec = out.dayDone[d] || {};
      Object.keys(rec).forEach(function (id) { if (rec[id]) doneEver[id] = true; });
    });
    var st = out.settings;
    if (st.dailyLearn == null) {
      var dn = Number(st.dailyNew);
      if (!isFinite(dn) || dn < 0) dn = 20;
      st.dailyLearn = dn >= 999 ? (NS.words.length || 246) : dn;
    }
    st.dailyLearn = clampLearn(st.dailyLearn);
    st.dailyNew = st.dailyLearn;
    var dp = Number(st.dailyPractice);
    if (!isFinite(dp) || dp < 0) dp = 20;
    st.dailyPractice = Math.max(0, Math.min(500, Math.round(dp)));
    var gc = Number(st.grammarCount);
    if (!isFinite(gc) || gc < 0) gc = 20;
    st.grammarCount = Math.max(0, Math.min(500, Math.round(gc)));
    if (["vocab", "mixed", "grammar"].indexOf(st.examType) < 0) st.examType = "mixed";
    var boxMap = { 0: 1, 1: 4, 2: 5, 3: 6, 4: 7, 5: 8 };
    var stageDays = [5 / 1440, 30 / 1440, 0.5, 1, 2, 4, 7, 15, 30];
    Object.keys(out.vocab).forEach(function (id) {
      var p = out.vocab[id];
      if (!p) return;
      if (p.stage == null) p.stage = boxMap[p.box || 0] || 1;
      if (p.suspended == null) p.suspended = false;
      if (p.repeatToday == null) p.repeatToday = false;
      if (p.debt == null) p.debt = 0;
      if (p.debtDay == null) p.debtDay = null;
      if (p.lastDay == null) p.lastDay = p.last ? NS.dateKey(new Date(p.last)) : null;
      if (p.learned == null) p.learned = !!(p.seen && (p.suspended || doneEver[id] || (p.lastDay && !p.repeatToday)));
      if (!p.fsrs) {
        var days = stageDays[Math.max(0, Math.min(stageDays.length - 1, (p.stage || 1) - 1))] || 1;
        var intervalDays = Math.max(1, Math.round(days));
        var nowMs = Date.now();
        var due = (typeof p.due === "number" && p.due > 0) ? p.due : nowMs + intervalDays * DAY;
        var lastRev = (typeof p.last === "number" && p.last > 0) ? p.last : due - intervalDays * DAY;
        p.fsrs = { due: due, stability: Math.max(0.5, intervalDays), difficulty: 5, scheduled_days: intervalDays, reps: Math.max(1, p.stage || 1), lapses: p.wrong || 0, learning_steps: 0, state: 2, last_review: lastRev };
      }
      p.due = p.fsrs.due;
      if (!p.firstDay && p.last) p.firstDay = NS.dateKey(new Date(p.last));
      // 首次复习规则（艾宾浩斯/墨墨式，按认识程度）：新词首次反馈——认识→7 天后复习；模糊/忘记→第二天复习
      if (p.learned && p.fsrs && (p.fsrs.reps || 0) === 1 && p.firstDay && p.firstRatingToday) {
        var fparts = String(p.firstDay).split("-");
        if (fparts.length === 3) {
          var firstGap = p.firstRatingToday === "know" || p.firstRatingToday === "easy" ? 7 : 1;
          var firstRev = new Date(+fparts[0], +fparts[1] - 1, +fparts[2] + firstGap, 4, 0, 0, 0);
          if (p.fsrs.due !== firstRev.getTime()) { p.fsrs.due = firstRev.getTime(); p.fsrs.scheduled_days = firstGap; p.due = p.fsrs.due; }
        }
      }
      // 时区修正：按真实时间戳（p.last）用当前本地时区重算「学习日」，修正改时区前被存成旧时区日期的记录
      if (typeof p.last === "number" && p.last > 0) {
        var correctLastDay = NS.dayKey(new Date(p.last));
        if (p.lastDay !== correctLastDay) {
          var oldLastDay = p.lastDay;
          p.lastDay = correctLastDay;
          if (oldLastDay && out.dayDone[oldLastDay] && out.dayDone[oldLastDay][id]) {
            if (!out.dayDone[correctLastDay]) out.dayDone[correctLastDay] = {};
            out.dayDone[correctLastDay][id] = true;
            delete out.dayDone[oldLastDay][id];
          }
        }
      }
    });
    // 今日完成账本：直接按「今天真正完成过的单词 id」记录，避免日期/多标签页导致进度对不上
    var tk = NS.todayKey();
    var dd = out.dayDone[tk] || (out.dayDone[tk] = {});
    Object.keys(out.vocab).forEach(function (id) {
      var p = out.vocab[id];
      if (p && p.seen && p.lastDay === tk && !p.repeatToday) dd[id] = true;
    });
    return out;
  }
  NS.normalizeState = normalizeState;
  function load() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        var s = JSON.parse(raw);
        if (s && s.v === 1) return normalizeState(s);
      }
    } catch (e) {}
    return defaultState();
  }
  NS.state = load();
  NS.save = function () {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(NS.state)); } catch (e) {}
    // 应用层挂钩：登录后自动把改动同步到云端（app.js 里设置 NS.afterSave）
    if (typeof NS.afterSave === "function") { try { NS.afterSave(); } catch (e) {} }
  };
  NS.resetState = function () {
    NS.state = defaultState();
    NS.save();
  };

  /* ---------- 词库进度 ---------- */
  NS.getProg = function (id) { return NS.state.vocab[id] || null; };
  NS.recordDaily = function (correct) {
    var k = NS.todayKey();
    var d = NS.state.daily[k] || (NS.state.daily[k] = { a: 0, c: 0 });
    d.a += 1;
    if (correct) d.c += 1;
    NS.save();
  };
  // 欠账（用户 2026-12-20 定）：点「模糊」欠 2 次「认识」、点「忘记」欠 3 次「认识」，每次「认识」还 1 笔
  NS.DEBT = { fuzzy: 2, forget: 3 };
  // 墨墨式反馈：know 认识 / fuzzy 模糊 / forget 忘记 / suspend 熟知（永久不再复习）
  // 当天第一次反馈 → 交给 FSRS 决定长期间隔；当天后续反馈 → 只影响当天是否再出现
  NS.rateWord = function (id, rating) {
    if (rating === "unknown") rating = "forget";
    var now = Date.now(), today = NS.todayKey();
    var p = NS.state.vocab[id];
    var isNew = !p || !p.seen;
    if (!p) p = NS.state.vocab[id] = { seen: true, right: 0, wrong: 0, last: 0, firstDay: today, lastDay: null, repeatToday: false, suspended: false, fsrs: null };
    if (!p.seen) { p.seen = true; if (!p.firstDay) p.firstDay = today; }
    if (!p.fsrs) p.fsrs = NS.makeEmptyFsrs(now);
    if (p.suspended == null) p.suspended = false;
    if (p.repeatToday == null) p.repeatToday = false;
    if (p.learned == null) p.learned = false;
    p.last = now;
    var firstToday = p.lastDay !== today;
    if (p.debt == null) p.debt = 0;
    if (p.debtDay == null) p.debtDay = null;
    var completed = false;
    if (rating === "suspend") {
      // 熟知：直接清零并完成，永久不再复习
      p.suspended = true;
      p.suspendedAt = now;
      p.repeatToday = false;
      p.lastDay = today;
      p.debt = 0;
      p.debtDay = today;
      p.right = (p.right || 0) + 1;
      p.learned = true;
      p.learnedAt = now;
      completed = true;
    } else {
      if (firstToday) {
        // 墨墨规则：当天首次反馈决定 FSRS 长期间隔
        p.lastDay = today;
        p.firstRatingToday = rating;
        var firstEver = !p.fsrs || !p.fsrs.reps; // 新词第一次反馈（FSRS 还是空卡）
        NS.scheduleFsrs(p, rating, now);
        if (firstEver) {
          // 艾宾浩斯/墨墨式首次复习（按认识程度）：认识→7 天后复习；模糊/忘记→第二天复习；之后由 FSRS 接手
          var firstGap = rating === "know" ? 7 : 1;
          var firstRev = new Date(now); firstRev.setHours(4, 0, 0, 0);
          if (firstRev.getTime() <= now) firstRev.setDate(firstRev.getDate() + 1);
          firstRev.setDate(firstRev.getDate() + (firstGap - 1));
          p.fsrs.due = firstRev.getTime();
          p.fsrs.scheduled_days = firstGap;
          p.due = p.fsrs.due;
        } else if (rating === "fuzzy" || rating === "forget") {
          // 到期复习的词点模糊/忘记：明天（下个学习日 4 点）必须再复习（不超过 FSRS 给的更短间隔）
          var ndFz = new Date(now); ndFz.setHours(4, 0, 0, 0);
          if (ndFz.getTime() <= now) ndFz.setDate(ndFz.getDate() + 1);
          if (p.fsrs.due > ndFz.getTime()) { p.fsrs.due = ndFz.getTime(); p.fsrs.scheduled_days = 1; p.due = p.fsrs.due; }
        }
        // 新的一天重新开始计欠账
        p.debt = 0;
        p.debtDay = today;
      } else {
        // 当天不是第一次：不改 FSRS 长期间隔
        p.lastDay = today;
        if (p.debtDay !== today) { p.debt = 0; p.debtDay = today; }
      }
      if (rating === "know") {
        p.right = (p.right || 0) + 1;
        // 每点一次「认识」还 1 笔欠账；欠账为 0 才算今天完成
        if (p.debt > 0) p.debt -= 1;
        if (p.debt === 0) {
          p.repeatToday = false;
          completed = true;
        } else {
          p.repeatToday = true;
          completed = false;
        }
      } else if (rating === "fuzzy") {
        // 模糊：欠 2 次「认识」
        p.right = (p.right || 0) + 1;
        p.debt += NS.DEBT.fuzzy;
        p.repeatToday = true;
        completed = false;
      } else {
        // 忘记：欠 3 次「认识」
        p.wrong = (p.wrong || 0) + 1;
        p.debt += NS.DEBT.forget;
        p.repeatToday = true;
        completed = false;
        // 不再自动收进错题本：只有卡片上点 ⭐ 加星的词才进
      }
    }
    if (completed) {
      // 欠账清零 = 这个词背过了 → 计入总进度（主流程 / 单元单独背都算，每个词只算一次）
      if (!p.learned) { p.learned = true; p.learnedAt = now; }
      var ddAll = NS.state.dayDone || (NS.state.dayDone = {});
      var dd = ddAll[today] || (ddAll[today] = {});
      dd[id] = true;
    }
    NS.recordDaily(rating === "know" || rating === "suspend");
    NS.save();
    return { isNew: isNew, firstToday: firstToday, due: p.due, fsrs: p.fsrs, suspended: !!p.suspended, debt: p.debt, completed: completed };
  };

  /* ---------- 错题本（⭐ 加星收藏：墨墨背词 / 听写练习 / 语法 13 章 / 模拟考试 分开收） ---------- */
  // 只有点 ⭐ 加星的词 / 题才进错题本；答错不自动收
  function starMap(kind) {
    if (kind === "memo") return NS.state.starMemo || (NS.state.starMemo = {});
    if (kind === "practice") return NS.state.starPractice || (NS.state.starPractice = {});
    if (kind === "grammar") return NS.state.starGrammar || (NS.state.starGrammar = {});
    return NS.state.starExam || (NS.state.starExam = {});
  }
  NS.isStarred = function (kind, id) { return !!starMap(kind)[id]; };
  NS.setStar = function (kind, id, on) {
    if (kind === "grammar") { if (!NS.gQById[id]) return false; }
    else if (!NS.byId[id]) return false;
    var m = starMap(kind);
    if (on) { if (!m[id]) m[id] = Date.now(); }
    else delete m[id];
    NS.save();
    return !!m[id];
  };
  NS.toggleStar = function (kind, id) {
    return NS.setStar(kind, id, !NS.isStarred(kind, id));
  };
  NS.removeStar = function (kind, id) { return NS.setStar(kind, id, false); };
  NS.starCount = function (kind) { return Object.keys(starMap(kind)).length; };
  // 按词库单元顺序返回加星的词 id
  NS.starIds = function (kind) {
    var m = starMap(kind);
    return NS.words.filter(function (w) { return !!m[w.id]; }).map(function (w) { return w.id; });
  };
  // 模拟考试错题本：每道错题 = key（词汇 v:wordId / 语法 g:qid）+ {kind, wordId/qid, mode, ts}
  NS.examWrongKey = function (it) { return it.kind === "vocab" ? "v:" + it.wordId : "g:" + it.qid; };
  NS.isExamStarred = function (key) { return !!(NS.state.starExam || {})[key]; };
  NS.setExamStar = function (key, item) {
    var m = NS.state.starExam || (NS.state.starExam = {});
    if (item) {
      if (!m[key]) m[key] = { kind: item.kind, wordId: item.wordId || "", qid: item.qid || "", mode: item.mode || "", ts: Date.now() };
    } else delete m[key];
    NS.save();
    return !!m[key];
  };
  NS.removeExamStar = function (key) { return NS.setExamStar(key, null); };
  NS.examStarEntries = function () {
    var m = NS.state.starExam || {};
    return Object.keys(m).map(function (k) {
      var e = m[k];
      return { key: k, kind: e.kind, wordId: e.wordId || "", qid: e.qid || "", mode: e.mode || "", ts: e.ts || 0 };
    }).sort(function (a, b) { return (b.ts || 0) - (a.ts || 0); });
  };
  // 每道语法题的练习记录（今天做过的今天不再出；progress 显示 已练/总数）
  NS.recordGrammarQ = function (qid, ok) {
    if (!NS.gQById[qid]) return;
    var gq = NS.state.grammarQ || (NS.state.grammarQ = {});
    var e = gq[qid] || (gq[qid] = { n: 0, right: 0, wrong: 0, lastDay: null });
    e.n += 1;
    if (ok) e.right += 1; else e.wrong += 1;
    e.lastDay = NS.todayKey();
    NS.save();
  };
  NS.grammarProgress = function (chapterId) {
    var ch = NS.gById[chapterId];
    if (!ch) return { total: 0, done: 0, todayDone: 0 };
    var gq = NS.state.grammarQ || {};
    var today = NS.todayKey();
    var done = 0, todayDone = 0;
    ch.questions.forEach(function (q) {
      var e = gq[q.id];
      if (e && e.n > 0) { done++; if (e.lastDay === today) todayDone++; }
    });
    return { total: ch.questions.length, done: done, todayDone: todayDone };
  };
  // 语法抽题：今天做过的今天不再出；先出从没练过的（乱序），不够再出以前练过、今天没练的（乱序）
  NS.pickGrammarQuestions = function (chapterId, want) {
    var ch = NS.gById[chapterId];
    if (!ch) return [];
    var gq = NS.state.grammarQ || {};
    var today = NS.todayKey();
    var unseen = [], seen = [];
    ch.questions.forEach(function (q) {
      var e = gq[q.id];
      if (e && e.lastDay === today) return;
      if (!e || !e.n) unseen.push(q); else seen.push(q);
    });
    var pool = NS.shuffle(unseen).concat(NS.shuffle(seen));
    if (want > 0 && want < pool.length) pool = pool.slice(0, want);
    return pool;
  };
  NS.recordGrammar = function (chapterId, right, total) {
    var g = NS.state.grammar[chapterId] || (NS.state.grammar[chapterId] = { best: 0, bestTotal: total, done: 0, right: 0, total: 0 });
    g.done = (g.done || 0) + 1;
    g.right += right; g.total += total;
    if (total > 0) {
      var prevPct = g.bestTotal ? g.best / g.bestTotal : -1;
      var newPct = right / total;
      if (newPct > prevPct) { g.best = right; g.bestTotal = total; }
    }
    NS.save();
  };

  /* ---------- 规范化与判分 ---------- */
  function foldDe(s) {
    var x = String(s == null ? "" : s);
    try { x = x.normalize("NFC"); } catch (e) {}
    return x.toLowerCase().trim()
      .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss")
      .replace(/[\u0308\u00a8]/g, "")   // 单独的「两点」符号（如复数标记 -̈ 上的点）
      .replace(/[’'`´]/g, "")
      .replace(/[.,!?;:"„“”()\[\]…\-–—]/g, "")
      .replace(/\s+/g, "")   // 空格不敏感：der Mann 和 derMann 都算对
      .trim();
  }
  // 空格智能判定：允许少空格/多空格在词与词之间、标点旁，但不允许把同一个单词从中间拆开
  function tokensOf(s) {
    return String(s == null ? "" : s).split(/\s+/).map(foldDe).filter(Boolean);
  }
  function spacesOk(expected, input) {
    var e = tokensOf(expected), u = tokensOf(input);
    if (!e.length || !u.length) return false;
    var reach = [0];
    for (var ti = 0; ti < u.length; ti++) {
      var ut = u[ti], next = [];
      for (var ri = 0; ri < reach.length; ri++) {
        var pos = reach[ri], acc = "";
        for (var k = pos; k < e.length; k++) {
          acc += e[k];
          if (acc === ut) next.push(k + 1);
          if (acc.length >= ut.length) break;
        }
      }
      if (!next.length) return false;
      reach = next.filter(function (v, i, a) { return a.indexOf(v) === i; });
    }
    return reach.indexOf(e.length) >= 0;
  }
  NS.spacesOk = spacesOk;
  function normZh(s) {
    return String(s == null ? "" : s).toLowerCase()
      .replace(/[\s，,。.！!？?；;：:、（）()“”"'‘’…\-–—~～\/]/g, "").trim();
  }
  function levenshtein(a, b) {
    if (a === b) return 0;
    var m = a.length, n = b.length;
    if (!m) return n; if (!n) return m;
    var prev = [], cur = [], i, j;
    for (j = 0; j <= n; j++) prev[j] = j;
    for (i = 1; i <= m; i++) {
      cur[0] = i;
      for (j = 1; j <= n; j++) {
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      }
      prev = cur.slice();
    }
    return prev[n];
  }
  NS.foldDe = foldDe;
  NS.normZh = normZh;
  NS.levenshtein = levenshtein;

  // 指出拼写差在哪：少写 / 多写 / 把 X 写成了 Y
  function typoDiff(expected, input) {
    var norm = function (x) {
      return String(x == null ? "" : x).toLowerCase().replace(/[.,!?;:'"„“”()\[\]…\-–—\s]/g, "");
    };
    var e = norm(expected), u = norm(input);
    if (e === u) return "";
    var p0 = 0;
    while (p0 < e.length && p0 < u.length && e.charAt(p0) === u.charAt(p0)) p0++;
    var s0 = 0;
    while (s0 < e.length - p0 && s0 < u.length - p0 && e.charAt(e.length - 1 - s0) === u.charAt(u.length - 1 - s0)) s0++;
    var eb = e.slice(p0, e.length - s0), ub = u.slice(p0, u.length - s0);
    if (!ub) return "少写了「" + eb + "」";
    if (!eb) return "多写了「" + ub + "」";
    return "把「" + eb + "」写成了「" + ub + "」";
  }
  NS.typoDiff = typoDiff;
  NS.gradeGerman = function (word, input) {
    var u = foldDe(input);
    if (!u) return { ok: false, empty: true };
    var candidates = [{ text: word.answer, kind: "full" }];
    (word.alts || []).forEach(function (a) { candidates.push({ text: a, kind: "alt" }); });
    // 界面上显示的完整写法也必须判对（如 mein, meine / Wie geht es dir? / Wie geht's dir?）
    if (word.de && foldDe(word.de) !== foldDe(word.answer)) {
      var seenDe = candidates.some(function (c) { return foldDe(c.text) === foldDe(word.de); });
      if (!seenDe) candidates.push({ text: word.de, kind: "full" });
    }
    // 名词也接受带复数标注的词典写法：der Mann, -̈er（以及旧写法 der Mann, ¨-er）
    if (word.kind === "noun" && word.pluralRaw) {
      var pr = String(word.pluralRaw);
      candidates.push({ text: word.answer + ", " + pr, kind: "plural" });
      var altPr = pr.replace(/-\u0308/g, "¨-");
      if (altPr !== pr) candidates.push({ text: word.answer + ", " + altPr, kind: "plural" });
    }
    var i, spaceFail = null;
    for (i = 0; i < candidates.length; i++) {
      if (foldDe(candidates[i].text) === u) {
        if (!spacesOk(candidates[i].text, input)) {
          spaceFail = candidates[i].text;
          continue;
        }
        var note = "";
        if (candidates[i].kind === "alt") {
          if (word.optionalArticle) note = "答对了！语言名词通常不加冠词，写 " + candidates[i].text + " 也算对";
          else if (word.kind === "noun") note = "拼写对了！完整形式要带冠词：" + word.answer;
          else note = "答对了！标准写法：" + word.answer;
        } else if (candidates[i].kind === "plural") {
          note = "复数标注也写对了：" + word.pluralRaw + (word.pluralFull ? " → " + word.pluralFull : "");
        }
        return { ok: true, matched: candidates[i], note: note };
      }
    }
    if (spaceFail) {
      return { ok: false, near: true, note: "空格位置不对：单词中间不要加空格，正确写法是「" + spaceFail + "」" };
    }
    // 近似拼写判断
    var best = 999, bestText = word.answer;
    for (i = 0; i < candidates.length; i++) {
      var c = foldDe(candidates[i].text);
      var d = levenshtein(u, c);
      if (d < best) { best = d; bestText = candidates[i].text; }
    }
    var len = foldDe(word.answer).length;
    var tol = len >= 8 ? 2 : (len >= 4 ? 1 : 0);
    if (best <= tol) {
      var diff = typoDiff(bestText, input);
      return { ok: false, near: true, note: "就差一点点！正确拼写：" + bestText + (diff ? "（" + diff + "）" : "") };
    }
    return { ok: false, near: false, note: "" };
  };

  NS.gradeZh = function (word, input) {
    var u = normZh(input);
    if (!u) return { ok: false, empty: true };
    var alts = (word.zhAlts && word.zhAlts.length ? word.zhAlts : [word.zh]).map(normZh).filter(Boolean);
    for (var i = 0; i < alts.length; i++) {
      if (alts[i] === u) return { ok: true, note: "" };
    }
    if (u.length >= 2) {
      for (var j = 0; j < alts.length; j++) {
        if (alts[j].indexOf(u) >= 0) return { ok: true, note: "可以，完整意思是：" + word.zh };
      }
    }
    return { ok: false, near: false, note: "" };
  };

  NS.gradeFill = function (input, accept) {
    var u = foldDe(input);
    if (!u) return false;
    for (var i = 0; i < accept.length; i++) {
      if (foldDe(accept[i]) === u) return true;
    }
    return false;
  };

  /* ---------- 范围与队列 ---------- */
  NS.getScopeWords = function (scope) {
    if (!scope || scope === "all") return NS.words.slice();
    var n = parseInt(String(scope).replace("u", ""), 10);
    return NS.words.filter(function (w) { return w.unit === n; });
  };
  NS.scopeLabel = function (scope) {
    if (!scope || scope === "all") return "全部单元";
    var n = parseInt(String(scope).replace("u", ""), 10);
    var u = NS.units.filter(function (x) { return x.unit === n; })[0];
    return u ? u.name : "全部单元";
  };
  NS.dailyLearn = function () {
    var s = NS.state.settings;
    var v = s.dailyLearn != null ? s.dailyLearn : s.dailyNew;
    return clampLearn(v);
  };
  NS.isDueToday = function (p, now, today) {
    if (!p || !p.seen || p.suspended) return false;
    return p.due <= now || (p.repeatToday && p.lastDay === today);
  };
  NS.doneTodayIds = function (today) {
    return (NS.state.dayDone && NS.state.dayDone[today || NS.todayKey()]) || {};
  };
  // 今日「学过」的不同单词数（全局，跨所有单元）：只要今天见过这个词（无论认识/模糊/忘记）就算占用了每日学习量
  NS.studiedTodayGlobal = function (today) {
    today = today || NS.todayKey();
    var n = 0;
    NS.words.forEach(function (w) {
      var p = NS.state.vocab[w.id];
      if (p && p.seen && p.lastDay === today) n++;
    });
    return n;
  };
  /* ---------- 顺序背词 · 总进度（2026-12-20 新版墨墨页） ---------- */
  // 已背过的词（总进度 X / 246 的口径：主流程和单元单独背都算，每个词只算一次）
  NS.isLearnedId = function (id) { var p = NS.state.vocab[id]; return !!(p && p.learned); };
  NS.learnedCount = function () {
    var n = 0;
    NS.words.forEach(function (w) { if (NS.isLearnedId(w.id)) n++; });
    return n;
  };
  NS.unitLearnStats = function (unitNo) {
    var ws = NS.getScopeWords("u" + unitNo);
    var learned = 0;
    ws.forEach(function (w) { if (NS.isLearnedId(w.id)) learned++; });
    return { learned: learned, total: ws.length };
  };
  // 某个词在本单元里的位置（第几 / 共几）
  NS.posInUnit = function (id) {
    var w = NS.byId[id]; if (!w) return null;
    var ws = NS.getScopeWords("u" + w.unit);
    var idx = 0, u = NS.units.filter(function (x) { return x.unit === w.unit; })[0];
    for (var j = 0; j < ws.length; j++) { if (ws[j].id === id) { idx = j + 1; break; } }
    return { unit: w.unit, unitName: u ? u.name : "", idxInUnit: idx, unitCount: ws.length };
  };
  // 现在顺序背到哪了：按单元顺序第一个还没背过的词
  NS.nextPos = function () {
    for (var i = 0; i < NS.words.length; i++) {
      var w = NS.words[i];
      if (!NS.isLearnedId(w.id)) {
        var pos = NS.posInUnit(w.id);
        pos.id = w.id; pos.word = w;
        return pos;
      }
    }
    return null;
  };
  // 今日主流程（「开始背」）已完成词数：只记主流程，单元单独背不占今日目标
  NS.mainDoneToday = function (today) {
    today = today || NS.todayKey();
    var m = NS.state.mainDaily && NS.state.mainDaily[today];
    return m ? Object.keys(m).length : 0;
  };
  NS.markMainDone = function (id) {
    if (!NS.state.mainDaily) NS.state.mainDaily = {};
    var k = NS.todayKey();
    var d = NS.state.mainDaily[k] || (NS.state.mainDaily[k] = {});
    d[id] = true;
  };
  // 到期复习的词（含今天点过模糊/忘记、欠账没补完的）
  NS.dueIds = function () {
    var now = Date.now(), today = NS.todayKey();
    return NS.words.filter(function (w) { return NS.isDueToday(NS.state.vocab[w.id], now, today); }).map(function (w) { return w.id; });
  };
  NS.dueCount = function () { return NS.dueIds().length; };
  // 今天还欠「认识」没补完的词（按单元顺序）
  NS.pendingIds = function () {
    var today = NS.todayKey();
    return NS.words.filter(function (w) {
      var p = NS.state.vocab[w.id];
      return p && p.seen && !p.suspended && p.repeatToday && p.lastDay === today;
    }).map(function (w) { return w.id; });
  };
  // 今日计划（墨墨式自动分配）：今日目标 = 复习 + 新词。到期复习优先占名额，剩下的名额给新词
  NS.planToday = function () {
    var today = NS.todayKey();
    var dl = NS.dailyLearn();
    var mainDone = NS.mainDoneToday(today);
    var pending = NS.pendingIds();
    var pendingSet = {};
    pending.forEach(function (id) { pendingSet[id] = true; });
    var dueReview = NS.dueIds().filter(function (id) { return !pendingSet[id]; });
    // 以前见过但没背完（learned=false）又到期了的词已在 dueReview 里，别再当新词塞一遍
    var dueSet = {};
    dueReview.forEach(function (id) { dueSet[id] = true; });
    var fresh = NS.words.filter(function (w) { return !NS.isLearnedId(w.id) && !pendingSet[w.id] && !dueSet[w.id]; });
    var remaining = Math.max(0, dl - mainDone);
    var newQuota = Math.max(0, remaining - pending.length - dueReview.length);
    var newIds = fresh.slice(0, newQuota).map(function (w) { return w.id; });
    return {
      dl: dl, mainDone: mainDone, remaining: remaining,
      pending: pending, dueReview: dueReview,
      dueN: pending.length + dueReview.length,   // 还要做的复习（含今天欠账待巩固）
      newQuota: newQuota, newPlanned: newIds.length, freshRemaining: fresh.length,
      queue: pending.concat(dueReview, newIds)
    };
  };
  // 主流程队列：今天欠账待巩固 + 到期复习（按单元顺序）+ 剩余名额的新词（按单元顺序）
  NS.buildOrderQueue = function () {
    var p = NS.planToday();
    return { pending: p.pending, ids: p.queue };
  };
  // 单元单独背：先背这个单元还没背过的词；都背过了就从单元第一个词开始复习一遍
  NS.buildUnitQueue = function (unitNo) {
    var ws = NS.getScopeWords("u" + unitNo);
    var fresh = ws.filter(function (w) { return !NS.isLearnedId(w.id); });
    return { ids: (fresh.length ? fresh : ws).map(function (w) { return w.id; }), review: !fresh.length };
  };
  NS.buildReviewQueue = function () { return { ids: NS.shuffle(NS.dueIds()) }; };
  // 兼容旧调用：按新主流程给队列
  NS.buildMemorizeQueue = function (scope, opts) {
    var q = NS.buildOrderQueue();
    return { ids: q.ids, free: false };
  };
  NS.memoCounts = function (scope) {
    var today = NS.todayKey();
    var dl = NS.dailyLearn();
    var learned = NS.learnedCount();
    var mainDone = NS.mainDoneToday(today);
    var plan = NS.planToday();
    var newToday = 0, mastered = 0;
    NS.words.forEach(function (w) {
      var p = NS.state.vocab[w.id];
      if (p && p.firstDay === today) newToday++;
      if (NS.isMastered(p)) mastered++;
    });
    return {
      total: NS.words.length,
      learned: learned,
      remaining: NS.words.length - learned,
      seen: learned,
      mastered: mastered,
      due: plan.dueN,
      repeatPending: plan.pending.length,
      dueReview: plan.dueReview.length,
      reviewPlan: plan.dueN,
      newPlan: plan.newPlanned,
      mainDone: mainDone,
      newRemaining: Math.max(0, dl - mainDone),
      newDone: newToday,
      doneToday: Object.keys(NS.doneTodayIds(today)).length,
      studiedToday: NS.studiedTodayGlobal(today),
      dailyLearn: dl
    };
  };
  // 今日目标完成：主流程背满 dailyLearn 个；全部单词都背完时，当天到期复习清完也算完成
  NS.isDayDone = function () {
    var plan = NS.planToday();
    if (plan.dl <= 0) return plan.mainDone > 0 || NS.isMemoChecked();
    if (plan.mainDone >= plan.dl) return true;
    if (!NS.nextPos() && plan.queue.length === 0) return true;
    return false;
  };
  // 打卡记录分两类：墨墨背词打卡(memo) / 默写听写打卡(practice)，同一天可各打一次
  NS.isMemoChecked = function (day) {
    var r = NS.state.checkins && NS.state.checkins[day || NS.todayKey()];
    return !!(r && (r.memo === true || r.words != null || r.done != null || r.auto === true));
  };
  NS.isPracticeChecked = function (day) {
    var r = NS.state.checkins && NS.state.checkins[day || NS.todayKey()];
    return !!(r && r.practice === true);
  };
  NS.practiceToday = function () {
    var k = NS.todayKey();
    var pd = (NS.state.practiceDaily && NS.state.practiceDaily[k]) || { done: 0, correct: 0 };
    var target = Number(NS.state.settings.dailyPractice);
    if (!isFinite(target) || target < 0) target = 20;
    target = Math.max(0, Math.min(500, Math.round(target)));
    var done = pd.done || 0, correct = pd.correct || 0;
    return {
      key: k, done: done, correct: correct, target: target,
      remaining: Math.max(0, target - done),
      doneFlag: target > 0 ? done >= target : done > 0
    };
  };
  // 某个单元在某个题型下的题量统计（给默写页展示，数字必须自洽：词+句=总题数，可练+跳过=总题数）
  NS.unitStats = function (scope) {
    var pool = NS.getScopeWords(scope);
    var total = pool.length, words = 0, sentences = 0;
    pool.forEach(function (w) {
      if (/\s/.test(w.bare || "")) sentences++; else words++;
    });
    // 词库已清理：全部内容都能听写、默写、看中文写德语
    return { total: total, words: words, sentences: sentences, usable: total };
  };
  /* ---------- 听写 / 默写顺序进度（和墨墨背词同规则：按单元顺序往下排） ---------- */
  // 下次默写从词库第几个词开始（词库顺序 = 预备一 → 预备六 → Lektion 1 → Lektion 8，单元内按词表顺序）
  NS.practicePosIndex = function () {
    var st = NS.state.settings || {};
    if (st.practicePos) {
      for (var i = 0; i < NS.words.length; i++) {
        if (NS.words[i].id === st.practicePos) return i;
      }
    }
    // 还没记录过位置：从旧范围设置的开头开始（全部单元 = 预备一第 1 词）
    if (st.scope && st.scope !== "all") {
      var ws = NS.getScopeWords(st.scope);
      if (ws.length) {
        for (var j = 0; j < NS.words.length; j++) if (NS.words[j].id === ws[0].id) return j;
      }
    }
    return 0;
  };
  // 现在默写到哪了：单元 / 单元内第几词 / 全部第几词
  NS.practicePosInfo = function () {
    var idx = NS.practicePosIndex();
    var w = NS.words[idx];
    var pos = NS.posInUnit(w.id);
    return { index: idx, id: w.id, word: w, unit: pos.unit, unitName: pos.unitName, idxInUnit: pos.idxInUnit, unitCount: pos.unitCount, total: NS.words.length };
  };
  // 记下下次从第几个词接着默写（超出末尾自动回到开头，一直循环）
  NS.setPracticePosIndex = function (idx) {
    var n = NS.words.length;
    if (!n) return;
    idx = ((Math.round(idx) % n) + n) % n;
    NS.state.settings.practicePos = NS.words[idx].id;
    NS.save();
  };
  // 跳到某个词（选「从哪个单元开始」时用）
  NS.jumpPracticePos = function (wordId) {
    if (!NS.byId[wordId]) return;
    NS.state.settings.practicePos = wordId;
    NS.save();
  };
  // 每日默写出题：从 startIdx 开始按词库单元顺序连续取 count 个词（跨单元自动接着排，排完一圈从头接）
  NS.buildPracticeDailyQuestions = function (mode, count, startIdx) {
    var n = NS.words.length;
    if (!n) return [];
    startIdx = ((Number(startIdx) || 0) % n + n) % n;
    count = Math.max(0, Math.min(Number(count) || 0, n));
    var out = [];
    for (var k = 0; k < count; k++) {
      var w = NS.words[(startIdx + k) % n];
      out.push({ wordId: w.id, mode: mode === "mixed" ? NS.pickModeForWord(w, "mixed") : mode });
    }
    return out;
  };
  NS.recordPractice = function (correct) {
    var k = NS.todayKey();
    var all = NS.state.practiceDaily || (NS.state.practiceDaily = {});
    var pd = all[k] || (all[k] = { done: 0, correct: 0 });
    pd.done += 1;
    if (correct) pd.correct += 1;
    NS.save();
  };
  NS.pickModeForWord = function (w, mode) {
    if (mode === "mixed") {
      var modes = ["listen-zh", "listen-de", "zh-de"];
      return modes[Math.floor(Math.random() * modes.length)];
    }
    return mode;
  };
  NS.buildPracticeQuestions = function (ids, mode, count) {
    // 词库已简化清理：全部词条都可以听音写词 / 听音写中文 / 看中文写德语，不再跳过任何内容
    var pool = NS.words.filter(function (w) { return ids.indexOf(w.id) >= 0; });
    var out = [];
    if (mode === "mixed") {
      NS.shuffle(pool).forEach(function (w) {
        out.push({ wordId: w.id, mode: NS.pickModeForWord(w, "mixed") });
      });
    } else {
      out = NS.shuffle(pool).map(function (w) { return { wordId: w.id, mode: mode }; });
    }
    return out.slice(0, Math.min(count || 20, out.length));
  };
  // 每个单元关联的语法点（选单元考试时，语法题只从这些章节抽）
  // u1–u6 = 预备单元 Vorkurs 1–6；u7–u14 = 正式单元 Lektion 1–8
  NS.UNIT_GRAMMAR = {
    u1: ["g01", "g02", "g03", "g04", "g05"],
    u2: ["g02", "g03", "g04", "g05"],
    u3: ["g01", "g02", "g03", "g04", "g05", "g10"],
    u4: ["g02", "g03", "g04", "g05", "g06", "g10"],
    u5: ["g02", "g03", "g04", "g05"],
    u6: ["g01", "g02", "g03", "g04", "g05", "g06", "g10"],
    u7: ["g01", "g03", "g04", "g05", "g06"],
    u8: ["g01", "g03", "g04", "g05", "g10"],
    u9: ["g06", "g07", "g08", "g10"],
    u10: ["g02", "g03", "g08", "g12"],
    u11: ["g03", "g06", "g07", "g13"],
    u12: ["g02", "g07", "g08", "g10"],
    u13: ["g02", "g08", "g11", "g13"],
    u14: ["g08", "g10", "g13"]
  };
  NS.getScopeGrammar = function (scope) {
    if (!scope || scope === "all") return NS.grammar.map(function (ch) { return ch.id; });
    return NS.UNIT_GRAMMAR[scope] || [];
  };
  NS.getScopeGrammarQuestions = function (scope) {
    var ids = NS.getScopeGrammar(scope);
    return NS.gQuestions.filter(function (q) { return ids.indexOf(q.chapterId) >= 0; });
  };
  NS.EXAM_TYPES = ["vocab", "mixed", "grammar"];
  // type: vocab 纯词汇 / mixed 50%词汇+50%语法 / grammar 纯语法（不分单元，全部 13 章）
  NS.buildExamQuestions = function (scope, count, type) {
    count = count || 20;
    if (NS.EXAM_TYPES.indexOf(type) < 0) type = "mixed";
    var words = NS.getScopeWords(scope);
    var grammarPool;
    if (type === "grammar") grammarPool = NS.gQuestions.slice();            // 纯语法：全部单元、全部 13 章
    else if (type === "mixed") grammarPool = NS.getScopeGrammarQuestions(scope);
    else grammarPool = [];
    var gCount = 0, vCount = 0;
    if (type === "vocab") {
      vCount = Math.min(count, words.length);
    } else if (type === "grammar") {
      gCount = Math.min(count, grammarPool.length);
    } else {
      var target = Math.min(count, grammarPool.length + words.length);
      gCount = Math.min(Math.round(target * 0.5), grammarPool.length);
      vCount = Math.min(target - gCount, words.length);
      gCount = Math.min(target - vCount, grammarPool.length); // 词不够时用语法题补齐
    }
    var gq = NS.shuffle(grammarPool).slice(0, gCount).map(function (q) { return { kind: "grammar", qid: q.id }; });
    var vq = [];
    NS.shuffle(words).forEach(function (w) {
      if (vq.length >= vCount) return;
      var modes = ["listen-de", "zh-de", "listen-zh"];
      vq.push({ kind: "vocab", wordId: w.id, mode: modes[Math.floor(Math.random() * modes.length)] });
    });
    return NS.shuffle(gq.concat(vq));
  };

  /* ---------- 统计 ---------- */
  NS.getStats = function () {
    var now = Date.now(), today = NS.todayKey();
    var seen = 0, mastered = 0, due = 0;
    NS.words.forEach(function (w) {
      var p = NS.state.vocab[w.id];
      if (p && p.seen) { seen++; if (NS.isMastered(p)) mastered++; if (NS.isDueToday(p, now, today)) due++; }
    });
    var totalA = 0, totalC = 0, studyDays = 0;
    Object.keys(NS.state.daily).forEach(function (k) {
      var d = NS.state.daily[k];
      totalA += d.a || 0; totalC += d.c || 0;
      if ((d.a || 0) > 0) studyDays++;
    });
    var streak = 0;
    var d = new Date(); d.setHours(12, 0, 0, 0);
    if (!((NS.state.daily[NS.dateKey(d)] || {}).a > 0)) d.setDate(d.getDate() - 1);
    for (var guard = 0; guard < 4000; guard++) {
      var k = NS.dateKey(d);
      if ((NS.state.daily[k] || {}).a > 0) { streak++; d.setDate(d.getDate() - 1); } else break;
    }
    var gDone = 0, gBestSum = 0;
    NS.grammar.forEach(function (ch) {
      var g = NS.state.grammar[ch.id];
      if (g && g.done > 0) { gDone++; gBestSum += g.bestTotal ? (g.best / g.bestTotal) : 0; }
    });
    var starAll = {};
    Object.keys(NS.state.starMemo || {}).forEach(function (id) { starAll[id] = true; });
    Object.keys(NS.state.starPractice || {}).forEach(function (id) { starAll[id] = true; });
    return {
      totalWords: NS.words.length,
      seen: seen, mastered: mastered, due: due,
      wrongVocab: Object.keys(starAll).length,
      starMemo: Object.keys(NS.state.starMemo || {}).length,
      starPractice: Object.keys(NS.state.starPractice || {}).length,
      wrongGrammar: Object.keys(NS.state.starGrammar || {}).length,
      wrongExam: Object.keys(NS.state.starExam || {}).length,
      totalAnswered: totalA, totalCorrect: totalC,
      accuracy: totalA ? Math.round(totalC / totalA * 100) : 0,
      streak: streak, studyDays: studyDays,
      grammarDone: gDone, grammarAvg: gDone ? Math.round(gBestSum / gDone * 100) : 0
    };
  };
})();
