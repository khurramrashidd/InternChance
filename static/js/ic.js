/* InternChance front end: tool forms, saved work (browser or account), tracker, speech, timer, sharing. */
(function () {
  "use strict";
  var PD = window.PD, U = window.PDUI, $ = U.$, $$ = U.$$, t = PD.i18n, esc = U.esc;
  var KEY = PD.signedIn ? "ic_ws_" + PD.uid : "ic_ws";
  var LISTS = ["apps", "goals", "log", "deadlines", "scores", "days"];
  var icon = "&#10003;";
  function today() { var d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }
  function uid() { return Math.random().toString(36).slice(2, 10); }
  function json(id) { var e = document.getElementById(id); try { return e ? JSON.parse(e.textContent) : {}; } catch (x) { return {}; } }

  /* ---------------- saved work */
  function blank() { var w = { profile: {}, updated: "" }; LISTS.forEach(function (k) { w[k] = []; }); return w; }
  function shape(w) { var b = blank(); w = w || {}; LISTS.forEach(function (k) { if (Array.isArray(w[k])) b[k] = w[k]; }); b.profile = w.profile || {}; b.updated = w.updated || ""; return b; }
  var ws = shape(U.store(KEY)), pushTimer;
  function push() {
    if (!PD.signedIn) return Promise.resolve();
    return U.postJSON("/me/workspace", ws).then(function (r) { if (!r.ok) U.toast(r.j.error || t.fail); }).catch(function () { U.toast(t.fail); });
  }
  function save() {
    ws.updated = new Date().toISOString(); U.store(KEY, ws);
    if (PD.signedIn) { clearTimeout(pushTimer); pushTimer = setTimeout(push, 900); }
    draw();
  }
  function merge(a, b) { /* used once, when browser-only work joins an account */
    var out = shape(a), m = shape(b);
    LISTS.forEach(function (k) {
      var id = function (x) { return x.id || x.date + (x.stream || ""); }, have = {};
      out[k].forEach(function (x) { have[id(x)] = 1; });
      out[k] = out[k].concat(m[k].filter(function (x) { return !have[id(x)]; }));
    });
    out.profile = Object.assign({}, m.profile, out.profile);
    return out;
  }
  function load() {
    if (!PD.signedIn) return;
    fetch("/me/workspace", { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (j) {
      if (!j.ok) return;
      var server = shape(j.ws), guest = U.store("ic_ws");
      if ((server.updated || "") >= (ws.updated || "")) ws = server;
      if (guest && LISTS.some(function (k) { return (guest[k] || []).length; }) || (guest && guest.profile && guest.profile.cgpa && !ws.profile.cgpa)) { ws = merge(ws, guest); U.store("ic_ws", null); save(); }
      U.store(KEY, ws); draw(); fillForms();
    }).catch(function () { /* offline: the browser copy is shown */ });
  }
  window.addEventListener("pagehide", function () {
    if (PD.signedIn && pushTimer && U.store(KEY)) fetch("/me/workspace", { method: "POST", keepalive: true, credentials: "same-origin", headers: { "Content-Type": "application/json", "X-CSRF": PD.csrf }, body: JSON.stringify(ws) }).catch(function () {});
  });
  $$("[data-logout]").forEach(function (f) { f.addEventListener("submit", function (e) { if (e.defaultPrevented) return; clearTimeout(pushTimer); pushTimer = 0; U.store(KEY, null); }); });

  /* ---------------- fill forms from the saved profile */
  function fillForms() {
    var form = $("#score-form");
    if (form) { Object.keys(ws.profile).forEach(function (k) { var el = form.elements[k]; if (el && ws.profile[k] !== "" && ws.profile[k] != null) el.value = ws.profile[k]; }); streamLabels(); }
    $$("[data-fill]").forEach(function (el) { var v = ws.profile[el.dataset.fill]; if (v && !el.dataset.touched) el.value = v; });
    var box = $("[data-outcome-fields]");
    if (box) {
      box.innerHTML = Object.keys(ws.profile).filter(function (k) { return k !== "skills" && k !== "role"; }).map(function (k) { return '<input type="hidden" name="' + esc(k) + '" value="' + esc(ws.profile[k]).replace(/"/g, "&quot;") + '">'; }).join("");
      $("[data-outcome-shown]").textContent = ws.profile.cgpa ? Object.keys(ws.profile).filter(function (k) { return k !== "skills" && k !== "role" && ws.profile[k] !== ""; }).map(function (k) { return k + ": " + ws.profile[k]; }).join(" · ") : t.fillFirst;
    }
  }
  document.addEventListener("input", function (e) { if (e.target.dataset && e.target.dataset.fill) e.target.dataset.touched = "1"; });
  var streams = json("stream-labels");
  function streamLabels() {
    var sel = $("[data-stream]"); if (!sel) return; var s = streams[sel.value] || {};
    $$("[data-label]").forEach(function (el) { el.textContent = s[el.dataset.label] || ""; });
    $$("[data-only]").forEach(function (el) { var on = el.dataset.only === sel.value; el.hidden = !on; $("input", el).disabled = !on; });
    $$("[data-not]").forEach(function (el) { var on = el.dataset.not !== sel.value; el.hidden = !on; $("input", el).disabled = !on; });
  }
  if ($("[data-stream]")) $("[data-stream]").addEventListener("change", streamLabels);
  function useProfile(p, go) {
    ws.profile = Object.assign({}, ws.profile, p);
    if (p.dsa_solved != null) delete ws.profile.level;
    save(); U.toast(t.filled); if (go) { var leave = function () { location.href = go; }; clearTimeout(pushTimer); pushTimer = 0; push().then(leave, leave); }
  }

  /* ---------------- every tool form */
  var last = {};
  function send(name, data) {
    data.append("csrf", PD.csrf);
    return fetch("/do/" + name, { method: "POST", credentials: "same-origin", headers: { "X-CSRF": PD.csrf }, body: data })
      .then(function (r) { return r.json(); }, function () { return { ok: false, error: t.fail }; }).catch(function () { return { ok: false, error: t.fail }; });
  }
  function run(form, name, out) {
    var err = $("[data-err]", form), btn = $("button[type=submit]", form), label = btn && $("span", btn), old = label && label.textContent, data = new FormData(form);
    if (form.classList.contains("busy")) return;
    form.classList.add("busy"); if (label) label.textContent = t.working; err.hidden = true;
    send(name, data).then(function (j) {
      form.classList.remove("busy"); if (label) label.textContent = old;
      if (!j.ok) { err.textContent = j.error || t.fail; err.hidden = false; return; }
      last[name] = j; out.innerHTML = j.html; ready(out); after(name, j, form);
      if (name !== "more") (name === "score" && innerWidth > 960 ? form : out).scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }
  document.addEventListener("submit", function (e) {
    var f = e.target.closest("[data-tool]"); if (!f) return; e.preventDefault();
    if (!f.checkValidity()) { f.reportValidity(); return; }
    run(f, f.dataset.tool, f.nextElementSibling);
  });
  function after(name, j, form) {
    if (name === "score") {
      var p = {}; new FormData(form).forEach(function (v, k) { if (k !== "csrf" && v !== "") p[k] = v; });
      ["role", "skills"].forEach(function (k) { if (ws.profile[k]) p[k] = ws.profile[k]; }); ws.profile = p;
      ws.scores = ws.scores.filter(function (x) { return !(x.date === today() && x.stream === j.stream); }).concat([{ date: today(), chance: j.chance, stream: j.stream }]); save();
    }
    if (name === "roadmap") { ws.profile.role = form.elements.role.value; ws.profile.skills = form.elements.skills.value; save(); }
    if (name === "grade" && (form.id === "daily" || form.id === "mock")) {
      if (form.id === "daily" || !ws.days.some(function (d) { return d.date === today(); })) ws.days = ws.days.filter(function (d) { return d.date !== today(); }).concat([{ date: today(), right: j.right, total: j.total }]);
      save(); stopTimer(); form.hidden = true;
    }
  }

  /* ---------------- buttons inside results */
  function copy(text) {
    var ok = function () { U.toast(t.copied); };
    if (navigator.clipboard && isSecureContext) navigator.clipboard.writeText(text).then(ok); else { var a = document.createElement("textarea"); a.value = text; document.body.appendChild(a); a.select(); document.execCommand("copy"); a.remove(); ok(); }
  }
  function blob(content, type, name) { var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([content], { type: type })); a.download = name; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); }
  function postForm(action, fields) {
    var f = document.createElement("form"); f.method = "post"; f.action = action;
    Object.keys(fields).forEach(function (k) { var i = document.createElement("input"); i.type = "hidden"; i.name = k; i.value = fields[k]; f.appendChild(i); });
    document.body.appendChild(f); f.submit(); f.remove();
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("button, a"); if (!b) return; var d = b.dataset;
    if ("copy" in d) copy(d.copy);
    else if ("copyText" in d) copy($("[data-copy-from]", b.closest(".answer")).innerText.trim());
    else if ("useProfile" in d) { var name = b.closest("[data-out]").dataset.out; useProfile(last[name].profile, d.go); }
    else if ("run" in d) {
      var out = $('[data-out="' + d.run + '"]', b.closest(".card")); b.disabled = true; out.innerHTML = '<p class="muted">' + esc(t.working) + "</p>";
      send(d.run, new FormData($("#score-form"))).then(function (j) { b.disabled = false; out.innerHTML = j.ok ? j.html : '<p class="tool-err">' + esc(j.error || t.fail) + "</p>"; });
    }
    else if ("report" in d) { var p = { csrf: PD.csrf, role: ws.profile.role || "", skills: ws.profile.skills || "" }; new FormData($("#score-form")).forEach(function (v, k) { p[k] = v; }); postForm("/report.pdf", p); }
    else if ("shareImage" in d) {
      fetch(d.shareImage).then(function (r) { return r.blob(); }).then(function (x) {
        var file = new File([x], "InternChance-score.png", { type: "image/png" });
        if (navigator.canShare && navigator.canShare({ files: [file] })) return navigator.share({ files: [file], text: d.shareText });
        blob(x, "image/png", "InternChance-score.png"); copy(d.shareText);
      }).catch(function (x) { if (x && x.name !== "AbortError") U.toast(t.fail); });
    }
    else if ("weak" in d) { var f = $('[data-tool="rewrite"]'); f.elements.lines.value = d.weak; f.scrollIntoView({ behavior: "smooth" }); }
    else if ("csv" in d) blob("\ufeff" + last.campus.csv, "text/csv", "InternChance-class-scores.csv");
    else if ("addDeadline" in d) { if (!ws.deadlines.some(function (x) { return x.title === d.title; })) ws.deadlines.push({ id: uid(), title: d.title, date: d.date, url: d.url }); save(); U.toast(t.saved); }
    else if ("mark" in d) mark(b.closest("[data-answer-box]"), b);
    else if ("mic" in d) listen(b);
    else if ("chatQ" in d) { $("[data-chat-form] textarea").value = b.textContent; $("[data-chat-form]").requestSubmit(); }
    else if ("timerStart" in d) startTimer(b);
    else if ("keepClear" in d) { var k = $("[data-keep]"); U.store(k.dataset.keep, null); k.reset(); }
  });

  /* ---------------- what-if sliders */
  var DSA = { 1: "0-49", 2: "50+", 3: "150+", 4: "300+", 5: "500+" }, whatTimer;
  function showSliders(box) { $$(".slider", box).forEach(function (s) { var i = $("input", s); $("output", s).textContent = "dsa" in i.dataset ? DSA[i.value] : i.value; }); }
  document.addEventListener("input", function (e) {
    var box = e.target.closest && e.target.closest("[data-whatif]"); if (!box) return; showSliders(box); clearTimeout(whatTimer);
    whatTimer = setTimeout(function () {
      var data = new FormData($("#score-form")); data.delete("dsa_solved"); $$("input", box).forEach(function (i) { data.set(i.name, i.value); });
      send("whatif", data).then(function (j) { if (j.ok) $("[data-whatif-out]", box).textContent = j.chance + "% · " + j.band; });
    }, 180);
  });

  /* ---------------- speaking and marking */
  var Rec = window.SpeechRecognition || window.webkitSpeechRecognition, live = null;
  function listen(b) {
    if (live) { live.stop(); return; }
    var box = b.closest("[data-answer-box]"), area = $("[data-a]", box), label = $("span", b), old = label.textContent, start = area.value ? area.value + " " : "", t0 = Date.now(), r = new Rec();
    r.lang = b.dataset.micLang || PD.speech; r.continuous = true; r.interimResults = true;
    r.onresult = function (ev) { var s = ""; for (var i = 0; i < ev.results.length; i++) s += ev.results[i][0].transcript + " "; area.value = (start + s).trim(); count(area); };
    r.onerror = function (ev) { if (ev.error !== "no-speech" && ev.error !== "aborted") U.toast(t.noMic); };
    r.onend = function () { live = null; b.classList.remove("listening"); label.textContent = old; box.dataset.seconds = String((+box.dataset.seconds || 0) + (Date.now() - t0) / 1000); };
    try { r.start(); live = r; b.classList.add("listening"); label.textContent = t.stop; } catch (x) { U.toast(t.noMic); }
  }
  function count(area) { var c = $("[data-count]", area.closest("[data-answer-box]")); if (c) c.textContent = (area.value.match(/\S+/g) || []).length + " " + t.words; }
  document.addEventListener("input", function (e) { if (e.target.matches && e.target.matches("[data-a]")) { count(e.target); if (!live) e.target.closest("[data-answer-box]").dataset.seconds = "0"; } });
  function mark(box, b) {
    if (live) live.stop();
    var data = new FormData(), out = $("[data-mark-out]", box); b.disabled = true; out.innerHTML = '<p class="muted">' + esc(t.working) + "</p>";
    setTimeout(function () {
      data.append("question", $("[data-q]", box).textContent); data.append("answer", $("[data-a]", box).value); data.append("seconds", box.dataset.seconds || 0);
      send("mark", data).then(function (j) {
        b.disabled = false; out.innerHTML = j.ok ? j.html : '<p class="tool-err">' + esc(j.error || t.fail) + "</p>"; if (!j.ok || j.score == null) return;
        box.dataset.mark = j.score; var avg = $("[data-interview-avg]"); if (!avg || !avg.parentNode.contains(box)) return;
        var all = $$("[data-mark]", avg.parentNode).map(function (x) { return +x.dataset.mark; }).filter(function (x) { return x > 0; }); if (!all.length) return;
        avg.hidden = false; avg.textContent = t.average + ": " + Math.round(all.reduce(function (a, c) { return a + c; }, 0) / all.length) + "/100 (" + all.length + ")";
      });
    }, 250);
  }

  /* ---------------- chat */
  var cf = $("[data-chat-form]"), hist = [];
  if (cf) cf.addEventListener("submit", function (e) {
    e.preventDefault(); var log = $("[data-chat-log]"), area = $("textarea", cf), msg = area.value.trim(); if (!msg || cf.classList.contains("busy")) return;
    if (live) live.stop();
    var me = document.createElement("div"), bot = document.createElement("div"); me.className = "msg msg-you"; me.dir = "auto"; me.textContent = msg; bot.className = "msg msg-bot typing"; bot.dir = "auto"; log.append(me, bot); area.value = ""; cf.classList.add("busy"); bot.scrollIntoView({ block: "nearest" });
    U.postJSON("/do/chat", { message: msg, history: hist }).then(function (r) {
      bot.classList.remove("typing"); cf.classList.remove("busy"); if (!r.ok) { bot.textContent = r.j.error || t.fail; return; }
      bot.innerHTML = r.j.html + (r.j.crisis ? '<p><a class="btn btn-small" href="tel:14416">14416</a> <a class="btn btn-small btn-ghost" href="tel:112">112</a></p>' : '<p class="msg-meta">' + esc(r.j.by) + "</p>");
      hist.push({ who: "you", text: msg }, { who: "bot", text: r.j.text }); hist = hist.slice(-6); bot.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }).catch(function () { bot.classList.remove("typing"); cf.classList.remove("busy"); bot.textContent = t.fail; });
  });

  /* ---------------- mock test timer */
  var tick = null;
  function stopTimer() { clearInterval(tick); tick = null; }
  function startTimer(b) {
    var bar = $("[data-timer]"), end = Date.now() + bar.dataset.timer * 1000, form = $("#mock"); $("[data-timer-body]").hidden = false; b.hidden = true;
    tick = setInterval(function () {
      var s = Math.max(0, Math.round((end - Date.now()) / 1000)); $("b", bar).textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); bar.classList.toggle("low", s < 60);
      if (!s) { stopTimer(); U.toast(t.timeUp); form.requestSubmit(); }
    }, 500);
  }

  /* ---------------- tracker */
  function streak() { var have = {}, n = 0, d = new Date(today() + "T00:00:00Z"); ws.days.forEach(function (x) { have[x.date] = 1; }); if (!have[today()]) d.setUTCDate(d.getUTCDate() - 1); while (have[d.toISOString().slice(0, 10)]) { n++; d.setUTCDate(d.getUTCDate() - 1); } return n; }
  function week() { var d = new Date(today() + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7); return d.toISOString().slice(0, 10); }
  var LOGS = { dsa: "dsa_solved", project: "projects", event: "events", cert: "certs" };
  $$("[data-add]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      e.preventDefault(); var kind = f.dataset.add, row = { id: uid() }; new FormData(f).forEach(function (v, k) { if (v !== "") row[k] = v; });
      if (kind === "goals") { row.done = 0; row.target = +row.target || 1; row.week = week(); }
      if (kind === "log") { row.date = today(); row.count = Math.max(1, +row.count || 1); bump(row.kind, row.count); }
      if (kind === "apps") row.date = today();
      ws[kind].push(row); f.reset(); save();
    });
  });
  function bump(kind, n) { var k = LOGS[kind]; if (k === "dsa_solved" && ws.profile.stream && ws.profile.stream !== "tech") return; ws.profile[k] = Math.max(0, (+ws.profile[k] || 0) + n); }
  function remove(b) { return '<button class="linklike" type="button" data-del="' + b[0] + '" data-id="' + esc(b[1]) + '">' + esc(t.remove) + "</button>"; }
  function safeUrl(u) { return /^https?:\/\//i.test(u || "") ? u : ""; }
  function days(d) { return Math.round((new Date(d) - new Date(today())) / 86400000); }
  function due(d) { var n = days(d); return esc(d) + " (" + (n < 0 ? t.late : n + " " + esc(t.daysLeft)) + ")"; }
  function chart(rows) {
    var W = 720, H = 220, L = 40, B = 28, T = 12, R = 50, x = function (i) { return L + i * (W - L - R) / (rows.length - 1); }, y = function (v) { return T + (100 - v) * (H - T - B) / 100; }, s = "";
    [0, 25, 50, 75, 100].forEach(function (v) { s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="var(--border)"/><text x="' + (L - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end" font-size="11" fill="var(--muted)">' + v + "%</text>"; });
    s += '<polyline fill="none" stroke="#257de0" stroke-width="2" points="' + rows.map(function (r, i) { return x(i) + "," + y(r.chance); }).join(" ") + '"/>';
    rows.forEach(function (r, i) { s += '<circle cx="' + x(i) + '" cy="' + y(r.chance) + '" r="4.5" fill="#257de0" stroke="var(--card)" stroke-width="2"><title>' + esc(r.date) + ": " + r.chance + "%</title></circle>"; if (i === 0 || i === rows.length - 1) s += '<text x="' + x(i) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="11" fill="var(--muted)">' + esc(r.date.slice(5)) + "</text>"; });
    var z = rows[rows.length - 1]; s += '<text x="' + (x(rows.length - 1) + 9) + '" y="' + (y(z.chance) + 4) + '" font-size="13" font-weight="700" fill="var(--ink)">' + z.chance + "%</text>";
    return '<svg class="line-chart" dir="ltr" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + rows.map(function (r) { return r.date + " " + r.chance + "%"; }).join(", ") + '">' + s + "</svg>";
  }
  function list(sel, rows, fn) { var ul = $(sel); if (ul) ul.innerHTML = rows.length ? rows.map(fn).join("") : '<li class="muted">' + esc(t.empty) + "</li>"; }
  function draw() {
    var st = $("[data-streak]"), n = streak(); if (st) st.textContent = n + " " + t.streak;
    var home = $("[data-home-week]"), z = ws.scores[ws.scores.length - 1];
    if (home && (z || n || ws.apps.length)) { home.hidden = false; $("[data-home-week-body]", home).innerHTML = '<div class="stat-strip">' + [[z ? z.chance + "%" : "-", "/score", "target"], [n, "/practice", "streak"], [ws.apps.length, "/tracker", "apps"]].map(function (r, i) { return "<div><b>" + esc(r[0]) + '</b><a class="on-dark" href="' + r[1] + '">' + esc([home.dataset.a || "Score", t.streak, home.dataset.c || "Tracker"][i]) + "</a></div>"; }).join("") + "</div>"; }
    if (!$("[data-tracker]")) return;
    var K = json("kinds"), S = json("statuses"), is = function (k) { return ws.apps.filter(function (a) { return a.status === k; }).length; };
    $("[data-stats]").innerHTML = [[K.apps, ws.apps.filter(function (a) { return a.status !== "wish"; }).length], [K.interviews, is("interview")], [K.offers, is("offer")], [K.streak, n], [K.score, z ? z.chance + "%" : "-"]].map(function (r) { return '<div class="card stat-box"><b>' + esc(r[1]) + "</b><span>" + esc(r[0]) + "</span></div>"; }).join("");
    var line = z ? ws.scores.filter(function (r) { return r.stream === z.stream; }).slice(-30) : []; if (line.length > 1) $("[data-score-chart]").innerHTML = chart(line);
    $("[data-board]").innerHTML = Object.keys(S).map(function (k) {
      return '<div class="board-col"><h3>' + esc(S[k]) + " (" + is(k) + ")</h3>" + ws.apps.filter(function (a) { return a.status === k; }).map(function (a) {
        var u = safeUrl(a.url); return '<div class="app-card"><b>' + (u ? '<a href="' + esc(u).replace(/"/g, "&quot;") + '" target="_blank" rel="noopener">' + esc(a.company) + "</a>" : esc(a.company)) + "</b><br>" + esc(a.role || "") + (a.next ? '<br><span class="small">' + due(a.next) + "</span>" : "") + (a.note ? '<br><span class="small muted">' + esc(a.note) + "</span>" : "") +
          '<select data-move="' + esc(a.id) + '" aria-label="' + esc(a.company) + '">' + Object.keys(S).map(function (s) { return '<option value="' + s + '"' + (s === k ? " selected" : "") + ">" + esc(S[s]) + "</option>"; }).join("") + "</select>" + remove(["apps", a.id]) + "</div>";
      }).join("") + "</div>";
    }).join("");
    list("[data-goals]", ws.goals.filter(function (g) { return !g.week || g.week === week(); }), function (g) { return "<li><span>" + (g.done >= g.target ? icon + " " : "") + esc(g.text) + "<small>" + (g.done || 0) + "/" + g.target + '</small></span><span class="row"><button class="chipbtn" type="button" data-goal="' + esc(g.id) + '">+1</button>' + remove(["goals", g.id]) + "</span></li>"; });
    list("[data-log]", ws.log.slice(-12).reverse(), function (r) { return "<li><span>" + esc(K[r.kind] || r.kind) + ": " + esc(r.count) + "<small>" + esc(r.date) + "</small></span>" + remove(["log", r.id]) + "</li>"; });
    list("[data-deadlines]", ws.deadlines.slice().sort(function (a, b) { return a.date < b.date ? -1 : 1; }), function (r) { return "<li><span>" + esc(r.title) + "<small>" + due(r.date) + "</small></span>" + remove(["deadlines", r.id]) + "</li>"; });
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-del], [data-goal]"); if (!b) return;
    if (b.dataset.goal) { ws.goals.forEach(function (g) { if (g.id === b.dataset.goal) g.done = Math.min(g.target, (g.done || 0) + 1); }); save(); return; }
    if (!window.confirm(t.confirm)) return; var k = b.dataset.del;
    ws[k] = ws[k].filter(function (r) { if (r.id !== b.dataset.id) return true; if (k === "log") bump(r.kind, -r.count); return false; }); save();
  });
  document.addEventListener("change", function (e) { var id = e.target.dataset && e.target.dataset.move; if (!id) return; ws.apps.forEach(function (a) { if (a.id === id) a.status = e.target.value; }); save(); });
  var ics = $("[data-ics]"); if (ics) ics.addEventListener("submit", function () { ics.elements.rows.value = JSON.stringify(ws.deadlines.concat(ws.apps.filter(function (a) { return a.next; }).map(function (a) { return { title: a.company + (a.role ? ": " + a.role : ""), date: a.next, url: a.url }; }))); });

  /* ---------------- small helpers: YouTube, LinkedIn people search, forms kept in this browser */
  var yt = $("[data-youtube]"); if (yt) yt.addEventListener("submit", function (e) { e.preventDefault(); var q = yt.elements.topic.value.trim(); if (q) window.open("https://www.youtube.com/results?search_query=" + encodeURIComponent(q + " tutorial"), "_blank", "noopener"); });
  var pp = $("[data-people]"); if (pp) pp.addEventListener("submit", function (e) { e.preventDefault(); var q = [pp.elements.company.value, pp.elements.college.value].join(" ").trim(); if (q) window.open("https://www.linkedin.com/search/results/people/?keywords=" + encodeURIComponent(q), "_blank", "noopener"); });
  var keep = $("[data-keep]");
  if (keep) {
    var kept = U.store(keep.dataset.keep) || {}; Object.keys(kept).forEach(function (k) { if (keep.elements[k]) keep.elements[k].value = kept[k]; });
    keep.addEventListener("input", function () { var o = {}; new FormData(keep).forEach(function (v, k) { if (k !== "csrf") o[k] = v; }); U.store(keep.dataset.keep, o); });
  }
  function ready(root) { if (Rec) $$("[data-mic]", root).forEach(function (b) { b.hidden = false; }); $$("[data-whatif]", root).forEach(showSliders); }

  ready(document); draw(); fillForms(); streamLabels(); load();
})();
