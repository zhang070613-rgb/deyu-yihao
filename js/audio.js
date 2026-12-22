/* 德语一号 · 音频播放：优先播放预生成的 mp3，失败时退回浏览器 TTS */
(function () {
  var current = null;
  var currentRate = 0.92;
  var speechOk = ("speechSynthesis" in window);

  function stop() {
    if (current) {
      try { current.pause(); } catch (e) {}
      current = null;
    }
    if (speechOk) {
      try { window.speechSynthesis.cancel(); } catch (e) {}
    }
  }

  function speak(text, rate) {
    if (!speechOk || !text) return false;
    try {
      var u = new SpeechSynthesisUtterance(text);
      u.lang = "de-DE";
      u.rate = rate || 0.9;
      var voices = window.speechSynthesis.getVoices().filter(function (v) { return /^de(-|_)/i.test(v.lang); });
      if (voices.length) u.voice = voices[0];
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(u);
      return true;
    } catch (e) { return false; }
  }

  function playFile(src, opts) {
    opts = opts || {};
    stop();
    var rate = opts.rate || currentRate;
    if (!src) {
      if (opts.text) speak(opts.text, rate);
      return;
    }
    try {
      var a = new Audio(src);
      a.playbackRate = rate;
      current = a;
      var p = a.play();
      if (p && p.catch) {
        p.catch(function () {
          if (opts.text) speak(opts.text, rate);
        });
      }
      a.onerror = function () {
        if (opts.text) speak(opts.text, rate);
      };
    } catch (e) {
      if (opts.text) speak(opts.text, rate);
    }
  }

  var _actx = null;
  function playDing() {
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return false;
      if (!_actx) _actx = new Ctx();
      if (_actx.state === "suspended") _actx.resume();
      var t = _actx.currentTime;
      // 铃声：高音主音 + 两个泛音，指数衰减，像“叮”
      var partials = [[1318.51, 0, 0.55], [1975.53, 0.012, 0.30], [2637.02, 0.024, 0.18], [3951.07, 0.036, 0.08]];
      partials.forEach(function (p) {
        var o = _actx.createOscillator(), g = _actx.createGain();
        o.type = "sine";
        o.frequency.setValueAtTime(p[0], t + p[1]);
        g.gain.setValueAtTime(0.0001, t + p[1]);
        g.gain.exponentialRampToValueAtTime(p[2], t + p[1] + 0.012);
        g.gain.exponentialRampToValueAtTime(0.0001, t + p[1] + 1.25);
        o.connect(g); g.connect(_actx.destination);
        o.start(t + p[1]); o.stop(t + p[1] + 1.3);
      });
      return true;
    } catch (e) { return false; }
  }
  // 加星「叮铃」音效：像流星划过 / 星星闪烁——几颗高音小铃铛快速上行 + 尾音微光
  function playBuzz() {
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return false;
      if (!_actx) _actx = new Ctx();
      if (_actx.state === "suspended") _actx.resume();
      var t = _actx.currentTime;
      // 叮-铃-铃-铃：E6 → G6 → B6 → E7 快速上行，每颗 = 基音 + 两个泛音的钟琴音色
      var notes = [[1318.51, 0], [1567.98, 0.055], [1975.53, 0.11], [2637.02, 0.165]];
      notes.forEach(function (n, idx) {
        var f = n[0], at = t + n[1];
        var decay = 0.55 + idx * 0.09;
        [[f, 0.24], [f * 2, 0.09], [f * 3.01, 0.035]].forEach(function (p) {
          var o = _actx.createOscillator(), g = _actx.createGain();
          o.type = "sine";
          o.frequency.setValueAtTime(p[0], at);
          g.gain.setValueAtTime(0.0001, at);
          g.gain.exponentialRampToValueAtTime(p[1], at + 0.008);
          g.gain.exponentialRampToValueAtTime(0.0001, at + decay);
          o.connect(g); g.connect(_actx.destination);
          o.start(at); o.stop(at + decay + 0.05);
        });
      });
      // 流星尾巴：高音闪烁轻颤收尾
      var sh = _actx.createOscillator(), sg = _actx.createGain();
      sh.type = "sine";
      sh.frequency.setValueAtTime(3951.07, t + 0.2);
      sh.frequency.exponentialRampToValueAtTime(4698.86, t + 0.5);
      sg.gain.setValueAtTime(0.0001, t + 0.2);
      sg.gain.exponentialRampToValueAtTime(0.07, t + 0.22);
      sg.gain.exponentialRampToValueAtTime(0.0001, t + 0.9);
      sh.connect(sg); sg.connect(_actx.destination);
      sh.start(t + 0.2); sh.stop(t + 0.95);
      return true;
    } catch (e) { return false; }
  }
  window.AudioMgr = {
    stop: stop,
    playDing: playDing,
    playBuzz: playBuzz,
    speak: speak,
    setRate: function (r) { currentRate = r; },
    getRate: function () { return currentRate; },
    playWord: function (id, rate) {
      var w = window.DEYU && window.DEYU.byId[id];
      if (!w) return;
      playFile(w.audio, { text: w.speak, rate: rate || currentRate });
    },
    playText: function (text, src, rate) {
      playFile(src, { text: text, rate: rate || currentRate });
    },
    playExample: function (chapterId, idx, text) {
      playFile("audio/" + chapterId + "-ex" + (idx + 1) + ".mp3", { text: text });
    }
  };

  // 预加载语音列表（Chrome 需要触发一次 getVoices）
  if (speechOk) {
    try { window.speechSynthesis.getVoices(); } catch (e) {}
  }
})();
