// Phir Bolo web app. Plain JavaScript, no build step: open the page and it works.
// Flow: Home -> Session (prompt, listen, analyse, encourage, cue) -> Done -> Progress/Report.

const APP = (window.APP = { lang: "en", profile: null, keys: {}, languages: {}, caregiver: false,
  useBrowserASR: localStorage.getItem("browserASR") !== "0" });
const $ = (id) => document.getElementById(id);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, opts = {}) {
  const o = { ...opts };
  if (o.json) { o.body = JSON.stringify(o.json); o.headers = { "Content-Type": "application/json" }; o.method ||= "POST"; delete o.json; }
  const r = await fetch(path, o);
  if (!r.ok) throw new Error((await r.text()).slice(0, 200));
  return r.status === 204 ? null : r.headers.get("content-type")?.includes("json") ? r.json() : r;
}

function toast(msg, ms = 2600) {
  const el = $("toast"); el.textContent = msg; el.classList.remove("hidden");
  clearTimeout(toast._t); toast._t = setTimeout(() => el.classList.add("hidden"), ms);
}

// ------------------------------------------------------------------ startup
async function boot() {
  const size = parseFloat(localStorage.getItem("scale") || "1");
  document.documentElement.style.setProperty("--scale", size);
  APP.caregiver = localStorage.getItem("caregiver") === "1";
  document.body.classList.toggle("caregiver", APP.caregiver);
  $("cgChip").setAttribute("aria-pressed", APP.caregiver);
  const s = await api("/api/status");
  APP.keys = s.keys; APP.languages = s.languages; APP.profile = s.profile; APP.lang = s.profile.language || "en";
  $("logoMark").innerHTML = LOGO; renderIcons();
  applyTexts(); renderBanner(); renderHome();
  if (!APP.profile.consent) showConsent();
  setInterval(checkReminder, 30000);
}

// Speech-bubble logo (same as the favicon)
const LOGO = `<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M14 22a10 10 0 0 1 10-10h18a10 10 0 0 1 10 10v12a10 10 0 0 1-10 10H32l-10 8v-8a10 10 0 0 1-8-9z" fill="#fff"/><circle cx="27" cy="28" r="3" fill="#f29f38"/><circle cx="38" cy="28" r="3" fill="#f29f38"/></svg>`;

// Replace every <span data-icon="name"> with its Lucide line icon.
function renderIcons(root = document) {
  root.querySelectorAll("[data-icon]").forEach((el) => { if (!el.firstChild) el.innerHTML = icon(el.dataset.icon); });
}

function applyTexts() {
  document.documentElement.lang = APP.lang;
  document.querySelectorAll("[data-t]").forEach((el) => (el.textContent = t(el.dataset.t)));
  $("langName").textContent = APP.languages[APP.lang]?.native || APP.lang;
  $("patientName").textContent = APP.profile.name || "";
}

function renderBanner() {
  // one short line, family view only; the full explanation lives in Settings > AI services
  const miss = [];
  if (!APP.keys.sarvam) miss.push(t("sarvam_missing"));
  if (!APP.keys.gemini) miss.push(t("gemini_missing"));
  $("demoBanner").innerHTML = miss.length ? icon("flask-conical", 22) + `<span><b>${esc(t("demo_mode"))}</b> · ${miss.map(esc).join(" · ")}</span>` : "";
  $("demoBanner").onclick = () => go("settings");
  $("demoBanner").classList.toggle("hidden", !miss.length || !APP.caregiver);
}

function toggleCaregiver() {
  APP.caregiver = !APP.caregiver; localStorage.setItem("caregiver", APP.caregiver ? "1" : "0");
  document.body.classList.toggle("caregiver", APP.caregiver);
  $("cgChip").setAttribute("aria-pressed", APP.caregiver); renderBanner();
  if (APP.caregiver) toast(t("family_info"), 5000);
}

function go(screen, focus) {
  if (SESSION.active && screen !== "session") { requestStop(); }
  document.querySelectorAll(".screen").forEach((s) => s.classList.toggle("hidden", s.id !== screen));
  document.querySelectorAll(".tabbar button").forEach((b) => b.classList.toggle("on", b.dataset.go === screen));
  document.body.classList.toggle("in-session", screen === "session");
  window.scrollTo({ top: 0, behavior: "smooth" });
  ({ home: renderHome, progress: renderProgress, words: renderWords, settings: renderSettings }[screen] || (() => {}))();
  if (focus === "lang") setTimeout(() => $("langCard").scrollIntoView({ behavior: "smooth" }), 100);
}

// ------------------------------------------------------------------ bottom sheets (language, more practice, add word)
function sheet(title, body) {
  $("sheetCard").innerHTML = `<div class="sheet-head"><h2>${esc(title)}</h2>
    <button class="close-btn" onclick="closeSheet()" aria-label="${esc(t("close"))}">${icon("x")}</button></div>${body}`;
  $("sheet").classList.remove("hidden");
}
function closeSheet() { $("sheet").classList.add("hidden"); }

function langButtons() {
  const list = Object.entries(APP.languages).sort((a, b) => (b[0] === "en") - (a[0] === "en")); // English first
  return list.map(([k, l]) =>
    `<button class="lang-btn ${k === APP.lang ? "on" : ""}" onclick="setLang('${k}')"><b>${esc(l.native)}</b><small>${esc(l.name)}</small></button>`).join("");
}
function openLangSheet() { sheet(t("choose_lang"), `<div class="lang-grid">${langButtons()}</div>`); }

// "More practice": the other proven exercises, one tap each. Kept off the home screen so it stays calm.
const MODES = ["repeat", "naming", "phrase", "sing", "loud", "ddk", "count"];
function openModes() {
  sheet(t("more_practice"), `<div class="mode-grid">${MODES.map((m) =>
    `<button class="mode-tile" onclick="closeSheet();startSession('${m}')"><span class="art">${ART[m] || ART.custom}</span><b>${esc(t("ex_" + m))}</b></button>`).join("")}</div>`);
}

async function renderHome() {
  const loc = (BROWSER_LANG[APP.lang] || "en-IN");
  try { $("todayDate").textContent = new Date().toLocaleDateString(loc, { weekday: "long", day: "numeric", month: "long" }); } catch {}
  $("heroArt").innerHTML = ART.plan;
  const n = APP.profile.words_per_session || 5;
  $("planSub").textContent = t("plan_sub", { n, m: Math.max(3, Math.round(n * 1.6)) });
  try {
    const p = await api(`/api/progress?lang=${APP.lang}&days=1`);
    // never shame a broken streak: show the number only from 2 days, otherwise just the label
    $("streakNum").textContent = p.streak_days >= 2 ? p.streak_days : "–";
    $("streakLbl").textContent = t("streak", { n: "" }).replace(/\s+/g, " ").trim();
    $("todayNum").textContent = p.attempts || 0;
  } catch {}
}

// ------------------------------------------------------------------ voice output
let currentAudio = null;
async function speak(text, { pace = 0.8, lang = APP.lang } = {}) {
  if (!text) return;
  stopSpeaking();
  try {
    const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, lang, pace }) });
    if (r.status === 200) return playBlob(await r.blob());
  } catch {}
  return browserSpeak(text, lang, pace);
}
function browserSpeak(text, lang, pace) {
  return new Promise((res) => {
    if (!("speechSynthesis" in window)) return res();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = BROWSER_LANG[lang] || "en-IN"; u.rate = Math.max(0.5, pace * 0.95);
    const v = speechSynthesis.getVoices().find((v) => v.lang?.replace("_", "-").startsWith(u.lang.slice(0, 2)));
    if (v) u.voice = v;
    u.onend = u.onerror = () => res();
    speechSynthesis.speak(u);
    setTimeout(res, 2500 + text.length * 120); // safety if onend never fires
  });
}
function playBlob(blob) { return playUrl(URL.createObjectURL(blob)); }
function playUrl(url) {
  return new Promise((res) => {
    currentAudio = new Audio(url); currentAudio.onended = currentAudio.onerror = () => res();
    currentAudio.play().catch(() => res());
  });
}
function stopSpeaking() { try { speechSynthesis.cancel(); } catch {} if (currentAudio) { currentAudio.pause(); currentAudio = null; } }
async function sayWord(w, pace = 0.7) {
  if (w.has_audio) return playUrl(`/api/words/${w.id}/audio?ts=${Date.now()}`); // family's own voice
  return speak(w.text, { pace });
}

// ------------------------------------------------------------------ session engine
const SESSION = { active: false };

async function startSession(mode = "plan") {
  if (!APP.profile.consent) return showConsent();
  if (SESSION.active) return;
  closeModal();
  SESSION.active = true; // blocks double taps while the mood check is open
  let mood;
  try { mood = await moodCheck(); } finally { SESSION.active = false; }
  const s = await api("/api/session/start", { json: { mode, mood } });
  if (!s.words.length) return toast("No practice items for this mode yet");
  Object.assign(SESSION, { active: true, id: s.session_id, words: s.words, idx: 0, done: 0, stop: false,
    skip: false, results: [], patience: s.patience_s * 1000, prevWordId: 0, mode, mood, tiredAsked: false,
    stopReason: null, loudTarget: s.loud_target_s, cueOrder: s.cue_order });
  go("session");
  renderDots();
  if (s.welcome_back) await speak(t("welcome_back"));
  for (SESSION.idx = 0; SESSION.idx < SESSION.words.length && !SESSION.stop; SESSION.idx++) {
    await practiseWord(SESSION.words[SESSION.idx]);
    SESSION.prevWordId = SESSION.words[SESSION.idx].id;
    renderDots();
  }
  await finishSession();
}

// "How are you feeling today?" - tap a face, or just say it.
let moodResolve = null;
async function moodCheck() {
  modal(`<div style="text-align:center"><h2>${esc(t("mood_q"))}</h2>
    <div class="mood-grid">
      <button class="mood-btn good" onclick="moodPick('good')"><span class="art">${ART.mood_good}</span>${esc(t("mood_good"))}</button>
      <button class="mood-btn ok" onclick="moodPick('ok')"><span class="art">${ART.mood_ok}</span>${esc(t("mood_ok"))}</button>
      <button class="mood-btn tired" onclick="moodPick('tired')"><span class="art">${ART.mood_tired}</span>${esc(t("mood_tired"))}</button>
    </div><div class="muted" id="moodHeard">${icon("mic", 20)} ${esc(t("listening"))}</div></div>`);
  const picked = new Promise((res) => (moodResolve = res));
  speak(t("mood_q"));
  // listen for a spoken answer in parallel; a tap wins
  const spoken = (async () => {
    await sleep(1800);
    if (!moodResolve) return null;
    const r = await recordShort(5);
    if (!r || !r.heardSpeech || !moodResolve) return null;
    const fd = new FormData(); fd.append("audio", r.wav, "m.wav"); fd.append("lang", APP.lang); fd.append("browser_transcript", r.browserText || "");
    try { const m = await api("/api/mood", { method: "POST", body: fd }); if (m.heard && $("moodHeard")) $("moodHeard").textContent = "“" + m.heard + "”"; return m.mood; } catch { return null; }
  })();
  const timeout = sleep(15000).then(() => "ok");
  const mood = await Promise.race([picked, spoken.then((m) => m || picked), timeout]);
  moodResolve = null; stopShortRec(); closeModal();
  if (mood === "tired") await speak(t("rest_ok").split(".")[0] + ".");
  return mood;
}
function moodPick(m) { moodResolve?.(m); }

// Simple hummed tune for "Sing it" (melodic intonation): high/low notes per syllable.
async function playMelody(units) {
  // Melodic Intonation Therapy style: two notes, one per syllable, and the patient taps
  // their (left) hand on each beat. The syllables light up with the tune.
  $("targetText").innerHTML = `<div class="beats">${units.map((u, i) => `<span class="beat ${i % 2 ? "" : "high"}" id="beat${i}">${esc(u)}</span>`).join("")}</div>` +
    `<div class="tap-hint">${icon("hand", 30)}</div>`;
  units.forEach((_, i) => setTimeout(() => { document.querySelectorAll(".beat").forEach((b) => b.classList.remove("on"));
    $("beat" + i)?.classList.add("on"); }, 100 + i * 500));
  try {
    const c = new AudioContext(); let tm = c.currentTime + 0.1;
    units.forEach((u, i) => {
      const f = i % 2 ? 220 : 294, o = c.createOscillator(), g = c.createGain();
      o.type = "triangle"; o.frequency.value = f;
      g.gain.setValueAtTime(0.0001, tm); g.gain.exponentialRampToValueAtTime(0.25, tm + 0.05);
      g.gain.exponentialRampToValueAtTime(0.0001, tm + 0.45);
      o.connect(g).connect(c.destination); o.start(tm); o.stop(tm + 0.5); tm += 0.5;
    });
    await sleep(units.length * 500 + 300); c.close();
  } catch {}
}

// progress bar instead of dots: "2 / 5"
function renderDots() {
  const n = SESSION.words.length, i = Math.min(n, SESSION.results.filter(Boolean).length);
  $("progressFill").style.width = (n ? (100 * i) / n : 0) + "%";
  $("progressText").textContent = `${Math.min(n, SESSION.idx + 1)} / ${n}`;
}

function showWord(w, { reveal = "full", prompt = "" } = {}) {
  $("picture").innerHTML = wordArt(w);
  if (reveal === "full") $("targetText").textContent = w.text;
  else if (reveal === "cue") $("targetText").innerHTML = `<span class="cue">${esc(w.cue)}</span><span class="hidden-rest">${esc(w.text.slice(w.cue.length))}</span>`;
  else $("targetText").innerHTML = "&nbsp;";
  $("promptText").textContent = prompt;
}

function feedback(kind, text) {
  const icons = { clear: "star", close: "thumbs-up", none: "hand", unsure: "ear" };
  $("feedback").className = "feedback " + kind; $("fbIcon").innerHTML = icon(icons[kind] || "star", 40);
  $("fbText").textContent = text;
}
function hideFeedback() { $("feedback").className = "feedback hidden"; }

async function practiseExercise(w) {
  // loud / pa-ta-ka: one instruction, one try per item (the session repeats the item)
  const k = w.kind;
  hideFeedback(); $("exResult").classList.add("hidden"); $("liveAnalysis").innerHTML = "";
  showWord(w, { prompt: t("ins_" + k) });
  await speak(t("ins_" + k));
  if (k === "ddk" && SESSION.idx === 0) await speak(w.text.replace(/-/g, " ") + " " + w.text.replace(/-/g, " "), { pace: 0.7 });
  if (SESSION.stop || SESSION.skip) return false;
  const res = await listenAndAnalyse(w, 1, 0, k);
  if (!res || res.outcome === "skip") return false;
  if (res.outcome === "stop") { SESSION.stop = true; return false; }
  const ex = res.analysis.exercise || {};
  let big = "", pct = ex.score || 0;
  if (k === "loud") { big = `${(ex.max_phonation_s || 0).toFixed(1)} s`; pct = Math.min(100, 100 * (ex.max_phonation_s || 0) / (ex.target_s || 6)); }
  if (k === "ddk") big = ex.rate_sps ? `${ex.beats} × · ${ex.rate_sps}/s` : `${ex.beats || 0} ×`;
  $("exResult").innerHTML = `<div class="ex-big">${esc(big)}</div><div class="meter"><i style="width:${pct}%"></i></div><div class="muted">${esc(ex.summary || "")}</div>`;
  $("exResult").classList.remove("hidden");
  if (APP.caregiver) $("liveAnalysis").innerHTML = analysisHTML(res);
  if (res.outcome === "none") { feedback("none", t("take_time")); await speak(t("take_time")); return false; }
  const ok = res.outcome === "clear";
  feedback(ok ? "clear" : "close", ok ? t("well_done") : t("good_try")); await speak(ok ? t("well_done") : t("good_try"));
  await checkTiredness(res);
  return ok;
}

async function practiseWord(w) {
  SESSION.skip = false;
  $("exResult").classList.add("hidden");
  if (w.kind === "loud" || w.kind === "ddk") {
    const ok = await practiseExercise(w);
    SESSION.results[SESSION.idx] = ok ? "ok" : "tried"; if (!SESSION.skip) SESSION.done++;
    await sleep(600); return;
  }
  const naming = w.exercise === "naming", singing = w.exercise === "sing", counting = w.kind === "count";
  let cue = 0, success = false;
  if (SESSION.mode === "probe") { // weekly check: one try, no hints, neutral feedback
    showWord(w, { reveal: "none", prompt: t("what_is") }); await speak(t("what_is"));
    const res = await listenAndAnalyse(w, 1, 0, "probe");
    if (res?.outcome === "stop") { SESSION.stop = true; return; }
    if (res && APP.caregiver) $("liveAnalysis").innerHTML = analysisHTML(res);
    feedback("clear", t("thank_you")); await sleep(700);
    SESSION.results[SESSION.idx] = "ok"; SESSION.done++; return;
  }
  // Cue order (set by the therapist): "increasing" = least help first (picture -> hint -> whole word);
  // "decreasing" = errorless, most help first (whole word -> first sound -> picture). Evidence suggests
  // more cues early can suit more severe aphasia; both orders work.
  const ladder = SESSION.cueOrder === "decreasing" && !singing && !counting ? [2, 1, 0] : [0, 1, 2];
  for (let tryNo = 1; tryNo <= 3 && !SESSION.stop && !SESSION.skip; tryNo++) {
    hideFeedback(); $("liveAnalysis").innerHTML = "";
    cue = ladder[tryNo - 1];
    // ---- the cue ladder: picture/model -> first sound -> whole word
    if (cue === 0 && singing) {
      showWord(w, { prompt: t("ins_sing") }); await speak(t("ins_sing")); await playMelody(w.units || [w.text]); await sayWord(w, 0.55);
    } else if (cue === 0 && counting) {
      showWord(w, { prompt: t("ins_count") }); await speak(t("ins_count")); await sayWord(w, 0.6);
    } else if (cue === 0) {
      if (naming) { showWord(w, { reveal: "none", prompt: t("what_is") }); await speak(t("what_is")); }
      else { showWord(w, { prompt: t("listen") }); await speak(t("listen")); await sayWord(w); showWord(w, { prompt: t("now_you") }); await speak(t("now_you")); }
    } else if (cue === 1) {
      if (naming && w.semantic_cue) { // semantic hint first (Semantic Feature Analysis style)
        showWord(w, { reveal: "none", prompt: w.semantic_cue }); await speak(w.semantic_cue);
      }
      showWord(w, { reveal: naming ? "cue" : "full", prompt: w.cue + "…" });
      await speak(w.cue + "…", { pace: 0.6 });
    } else {
      showWord(w, { prompt: t("say_with_me") }); await sayWord(w, 0.6); await speak(t("say_with_me"));
    }
    if (SESSION.stop || SESSION.skip) break;

    const res = await listenAndAnalyse(w, tryNo, cue, singing ? "sing" : counting ? "count" : naming ? "naming" : w.kind === "phrase" ? "phrase" : "repeat");
    if (res?.outcome === "skip") break;
    if (!res) { toast(t("mic_blocked")); break; } // no microphone: move on, never ask the patient to judge
    if (APP.caregiver) $("liveAnalysis").innerHTML = analysisHTML(res);
    const o = res.outcome;
    if (o === "stop") { SESSION.stop = true; break; }
    if (o === "clear") { feedback("clear", t("well_done")); await speak(t("well_done")); success = true; await checkTiredness(res); break; }
    if (o === "close" || o === "unsure") { feedback("close", t("good_try")); await speak(t("good_try")); }
    if (o === "none") {
      const msg = res.hint === "noisy" ? t("noisy") : res.hint === "louder" ? t("louder") : t("take_time");
      feedback("none", msg); await speak(msg);
    }
    // (the app decides clear/close by itself; family can correct it later in Family view)
    if (res.hint === "noisy" && o !== "none") toast(t("noisy"));
    if (await checkTiredness(res)) break;
  }
  if (!success && !SESSION.stop && !SESSION.skip) { feedback("close", t("next_one")); await speak(t("next_one")); }
  SESSION.results[SESSION.idx] = success || SESSION.skip ? (success ? "ok" : "skip") : "tried";
  if (!SESSION.skip) SESSION.done++;
  await sleep(500);
}

// Tiredness: the server compares the latest tries with the first ones (softer, slower,
// longer to start, more mistakes). If it looks like tiredness we ask; the patient decides.
let tiredResolve = null;
async function checkTiredness(res) {
  const td = res?.tiredness;
  if (!td?.suggest_stop || SESSION.tiredAsked) return false;
  SESSION.tiredAsked = true;
  if (APP.caregiver) toast(td.signals.join(" · "), 5000);
  $("tiredBox").classList.remove("hidden");
  speak(t("tired_q"));
  const choice = await new Promise((r) => (tiredResolve = r));
  $("tiredBox").classList.add("hidden"); tiredResolve = null;
  if (choice === "stop") { SESSION.stop = true; SESSION.stopReason = "tired"; return true; }
  return false;
}
function tiredChoice(c) { tiredResolve?.(c); }

let activeRec = null;
async function listenAndAnalyse(w, tryNo, cue, mode) {
  if (!Recorder.supported()) { toast(t("mic_blocked")); return null; }
  const mic = $("micBtn"), label = $("micLabel");
  mic.classList.add("listening"); label.textContent = t("listening");
  const quick = w.kind === "loud" || w.kind === "ddk"; // stop soon after the sound ends
  activeRec = new Recorder({ silenceMs: quick ? 1500 : SESSION.patience,
    noSpeechMs: SESSION.patience + 4000, maxMs: w.kind === "loud" ? 20000 : w.kind === "ddk" ? 10000 : (w.kind === "phrase" || w.kind === "count") ? 20000 : 12000,
    lang: BROWSER_LANG[APP.lang],
    onLevel: (lvl) => ($("micLevel").style.transform = `scale(${1 + lvl * 0.6})`) });
  APP.useBrowserASR = !APP.keys.sarvam && localStorage.getItem("browserASR") !== "0";
  let rec;
  try { rec = await activeRec.start(); }
  catch (e) { mic.classList.remove("listening"); label.textContent = t("tap_speak"); toast(t("mic_blocked")); return null; }
  finally { activeRec = null; }
  mic.classList.remove("listening"); mic.classList.add("busy"); label.textContent = t("checking");
  $("micLevel").style.transform = "scale(1)";
  if (SESSION.stop || SESSION.skip) { mic.classList.remove("busy"); label.textContent = t("tap_speak"); return { outcome: "skip" }; }
  const fd = new FormData();
  fd.append("audio", rec.wav, "attempt.wav"); fd.append("word_id", w.id); fd.append("session_id", SESSION.id);
  fd.append("attempt_no", tryNo); fd.append("mode", mode); fd.append("cue_level", cue);
  fd.append("browser_transcript", rec.browserText || ""); fd.append("previous_word_id", SESSION.prevWordId || 0);
  try { return await api("/api/attempt", { method: "POST", body: fd }); }
  catch (e) { toast("Could not check this try. " + e.message); return null; }
  finally { mic.classList.remove("busy"); label.textContent = t("tap_speak"); }
}

function micPressed() {
  if (activeRec) activeRec.stop(); // patient/caregiver finished early
  else if (!SESSION.active) startSession("plan");
}

// Family view only: correct the app's decision afterwards. It never blocks the session or asks the patient;
// the correction is stored with the attempt so the report and the therapist see it.
async function markAttempt(id, verdict, btn) {
  try { await api(`/api/attempt/${id}/verdict`, { json: { verdict } }); } catch { return; }
  btn.parentElement.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === btn));
  toast("✓ " + t("saved"));
}

function hearAgain() { const w = SESSION.words?.[SESSION.idx]; if (w) sayWord(w, 0.6); }
function skipWord() { SESSION.skip = true; stopSpeaking(); activeRec?.stop(); tiredResolve?.("go"); }
function requestStop() {
  if (!SESSION.active) return;
  SESSION.stop = true; stopSpeaking(); activeRec?.stop(); tiredResolve?.("stop");
}

async function finishSession() {
  const stopped = SESSION.stop, tired = SESSION.stopReason === "tired";
  SESSION.active = false; stopSpeaking();
  let streak = 0;
  try { streak = (await api(`/api/session/${SESSION.id}/end`, { json: { words_done: SESSION.done, stopped_early: stopped } })).streak; } catch {}
  document.querySelectorAll(".screen").forEach((s) => s.classList.toggle("hidden", s.id !== "done"));
  document.body.classList.remove("in-session");
  const n = SESSION.done;
  $("doneText").textContent = tired ? t("rest_ok") : stopped ? t("stop_kind") : t("well_done") + " " + t("done", { n });
  $("doneStreak").textContent = streak >= 2 ? t("streak", { n: streak }) : ""; // never mention a broken streak
  $("doneArt").innerHTML = tired ? ART.sleep : ART.custom;
  $("noteStatus").textContent = "";
  await speak(tired ? t("rest_ok") : stopped ? t("stop_kind") : `${t("well_done")} ${t("done", { n })} ${streak >= 2 ? t("streak", { n: streak }) : ""}`);
}

// ------------------------------------------------------------------ analysis panel (family / therapist view)
function ring(v, label, color, size = 74) {
  const r = 30, c = 2 * Math.PI * r, off = c * (1 - (v || 0) / 100);
  return `<div class="ring" style="width:${size}px"><svg viewBox="0 0 80 80" width="${size}" height="${size}"><circle cx="40" cy="40" r="${r}" fill="none" stroke="#efe9de" stroke-width="9"/>
    <circle cx="40" cy="40" r="${r}" fill="none" stroke="${color}" stroke-width="9" stroke-linecap="round"
    stroke-dasharray="${c}" stroke-dashoffset="${off}" transform="rotate(-90 40 40)"/>
    <text x="40" y="47" text-anchor="middle" font-size="21" font-weight="800" fill="#13211e">${v == null ? "–" : Math.round(v)}</text></svg>${label ? `<div>${label}</div>` : ""}</div>`;
}

// Short summary first (overall score, what went wrong, sound-by-sound chips, one tip); the rest under "See details".
function analysisHTML(res) {
  const a = res.analysis || {}, s = res.scores || {}, ac = a.acoustic || {}, ai = a.ai_listener || {}, stt = a.stt || {};
  const align = (a.alignment || []).map((o) =>
    o.op === "match" ? `<span class="ph match">${esc(o.t)}</span>` :
    o.op === "sub" ? `<span class="ph sub">${esc(o.t)}<small>→${esc(o.s)}</small></span>` :
    o.op === "del" ? `<span class="ph del">${esc(o.t)}</span>` : `<span class="ph ins">+${esc(o.s)}</span>`).join("");
  const pats = Object.entries(a.patterns || {}).map(([k, p]) =>
    `<li>${esc(p.label || k)} <span class="muted">${esc((p.examples || []).join(", "))}</span></li>`).join("");
  const words = (a.word_results || []).length > 1 ? `<div class="syls">${a.word_results.map((w) =>
    `<span class="syl ${w.status === "correct" ? "ok" : w.status === "close" ? "weak" : "missing"}" title="${esc(w.heard)}">${esc(w.target)}</span>`).join("")}</div>` : "";
  const m = (k, v) => `<div><span>${k}</span><b>${v ?? "–"}</b></div>`;
  const pitch = ac.pitch || {};
  const src = { sarvam: "Sarvam AI", browser: "Browser", demo: "Demo (simulated)", none: "–" }[stt.source] || stt.source;
  const syl = (a.sound?.per_syllable || []).map((p) =>
    `<span class="syl ${esc(p.status)}" title="model-voice ${p.dtw ?? "–"}${p.ai ? ", AI: " + esc(p.ai) : ""}">${esc(p.unit)}</span>`).join("");
  const tip = ai.caregiver_tip || (a.exercise?.summary) || "";
  return `<div class="analysis">
    <div class="an-head"><div class="big-ring">${ring(s.overall, "", "#0e5e57", 96)}</div>
      <div class="an-sum"><div class="an-label">${esc(a.error_type ? t("e_" + (res.outcome === "clear" && a.error_type !== "correct" ? "minor_slip" : a.error_type)) : a.error_label || "")}</div>
        <div class="heard">“${esc(a.heard || "—")}” <span class="muted">· ${esc(a.target || "")}</span></div>
        ${tip ? `<div class="an-tip">${icon("lightbulb", 20)} ${esc(tip)}</div>` : ""}</div></div>
    ${syl ? `<div class="syls">${syl}</div>` : words}
    ${res.attempt_id ? `<div class="mark-row"><span class="muted">${esc(t("app_decided"))}: <b>${esc(res.outcome === "clear" ? t("well_done") : t("good_try"))}</b></span>
      <button class="btn-small" onclick="markAttempt(${res.attempt_id},'good',this)">${icon("thumbs-up", 20)}${esc(t("mark_right"))}</button>
      <button class="btn-small" onclick="markAttempt(${res.attempt_id},'retry',this)">${icon("rotate-ccw", 20)}${esc(t("mark_wrong"))}</button></div>` : ""}
    <details class="more"><summary>${icon("chevron-right", 24)} ${esc(t("see_details"))}</summary>
      <div class="rings">${ring(s.accuracy, esc(t("r_accuracy")), "#0e5e57")}${ring(s.clarity, esc(t("r_clarity")), "#2f6fb3")}${ring(s.fluency, esc(t("r_fluency")), "#d9851c")}${ring(s.voice, esc(t("r_voice")), "#2e8b57")}${s.sound != null ? ring(s.sound, esc(t("r_sound")), "#c0567a") : ""}</div>
      <div><span class="tag src">STT: ${esc(src)}</span> <span class="tag src">AI: ${ai.source === "gemini" ? "Gemini" : "rule-based"}</span></div>
      ${a.exercise?.summary ? `<div class="ai"><b>${esc(t("ex_" + a.exercise.kind))}</b>: ${esc(a.exercise.summary)}${a.exercise.norm ? `<div class="muted">${esc(a.exercise.norm)}</div>` : ""}</div>` : ""}
      ${soundHTML(a.sound)}
      ${syl ? words : ""}
      <div class="align" title="Sound-by-sound comparison: green = right, amber = changed, red = left out, blue = added">${align}</div>
      ${pats ? `<ul>${pats}</ul>` : ""}
      ${a.fillers?.length ? `<div class="muted">Fillers: ${esc(a.fillers.join(", "))}</div>` : ""}
      ${ac.envelope ? waveSVG(ac.envelope) : ""}
      <div class="metrics">
        ${m(esc(t("m_latency")), ac.response_latency_s != null ? ac.response_latency_s + " s" : null)}
        ${m(esc(t("m_rate")), ac.speech_rate_sps != null ? ac.speech_rate_sps + " syll/s" : null)}
        ${m(esc(t("m_pauses")), ac.pause_count != null ? `${ac.pause_count} (${ac.longest_pause_s}s)` : null)}
        ${m(esc(t("m_loud")), ac.loudness_dbfs != null ? ac.loudness_dbfs + " dBFS" : null)}
        ${m(esc(t("m_noise")), ac.snr_db != null ? ac.snr_db + " dB" : null)}
        ${m(esc(t("m_pitch")), pitch.range_semitones != null ? pitch.range_semitones + " semitones" : null)}
        ${m("Sound quality", ac.quality)}
        ${m("Comparison", a.comparison_mode)}
      </div>
      <div class="ai"><b>${esc(t("second_listener"))}</b> ${ai.heard_as ? `heard “${esc(ai.heard_as)}”` : ""}
        <div>${esc(ai.articulation || "")} ${esc(ai.voice_quality || "")} ${esc(ai.fluency || "")}</div>
        ${ai.likely_pattern ? `<div class="muted">Pattern hint: ${esc(ai.likely_pattern)} (not a diagnosis)</div>` : ""}
        ${ai.note ? `<div class="muted">${esc(ai.note)}</div>` : ""}
      </div>
      ${stt.note ? `<div class="muted">${esc(stt.note)}</div>` : ""}
      ${res.attempt_id ? `<p><button class="btn-small" onclick="playUrl('/api/attempt/${res.attempt_id}/audio')">${icon("play", 22)} ${esc(t("play"))}</button></p>` : ""}
    </details>
  </div>`;
}

function soundHTML(snd) {
  if (!snd) return "";
  const names = { syllable_beats: "syllable beats", model_voice_match: "match to model voice", ai_listener: "AI listener" };
  const parts = Object.entries(snd.parts || {}).map(([k, v]) => `${names[k] || k} ${v}`).join(" · ");
  const syl = (snd.per_syllable || []).map((p) => `<span class="syl ${esc(p.status)}">${esc(p.unit)} <small>${p.status === "ok" ? "✓" : p.status === "unknown" ? "?" : p.heard ? esc(p.heard) : esc(p.status)}</small></span>`).join("");
  const ref = snd.model_match?.reference ? ` (compared with ${esc(snd.model_match.reference)})` : " (record a family voice for this word to compare with)";
  return `<div class="ai"><b>${icon("audio-lines", 20)} ${esc(t("sound_check"))}</b>: ${snd.score ?? "–"}
    <div class="syls">${syl}</div><div class="muted">${esc(parts)}${ref}${snd.beats?.note ? " · " + esc(snd.beats.note) : ""}</div></div>`;
}

function waveSVG(env) {
  const w = 300, h = 50, n = env.length;
  const pts = env.map((d, i) => { const y = Math.max(0, Math.min(1, (d + 70) / 60)); return `${(i / (n - 1)) * w},${h / 2 - y * h / 2} `; }).join("");
  const pts2 = env.map((d, i) => { const y = Math.max(0, Math.min(1, (d + 70) / 60)); return `${(i / (n - 1)) * w},${h / 2 + y * h / 2} `; }).reverse().join("");
  return `<svg class="wave" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><polygon points="${pts}${pts2}" fill="#0e5e57" opacity=".55"/></svg>`;
}

// ------------------------------------------------------------------ progress & report
function artFor(id) { const w = (APP.wordsCache || []).find((x) => x.id === id); return w ? wordArt(w) : ART.custom; }

async function renderProgress() {
  const [p, ws] = await Promise.all([api(`/api/progress?lang=${APP.lang}&days=21`), api(`/api/words?lang=${APP.lang}`)]);
  APP.lastProgress = p; APP.wordsCache = ws;
  const tile = (v, l, ic, c) => `<div class="tile-stat ${c}"><span class="ts-ic">${icon(ic, 24)}</span><b>${v ?? "–"}</b><span>${esc(l)}</span></div>`;
  $("tiles").innerHTML = tile(p.sessions_done, t("sessions"), "calendar-check", "peach") + tile(p.days_practised, t("days_practised"), "sun", "mint") +
    tile(p.minutes_practised, t("minutes"), "heart-pulse", "sky") + tile(p.averages.accuracy, t("avg_score"), "star", "lilac");
  $("chart").innerHTML = lineChart(p.daily_scores) + (p.includes_sample_data ? `<span class="tag sample">${t("sample")}</span>` : "");
  $("checks").innerHTML = (p.weekly_checks || []).length ? p.weekly_checks.map((c) =>
    `<span class="tag">${esc(c.date)}: ${c.clear}/${c.words} (${c.percent}%)</span>`).join(" ") : `<span class="muted">${esc(t("no_practice"))}</span>`;
  $("wordProgress").innerHTML = p.words.length ? p.words.map(wordRow).join("") : `<p class="muted">${esc(t("no_practice"))}</p>`;
  if (APP.caregiver) {
    renderReview();
    const rec = await api(`/api/attempts?lang=${APP.lang}&limit=15`);
    APP.recent = rec;
    $("recent").innerHTML = rec.map((r) => `<div class="wp"><span class="art">${wordArt(r)}</span>
      <div><div class="name">${esc(r.text)} <span class="muted">→ “${esc(r.transcript || "—")}”</span></div>
      <div class="meta">${r.created_at.replace("T", " ").slice(0, 16)} · ${esc(r.error_type ? t("e_" + r.error_type) : r.error_label)} ${r.caregiver_verdict ? "· caregiver: " + esc(r.caregiver_verdict) : ""}
      ${r.sample ? `<span class="tag sample">${t("sample")}</span>` : ""}</div></div>
      <div class="row-between">${r.has_audio ? `<button class="btn-small" aria-label="${esc(t("play"))}" onclick="playUrl('/api/attempt/${r.id}/audio')">${icon("play", 22)}</button>` : ""}
      <span class="trend ${r.scores.overall >= 75 ? "up" : r.scores.overall >= 50 ? "flat" : "down"}">${r.scores.overall ?? "–"}</span></div></div>`).join("");
    const notes = await api("/api/notes");
    $("notes").innerHTML = notes.length ? notes.map((n) => `<div class="wp"><span class="art" style="display:grid;place-items:center;color:var(--teal)">${icon("notebook-pen", 32)}</span><div><div>${esc(n.text)}</div>
      <div class="meta">${n.created_at.slice(0, 10)} ${n.sample ? `<span class="tag sample">${t("sample")}</span>` : ""}</div></div><span></span></div>`).join("") : `<p class="muted">${esc(t("no_practice"))}</p>`;
  }
}

// Tries the app genuinely could not judge (its listeners disagreed, or too little sound).
// The therapist (or family, with the therapist) listens and gives the verdict; it is then counted in progress.
async function renderReview() {
  const list = await api(`/api/review?lang=${APP.lang}`);
  $("review").innerHTML = list.length ? list.map((r) => `<div class="wp" id="rv${r.id}"><span class="art">${wordArt(r)}</span>
    <div><div class="name">${esc(r.text)} ${r.transcript ? `<span class="muted">→ “${esc(r.transcript)}”</span>` : ""}</div>
      <div class="meta">${r.created_at.slice(0, 10)} · ${esc(t(r.reason === "unclear" ? "review_unclear" : "review_conflict"))}</div>
      <div class="mark-row">${r.has_audio ? `<button class="btn-small" onclick="playUrl('/api/attempt/${r.id}/audio')">${icon("play", 20)}${esc(t("play"))}</button>` : ""}
        <button class="btn-small" onclick="reviewVerdict(${r.id},'good')">${icon("thumbs-up", 20)}${esc(t("mark_right"))}</button>
        <button class="btn-small" onclick="reviewVerdict(${r.id},'retry')">${icon("rotate-ccw", 20)}${esc(t("mark_wrong"))}</button></div></div></div>`).join("")
    : `<p class="muted">${esc(t("review_none"))}</p>`;
}
async function reviewVerdict(id, verdict) {
  $("rv" + id)?.remove(); // instant
  await api(`/api/attempt/${id}/verdict`, { json: { verdict } }).catch(() => {});
  toast("✓ " + t("saved"));
  if (!document.querySelector("#review .wp")) $("review").innerHTML = `<p class="muted">${esc(t("review_none"))}</p>`;
}

function wordRow(w) {
  const tr = w.trend >= 8 ? "up" : w.trend <= -8 ? "down" : "flat";
  const arrow = tr === "up" ? "▲" : tr === "down" ? "▼" : "●";
  const recs = w.recordings.map((r, i) => `<button class="btn-small" onclick="playUrl('/api/attempt/${r.attempt_id}/audio')">${icon("play", 20)} ${["first", "middle", "latest"][w.recordings.length === 1 ? 2 : i] || ""} ${r.when.slice(5)}</button>`).join("");
  return `<div class="wp"><span class="art">${artFor(w.word_id)}</span><div><div class="name">${esc(w.text)}</div>
    <div class="meta">${esc(t("tries", { n: w.attempts }))} · ${esc(t("clear_pct", { p: Math.round(w.success_rate * 100) }))}${APP.caregiver ? " · " + esc(w.common_patterns.map((p) => p.replace(/_/g, " ")).join(", ") || "no repeated errors") : ""}</div>
    ${sparkline(w.history.map((h) => h.score))}${APP.caregiver ? `<div class="recs">${recs}</div>` : ""}</div>
    <span class="trend ${tr}">${arrow} ${w.latest_score ?? "–"}</span></div>`;
}

function sparkline(vals) {
  if (vals.length < 2) return "";
  const w = 160, h = 28, n = vals.length;
  const pts = vals.map((v, i) => `${(i / (n - 1)) * w},${h - ((v || 0) / 100) * h}`).join(" ");
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><polyline points="${pts}" fill="none" stroke="#13786f" stroke-width="2.5" stroke-linejoin="round"/></svg>`;
}

function lineChart(data) {
  if (!data.length) return `<p class="muted">${esc(t("no_practice"))}</p>`;
  const w = 640, h = 220, pad = 30, n = data.length;
  const x = (i) => pad + (n === 1 ? (w - 2 * pad) / 2 : (i / (n - 1)) * (w - 2 * pad));
  const y = (v) => h - pad - ((v || 0) / 100) * (h - 2 * pad);
  const pts = data.map((d, i) => `${x(i)},${y(d.score)}`).join(" ");
  const area = `${x(0)},${y(0)} ${pts} ${x(n - 1)},${y(0)}`;
  const grid = [25, 50, 75, 100].map((g) => `<line x1="${pad}" x2="${w - pad}" y1="${y(g)}" y2="${y(g)}" stroke="#efe9de"/><text x="2" y="${y(g) + 5}" font-size="14" font-weight="600" fill="#5d6b68">${g}</text>`).join("");
  const dots = data.map((d, i) => `<circle cx="${x(i)}" cy="${y(d.score)}" r="5.5" fill="#f29f38" stroke="#fff" stroke-width="2"><title>${d.date}: ${d.score}</title></circle>`).join("");
  return `<svg class="chart" viewBox="0 0 ${w} ${h}">${grid}<polygon points="${area}" fill="#0e5e57" opacity=".08"/><polyline points="${pts}" fill="none" stroke="#0e5e57" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>${dots}
    <text x="${pad}" y="${h - 6}" font-size="14" font-weight="600" fill="#5d6b68">${data[0].date}</text><text x="${w - pad}" y="${h - 6}" font-size="14" font-weight="600" text-anchor="end" fill="#5d6b68">${data[n - 1].date}</text></svg>`;
}

async function makeReport() {
  const btn = $("reportBtn"); btn.disabled = true; btn.innerHTML = icon("sparkles", 26) + esc(t("checking"));
  try {
    const { report: r, stats } = await api("/api/report", { json: { lang: APP.lang, days: 7 } });
    APP.lastReport = r; APP.lastStats = stats;
    const li = (arr) => (arr || []).map((x) => `<li>${esc(x)}</li>`).join("");
    $("report").innerHTML = `<div class="report">
      ${r.note ? `<p class="muted">${esc(r.note)}</p>` : ""}
      ${stats.includes_sample_data ? `<span class="tag sample">${t("sample")}</span>` : ""}
      <p class="headline">${esc(r.headline)}</p>
      <p>${esc(r.summary_patient_language)}</p>
      <h4>${esc(t("for_therapist"))}</h4><p>${esc(r.summary_therapist)}</p>
      <h4>${esc(t("observations"))}</h4><ul>${(r.observations || []).map((o) => `<li><span class="sev ${esc(o.severity)}">${esc(o.severity)}</span><b>${esc(o.area)}</b>: ${esc(o.finding)}</li>`).join("")}</ul>
      <h4>${esc(t("profile_q"))}</h4><p>${esc(r.possible_profile)}</p>
      <div class="row-between" style="align-items:flex-start"><div><h4>${esc(t("improving"))}</h4><ul>${li(r.words_improving)}</ul></div><div><h4>${esc(t("still_hard"))}</h4><ul>${li(r.words_hard)}</ul></div></div>
      <h4>${esc(t("plan_next"))}</h4>${(r.plan || []).map((p) => `<div class="plan-item"><b>${esc(p.goal)}</b> · ${esc(p.frequency)}<div>${esc(p.exercise)}</div><div>${(p.words || []).map((w) => `<span class="tag">${esc(w)}</span>`).join(" ")}</div></div>`).join("")}
      ${r.mood_and_energy ? `<h4>${esc(t("mood_energy"))}</h4><p>${esc(r.mood_and_energy)}</p>` : ""}
      ${(stats.needs_therapist_review || []).length ? `<h4>${esc(t("review_title"))}</h4><p>${esc(t("review_intro"))} <b>${stats.needs_therapist_review.length}</b> · ${esc([...new Set(stats.needs_therapist_review.map((x) => x.word))].join(", "))}</p>` : ""}
      <h4>${esc(t("tips_family"))}</h4><ul>${li(r.caregiver_tips)}</ul>
      <h4>${esc(t("questions_th"))}</h4><ul>${li(r.questions_for_therapist)}</ul>
      <p class="headline">${esc(r.encouragement)}</p>
      <div class="recs">
        <button class="btn-primary" onclick="applyPlan()">${icon("star", 24)}${esc(t("use_focus"))}</button>
        <button class="btn-secondary" onclick="whatsappReport()">${icon("message-circle", 24)}${esc(t("wa_send"))}</button>
        <button class="btn-secondary" onclick="shareReport()">${icon("share-2", 24)}${esc(t("share"))}</button>
        <button class="btn-secondary" aria-label="${esc(t("hear_again"))}" onclick="speak(APP.lastReport.summary_patient_language)">${icon("volume-2", 24)}</button>
      </div></div>`;
  } catch (e) { toast("Report failed: " + e.message); }
  btn.disabled = false; btn.innerHTML = icon("sparkles", 26) + esc(t("make_report"));
}

async function applyPlan() {
  const words = APP.lastReport?.next_week_focus_words || [];
  const r = await api("/api/plan/apply", { json: { lang: APP.lang, words } });
  toast(t("focus_set", { n: r.count }));
}

function reportText() {
  const r = APP.lastReport; if (!r) return "";
  return `Phir Bolo – ${t("report")}\n\n${r.headline}\n\n${r.summary_patient_language}\n\nTherapist summary:\n${r.summary_therapist}\n\nPlan:\n` +
    (r.plan || []).map((p) => `• ${p.goal} (${p.frequency}): ${p.exercise} [${(p.words || []).join(", ")}]`).join("\n") +
    `\n\nImproving: ${(r.words_improving || []).join(", ")}\nStill hard: ${(r.words_hard || []).join(", ")}` +
    (r.mood_and_energy ? `\n\nMood & energy: ${r.mood_and_energy}` : "") +
    ((APP.lastStats?.needs_therapist_review || []).length ? `\n\nPlease listen (app could not judge): ${[...new Set(APP.lastStats.needs_therapist_review.map((x) => x.word))].join(", ")}` : "");
}
// WhatsApp: automatic via Cloud API if keys are set, otherwise open WhatsApp with the text ready (click-to-chat).
async function whatsappReport() {
  if (!APP.lastReport) return;
  if (APP.keys.whatsapp) {
    const r = await api("/api/whatsapp/send", { json: { kind: "report", to: "both" } });
    return toast(r.status === "sent" ? "WhatsApp ✓" : "WhatsApp: " + (r.detail || r.results?.map((x) => x.detail).join(", ")), 5000);
  }
  const num = (APP.profile.caregiver_phone || APP.profile.therapist_phone || "").replace(/\D/g, "");
  const n = num.length === 10 ? "91" + num : num;
  window.open(`https://wa.me/${n}?text=${encodeURIComponent(reportText())}`, "_blank");
}
async function shareReport() {
  const text = reportText(); if (!text) return;
  if (navigator.share) { try { await navigator.share({ title: "Phir Bolo report", text }); return; } catch {} }
  try { await navigator.clipboard.writeText(text); toast(t("report_copied")); } catch { window.print(); }
}

// ------------------------------------------------------------------ words
async function renderWords() {
  if (APP.wordsCache?.[0]?.lang === APP.lang) drawWords(); // show the cached list immediately
  APP.wordsCache = await api(`/api/words?lang=${APP.lang}`);
  drawWords();
}
function drawWords() {
  const ws = APP.wordsCache || [];
  $("wordGrid").innerHTML = ws.map((w) => `<div class="wcard ${w.active ? "" : "off"}">
    <div class="art">${wordArt(w)}</div>
    <div class="txt">${esc(w.text)}</div>
    ${w.aliases?.length ? `<div class="muted cg-only">also: ${esc(w.aliases.join(", "))}</div>` : ""}
    ${w.semantic_cue ? `<div class="muted cg-only">${icon("lightbulb", 18)} ${esc(w.semantic_cue)}</div>` : ""}
    <div class="acts">
      <button onclick="sayWordId(${w.id})" title="Hear" aria-label="Hear">${icon("volume-2")}</button>
      <button class="${w.has_audio ? "has" : ""}" onclick="recordWordVoice(${w.id})" title="${esc(t("record_voice"))}" aria-label="${esc(t("record_voice"))}">${icon("mic")}</button>
      <button class="${w.focus ? "on" : ""}" onclick="patchWord(${w.id}, {focus: ${w.focus ? 0 : 1}})" title="Focus word" aria-label="Focus word">${icon("star")}</button>
      <button class="cg-only" onclick="editAliases(${w.id})" title="Accepted pronunciations" aria-label="Accepted pronunciations">${icon("pencil")}</button>
      ${w.kind === "word" ? `<button class="cg-only" onclick="editHint(${w.id})" title="Meaning hint for picture naming" aria-label="Meaning hint">${icon("lightbulb")}</button>` : ""}
      <button onclick="patchWord(${w.id}, {active: ${w.active ? 0 : 1}})" title="Hide / show" aria-label="Hide or show">${icon(w.active ? "eye" : "eye-off")}</button>
    </div></div>`).join("");
}
function sayWordId(id) { const w = APP.wordsCache.find((x) => x.id === id); if (w) sayWord(w); }
async function patchWord(id, data) {
  const w = APP.wordsCache.find((x) => x.id === id); Object.assign(w, data); drawWords(); // instant
  try { await api(`/api/words/${id}`, { method: "PUT", json: data }); } catch (e) { toast(e.message); renderWords(); }
}
async function editAliases(id) {
  const w = APP.wordsCache.find((x) => x.id === id);
  const v = prompt("Other accepted spellings/pronunciations, separated by commas (e.g. pani, paani):", (w.aliases || []).join(", "));
  if (v !== null) patchWord(id, { aliases: v.split(",").map((s) => s.trim()).filter(Boolean) });
}

let shortRec = null;
function stopShortRec() { try { shortRec?.stop(); } catch {} shortRec = null; }
async function editHint(id) {
  const w = APP.wordsCache.find((x) => x.id === id);
  let hint = w.semantic_cue || "";
  if (!hint && APP.keys.gemini) { toast(t("checking")); hint = (await api(`/api/words/${id}/semantic`, { method: "POST" })).semantic_cue || ""; }
  const v = prompt("Meaning hint used before the first-sound cue (e.g. 'You drink it when you are thirsty'). Leave empty to remove:", hint);
  if (v !== null) patchWord(id, { semantic_cue: v.trim() });
}

async function recordShort(seconds = 8) {
  const rec = (shortRec = new Recorder({ silenceMs: 1800, noSpeechMs: 6000, maxMs: seconds * 1000, lang: BROWSER_LANG[APP.lang] }));
  APP.useBrowserASR = !APP.keys.sarvam;
  return rec.start().then((r) => r).catch(() => { toast(t("mic_blocked")); return null; });
}

async function recordWordVoice(id) {
  modal(`<div class="center"><h2>${esc(t("record_voice"))}</h2><p>${esc(t("say_once"))}</p>
    <div class="mic-col" style="margin:10px 0 0"><div class="mic listening"><span class="mic-ic">${icon("mic", 58)}</span></div><div class="mic-label">${esc(t("listening"))}</div></div></div>`);
  const r = await recordShort(6); closeModal(); if (!r) return;
  const fd = new FormData(); fd.append("audio", r.wav, "voice.wav");
  await api(`/api/words/${id}/audio`, { method: "POST", body: fd }); toast("✓ " + t("saved")); renderWords();
}

// Pictures a family can pick for a new word (drawn illustrations, no emoji), or they take a photo.
const PICK_ART = ["custom", "water", "tea", "food", "medicine", "home", "sleep", "pain", "help", "yes", "no", "name", "mother", "call", "phrase"];
let NEW_WORD = {};
function openAddWord() {
  NEW_WORD = { concept: "custom", photo: "", audio: null };
  sheet(t("add_word"), `
    <p class="muted">${esc(t("add_hint"))}</p>
    <button class="btn-primary xl" id="nwRec" onclick="addWordRecord()">${icon("mic", 30)}<span>${esc(t("tap_speak"))}</span></button>
    <label>${esc(t("word_or_phrase"))} <input id="nwText" placeholder="…" /></label>
    <label>${esc(t("type_lbl"))} <select id="nwKind"><option value="word">${esc(t("word_lbl"))}</option><option value="phrase">${esc(t("phrase_lbl"))}</option></select></label>
    <label>${esc(t("picture"))}</label><div class="art-row" id="nwArt">${PICK_ART.map((k, i) =>
      `<button class="${i ? "" : "on"}" onclick="pickArt(this,'${k}')" aria-label="${k}">${ART[k]}</button>`).join("")}</div>
    <label>${esc(t("or_photo"))} <input type="file" accept="image/*" capture="environment" onchange="pickPhoto(this)" /></label>
    <div class="stack"><button class="btn-primary xl" onclick="saveNewWord()">${icon("check", 28)}${esc(t("save"))}</button></div>`);
}
async function addWordRecord() {
  const b = $("nwRec"), idle = () => (b.innerHTML = icon("mic", 30) + `<span>${esc(t("tap_speak"))}</span>`);
  b.innerHTML = icon("square", 28) + `<span>${esc(t("listening"))}</span>`; b.disabled = true;
  const r = await recordShort(6);
  b.disabled = false; idle();
  if (!r) return;
  NEW_WORD.audio = r.wav;
  b.innerHTML = `<span>${esc(t("checking"))}</span>`;
  const fd = new FormData(); fd.append("audio", r.wav, "w.wav"); fd.append("lang", APP.lang); fd.append("browser_transcript", r.browserText || "");
  try {
    const s = await api("/api/transcribe", { method: "POST", body: fd });
    if (s.transcript) $("nwText").value = s.transcript.replace(/[।.!?]+$/, "");
    else toast(t("type_word"));
  } catch { toast(t("type_word")); }
  b.innerHTML = icon("check", 30) + `<span>${esc(t("tap_speak"))}</span>`;
}
function pickArt(el, k) { NEW_WORD.concept = k; document.querySelectorAll("#nwArt button").forEach((b) => b.classList.toggle("on", b === el)); }
function pickPhoto(input) {
  const f = input.files?.[0]; if (!f) return;
  const img = new Image(), reader = new FileReader();
  reader.onload = () => { img.onload = () => { // shrink to 320px so it stores small
    const c = document.createElement("canvas"), s = 320 / Math.max(img.width, img.height);
    c.width = img.width * s; c.height = img.height * s; c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    NEW_WORD.photo = c.toDataURL("image/jpeg", 0.8); toast("✓ " + t("picture")); }; img.src = reader.result; };
  reader.readAsDataURL(f);
}
async function saveNewWord() {
  const text = $("nwText").value.trim(); if (!text) return toast(t("type_word"));
  const fd = new FormData(); fd.append("lang", APP.lang); fd.append("text", text); fd.append("emoji", "");
  fd.append("concept", NEW_WORD.concept || "custom");
  fd.append("kind", $("nwKind").value); fd.append("photo", NEW_WORD.photo || "");
  if (NEW_WORD.audio) fd.append("audio", NEW_WORD.audio, "voice.wav");
  await api("/api/words", { method: "POST", body: fd }); closeSheet(); toast("✓ " + text); renderWords();
}

async function recordNote() {
  $("noteStatus").textContent = t("listening");
  const r = await recordShort(15); if (!r) return;
  $("noteStatus").textContent = t("checking");
  const fd = new FormData(); fd.append("audio", r.wav, "n.wav"); fd.append("lang", APP.lang); fd.append("browser_transcript", r.browserText || "");
  let text = "";
  try { text = (await api("/api/transcribe", { method: "POST", body: fd })).transcript; } catch {}
  if (!text) text = prompt("Could not recognise the note. Type it here:") || "";
  const fd2 = new FormData(); fd2.append("text", text); fd2.append("audio", r.wav, "n.wav");
  await api("/api/notes", { method: "POST", body: fd2 });
  $("noteStatus").textContent = "✓ " + text;
}

// ------------------------------------------------------------------ settings
function renderSettings() {
  const badge = (el, ok) => { el.textContent = ok ? t("key_set") : t("key_not_set"); el.className = "badge " + (ok ? "ok" : "no"); };
  $("langGrid").innerHTML = langButtons();
  const p = APP.profile;
  // weekday names in the chosen language (0 = Monday, as the server expects)
  $("sWaDay").innerHTML = [0, 1, 2, 3, 4, 5, 6].map((i) => `<option value="${i}">${esc(new Date(2024, 0, 1 + i).toLocaleDateString(BROWSER_LANG[APP.lang] || "en-IN", { weekday: "long" }))}</option>`).join("");
  $("sName").value = p.name || ""; $("sMode").value = p.exercise_mode; $("sCount").value = p.words_per_session;
  $("sPatience").value = p.patience_s; $("sReminder").value = p.reminder_time; $("sNote").value = p.therapist_note || "";
  $("sLoud").value = p.loud_target_s || 6; $("sCue").value = p.cue_order || "increasing"; $("sCgPhone").value = p.caregiver_phone || ""; $("sThPhone").value = p.therapist_phone || "";
  $("sWaRem").checked = !!p.wa_reminders; $("sWaWeek").checked = !!p.wa_weekly; $("sWaDay").value = p.wa_report_day ?? 6;
  badge($("kWa"), APP.keys.whatsapp); $("sWaTpl").placeholder = APP.keys.whatsapp_template || "e.g. hello_world";
  api("/api/whatsapp/status").then((w) => { $("waLog").innerHTML = w.log.map((l) => `${esc(l.created_at.slice(5, 16).replace("T", " "))} · ${esc(l.kind)} → ${esc(l.status)} ${l.status === "failed" ? esc(l.detail.slice(0, 80)) : ""}`).join("<br>"); }).catch(() => {});
  badge($("kSarvam"), APP.keys.sarvam); badge($("kGemini"), APP.keys.gemini);
  if (APP.keys.locked) document.querySelectorAll("#sSarvam,#sGemini,#sWaToken,#sWaPhoneId,#sWaTpl").forEach((el) => { el.disabled = true; el.placeholder = "locked on this hosted demo"; });
  $("sListen").checked = APP.keys.gemini_listen; $("sBrowserASR").checked = localStorage.getItem("browserASR") !== "0";
  const sc = parseFloat(localStorage.getItem("scale") || "1");
  document.querySelectorAll(".seg button").forEach((b, i) => b.classList.toggle("on", [1, 1.12, 1.25][i] === sc));
}
async function setLang(k) {
  APP.lang = k; APP.profile.language = k; closeSheet(); applyTexts(); renderBanner(); // instant
  api("/api/profile", { method: "PUT", json: { language: k } }).then((p) => (APP.profile = p)).catch(() => {});
  renderHome();
  if (!$("settings").classList.contains("hidden")) renderSettings();
  if (!$("progress").classList.contains("hidden")) renderProgress();
  if (!$("words").classList.contains("hidden")) renderWords();
  speak(t("hello") + ". " + t("ready"));
}
async function saveProfile() {
  APP.profile = await api("/api/profile", { method: "PUT", json: { name: $("sName").value, exercise_mode: $("sMode").value,
    words_per_session: +$("sCount").value, patience_s: +$("sPatience").value, reminder_time: $("sReminder").value,
    therapist_note: $("sNote").value, loud_target_s: +$("sLoud").value, cue_order: $("sCue").value } });
  applyTexts(); toast("✓ " + t("saved"));
}
async function saveKeys() {
  if (APP.keys.locked) return toast("Keys are locked on this hosted demo.");
  const body = { GEMINI_LISTEN: $("sListen").checked ? "true" : "false" };
  if ($("sSarvam").value) body.SARVAM_API_KEY = $("sSarvam").value;
  if ($("sGemini").value) body.GEMINI_API_KEY = $("sGemini").value;
  if ($("sWaToken").value) body.WHATSAPP_TOKEN = $("sWaToken").value;
  if ($("sWaPhoneId").value) body.WHATSAPP_PHONE_NUMBER_ID = $("sWaPhoneId").value;
  if ($("sWaTpl").value) body.WHATSAPP_REMINDER_TEMPLATE = $("sWaTpl").value;
  APP.keys = await api("/api/settings", { method: "PUT", json: body });
  localStorage.setItem("browserASR", $("sBrowserASR").checked ? "1" : "0");
  $("sSarvam").value = $("sGemini").value = $("sWaToken").value = $("sWaPhoneId").value = $("sWaTpl").value = ""; renderSettings(); renderBanner(); toast("✓ " + t("saved"));
}
async function saveWhatsApp() {
  APP.profile = await api("/api/profile", { method: "PUT", json: { caregiver_phone: $("sCgPhone").value.trim(),
    therapist_phone: $("sThPhone").value.trim(), wa_reminders: $("sWaRem").checked ? 1 : 0, wa_weekly: $("sWaWeek").checked ? 1 : 0,
    wa_report_day: +$("sWaDay").value } });
  toast("✓ " + t("saved"));
}
async function waTest() {
  if (!APP.keys.whatsapp) {
    const num = ($("sCgPhone").value || "").replace(/\D/g, "");
    return window.open(`https://wa.me/${num.length === 10 ? "91" + num : num}?text=${encodeURIComponent("Phir Bolo: " + t("time_practice"))}`, "_blank");
  }
  const r = await api("/api/whatsapp/send", { json: { kind: "test", to: "caregiver" } });
  toast("WhatsApp: " + r.status + (r.detail ? " · " + r.detail : ""), 5000); renderSettings();
}
async function clearSample() { await api("/api/sample/clear", { method: "POST" }); toast("✓"); }
function setSize(s) {
  document.documentElement.style.setProperty("--scale", s); localStorage.setItem("scale", s);
  document.querySelectorAll(".seg button").forEach((b, i) => b.classList.toggle("on", [1, 1.12, 1.25][i] === s));
}

// ------------------------------------------------------------------ consent, reminder, modal
function showConsent() {
  modal(`<div class="done-art" style="width:150px;height:150px">${ART.plan}</div><h2 class="center">Phir Bolo</h2><p style="font-size:1.1rem">${esc(t("disclaimer"))}</p>
    <p class="muted">${esc(t("consent_more"))}</p>
    <button class="btn-primary xl" onclick="giveConsent()">${icon("check", 28)}${esc(t("ok"))}</button>`);
}
async function giveConsent() { APP.profile = await api("/api/profile", { method: "PUT", json: { consent: 1 } }); closeModal(); }

async function checkReminder() {
  const now = new Date(), hhmm = now.toTimeString().slice(0, 5), key = "rem-" + now.toDateString();
  if (hhmm !== APP.profile?.reminder_time || localStorage.getItem(key) || SESSION.active) return;
  localStorage.setItem(key, "1");
  chime();
  if ("Notification" in window && Notification.permission === "granted") new Notification("Phir Bolo", { body: t("time_practice") });
  modal(`<div class="center"><div class="done-art" style="width:150px;height:150px">${ART.plan}</div><h2>${esc(t("time_practice"))}</h2>
    <button class="btn-primary xl" onclick="closeModal();startSession('plan')">${icon("mic", 30)}${esc(t("start"))}</button>
    <button class="btn-secondary xl" onclick="closeModal()">${esc(t("close"))}</button></div>`);
  await speak(t("time_practice"));
  // voice answer: "haan" starts, anything else just waits for a tap
  const r = await recordShort(5); if (!r || !r.heardSpeech) return;
  const fd = new FormData(); fd.append("audio", r.wav, "y.wav"); fd.append("lang", APP.lang); fd.append("browser_transcript", r.browserText || "");
  try { const s = await api("/api/transcribe", { method: "POST", body: fd }); if (s.is_yes) { closeModal(); startSession("plan"); } } catch {}
}
function chime() {
  try { const c = new AudioContext(); [660, 880].forEach((f, i) => { const o = c.createOscillator(), g = c.createGain();
    o.frequency.value = f; g.gain.setValueAtTime(0.2, c.currentTime + i * 0.35); g.gain.exponentialRampToValueAtTime(0.001, c.currentTime + i * 0.35 + 0.6);
    o.connect(g).connect(c.destination); o.start(c.currentTime + i * 0.35); o.stop(c.currentTime + i * 0.35 + 0.6); }); } catch {}
}
function modal(html) { $("modalCard").innerHTML = html; $("modal").classList.remove("hidden"); }
function closeModal() { $("modal").classList.add("hidden"); }
if ("Notification" in window && Notification.permission === "default") document.addEventListener("click", () => Notification.requestPermission(), { once: true });
if ("speechSynthesis" in window) speechSynthesis.getVoices();

boot().catch((e) => { document.body.insertAdjacentHTML("afterbegin", `<div class="banner">Could not reach the server: ${esc(e.message)}</div>`); });
