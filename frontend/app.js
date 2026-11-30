/* Mera Hisaab frontend: mic, spoken replies, cards, history, reminder.
   All parsing and money maths happen on the server (backend/app). This file only shows and speaks. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);

  // ---------- small storage helpers (may be blocked in private windows) ----------
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* ignore */ } },
  };
  function uuid() {
    if (crypto.randomUUID) return crypto.randomUUID();
    return "d-" + Math.random().toString(36).slice(2) + Date.now().toString(36);
  }
  let deviceId = store.get("deviceId", null);
  if (!deviceId) { deviceId = uuid(); store.set("deviceId", deviceId); }

  const todayISO = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  };
  const rupee = (n) => "₹" + Number(n || 0).toLocaleString("en-IN");

  // ---------- API ----------
  async function api(path, opts = {}) {
    const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }
  async function turn(body) {
    return api("/api/turn", { method: "POST",
      body: JSON.stringify({ device_id: deviceId, today: todayISO(), text: "", alternatives: [], source: "voice", action: null, fields: null, ...body }) });
  }

  // ---------- speech output ----------
  const synth = window.speechSynthesis;
  let voices = [];
  function loadVoices() { voices = synth ? synth.getVoices() : []; showVoiceInfo(); }
  // Most natural Hindi voice first (#42): Edge "Natural" neural voices, then Google's, then any hi-IN, then any hi*
  const hindiVoice = () => {
    const hi = voices.filter((v) => v.lang && v.lang.replace("_", "-").toLowerCase().startsWith("hi"));
    return hi.find((v) => /natural/i.test(v.name)) || hi.find((v) => /google/i.test(v.name))
      || hi.find((v) => v.lang.replace("_", "-") === "hi-IN") || hi[0];
  };
  const indianEnVoice = () => voices.find((v) => v.lang === "en-IN");
  function showVoiceInfo() {
    const el = $("voiceInfo"); if (!el) return;
    if (!synth) { el.textContent = "Is browser mein bolne wali awaaz nahi hai. Jawab sirf screen par dikhega."; return; }
    const hv = hindiVoice();
    el.textContent = hv ? `Hindi awaaz: ${hv.name}` : "Hindi awaaz nahi mili. Jawab Hinglish mein bola jayega aur screen par dikhega.";
  }
  if (synth) { loadVoices(); synth.onvoiceschanged = loadVoices; } else showVoiceInfo();
  // Numbers are spoken as Hindi words ("aath sau", not "eight hundred"). Display text is unchanged.
  const NUM_HI = "एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानबे बानबे तिरानबे चौरानबे पंचानबे छियानबे सत्तानबे अट्ठानबे निन्यानबे".split(" ");
  const NUM_RO = "ek do teen chaar paanch chhah saat aath nau das gyaarah baarah terah chaudah pandrah solah satrah athaarah unnees bees ikkees baaees teyees chaubees pachchees chhabbees sattaaees atthaaees untees tees iktees battees taintees chauntees paintees chhattees saintees adtees untaalees chaalees iktaalees bayaalees taintaalees chavaalees paintaalees chhiyaalees saintaalees adtaalees unchaas pachaas ikyaavan baavan tirpan chauvan pachpan chhappan sattaavan atthaavan unsath saath iksath baasath tirsath chaunsath painsath chhiyaasath sadsath adsath unhattar sattar ikhattar bahattar tihattar chauhattar pachhattar chhihattar satattar athattar unyaasi assi ikyaasi bayaasi tiraasi chauraasi pachaasi chhiyaasi sattaasi atthaasi navaasi nabbe ikyaanve baanve tiraanve chauraanve pachaanve chhiyaanve sattaanve atthaanve ninyaanve".split(" ");
  function numWords(n, hindi) {
    const w = hindi ? NUM_HI : NUM_RO;
    const U = hindi ? { sau: "सौ", hazaar: "हज़ार", lakh: "लाख", crore: "करोड़", zero: "शून्य", minus: "माइनस" }
                    : { sau: "sau", hazaar: "hazaar", lakh: "laakh", crore: "karod", zero: "shunya", minus: "minus" };
    if (n === 0) return U.zero;
    if (n < 0) return U.minus + " " + numWords(-n, hindi);
    const out = [];
    const take = (div, unit) => { const q = Math.floor(n / div); if (q) { out.push(numWords(q, hindi), unit); n %= div; } };
    take(10000000, U.crore); take(100000, U.lakh); take(1000, U.hazaar);
    if (n >= 100) { out.push(w[Math.floor(n / 100) - 1], U.sau); n %= 100; }
    if (n) out.push(w[n - 1]);
    return out.join(" ");
  }
  function speakable(text, hindi) {
    return String(text || "").replace(/[०-९]/g, (d) => "०१२३४५६७८९".indexOf(d))
      .replace(/(\d),(?=\d{2,3}\b)/g, "$1")
      .replace(/-?\d+/g, (m) => (m.length > 9 ? m : " " + numWords(parseInt(m, 10), hindi) + " "));
  }

  // Split a reply into sentences with no punctuation, so no voice reads out "comma" or
  // "question mark". Each sentence is its own utterance; the gap between them is the pause.
  function phrases(text) {
    return String(text || "")
      .replace(/[()"“”'‘’]/g, " ")
      .replace(/₹\s*/g, "")
      .replace(/[,;:]+/g, " ")
      .split(/[.?!।\n]+/)
      .map((p) => p.replace(/\s+/g, " ").trim())
      .filter((p) => p && /[\p{L}\p{N}]/u.test(p));
  }
  function speak(resp) {
    return new Promise((resolve) => {
      if (!synth || !resp) return resolve();
      synth.cancel();
      const hv = hindiVoice();
      const parts = phrases(speakable(hv ? resp.say : resp.show, !!hv));
      if (!parts.length) return resolve();
      let done = false;
      const finish = () => { if (!done) { done = true; setMic("idle"); resolve(); } };
      parts.forEach((p, i) => {
        const u = new SpeechSynthesisUtterance(p);
        if (hv) { u.voice = hv; u.lang = "hi-IN"; } else { const ev = indianEnVoice(); if (ev) u.voice = ev; u.lang = "en-IN"; }
        u.rate = 0.95;
        if (i === parts.length - 1) { u.onend = finish; u.onerror = finish; }
        synth.speak(u);
      });
      setMic("speaking");
      // safety: some browsers never fire onend
      setTimeout(finish, Math.min(45000, 2500 + parts.join(" ").length * 90 + parts.length * 400));
    });
  }

  // ---------- speech input ----------
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, listening = false, gotResult = false, lastTyped = "";
  function setMic(state) {
    const m = $("mic");
    m.classList.toggle("listening", state === "listening");
    m.classList.toggle("speaking", state === "speaking");
    $("status").textContent = state === "listening" ? "Sun raha hoon… boliye"
      : state === "speaking" ? "Bol raha hoon…" : state === "busy" ? "Soch raha hoon…" : "Mic dabaiye aur boliye";
  }
  function startListening() {
    if (!SR) { showLocalError("Is browser mein voice nahi chalti. Chrome use karein, ya neeche type karein / form bhariye.", true); return; }
    if (location.protocol !== "https:" && !["localhost", "127.0.0.1"].includes(location.hostname)) {
      showLocalError("Mic sirf https ya localhost par chalta hai. Neeche type kar sakte hain.", true); return;
    }
    if (synth) synth.cancel();             // never listen while speaking
    if (listening) { rec.stop(); return; }
    rec = new SR();
    rec.lang = $("lang").value;
    rec.interimResults = true;
    rec.maxAlternatives = 3;
    rec.continuous = false;
    gotResult = false;
    rec.onstart = () => { listening = true; setMic("listening"); $("transcript").textContent = ""; };
    rec.onresult = (ev) => {
      let interim = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const res = ev.results[i];
        if (res.isFinal) {
          gotResult = true;
          const alts = Array.from(res).map((a) => a.transcript.trim());
          $("transcript").textContent = "“" + alts[0] + "”";
          sendText(alts[0], alts.slice(1), "voice");
        } else interim += res[0].transcript;
      }
      if (interim) $("transcript").textContent = interim + "…";
    };
    rec.onerror = (ev) => {
      listening = false; setMic("idle");
      // a blocked mic or no network is not a speech failure: stop onend from sending "fail"
      if (["not-allowed", "service-not-allowed", "network"].includes(ev.error)) gotResult = true;
      if (ev.error === "not-allowed" || ev.error === "service-not-allowed") {
        showLocalError("Mic ki permission band hai. Address bar mein 🔒 dabakar Microphone 'Allow' karein, ya type karein.", true);
      } else if (ev.error === "network") {
        showLocalError("Voice ke liye internet chahiye. Network nahi mila. Type karke bhej sakte hain.", true);
      } else if (ev.error === "no-speech" || ev.error === "audio-capture") {
        gotResult = true; turn({ action: "fail", source: "voice" }).then(render).catch(netError);
      }
    };
    rec.onend = () => {
      listening = false; setMic("idle");
      if (!gotResult) { gotResult = true; turn({ action: "fail", source: "voice" }).then(render).catch(netError); }
    };
    try { rec.start(); } catch (e) { /* already started */ }
  }

  // ---------- rendering ----------
  let lastResp = null;
  const SHIFT = { full: "Poora din", half: "Aadha din" };
  function card(k, v, cls = "") { return `<div class="card ${cls}"><span class="k">${k}</span><span class="v">${v}</span></div>`; }
  function esc(s) { return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
  function fmtDate(iso) {
    if (!iso) return "";
    if (iso === todayISO()) return "Aaj";
    const d = new Date(iso + "T00:00:00");
    return d.toLocaleDateString("en-IN", { day: "numeric", month: "short", weekday: "short" });
  }

  function render(r) {
    lastResp = r;
    const box = $("reply");
    box.hidden = false;
    box.className = "reply " + r.state;
    $("replyText").textContent = r.show;
    const d = r.draft, s = r.summary;
    let html = "";
    if (d && ["confirm", "need_field", "choose", "saved", "error"].includes(r.state)) {
      const miss = (f) => (r.missing === f ? "missing" : "");
      html += card("Thekedar", esc(d.contractor || "?"), miss("contractor"));
      html += card("Date", esc(fmtDate(d.date)) + (d.added_later ? '<span class="chip">Baad mein joda</span>' : ""));
      if (d.kind === "work") {
        html += card("Site", esc(d.site || "—"));
        html += card("Shift", esc(SHIFT[d.shift] || "?"), miss("shift"));
        // on read-back the rate and kharchi move into the receipt below
        if (!(r.state === "confirm" && s)) {
          html += card("Dihadi (rate)", d.rate ? rupee(d.rate) : "?", "money " + miss("rate"));
          html += card("Kharchi", rupee(d.advance), "money");
        }
      } else {
        html += card("Mile", d.amount ? rupee(d.amount) : "?", "big " + miss("amount"));
      }
    }
    if (s && (r.state === "confirm" || r.state === "saved" || r.state === "answer")) {
      if (r.state === "confirm" && d && d.kind === "work") {
        // all three numbers come from the server; the frontend only lays them out
        html += `<div class="receipt card big" aria-label="Hisaab">
          <div class="ln"><span>Kamaaye (${esc(SHIFT[d.shift] || "")}, rate ${rupee(d.rate)})</span><b>${rupee(s.earned)}</b></div>
          <div class="ln"><span>− Kharchi</span><b>${rupee(d.advance)}</b></div>
          <hr><div class="ln total"><span>Baaki</span><b>${rupee(s.balance)}</b></div></div>`;
      } else if (r.state !== "confirm") {
        html += card((s.contractor ? esc(s.contractor) + " se " : "") + "kul baaki", rupee(s.balance), "big due");
        html += card("Kamaaye", rupee(s.earned), "money");
        html += card("Kharchi + mile", rupee(s.advances + s.payments), "money");
      }
    }
    $("cards").innerHTML = html;
    $("notConfirmed").hidden = !(d || s);

    $("rows").innerHTML = (r.rows || []).map((row) => {
      if (row.kind === "total") return `<div class="row"><span>${esc(row.contractor)}</span><span class="bal due">${rupee(row.balance)}</span></div>`;
      const what = row.kind === "work"
        ? `${SHIFT[row.shift] || ""} · ${rupee(row.earned)}${row.advance ? " · kharchi " + rupee(row.advance) : ""}`
        : `Mile ${rupee(row.payment)}`;
      return `<div class="row"><span>${esc(fmtDate(row.date))}${row.added_later ? '<span class="chip">Baad mein</span>' : ""}</span>
        <span class="bal">${rupee(row.balance)}</span><span class="sub">${esc(what)}${row.site ? " · " + esc(row.site) : ""}</span></div>`;
    }).join("");

    $("choices").innerHTML = "";
    (r.choices || []).forEach((c) => {
      const b = document.createElement("button");
      b.className = "btn"; b.textContent = c.label;
      b.onclick = () => sendText(c.value, [], "typed");
      $("choices").appendChild(b);
    });
    $("btnConfirm").hidden = r.state !== "confirm";
    $("btnEdit").hidden = r.state !== "confirm";
    $("btnCancel").hidden = !(d && ["confirm", "need_field", "choose", "error"].includes(r.state));

    if (r.show_form) { $("formBox").open = true; prefillForm(d); }
    const st = $("stamp");
    st.hidden = r.state !== "saved";
    if (r.state === "saved") { st.classList.remove("thump"); void st.offsetWidth; st.classList.add("thump"); refreshHistory(); hideReminder(); }

    speak(r).then(() => {
      if ($("autoListen").checked && ["confirm", "need_field", "choose"].includes(r.state) && lastSource === "voice") startListening();
    });
  }

  function showLocalError(msg, keepText) {
    render({ state: "error", say: msg, show: msg, draft: lastResp && lastResp.draft, missing: null, choices: [], summary: null, rows: [], show_form: false });
    if (keepText && lastTyped) $("typed").value = lastTyped;
  }
  function netError() {
    const msg = "Server se baat nahi ho payi. Kuch save NAHI hua." + (lastTyped ? " Aapki baat neeche rakhi hai, dobara 'Bhejo' dabaiye." : "");
    if (lastTyped) $("typed").value = lastTyped;
    const r = { state: "error", say: msg, show: msg, draft: null, missing: null, choices: [], summary: null, rows: [], show_form: false };
    lastResp = r; $("reply").hidden = false; $("reply").className = "reply error"; $("replyText").textContent = msg;
    $("cards").innerHTML = ""; $("rows").innerHTML = ""; $("choices").innerHTML = "";
    $("btnConfirm").hidden = true; $("btnEdit").hidden = true; setMic("idle");
  }

  let lastSource = "voice";
  async function sendText(text, alternatives, source) {
    lastTyped = text; lastSource = source;
    setMic("busy");
    try { const r = await turn({ text, alternatives, source }); setMic("idle"); lastTyped = ""; render(r); }
    catch { netError(); }
  }
  async function sendAction(action) {
    lastSource = "typed";
    try { render(await turn({ action })); } catch { netError(); }
  }

  // ---------- history ----------
  async function refreshHistory() {
    let data;
    try { data = await api("/api/entries?device_id=" + encodeURIComponent(deviceId)); } catch { return; }
    const es = data.entries || [];
    $("demoBadge").hidden = !es.some((e) => e.demo);
    $("emptyHistory").hidden = es.length > 0;
    // totals per contractor (from server rows, no maths here beyond display)
    try {
      const st = await api("/api/statement?device_id=" + encodeURIComponent(deviceId));
      const last = {};
      (st.rows || []).forEach((r) => { last[r.contractor] = r.balance; });
      $("totals").innerHTML = Object.entries(last).map(([name, bal]) => card(esc(name) + " se baaki", rupee(bal), "big due")).join("");
    } catch { $("totals").innerHTML = ""; }
    $("entryList").innerHTML = "";
    es.forEach((e) => {
      const li = document.createElement("li");
      li.className = "entry";
      const main = e.kind === "work"
        ? `${esc(e.contractor)} · ${SHIFT[e.shift] || ""}${e.site ? " · " + esc(e.site) : ""}`
        : `${esc(e.contractor)} se paise mile`;
      const amt = e.kind === "work" ? `${rupee(e.earned)}<small>Kamaaye</small>` : `${rupee(e.amount)}<small><span class="chip got">Mile</span></small>`;
      li.innerHTML = `<span class="main">${main}</span><span class="amt ${e.kind === "payment" ? "got" : ""}">${amt}</span>
        <span class="meta">${esc(fmtDate(e.date))}${e.kind === "work" ? ` · rate ${rupee(e.rate)}${e.advance ? " · kharchi " + rupee(e.advance) : ""}` : ""}
        ${e.added_later ? '<span class="chip">Baad mein joda</span>' : ""}${e.demo ? '<span class="chip demo">Demo</span>' : ""}
        <span class="chip">Not confirmed by contractor</span></span>`;
      li.insertAdjacentHTML("afterbegin", `<span class="initial" aria-hidden="true">${esc(Array.from(String(e.contractor || "?").trim())[0] || "?").toUpperCase()}</span>`);
      const del = document.createElement("button");
      const TRASH = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6l1 2h4v2H4V5h4l1-2ZM6 9h12l-1 12H7L6 9Zm4 2v8h1.5v-8H10Zm3.5 0v8H15v-8h-1.5Z"/></svg>';
      del.className = "trash"; del.innerHTML = TRASH; del.setAttribute("aria-label", "Delete");
      let armed = false;
      const disarm = () => { armed = false; del.className = "trash"; del.innerHTML = TRASH; };
      del.onclick = async () => {
        // first tap asks, second tap deletes
        if (!armed) { armed = true; del.className = "trash armed"; del.textContent = "Hataayein?"; setTimeout(disarm, 4000); return; }
        try { await api(`/api/entries/${e.id}?device_id=${encodeURIComponent(deviceId)}`, { method: "DELETE" }); refreshHistory(); }
        catch { del.textContent = "Nahi hua, phir try karein"; }
      };
      li.querySelector(".meta").appendChild(del);
      $("entryList").appendChild(li);
    });
    return es;
  }

  // ---------- tap form ----------
  const tapForm = $("tapForm");
  function syncKind() {
    const pay = tapForm.kind.value === "payment";
    tapForm.querySelectorAll(".work-only").forEach((el) => (el.hidden = pay));
    tapForm.querySelectorAll(".pay-only").forEach((el) => (el.hidden = !pay));
  }
  tapForm.addEventListener("change", syncKind);
  function prefillForm(d) {
    tapForm.date.value = (d && d.date) || todayISO();
    if (!d) return;
    tapForm.kind.value = d.kind || "work"; syncKind();
    if (d.contractor) tapForm.contractor.value = d.contractor;
    if (d.site) tapForm.site.value = d.site;
    if (d.shift) tapForm.shift.value = d.shift;
    if (d.rate) tapForm.rate.value = d.rate;
    if (d.advance) tapForm.advance.value = d.advance;
    if (d.amount) tapForm.amount.value = d.amount;
  }
  tapForm.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const f = Object.fromEntries(new FormData(tapForm).entries());
    lastSource = "typed";
    try { render(await turn({ source: "tap", fields: f })); } catch { netError(); }
  });
  tapForm.date.value = todayISO();

  // ---------- samples ----------
  const SAMPLES = [
    "Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, aath sau dihadi, do sau kharchi mila",
    "Nahi, kharchi teen sau tha",
    "Sahi hai",
    "Kal bhi Raju ke yahan kaam kiya tha",
    "Raju ne hazaar rupaye diye",
    "Raju se kitna baaki hai?",
    "Raju ka poora hisaab sunao",
    "Kitne din kaam kiya?",
    "आज मोहन के साथ आधा दिन काम किया, सात सौ दिहाड़ी",
    "Today I worked full day with Shyam at DLF Phase 2, rate 900",
  ];
  SAMPLES.forEach((t) => {
    const b = document.createElement("button");
    b.className = "sample"; b.type = "button"; b.textContent = t;
    b.onclick = () => sendText(t, [], "typed");
    $("sampleList").appendChild(b);
  });

  // ---------- reminder ----------
  const rem = store.get("reminder", { on: false, time: "19:00", lastDay: null });
  $("remOn").checked = rem.on; $("remTime").value = rem.time;
  function saveRem() { rem.on = $("remOn").checked; rem.time = $("remTime").value || "19:00"; store.set("reminder", rem); remStatus(); }
  function remStatus() {
    const perm = "Notification" in window ? Notification.permission : "unsupported";
    $("remStatus").textContent = !rem.on ? "Reminder band hai."
      : perm === "granted" ? `Roz ${rem.time} baje yaad dilayega (agar aaj ki entry nahi hai).`
      : perm === "denied" ? `Notification ki permission band hai. Sirf app khulne par banner dikhega.`
      : `Roz ${rem.time} ke baad app kholne par banner dikhega.`;
  }
  $("remOn").addEventListener("change", async () => {
    if ($("remOn").checked && "Notification" in window && Notification.permission === "default") {
      try { await Notification.requestPermission(); } catch { /* ignore */ }
    }
    saveRem();
  });
  $("remTime").addEventListener("change", saveRem);
  function hideReminder() { $("reminderBanner").hidden = true; }
  $("dismissReminder").onclick = () => { rem.lastDay = todayISO(); store.set("reminder", rem); hideReminder(); };
  async function checkReminder() {
    if (!rem.on || rem.lastDay === todayISO()) return;
    const now = new Date();
    const [h, m] = rem.time.split(":").map(Number);
    if (now.getHours() * 60 + now.getMinutes() < h * 60 + m) return;
    let es = [];
    try { es = (await api("/api/entries?device_id=" + encodeURIComponent(deviceId))).entries || []; } catch { return; }
    if (es.some((e) => e.kind === "work" && e.date === todayISO() && !e.demo)) return;
    $("reminderBanner").hidden = false;
    rem.lastDay = todayISO(); store.set("reminder", rem);
    const msg = "Aaj ka hisaab likhna hai? Mic dabaiye aur boliye.";
    if ("Notification" in window && Notification.permission === "granted") {
      try {
        const reg = navigator.serviceWorker && (await navigator.serviceWorker.getRegistration());
        if (reg) reg.showNotification("Mera Hisaab", { body: msg, tag: "daily" });
        else new Notification("Mera Hisaab", { body: msg });
      } catch { /* banner is enough */ }
    }
  }
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
  setInterval(checkReminder, 60 * 1000);
  remStatus();

  // ---------- wiring ----------
  $("mic").onclick = () => { lastSource = "voice"; startListening(); };
  $("btnConfirm").onclick = () => sendAction("confirm");
  $("btnCancel").onclick = () => sendAction("cancel");
  // "Badlo": say the change into the mic, or fix it in the form (opened and filled with this entry)
  $("btnEdit").onclick = () => {
    if (synth) synth.cancel();
    prefillForm(lastResp && lastResp.draft);
    $("formBox").open = true;
    $("formBox").scrollIntoView({ block: "start" });
    setTimeout(() => { $("status").textContent = "Mic dabakar boliye kya badalna hai, ya form mein badlein"; }, 300);
  };
  $("btnRepeat").onclick = () => { if (lastResp) { lastSource = "typed"; speak(lastResp); } };
  $("typeForm").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const t = $("typed").value.trim(); if (!t) return;
    $("typed").value = ""; $("transcript").textContent = "“" + t + "”";
    sendText(t, [], "typed");
  });
  $("lang").value = store.get("lang", "hi-IN");
  $("lang").onchange = () => store.set("lang", $("lang").value);
  $("autoListen").checked = store.get("autoListen", true);
  $("autoListen").onchange = () => store.set("autoListen", $("autoListen").checked);
  $("demoSeed").onclick = async () => { try { await api("/api/demo/seed", { method: "POST", body: JSON.stringify({ device_id: deviceId, today: todayISO() }) }); refreshHistory(); } catch { netError(); } };
  $("demoClear").onclick = async () => { try { await api("/api/demo/clear", { method: "POST", body: JSON.stringify({ device_id: deviceId }) }); refreshHistory(); } catch { netError(); } };

  document.querySelectorAll(".tab").forEach((t) => (t.onclick = () => {
    document.querySelectorAll(".tab").forEach((x) => { x.classList.toggle("active", x === t); x.setAttribute("aria-selected", x === t); });
    ["talk", "history", "settings"].forEach((n) => ($("tab-" + n).hidden = n !== t.dataset.tab));
    if (t.dataset.tab === "history") refreshHistory();
  }));

  if (!SR) $("status").textContent = "Voice is browser mein nahi chalti (Chrome try karein). Type ya form use karein.";
  refreshHistory().then(checkReminder);
})();
