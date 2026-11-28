// Microphone recorder that produces 16 kHz mono WAV (what Sarvam and our
// analyser like best), shows a live level, and stops by itself after the
// patient goes quiet. Patience matters: people after a stroke speak slowly,
// so we wait `silenceMs` (default 6 s, set by the therapist) before stopping.

class Recorder {
  constructor({ onLevel, silenceMs = 6000, noSpeechMs = 8000, maxMs = 20000, lang = "hi-IN" } = {}) {
    Object.assign(this, { onLevel, silenceMs, noSpeechMs, maxMs, lang });
    this.chunks = []; this.running = false;
  }

  static supported() {
    return !!(navigator.mediaDevices?.getUserMedia && (window.AudioContext || window.webkitAudioContext));
  }

  async start() {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    const Ctx = window.AudioContext || window.webkitAudioContext;
    this.ctx = new Ctx();
    this.src = this.ctx.createMediaStreamSource(this.stream);
    this.proc = this.ctx.createScriptProcessor(4096, 1, 1);
    this.chunks = []; this.running = true;
    this.t0 = performance.now(); this.lastVoice = null; this.peak = 0; this.voicedMs = 0;
    // adaptive noise floor from the first 300 ms
    this.floor = null; this.floorSamples = [];
    this.done = new Promise((res) => (this._resolve = res));
    this.proc.onaudioprocess = (e) => {
      if (!this.running) return;
      const d = e.inputBuffer.getChannelData(0);
      this.chunks.push(new Float32Array(d));
      let s = 0; for (let i = 0; i < d.length; i++) s += d[i] * d[i];
      const rms = Math.sqrt(s / d.length);
      const db = 20 * Math.log10(rms + 1e-9);
      const now = performance.now() - this.t0;
      if (now < 300) this.floorSamples.push(db);
      else if (this.floor === null) this.floor = Math.min(-45, Math.max(-70, median(this.floorSamples) || -60));
      const thr = Math.max((this.floor ?? -55) + 10, -50);
      const voiced = db > thr;
      if (voiced) { this.lastVoice = now; this.voicedMs += (d.length / this.ctx.sampleRate) * 1000; }
      this.peak = Math.max(this.peak, db);
      this.onLevel?.(Math.max(0, Math.min(1, (db + 60) / 50)), voiced);
      const heardSpeech = this.voicedMs > 150;
      if ((heardSpeech && now - this.lastVoice > this.silenceMs) ||
          (!heardSpeech && now > this.noSpeechMs) || now > this.maxMs) this.stop();
    };
    this.src.connect(this.proc); this.proc.connect(this.ctx.destination);
    this._startBrowserASR();
    return this.done;
  }

  // Optional: browser speech recognition in parallel, used only when no Sarvam key.
  _startBrowserASR() {
    this.browserText = "";
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR || !window.APP?.useBrowserASR) return;
    try {
      const r = new SR(); r.lang = this.lang; r.interimResults = false; r.continuous = true;
      r.onresult = (e) => { for (const res of e.results) if (res.isFinal) this.browserText += res[0].transcript + " "; };
      r.onerror = () => {}; r.start(); this.asr = r;
    } catch { /* not available: fine */ }
  }

  stop() {
    if (!this.running) return;
    this.running = false;
    try { this.proc.disconnect(); this.src.disconnect(); } catch {}
    this.stream.getTracks().forEach((t) => t.stop());
    const rate = this.ctx.sampleRate;
    this.ctx.close();
    const finish = () => {
      const wav = encodeWav(downsample(concat(this.chunks), rate, 16000), 16000);
      this._resolve({ wav, browserText: this.browserText.trim(), heardSpeech: this.voicedMs > 150,
                      peakDb: this.peak, durationMs: performance.now() - this.t0 });
    };
    if (this.asr) { try { this.asr.stop(); } catch {} setTimeout(finish, 600); } else finish();
  }
}

function median(a) { if (!a.length) return null; const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; }
function concat(chunks) {
  const n = chunks.reduce((a, c) => a + c.length, 0); const out = new Float32Array(n); let o = 0;
  for (const c of chunks) { out.set(c, o); o += c.length; } return out;
}
function downsample(buf, from, to) {
  if (from === to) return buf;
  const ratio = from / to, n = Math.floor(buf.length / ratio), out = new Float32Array(n);
  for (let i = 0; i < n; i++) { // simple averaging low-pass
    const s = Math.floor(i * ratio), e = Math.min(buf.length, Math.floor((i + 1) * ratio));
    let sum = 0; for (let j = s; j < e; j++) sum += buf[j]; out[i] = sum / Math.max(1, e - s);
  }
  return out;
}
function encodeWav(samples, rate) {
  const buf = new ArrayBuffer(44 + samples.length * 2), v = new DataView(buf);
  const w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  w(0, "RIFF"); v.setUint32(4, 36 + samples.length * 2, true); w(8, "WAVE"); w(12, "fmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, rate, true);
  v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, "data");
  v.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i])); v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}
