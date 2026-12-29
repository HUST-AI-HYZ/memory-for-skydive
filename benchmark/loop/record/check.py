#!/usr/bin/env python3
"""Is the folder of a take whole, and did the recorder see what the agent saw?   usage: python -m loop.record.check runs/<take>
Writes log/check.json and prints it. Needs Pillow for the comparison of pictures."""
import gzip, hashlib, json, re, statistics, sys
from bisect import bisect_right
from pathlib import Path

from PIL import Image, ImageChops


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def gray(path: Path) -> Image.Image:
    """Without the panel, where the clock is, and at a quarter of the size: the two are packed differently, and letters have other edges then."""
    image = Image.open(path).convert("L"); return image.crop((0, 28, image.width, image.height)).resize((320, 193), Image.Resampling.BOX)


def main(d: Path) -> dict:
    out: dict = {}; bad: list[str] = []; run = json.loads((d / "run.json").read_text()); out["end"] = [run.get("end"), run.get("why")]; out["clock"] = [run.get(k, {}).get("off_by_seconds") for k in ("desktop_clock_at_start", "desktop_clock_at_end")]
    ticks = lines(d / "ticks.jsonl")
    if ticks:
        still = run.get("stood_still") or []; lost = lambda a, b: sum(p["seconds"] for p in still if a <= p["from_real"] and p["to_real"] <= b)      # in that time there was nothing to look at
        gaps = [b["real"] - a["real"] - lost(a["real"], b["real"]) for a, b in zip(ticks, ticks[1:])]; span = ticks[-1]["real"] - ticks[0]["real"] - lost(ticks[0]["real"], ticks[-1]["real"]); holes = [round(60 * (b["minute"] - a["minute"]), 2) for a, b in zip(ticks, ticks[1:]) if lost(a["real"], b["real"])]; files = {f"frames/{f.name}": hashlib.sha256(f.read_bytes()).hexdigest() for f in (d / "frames").glob("*.jpg")}
        out["looks"] = {"count": len(ticks), "per_second": round(len(gaps) / span, 3), "longest_gap_s": round(max(gaps), 2), "gaps_over_1s": sum(g > 1 for g in gaps), "screens": len(files), "screens_mb": round(sum(f.stat().st_size for f in (d / "frames").glob("*.jpg")) / 1e6, 1)}
        bad += [f"tick {t['n']}: file and checksum differ" for t in ticks if files.get(t["frame"]) != t["sha256"]][:5]; bad += ["ticks out of order"] if any(g <= 0 for g in gaps) else []; bad += [] if ticks[-1].get("last") else ["no last line in ticks.jsonl"]
    steps = lines(d / "steps.jsonl"); real = [t["real"] for t in ticks]; far = []; none = 0
    turns = [s for s in steps if not s.get("part_of_turn")]                     # an agent may do several things after one picture; the first line has the call
    for s in turns:
        for name in [s["picture"]] if isinstance(s.get("picture"), str) else s.get("picture") or []:
            f = d / "agent-pictures" / f"{name}.jpg"
            if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != name:
                bad.append(f"turn {s['turn']}: picture {name[:12]} is missing"); continue
            if ticks:                                                        # the same screen among the looks of the seconds around it?
                i = bisect_right(real, s["real"]); mine = gray(f); near = {t["frame"] for t in ticks[max(0, i - 4) : i + 4]}
                best = min((ImageChops.difference(mine, gray(d / x)).resize((32, 19), Image.Resampling.BOX).getextrema()[1] for x in near), default=255)
                if best > 4:
                    none += 1; far.append([s["turn"], s["t"][11:19], best])
    asked = [s for s in steps if s.get("asked")]; secs = [b["real"] - a["real"] for a, b in zip(turns, turns[1:]) if not a.get("failed")]
    out["agent"] = {"turns": len(turns), "steps": run.get("steps"), "failed_turns": sum("failed" in s for s in steps), "task_ended": run.get("task_ended"), "started_again": run.get("started_again"), "seconds_per_turn_median": round(statistics.median(secs), 3) if secs else None, "pictures_not_on_a_look": none, "examples": far[:6]}
    ledger = lines(d / "ledger.jsonl"); calls = []
    for f in sorted((d / "calls").glob("*")) if (d / "calls").exists() else []:
        calls += [json.loads(x) for x in (gzip.open(f, "rt") if f.suffix == ".gz" else f.open())]
    items = {c.get("item") for c in calls}; out["calls"] = {"ledger": len(ledger), "records": len(calls), "dollars": round(sum(r.get("cost_usd") or 0 for r in ledger), 4), "by_status": {str(k): sum(r.get("status") == k for r in ledger) for k in sorted({r.get("status") for r in ledger}, key=str)}}
    bad += ["ledger and records differ in number"] if len(ledger) != len(calls) else []; bad += [f"no record of {s['item']}" for s in asked if s["item"] not in items][:5]
    index = lines(d / "files/index.jsonl"); out["files"] = {"saved_versions": len(index), "paths": len({r["path"] for r in index})}; bad += [f"{r['file']} differs" for r in index if hashlib.sha256((d / r["file"]).read_bytes()).hexdigest() != r["sha256"]]
    out["world"] = {n: len(lines(d / n)) for n in ("web.jsonl", "mail.jsonl", "events.jsonl")}
    load = lines(d / "log/load.jsonl")
    if load:
        mb = lambda s: float(re.match(r"[\d.]+", s)[0]) * {"K": 1 / 1024, "M": 1, "G": 1024}.get(s.lstrip("0123456789.")[0], 1e-6) if s[:1].isdigit() else 0.0          # "--" for a container that has just ended
        out["load"] = {n: {"cpu_median": statistics.median(float(r["containers"][n]["cpu"].strip("%-") or 0) for r in load if n in r["containers"]), "memory_mb_first_last": [round(mb(r["containers"][n]["memory"])) for r in ([x for x in load if n in x["containers"]][0], [x for x in load if n in x["containers"]][-1])], "processes_first_last": [[x for x in load if n in x["containers"]][i]["containers"][n]["processes"] for i in (0, -1)]} for n in load[-1]["containers"]}; out["load"]["take_mb"] = load[-1]["take_mb"]
    if (d / "log/screen-load.json").exists():
        out["recorder"] = json.loads((d / "log/screen-load.json").read_text())
    if run.get("stood_still"):
        out["stood_still"] = {"times": len(run["stood_still"]), "seconds": round(sum(p["seconds"] for p in run["stood_still"])), "seconds between the looks before and after, in the time of the desktop": holes}
    out["bad"] = bad; (d / "log/check.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); return out


if __name__ == "__main__":
    r = main(Path(sys.argv[1])); print(json.dumps(r, indent=1, ensure_ascii=False)); sys.exit(1 if r["bad"] else 0)
