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
  // 加星「嗡」音效：低音锯齿波 + 低通滤波，短促闷响
  function playBuzz() {
    try {
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return false;
      if (!_actx) _actx = new Ctx();
      if (_actx.state === "suspended") _actx.resume();
      var t = _actx.currentTime;
      var o1 = _actx.createOscillator(), o2 = _actx.createOscillator();
      var filt = _actx.createBiquadFilter(), g = _actx.createGain();
      o1.type = "sawtooth"; o1.frequency.setValueAtTime(165, t);
      o2.type = "triangle"; o2.frequency.setValueAtTime(82, t);
      filt.type = "lowpass"; filt.frequency.setValueAtTime(620, t);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.30, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.26);
      o1.connect(filt); o2.connect(filt); filt.connect(g); g.connect(_actx.destination);
      o1.start(t); o2.start(t); o1.stop(t + 0.3); o2.stop(t + 0.3);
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
