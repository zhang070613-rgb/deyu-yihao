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

  NS.grammar = window.GRAMMAR_CHAPTERS || [];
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
  NS.BOX_DAYS = [0, 1, 2, 4, 7, 15];

  function pad(n) { return n < 10 ? "0" + n : "" + n; }
  NS.dateKey = function (d) {
    d = d || new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  };
  NS.todayKey = function () { return NS.dateKey(new Date()); };
  NS.lastNDays = function (n) {
    var out = [];
    for (var i = n - 1; i >= 0; i--) {
      var d = new Date();
      d.setHours(12, 0, 0, 0);
      d.setDate(d.getDate() - i);
      out.push({ key: NS.dateKey(d), date: d });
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
      grammar: {},
      daily: {},
      exams: [],
      settings: {
        dailyNew: 20,
        sessionSize: 20,
        practiceCount: 10,
        examCount: 20,
        scope: "all",
        mode: "listen-de",
        rate: 0.9
      }
    };
  }
  function load() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        var s = JSON.parse(raw);
        if (s && s.v === 1) {
          var base = defaultState();
          var out = Object.assign(base, s);
          out.settings = Object.assign(base.settings, s.settings || {});
          out.vocab = s.vocab || {};
          out.wrongVocab = s.wrongVocab || {};
          out.wrongGrammar = s.wrongGrammar || {};
          out.grammar = s.grammar || {};
          out.daily = s.daily || {};
          out.exams = s.exams || [];
          return out;
        }
      }
    } catch (e) {}
    return defaultState();
  }
  NS.state = load();
  NS.save = function () {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(NS.state)); } catch (e) {}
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
  NS.rateWord = function (id, rating) {
    var now = Date.now();
    var p = NS.state.vocab[id];
    var isNew = !p || !p.seen;
    if (!p) p = NS.state.vocab[id] = { box: 0, due: 0, seen: true, right: 0, wrong: 0, last: 0, firstDay: NS.todayKey() };
    if (!p.seen) { p.seen = true; if (!p.firstDay) p.firstDay = NS.todayKey(); }
    p.last = now;
    if (rating === "know") {
      p.box = Math.min((p.box || 0) + 1, 5);
      p.right = (p.right || 0) + 1;
      p.due = now + NS.BOX_DAYS[p.box] * DAY;
    } else if (rating === "fuzzy") {
      p.box = Math.min(Math.max(p.box || 0, 1), 3);
      p.due = now + 12 * 3600 * 1000;
      p.right = (p.right || 0) + 1;
    } else {
      p.box = 0;
      p.wrong = (p.wrong || 0) + 1;
      p.due = now + 10 * 60 * 1000;
      NS.addWrongVocab(id, "memorize");
    }
    NS.recordDaily(rating === "know");
    NS.save();
    return { isNew: isNew, box: p.box };
  };

  /* ---------- 错题本 ---------- */
  NS.addWrongVocab = function (id, mode) {
    var w = NS.words.filter(function (x) { return x.id === id; })[0];
    if (!w) return;
    var e = NS.state.wrongVocab[id] || (NS.state.wrongVocab[id] = { count: 0, last: 0, mode: mode || "" });
    e.count += 1; e.last = Date.now(); e.mode = mode || e.mode;
    NS.save();
  };
  NS.addWrongGrammar = function (qid) {
    if (!NS.gQById[qid]) return;
    var e = NS.state.wrongGrammar[qid] || (NS.state.wrongGrammar[qid] = { count: 0, last: 0, chapterId: NS.gQById[qid].chapterId });
    e.count += 1; e.last = Date.now();
    NS.save();
  };
  NS.removeWrongVocab = function (id) {
    if (NS.state.wrongVocab[id]) { delete NS.state.wrongVocab[id]; NS.save(); }
  };
  NS.removeWrongGrammar = function (qid) {
    if (NS.state.wrongGrammar[qid]) { delete NS.state.wrongGrammar[qid]; NS.save(); }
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
    return String(s == null ? "" : s).toLowerCase().trim()
      .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss")
      .replace(/[’'`´]/g, "")
      .replace(/[.,!?;:"„“”()\[\]…\-–—]/g, " ")
      .replace(/\s+/g, " ").trim();
  }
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

  NS.gradeGerman = function (word, input) {
    var u = foldDe(input);
    if (!u) return { ok: false, empty: true };
    var candidates = [{ text: word.answer, kind: "full" }];
    (word.alts || []).forEach(function (a) { candidates.push({ text: a, kind: "alt" }); });
    var i;
    for (i = 0; i < candidates.length; i++) {
      if (foldDe(candidates[i].text) === u) {
        var note = "";
        if (candidates[i].kind === "alt") {
          if (word.kind === "noun") note = "拼写对了！完整形式要带冠词：" + word.answer;
          else note = "答对了！标准写法：" + word.answer;
        }
        return { ok: true, matched: candidates[i], note: note };
      }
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
      return { ok: false, near: true, note: "就差一点点！正确拼写：" + word.answer };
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
  NS.memoCounts = function (scope) {
    var now = Date.now(), today = NS.todayKey();
    var pool = NS.getScopeWords(scope);
    var due = 0, fresh = 0, newDone = 0, seen = 0, mastered = 0;
    pool.forEach(function (w) {
      var p = NS.state.vocab[w.id];
      if (p && p.seen) {
        seen++;
        if (p.due <= now) due++;
        if (p.box >= 4) mastered++;
        if (p.firstDay === today) newDone++;
      } else fresh++;
    });
    var limit = Math.max(0, (NS.state.settings.dailyNew || 20) - newDone);
    return { due: due, fresh: fresh, newRemaining: Math.min(limit, fresh), newDone: newDone, seen: seen, mastered: mastered, total: pool.length };
  };
  NS.buildMemorizeQueue = function (scope, opts) {
    opts = opts || {};
    var now = Date.now();
    var pool = NS.getScopeWords(scope);
    if (opts.ids) pool = NS.words.filter(function (w) { return opts.ids.indexOf(w.id) >= 0; });
    var due = pool.filter(function (w) {
      var p = NS.state.vocab[w.id]; return p && p.seen && p.due <= now;
    }).sort(function (a, b) { return NS.state.vocab[a.id].due - NS.state.vocab[b.id].due; });
    var fresh = pool.filter(function (w) { var p = NS.state.vocab[w.id]; return !p || !p.seen; });
    var today = NS.todayKey();
    var newDone = pool.filter(function (w) { var p = NS.state.vocab[w.id]; return p && p.firstDay === today; }).length;
    var limit = Math.max(0, (NS.state.settings.dailyNew || 20) - newDone);
    var q = due.concat(fresh.slice(0, limit));
    var free = false;
    if (!q.length) {
      var seenPool = pool.filter(function (w) { var p = NS.state.vocab[w.id]; return p && p.seen; });
      var base = seenPool.length ? seenPool : pool;
      q = NS.shuffle(base).slice(0, NS.state.settings.sessionSize || 20);
      free = true;
    }
    q = q.slice(0, NS.state.settings.sessionSize || 20);
    return { ids: q.map(function (w) { return w.id; }), free: free };
  };
  NS.pickModeForWord = function (w, mode) {
    if (mode === "mixed") {
      var modes = ["listen-zh"];
      if (w.short) modes.push("listen-de", "zh-de");
      return modes[Math.floor(Math.random() * modes.length)];
    }
    if (mode === "listen-de" || mode === "zh-de") return w.short ? mode : null;
    return mode;
  };
  NS.buildPracticeQuestions = function (ids, mode, count) {
    var pool = NS.words.filter(function (w) { return ids.indexOf(w.id) >= 0; });
    var out = [];
    if (mode === "mixed") {
      NS.shuffle(pool).forEach(function (w) {
        var m = NS.pickModeForWord(w, "mixed");
        if (m) out.push({ wordId: w.id, mode: m });
      });
    } else {
      var fit = pool.filter(function (w) { return mode === "listen-zh" ? true : w.short; });
      out = NS.shuffle(fit).map(function (w) { return { wordId: w.id, mode: mode }; });
    }
    return out.slice(0, Math.min(count || 20, out.length));
  };
  NS.buildExamQuestions = function (scope, count) {
    count = count || 20;
    var words = NS.getScopeWords(scope);
    var gCount = Math.min(Math.round(count * 0.4), NS.gQuestions.length);
    var vCount = count - gCount;
    var gq = NS.shuffle(NS.gQuestions).slice(0, gCount).map(function (q) { return { kind: "grammar", qid: q.id }; });
    var vq = [];
    NS.shuffle(words).forEach(function (w) {
      if (vq.length >= vCount) return;
      var modes = w.short ? ["listen-de", "zh-de", "listen-zh"] : ["listen-zh"];
      vq.push({ kind: "vocab", wordId: w.id, mode: modes[Math.floor(Math.random() * modes.length)] });
    });
    return NS.shuffle(gq.concat(vq));
  };

  /* ---------- 统计 ---------- */
  NS.getStats = function () {
    var now = Date.now();
    var seen = 0, mastered = 0, due = 0;
    NS.words.forEach(function (w) {
      var p = NS.state.vocab[w.id];
      if (p && p.seen) { seen++; if (p.box >= 4) mastered++; if (p.due <= now) due++; }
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
    return {
      totalWords: NS.words.length,
      seen: seen, mastered: mastered, due: due,
      wrongVocab: Object.keys(NS.state.wrongVocab).length,
      wrongGrammar: Object.keys(NS.state.wrongGrammar).length,
      totalAnswered: totalA, totalCorrect: totalC,
      accuracy: totalA ? Math.round(totalC / totalA * 100) : 0,
      streak: streak, studyDays: studyDays,
      grammarDone: gDone, grammarAvg: gDone ? Math.round(gBestSum / gDone * 100) : 0
    };
  };
})();
