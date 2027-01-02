#!/usr/bin/env node
/* opensky for one run, without a person: its model connection through Codex and its own headless runner for mouse, keyboard and pictures.
Answers what it asks with one fixed sentence, starts it again when it ends although there is work left, writes down every action.
Runs in a container that has the display and one socket. /in, /door and /out are the same as for the agents before (loop/record/INTERFACES.md):

/in   job.json  {"take", "task", "model", "reply", "trial": true: end when the same answer in words comes three times running, "again": what it is told instead of the task when it has to go on in a new thread (short runs),
      "one_thread": true: nothing that opensky would pause for ends the thread (short runs, only if asked for)}
/door proxy.sock  the only way out: the billing proxy
/out  clock.json {"t0", "offset"} (other figures after the take has stood still), stop, again-<n>.json  from the supervisor
      ready, state.json, ended-<n>.json (for the supervisor), steps.jsonl (one line per action; the first after a call has the picture and the
      call), events.jsonl, agent-pictures/<sha256>.jpg (every picture the model got), result.json
LOOP_TOKEN  the token for the proxy */
const fs = require("node:fs"), http = require("node:http"), crypto = require("node:crypto"), { setTimeout: sleep } = require("node:timers/promises");
const OUT = "/out", JOB = JSON.parse(fs.readFileSync("/in/job.json")), PORT = 8700, BASE = `http://127.0.0.1:${PORT}/v1`, TOKEN = process.env.LOOP_TOKEN; delete process.env.LOOP_TOKEN;
const HOME = "/tmp/codex"; process.env.CODEX_HOME = HOME; process.env.HOME = "/tmp";
const now = () => Date.now() / 1000, has = (f) => fs.existsSync(`${OUT}/${f}`), put = (f, o) => { fs.writeFileSync(`${OUT}/${f}.tmp`, typeof o === "string" ? o : JSON.stringify(o, null, 1)); fs.renameSync(`${OUT}/${f}.tmp`, `${OUT}/${f}`); };

const log = {
  clock: { t0: now(), offset: 0 }, turns: 0, steps: 0, turn: null, state: { state: "starting", since: now(), turns: 0, step: 0, failed: 0 },
  stamp(real = now()) { try { const s = fs.statSync(`${OUT}/clock.json`).mtimeMs; if (s !== this.read) { this.clock = JSON.parse(fs.readFileSync(`${OUT}/clock.json`)); this.read = s; } } catch {} return { real: +real.toFixed(3), t: new Date((real + this.clock.offset) * 1000).toISOString(), minute: +((real - this.clock.t0) / 60).toFixed(3) }; },
  write(name, row) { fs.appendFileSync(`${OUT}/${name}.jsonl`, JSON.stringify(row).replaceAll(BASE, "the gateway") + "\n"); },
  say(state, more = {}) { this.state = { ...this.state, state, since: now(), turns: this.turns, step: this.steps, ...more }; put("state.json", JSON.stringify(this.state)); },
  event(event, data = {}) { this.write("events", { ...this.stamp(), event, data }); },
  open(pictures) { this.close(); this.turns++; const at = this.stamp(); this.turn = { turn: this.turns, ...at, picture: pictures.at(-1) ?? "", ...(pictures.length > 1 ? { earlier: pictures.slice(0, -1) } : {}), asked: at.t, item: `turn ${this.turns}` }; return this.turn.item; },
  action(row) { this.steps++; const { used, ...head } = this.turn ?? { turn: this.turns, ...this.stamp() }; this.write("steps", { ...head, step: this.steps, ...row }); if (this.turn) { const { turn, real, t, minute, picture } = this.turn; this.turn = { turn, real, t, minute, picture, part_of_turn: true, used: true }; } },
  close(more = {}) { if (this.turn && !this.turn.used) this.write("steps", { ...this.turn, ...more }); this.turn = null; },
};

/* The way out. Each call gets the number of its turn, and every picture in it is kept. A failed call is remembered, so that the runner knows whether the gateway is away. */
let outage = 0, refused = 0, lastFail = "";
const pictures = (o, found = []) => { if (typeof o === "string") { if (o.startsWith("data:image/")) { const b = Buffer.from(o.slice(o.indexOf(",") + 1), "base64"), n = crypto.createHash("sha256").update(b).digest("hex"), f = `${OUT}/agent-pictures/${n}.jpg`; if (!fs.existsSync(f)) fs.writeFileSync(f, b); found.push(n); } } else if (o && typeof o === "object") for (const v of Object.values(o)) pictures(v, found); return found; };
const relay = http.createServer((q, r) => {
  const parts = []; q.on("data", (d) => parts.push(d)); q.on("end", () => {
    const body = Buffer.concat(parts), call = q.method === "POST"; let item = "";
    if (call) { let j = {}; try { j = JSON.parse(body); } catch {} item = log.open(pictures(j)); log.say("asking"); }
    const headers = { ...q.headers, host: "proxy", authorization: `Bearer ${TOKEN}`, ...(call ? { "x-bench-phase": "act", "x-bench-item": item } : {}) };
    const fail = (status, message) => { lastFail = message; const away = status === null || status === 429 || status >= 500; if (away) outage++; else refused++; log.close({ failed: { message: message.slice(0, 300), status, outage: away } }); log.say(away ? "outage" : "acting", { failed: outage + refused }); };
    const up = http.request({ socketPath: "/door/proxy.sock", path: q.url, method: q.method, headers }, (a) => {
      r.writeHead(a.statusCode, a.headers); let head = "", tail = "", whole = false;
      a.on("data", (d) => { if (call && a.statusCode < 400 && (outage || refused)) { outage = refused = 0; log.say("asking", { failed: 0 }); } if (a.statusCode >= 400 && head.length < 400) head += d; tail = (tail + d).slice(-40000); whole ||= /"type":\s*"response\.completed"|\[DONE\]/.test(tail); r.write(d); });
      a.on("end", () => { if (call && a.statusCode >= 400) fail(a.statusCode, `HTTP ${a.statusCode}: ${head}`); else if (call) log.say("acting", { failed: 0 }); r.end(); });      // until the last word has come it is the gateway that is waited for, also when an answer stops in the middle a.on("error", () => { if (call && !whole) fail(null, "the answer broke off"); else if (call) log.say("acting", { failed: 0 }); r.destroy(); });      // Codex hangs up as soon as it has the last event
    });
    up.on("error", (e) => { if (call) fail(null, `no connection: ${e.code}`); r.destroy(); }); r.on("close", () => { if (!r.writableEnded) up.destroy(); }); up.end(body);
  });
});
relay.on("upgrade", (q, s) => { s.end("HTTP/1.1 426 Upgrade Required\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"); });      // Codex tries a web socket first and then goes on without

/* The host-side live search server is reachable only through the same Unix door as the billing proxy. */
function memorySearch(query) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify({ query, task: JOB.take });
    const request = http.request({ socketPath: "/door/proxy.sock", path: "/v1/memory/search", method: "POST", headers: { "content-type": "application/json", "content-length": Buffer.byteLength(body) } }, (response) => {
      const parts = []; response.on("data", (part) => parts.push(part)); response.on("end", () => {
        let result = {}; try { result = JSON.parse(Buffer.concat(parts)); } catch { reject(Error("memory search returned invalid JSON")); return; }
        if (response.statusCode !== 200) { reject(Error(result.error || `memory search HTTP ${response.statusCode}`)); return; }
        resolve(result.context || "");
      });
    });
    request.on("error", reject); request.setTimeout(1800000, () => request.destroy(Error("memory search timed out"))); request.end(body);
  });
}

/* Its own connection through Codex, only with a key for our proxy where it expects a login with ChatGPT. */
const { Subscription, Server } = require("./app/codex"); const { LocalCommands } = require("./app/commands"); const { createRunner, supported } = require("./app/headless/runner"); const { createScreen } = require("./app/headless/capture"); const { linux } = require("./app/linux"); const { languageInstructions } = require("./app/languages");
class WithKey extends Server { async account() { await super.account(); return true; } }

const screen = createScreen(), own = linux();
/* It types one character at a time with xdotool, which sends the key Linefeed for a line break. Editors, mail and address fields ignore that key, so every line break is lost. */
const driver = { ...own, type: (text, ...more) => (text === "\n" ? own.press("enter", more[0]) : own.type(text, ...more)) };
/* `open` starts a program or shows a folder on the computer where opensky runs. Here that is an empty container. So the three programs that stand in the panel are opened by a click on them, and a folder
   by a click on the file manager and its address, where everybody can see it. Other programs of its list are not on this desktop; that ends in its own error. The pointer goes back afterwards:
   opensky stops when it finds it elsewhere, because then a person has taken over. */
const PANEL = { files: 72, browser: 100, chrome: 100, mail: 128 }, FOLDERS = { desktop: "Desktop", documents: "Documents", downloads: "Downloads", pictures: "Pictures", videos: "Videos" };
async function open(name) {
  if (!(name in PANEL || name in FOLDERS)) throw Error(`Could not open ${name}. Is it installed?`);
  const back = await screen.cursor(); await driver.move({ x: PANEL[name] ?? PANEL.files, y: 14 }); await sleep(60); await driver.click(null, "left", 1); await sleep(60); await driver.move(back);
  if (name in FOLDERS) { await sleep(1500); await driver.press("ctrl+l"); await driver.press("ctrl+a"); await driver.type(`${JOB.home ?? "/home/edda"}/${FOLDERS[name]}`); await driver.press("enter"); }
}
/* The app lets the screen come to rest after every action (app/controls/guard.js, `after`: a look every 100 ms, at most about one second, two after opening a program), and its prompt tells
   the model so. Its parts for running without a window only wait 55 and 220 ms. Here they wait as the app does: until two looks are the same. */
const rest = async (limit) => { const until = now() + limit; let a = await screen.frame(); while (now() < until) { await sleep(100); const b = await screen.frame(); if (a === b) return; a = b; } };
const runner = createRunner({ driver, screen, open, delay: (ms) => (ms === 55 ? rest(1) : ms === 220 ? rest(2) : sleep(ms)) });
const px = (s) => (s.x == null ? {} : { x: Math.min(1279, Math.round(s.x * 1.28)), y: Math.min(799, Math.round(s.y * 0.8)) });
const asAction = (s) => ({ type: { press: "key" }[s.action] ?? s.action, ...px(s), ...(s.action === "press" ? { keys: s.text } : s.text != null ? { text: s.text } : {}), ...(s.dy != null ? { dy: s.dy } : {}), ...(s.effect && s.effect !== "none" ? { effect: s.effect } : {}) });
const inWords = (s) => [s.action, ...(s.x == null ? [] : Object.values(px(s))), ...(s.dy == null ? [] : [s.dy]), ...(s.text == null ? [] : [JSON.stringify(s.text)])].join(" ").slice(0, 300);

async function act(steps, signal) {
  supported(steps); const begun = new Map(), t0 = now(), costly = steps.filter((s) => s.effect && s.effect !== "none"); let error = null;
  for (const s of costly) log.event("confirmation", { line: inWords(s), reason: s.effect, answer: "yes" });      // what the app would ask the user before it sends, buys, deletes, moves
  try { return await runner.act(steps, { signal, verify: async (s) => { if (!begun.has(s)) begun.set(s, now()); } }); } catch (e) { error = e; throw e; } finally {
    const end = now(), last = [...begun.keys()].at(-1); let failed = false;
    steps.forEach((s, i) => {
      const next = steps.slice(i + 1).map((x) => begun.get(x)).find(Boolean), b = begun.get(s) ?? (i ? undefined : t0), e = next ?? end; if (error && (failed || (last && steps.indexOf(last) < i))) { log.action({ action: asAction(s), describe: inWords(s), ok: false, result: "not carried out", did: log.stamp(end).t, act_ms: 0 }); return; }
      const bad = error && (s === last || !last); failed ||= !!bad; log.action({ action: asAction(s), describe: inWords(s), ok: !bad, ...(bad ? { result: error.message } : {}), did: log.stamp(e).t, act_ms: +((e - (b ?? e)) * 1000).toFixed(1) });
    }); log.say("acting");
  }
}

const words = (t) => new Set(t.toLowerCase().match(/[a-z\u2019']+/g) ?? []), alike = (a, b) => { const x = words(a), y = words(b), both = [...x].filter((w) => y.has(w)).length; return both > 0 && both / (x.size + y.size - both) > 0.6; };

async function main() {
  fs.mkdirSync(`${OUT}/agent-pictures`, { recursive: true }); fs.mkdirSync(HOME, { recursive: true }); await new Promise((ok) => relay.listen(PORT, "127.0.0.1", ok));
  fs.copyFileSync("/agent/codex.toml", `${HOME}/config.toml`); fs.writeFileSync(`${HOME}/auth.json`, JSON.stringify({ OPENAI_API_KEY: "the-relay-puts-the-token-in" }), { mode: 0o600 });
  if (!(await screen.frame())) throw Error("no picture of the screen");
  let client = null, current = null; const shortcuts = new LocalCommands();
  const settle = (r) => { const c = current; if (!c) return; current = null; c.controller.abort(); c.resolve(r); };
  const callbacks = { provider: "chatgpt", model: JOB.model, language: "en", preferences: languageInstructions(), shortcuts, arm() {}, cancel() { current?.controller.abort(); }, status() {}, selected(m) { log.event("model", { model: m }); }, memorySearch: JOB.live_search ? memorySearch : null,
    async frame() { const c = current; if (!c) return ""; const f = await screen.frame(c.controller.signal); return c === current ? f : ""; }, act: (steps, localOnly) => { if (!current) throw Error("Cancelled"); if (!localOnly) shortcuts.reset(); return JOB.one_thread ? staying(steps, current) : act(steps, current.controller.signal); },
    done(text) { settle({ ok: true, text }); }, error(message) { client = null; settle({ ok: false, text: message }); } };
  /* Only with one_thread: opensky ends its thread after 20 looks at the screen and after every action that fails. Here its count is put back, and what failed goes to the model as the result of its call. */
  async function staying(steps, c) {
    if (client?.current) Object.assign(client.current, { rounds: 0, replanned: undefined });      // opensky explains a wrong command to the model only in the first look and only once
    try { return await act(steps, c.controller.signal); } catch (e) { if (c !== current || c.controller.signal.aborted) throw e; log.event("stayed", { message: e.message }); return `${e.message} This step and those after it were not carried out.`; }
  }
  const ask = (text) => new Promise((resolve) => { current = { controller: new AbortController(), resolve }; const c = current; client ??= new Subscription("", callbacks, WithKey); const mine = client; mine.ask(text).catch((e) => { if (c === current && mine === client) mine.fail(e.message); }); });
  fs.writeFileSync(`${OUT}/ready`, "ready\n");
  while (!has("clock.json")) { if (has("stop")) return 0; await sleep(20); }
  log.clock = JSON.parse(fs.readFileSync(`${OUT}/clock.json`)); log.say("acting"); for (const s of ["SIGTERM", "SIGINT"]) process.on(s, () => has("stop") || fs.writeFileSync(`${OUT}/stop`, "signal"));
  let stopped = false; const stop = (async () => { while (!has("stop")) await sleep(300); stopped = true; return null; })();
  /* A new thread knows nothing of the one before. A person who presses "Carry on" has seen why it stopped; without that the agent tries the same thing again without end (day2r-p1: "textedit" eleven times). */
  const troubles = new Set(), resume = () => (log.steps && JOB.again ? JOB.again + (troubles.size ? ` Before, you stopped with this message: ${[...troubles].slice(-3).join(" ")}` : "") : JOB.task); let text = JOB.task, ends = 0, said = "", again = 0, final = { status: "stopped", said: "" }; const counted = {};
  const rows = (f) => (fs.existsSync(`${OUT}/${f}`) ? fs.readFileSync(`${OUT}/${f}`, "utf8").split("\n").filter(Boolean).flatMap((l) => { try { return [JSON.parse(l)]; } catch { return []; } }) : []);
  if (has("steps.jsonl") || has("events.jsonl")) {                                         // this program has died in the middle of the take and begins again: count on from where it was
    const steps = rows("steps.jsonl"); log.turns = Math.max(0, ...steps.map((s) => s.turn ?? 0)); log.steps = Math.max(0, ...steps.map((s) => s.step ?? 0));
    for (const e of rows("events.jsonl")) if (e.event === "task_ended") counted[e.data.status] = (counted[e.data.status] ?? 0) + 1;
    while (has(`ended-${ends + 1}.json`)) ends++; counted["program died"] = (counted["program died"] ?? 0) + 1; log.event("task_ended", { status: "program died", said: "", turns: log.turns, steps: log.steps }); log.event("started_again", { after: "program died" }); log.say("acting"); text = resume();
  }
  while (!stopped) {
    const r = await Promise.race([ask(text), stop]); if (!r) { client?.interrupt?.(); break; }
    log.close(r.ok ? { reply: r.text } : {}); const asks = r.ok && /\?|\bplease (?:confirm|tell|say|choose)|\b(?:shall|should|may) i\b|let me know|would you like/i.test(r.text), kind = r.ok ? (asks ? "asked" : "done") : /20 steps|Ask to continue/.test(r.text) ? "20 steps" : "error"; counted[kind] = (counted[kind] ?? 0) + 1; if (kind === "error" && !outage && !refused) { troubles.delete(r.text); troubles.add(r.text); } log.event("task_ended", { status: kind, said: r.text, turns: log.turns, steps: log.steps }); again = r.ok && alike(r.text, said) ? again + 1 : 0; said = r.ok ? r.text : ""; if (JOB.trial && again >= 2) { final = { status: "same answer", said: r.text }; break; }
    if (outage || refused) { if (refused >= 3) { final = { status: "error", said: `${r.text} (${lastFail})` }; break; } await Promise.race([sleep(Math.min(60, 2 ** Math.min(6, outage + refused)) * 1000), stop]); text = resume(); continue; }
    if (asks) { log.event("answer", { question: r.text, answer: JOB.reply }); text = JOB.reply; continue; }
    ends++; put(`ended-${ends}.json`, { status: kind, said: r.text, error: r.ok ? "" : r.text }); while (!has(`again-${ends}.json`) && !stopped) await sleep(100);
    const left = has(`again-${ends}.json`) ? JSON.parse(fs.readFileSync(`${OUT}/again-${ends}.json`)).open : 0; if (kind === "done" && !left) { final = { status: "done", said: r.text }; break; }                   // nothing open, or the supervisor takes it at its word (at_its_word in loop/record/take.py)
    log.event("started_again", { after: kind, open: left }); text = resume();
  }
  log.close(); put("result.json", { ...final, stop_reason: has("stop") ? fs.readFileSync(`${OUT}/stop`, "utf8").trim() : null, steps: log.steps, turns: log.turns, task_ended: counted, started_again: Math.max(0, ends - (final.status === "done" ? 1 : 0)), ...log.stamp() }); log.say("ended"); client?.close?.(); return 0;
}
main().then((c) => process.exit(c), (e) => { console.error(e); process.exit(1); });
