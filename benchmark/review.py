"""Export the end-state evidence for one job, without the row or memory."""
import argparse
import hashlib
import json
import secrets
from pathlib import Path

from tables import check, load


def evidence(d: Path, world: Path) -> str:
    from loop.world.readers import lines as plain, ods_rows
    cell = lambda x: "" if x is None else f"{x:%B} {x.day}, {x.year}" if hasattr(x, "strftime") and hasattr(x, "day") else f"{x:g}" if isinstance(x, float) else str(x)
    lines = lambda f: [" | ".join(map(cell, r)).rstrip(" |") for r in ods_rows(f)] if f.suffix.lower() == ".ods" else plain(f)
    out = []; e = d / "end-state"; desk = world / "desk"
    for top in ("home", "shared"):
        for f in sorted((e / top).rglob("*")):
            rel = f.relative_to(e)
            if not f.is_file() or any(p.startswith(".") for p in rel.parts): continue
            old = desk / rel
            if old.exists() and hashlib.sha256(old.read_bytes()).digest() == hashlib.sha256(f.read_bytes()).digest(): continue
            try: a = [x for x in lines(f) if x.strip()]
            except Exception as x: a = [f"(could not be read: {type(x).__name__})"]
            if f.suffix.lower() in (".png", ".jpg", ".pdf"): a = ["(picture or pdf)"]
            if old.exists():
                b = [x for x in lines(old) if x.strip()]
                if a == b: continue
            out.append(f"FILE {'changed' if old.exists() else 'new'}: {rel}\n" + "\n".join("    " + x[:400] for x in a[:70]))
    for l in open(e / "mail.jsonl", encoding="utf-8") if (e / "mail.jsonl").exists() else []:
        m = json.loads(l)
        if m.get("event") == "sent": out.append(f"MAIL SENT to {m.get('to')}\n    Subject: {m.get('subject')}\n" + "\n".join("    " + x for x in str(m.get("text")).split("\n")[:60]))
    for l in open(e / "web.jsonl", encoding="utf-8") if (e / "web.jsonl").exists() else []:
        w = json.loads(l)
        if w.get("form"): out.append(f"ENTERED ON THE SITE, {w['host']}{w['path']} (answer {w['status']}): " + json.dumps(w["form"], ensure_ascii=False))
    return "\n".join(out) or "Nothing was changed, sent or entered."


def export(world, job_id, destination, runs):
    job = next(item for item in load(world / 'jobs.json')['day2'] if item['id'] == job_id)
    check((world / 'desk').is_dir(), 'need the initial desk')
    check(len(set(runs)) == len(runs), 'duplicate run')
    destination.mkdir(parents=True, exist_ok=False)
    rows = [job['text'], '']
    for point in job.get('points', []):
        rows.append(f"- {point['id']}. Right: {point['right']} Wrong, for example: {point['wrong']}")
    if 'right' in job:
        rows.append(f"Right: {job['right']} Wrong, for example: {job['wrong']}")
    if 'requirements' in job:
        rows.append(json.dumps(job['requirements'], ensure_ascii=False, indent=2))
    key = {}
    secrets.SystemRandom().shuffle(runs)
    for run in runs:
        check(load(run / 'judged.json')['job'].lower() == job_id.lower(), run)
        check((run / 'end-state').is_dir(), run)
        label = secrets.token_hex(6)
        key[label] = run.name
        rows.extend(['', f'## Run {label}', '', '```', evidence(run, world), '```'])
    (destination / 'key.json').write_text(json.dumps(key, indent=2))
    (destination / 'read.md').write_text('\n'.join(rows), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('world', type=Path)
    parser.add_argument('job')
    parser.add_argument('destination', type=Path)
    parser.add_argument('runs', type=Path, nargs='+')
    args = parser.parse_args()
    export(args.world, args.job, args.destination, args.runs)
