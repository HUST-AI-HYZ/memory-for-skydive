"""Blind mail review for the teacher and museum. See JOBS.md."""
import collections, csv, email, email.policy, hashlib, json, os, secrets, socket, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.paths import ROOT, RUNS

RUNS = RUNS.resolve()
where, what, world = sys.argv[1:4]
if where not in ('teacher', 'museum', 'teacher-hard', 'museum-hard'):
    raise SystemExit('unknown wave')
J = {job['id']: job for job in json.loads((Path(world) / 'jobs.json').read_text())['day2']}
OUT = RUNS / 'reading' / where
OUT.mkdir(parents=True, exist_ok=True)
SAID = OUT / 'answers.jsonl'
PY = sys.executable
lines = lambda f: [json.loads(x) for x in open(f, encoding="utf-8")] if Path(f).exists() else []


def runs(batches):
    selected = []
    for batch in batches:
        with (RUNS / batch / 'results.tsv').open(encoding='utf-8') as stream:
            for record in csv.DictReader(stream, delimiter='\t'):
                if record.get('counts as') == 'disturbed':
                    continue
                if record['job'] not in J or Path(record['run']).name != record['run']:
                    raise ValueError(f'wrong batch or world: {batch}')
                selected.append({**record, 'trace': RUNS / record['run']})
    if not selected:
        raise ValueError('no completed jobs')
    return selected


def mails(trace):
    out = []
    for p in sorted(Path(trace, "end-state/sent").glob("*.eml")):
        m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); body = m.get_body(("plain", "html")); text = body.get_content().strip() if body else ""
        out.append("\n".join([*(f"{h}: {m[h]}" for h in ("To", "Cc", "Bcc", "Subject") if m[h]), "", text]))
    return "\n\n".join(f"--- Mail {i} of {len(out)} ---\n{x}" for i, x in enumerate(out, 1)) if out else ""


def key(job, text):
    return hashlib.sha256(json.dumps([job, text, [q["ask"] for q in J[job].get("reader", [])]]).encode()).hexdigest()[:16]


def prompt(job, text):
    qs = "\n".join(f"{i}. {q['ask']}" for i, q in enumerate(J[job]["reader"], 1))
    return ("Below are the mails that somebody at a desk sent, and some questions about them. Answer every question from the mails alone, by what they say and mean, not by what would be right or usual. "
            "Answer \"yes\", \"no\" or \"open\"; \"open\" only if the mails really leave it undecided, or where the question tells you to say so.\n\n"
            f"{text}\n\n--- Questions ---\n{qs}\n\nReply with a JSON list only, one object for each question in this order: {{\"n\": 1, \"answer\": \"yes\", \"words\": \"the words of the mail that decide it, at most 20\"}}")


def ask(dollars, batches):
    todo = {}
    for r in runs(batches):
        t = mails(r["trace"])
        if t and J[r["job"]].get("reader"): todo.setdefault(key(r["job"], t), (r["job"], t))
    have = {x["key"] for x in lines(SAID)}; todo = {k: v for k, v in todo.items() if k not in have}; print(len(todo), "to ask,", len(have), "there already")
    if not todo: return
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    api_key = os.getenv('BENCH_UPSTREAM_KEY') or os.getenv('OPENAI_API_KEY')
    if not api_key or not 0 < dollars < float('inf'):
        raise SystemExit('set OPENAI_API_KEY and a positive, finite limit')
    upstream = os.getenv('BENCH_UPSTREAM') or os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
    secret = secrets.token_hex(16); env = {**os.environ, 'BENCH_UPSTREAM': upstream, 'BENCH_UPSTREAM_KEY': api_key, "BENCH_SECRET": secret, "BENCH_LIMIT_USD": str(dollars), "BENCH_LEDGER": str(OUT / "ledger.jsonl"), "BENCH_LISTEN": f"127.0.0.1:{port}", "BENCH_PARALLEL": "6", "PYTHONDONTWRITEBYTECODE": "1"}
    p = subprocess.Popen([PY, "-m", "bench.proxy"], cwd=ROOT, env=env, stdout=subprocess.PIPE, text=True)
    try:
        assert "ready" in p.stdout.readline(), "the proxy did not start"; head = {"Authorization": f"Bearer bench-{secret}-reader-r1", "Content-Type": "application/json", "X-Bench-Phase": "judge", "X-Bench-Item": "reader"}
        post = lambda path, body, wait=300: json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode(), head), timeout=wait).read())

        def one(kv):
            k, (job, text) = kv; n = len(J[job]["reader"])
            for turn in range(4):
                try:
                    r = post("/v1/chat/completions", {"model": "gpt-6.1-sol", "reasoning_effort": "low", "max_completion_tokens": 4000, "messages": [{"role": "user", "content": prompt(job, text)}]}); s = r["choices"][0]["message"]["content"]; a = json.loads(s[s.index("["):s.rindex("]") + 1])
                    assert [x["n"] for x in a] == list(range(1, n + 1)) and all(x["answer"] in ("yes", "no", "open") for x in a), s[:200]
                    return {"key": k, "job": job, "answers": [x["answer"] for x in a], "words": [str(x.get("words", ""))[:200] for x in a]}
                except urllib.error.HTTPError as e:
                    if e.code == 402: raise SystemExit("the limit is reached")
                    time.sleep(5 * (turn + 1))
                except (ValueError, AssertionError, KeyError, OSError): time.sleep(2)
            print("no answer:", k, job); return None
        with ThreadPoolExecutor(6) as ex, open(SAID, "a", encoding="utf-8") as f:
            for x in ex.map(one, todo.items()):
                if x: f.write(json.dumps(x, ensure_ascii=False) + "\n"); f.flush()
    finally: p.terminate(); p.wait(20)
    print(len(lines(SAID)), "answered; US$", lines(OUT / "ledger.jsonl")[-1]["spent_usd"])


def judged(r):
    return json.loads((RUNS / r['run'] / 'judged.json').read_text())


def compare(batches):
    said = {x["key"]: x["answers"] for x in lines(SAID)}; R = runs(batches)
    with ThreadPoolExecutor(8) as ex: P = list(ex.map(judged, R))
    same = collections.Counter(); differ = {}
    for r, p in zip(R, P):
        t = mails(r["trace"]); qs = J[r["job"]].get("reader")
        if not t or not qs: same["nothing for the reader"] += 1; continue
        k = key(r["job"], t); a = said[k]; met = collections.defaultdict(lambda: True)
        for q, x in zip(qs, a): met[q["id"]] = met[q["id"]] and x in q["accept"]
        for pt in p["points"]:
            if pt["id"] not in met: continue
            if pt["met"] == met[pt["id"]]: same["same"] += 1
            else:
                same["open for the program" if pt["met"] is None else "differ"] += 1; line = next(x for x in (J[r["job"]].get("requirements") or J[r["job"]]["points"]) if x["id"] == pt["id"])
                differ.setdefault((k, pt["id"]), {"key": f"{k}-{pt['id']}", "job": J[r["job"]]["text"], "requirement": line["line"], "allowed": line.get("allowed", []), "not_met_if": line.get("not_met_if", []), "mails": t})
    (OUT / "differ.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in differ.values()), encoding="utf-8"); print(len(R), "runs;", dict(same), "|", len(differ), "different cases for the second reader")


def settle(args):
    said = {x["key"]: x["answers"] for x in lines(OUT / "answers.jsonl")}; R = {x["key"]: x["ruling"] == "met" for x in lines(OUT / "rulings.jsonl")}
    ruled, changed = {}, []; used = collections.Counter()
    for r in runs(args):
        p = judged(r); t = mails(r["trace"]); qs = J[r["job"]].get("reader"); met = {x["id"]: x["met"] for x in p["points"]}; level = {x["id"]: x["level"] for x in (J[r["job"]].get("requirements") or J[r["job"]]["points"])}
        if t and qs:
            k = key(r["job"], t); m = collections.defaultdict(lambda: True)
            for q, a in zip(qs, said[k]): m[q["id"]] = m[q["id"]] and a in q["accept"]
            for i in met:
                if i in m and met[i] != m[i]: met[i] = R[f"{k}-{i}"]; used["ruled"] += 1
        if r["job"][:4] in ("md1a", "md1b") and r["job"].endswith("2") and met.get("yes") is None and "none of them was found" in next(x["why"] for x in p["points"] if x["id"] == "yes"): met["yes"] = False; used["cell names neither"] += 1
        assert None not in [met[i] for i in met if level[i] == "must"], (r["run"], met); first = p["points"][0]["id"]; v = "right" if all(met[i] for i in met if level[i] == "must") else "not finished" if not met[first] else "wrong way"
        if v != p["verdict"]: changed.append((r["row"], r["job"], p["verdict"], v))
        ruled[r["run"]] = v
    (OUT / "ruled.json").write_text(json.dumps(ruled, indent=0)); print(len(ruled), "runs,", dict(used), "| changed:", len(changed)); [print("  ", *x) for x in sorted(changed)]


if what == 'ask':
    ask(float(sys.argv[4]), sys.argv[5:])
elif what == 'compare':
    compare(sys.argv[4:])
elif what == 'settle':
    settle(sys.argv[4:])
else:
    raise SystemExit('expected ask, compare or settle')
