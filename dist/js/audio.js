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

  window.AudioMgr = {
    stop: stop,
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
