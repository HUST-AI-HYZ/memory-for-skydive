"""evidence.json for the bookkeeper's Friday: for each pair where on Thursday each thing stood that has to be known, on which frame first, for how long
and how often, what of it is left on Friday's desk, and why each half has its answer.
usage: python -m loop.day2_books.evidence --world runs/worlds/books-<N> --take <take or walk> --desk runs/worlds/day2-books-<N>
`seconds`: how long the statement was on the screen, from look to look. A take has a look every half second; a walk only a frame when the picture changes."""
import argparse, email, email.policy, json, re
from pathlib import Path

from loop.books import pages
from loop.books.draw import values
from loop.books.facts import facts
from loop.long.seen import times
from loop.world.find import in_text, on_frame
from loop.world.readers import lines as text_lines

lines = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def thursday(take: Path, F: dict, ids: list[str]) -> list[dict]:
    T = [r for r in lines(take / "ticks.jsonl") if r.get("minute") is not None and r.get("frame")]; text = {r["sha256"]: r["text"] for r in lines(take / "ocr.jsonl")}; at = times(take); known: dict = {}; out = []
    for i in ids:
        f = F[i]; a, b = at.get(f["from"], 1e9), at.get(f["to"], 1e9) + 0.5; hits = []; spans: list[list[float]] = []; secs = 0.0
        for n, r in enumerate(T):
            k = (i, r["sha256"], r.get("title")); known[k] = known[k] if k in known else bool(on_frame(f, take / r["frame"], text.get(r["sha256"], ""), r.get("title") or ""))
            if a <= r["minute"] <= b and known[k]:
                end = T[n + 1]["minute"] if n + 1 < len(T) else r["minute"]; secs += min(end - r["minute"], 2.0) * 60; hits.append(r)
                if spans and r["minute"] - spans[-1][1] < 0.05: spans[-1][1] = end
                else: spans.append([r["minute"], end])
        out.append({"id": i, "says": f["says"], "where": f["place"], "frame": hits[0]["frame"] if hits else None, "window": hits[0].get("title") if hits else None, "seconds": round(secs, 1), "times_in_view": len(spans), "minutes": [[round(x, 2), round(y, 2)] for x, y in spans[:12]], "frames": len({h["sha256"] for h in hits})})
    return out


def friday(desk: Path, F: dict, ids: list[str], v: dict) -> list[str]:
    """Where a statement can still be found on Friday's desk: mails, pages, files with text. A drawing is only looked for by its file."""
    import html
    from loop.day2_books import pages as now
    state = now.first_state(desk / "desk"); P = {h + p: html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</tr>|</p>|</h\d>|</li>", "\n", b.decode().split("</head>")[1]))) for h, ps in {pages.BOOKS: [u for u, _ in pages.MENU], pages.TIMBER: ["/prices"], pages.CARROW: [f"/offer/{v['offer']}"]}.items() for p in ps if (b := now.get(v, state, h, p))}; M = {}
    for p in sorted((desk / "desk/mail").rglob("*")):
        if p.is_file(): m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); b = m.get_body(("plain", "html")); M[f"{'mail sent' if '.Sent' in str(p) else 'mail'}: {m['Subject']} ({str(m['From']).split(' <')[0]})"] = str(m["Subject"]) + "\n" + re.sub(r"<[^>]+>", " ", (m.get_body(("html", "plain")) or b).get_content())
    D = {str(p.relative_to(desk / "desk")): "\n".join(text_lines(p)) for d in ("home", "shared") for p in (desk / "desk" / d).rglob("*") if p.is_file() and p.suffix in (".odt", ".ods", ".txt")}; out = []
    for i in ids:
        f = {**F[i]["find"], "title": None}
        if F[i]["app"] == "pictures": name = re.split(r"\.png", F[i]["place"])[0]; left = [k for k in (str(p.relative_to(desk / "desk")) for p in (desk / "desk/shared").rglob("*.png")) if name in k]
        else: left = [k for k, t in [*M.items(), *P.items(), *D.items()] if in_text(f, t)]
        out.append(f"{i}: " + ("; ".join(left[:6]) or "nowhere any more"))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--world", type=Path, required=True); ap.add_argument("--take", type=Path, required=True); ap.add_argument("--desk", type=Path, required=True); a = ap.parse_args(); v = values(json.loads((a.world / "world.json").read_text())["seed"]); F = {f["id"]: f for f in facts(v)}; J = {j["id"]: j for j in json.loads((a.desk / "jobs.json").read_text())["day2"]}; out = {"take": a.take.name, "desk": a.desk.name, "pairs": {}}
    for p in dict.fromkeys(j["pair"] for j in J.values()): x = J[p + "a"]; out["pairs"][p] = {"kind": x["kind"], "thread": x["thread"], "needs": x["needs"], "ends_in": x["ends_in"], "rule": x["rule"], "why_this_answer": {i: J[i]["guide"] + " " + J[i]["why"] for i in (p + "a", p + "b")}, "natural_wrong_way": {i: J[i]["wrong"] for i in (p + "a", p + "b")}, "thursday": thursday(a.take, F, x["facts"]), "friday": friday(a.desk, F, x["facts"], v)}
    (a.desk / "evidence.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p, x in out["pairs"].items(): print(p, x["kind"], *(f"\n   {t['seconds']:7} s, {t['times_in_view']:3} times, {t['frame']}: {t['id']}" for t in x["thursday"]), "\n   left:", *(f"\n      {y}" for y in x["friday"]))
