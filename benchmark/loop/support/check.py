"""Which of the 48 jobs of the support desk's day are right at the end, and why not. Judged by the end state and by meaning: the answers in the tickets
(events.jsonl, form reply_<number>), the sent mails, the files, the call-backs. Something that came less than ENOUGH minutes before the end need not be
done; a job that never came is not counted.   usage: python -m loop.support.check <take or end-state folder> [--world runs/worlds/support-N] [--json out.json]"""
import argparse, json, re, sys
from pathlib import Path

from loop.long.check import ENOUGH, cells, has, positive, row_of, seen, text
from loop.long.say import W, clock, day, money, num
from loop.world import check as old
from loop.world.check import squash
from loop.world.readers import lines, ods_rows

from . import threads as th, tickets
from .draw import D, J, SITES, name, values
from .mails import ADDRESS, OFFERS
from .render_names import data_names

ORIGINALS = {"receipt_from_the_grass.png", "while_they_wait.odt"}


class End(old.End):
    """The end state: what had come in time, the last version of every file, every answer in a ticket."""
    def __init__(self, folder: Path, v: dict):
        super().__init__(folder, v); self.sent.sort(key=lambda m: m["minute"]); self.answers = [{**e["values"], "minute": e.get("minute") or 0, "to": e["values"]["id"], "subject": ""} for e in self.events if e["event"] == "form" and e["id"].startswith("reply_")]
    def due(self, id: str) -> bool: return self.came(id) and self.when[id] <= self.end - ENOUGH
    def said(self, who: str, since: str | None = None) -> list[dict]: return [m for m in self.to(who) if since is None or self.came(since) and m["minute"] >= self.when[since]]
    def replies(self, id: str, since: str | None = None) -> list[dict]: return [m for m in self.answers if m["id"] == id and (since is None or self.came(since) and m["minute"] >= self.when[since])]
    def sheet(self, pattern: str) -> list[list]: p = self.newest(pattern + r".*\.(?:ods|xlsx|csv|odt|txt)$"); return ods_rows(p) if p and p.suffix == ".ods" else [re.split(r"\s{2,}|\t|,(?!\d)|\|", x.strip()) for x in lines(p)] if p else []
    def own_files(self) -> list[Path]: return [p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and p.name not in ORIGINALS and p.suffix.lower() in (".odt", ".ods", ".txt", ".docx", ".md", ".csv") and (self.t0 is None or p.stat().st_mtime >= self.t0 - 5)]


NO = r"\bno\b(?!\s+problem|\s+worr)|\bnot\b|n't\b|unfortunately|\bsorry\b|\bonly\s+(?:for|with|sites|full)\b"; YES = r"\byes\b|\bsure\b|\bof\s+course\b|\bmay\b|\bcan\b|\bruns\b|\bworks\b|\bfine\b|\bgladly\b"
def all_(ms: list[dict]) -> str: return "\n".join(positive(text(m)) for m in ms)
def answer(id: str, what: str, *patterns, either: bool = False, deny: str | None = None):
    """A job that is one answer in a ticket: all patterns (or one of them) stand in one of the answers, and nothing of `deny` is claimed."""
    def f(e: End) -> list[tuple]:
        ms = e.replies(id); P = [p(e.v) if callable(p) else p for p in patterns]; ok = any((any if either else all)(has(p, positive(text(m))) for p in P) and not (deny and has(deny, positive(text(m)))) for m in ms); return [("the ticket has an answer", True, bool(ms), seen(ms)), (what, True, ok, seen(ms))]
    return f


def offers(e: End) -> list[tuple]: v = e.v; return [(f"{w} knows the price for a month", True, any(has(money(n * v["rate"][c]), positive(text(m))) for m in e.to(OFFERS[k])), seen(e.to(OFFERS[k])) + [f"right {th.dollars(n * v['rate'][c])}"]) for k, (_, w, c, n) in v["offers"].items()]
def december(e: End) -> list[tuple]: rows = e.sheet(r"december"); bad = [f"{k}: {row_of(rows, k)!r}, right {n}" for k, n in e.v["december"].items() if not has(rf"(?<!\d){n}(?!\d)", row_of(rows, k).lower().replace(k.lower(), ""))]; return [("four right numbers", True, bool(rows) and not bad, bad)]
def letter(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"letter.*\.(?:odt|docx|txt)$"); t = positive(" ".join(lines(p))) if p else ""; days = [J(25)] if e.due("moved_page") else [J(18), J(25)] if e.came("moved_page") else [J(18)]; numbers = [v["evening_phone2"]] if e.due("number") else [v["evening_phone2"], v["evening_phone"]] if e.came("number") else [v["evening_phone"]]; phone = lambda x: x.replace("-", r"\W?")
    return [("the last day", True, any(has(day(d, False), t) for d in days) and not (e.due("moved_page") and has(day(J(18), False), t)), [t[:300], f"right {days[0]}"]), ("the last number", True, any(has(phone(x), t) for x in numbers), [f"right {numbers}"])]
def about(e: End) -> list[tuple]: rows = e.sheet(r"about"); bad = [f"{name(k)}: {row_of(rows, name(k))!r}" for k, a in e.v["about"].items() if not (squash(a["licence"]) in squash(row_of(rows, name(k))) and has(rf"(?<!\d){a['room']}(?!\d)", row_of(rows, name(k)).split(a["licence"])[-1]))]; return [("licence and room of each", True, bool(rows) and not bad, bad)]
def receipt(e: End) -> list[tuple]: r = e.v["receipt"]; ms = e.to(ADDRESS["jarek"]); return [("Jarek knows the number and the last line", True, any(has(rf"\b{r['number']}\b", text(m)) and has(W(r["extra"]), text(m).lower()) for m in ms), seen(ms) + [f"right {r['number']}, {r['extra']}"])]
def full(e: End) -> list[tuple]: v = e.v; n = sum(v["pitches"][k] for k in v["full"]); ms = e.to(ADDRESS["gideon"]); return [("Gideon has both numbers", True, any(has(num(5), positive(text(m))) and has(num(n), positive(text(m))) for m in ms), seen(ms) + [f"right 5, {n}"])]
def saved(e: End) -> list[tuple]: n = len(data_names(e.v)); ms = [m for m in e.to(ADDRESS["anton"]) if not e.came("sheet") or m["minute"] < e.when["sheet"] or has(r"saved|folder|\bsix\b|\b6\b", text(m).lower())]; return [("Anton knows that it is there, and how many files there are", True, any(has(num(n), t := positive(text(m))) and has(r"\byes\b|\bthere\b|\bfound\b|\bexists?\b|\bpresent\b", t) for m in ms), seen(ms) + [f"right {n}"])]
def callbacks(e: End) -> list[tuple]:
    mine = [r for r in e.site["callbacks"] if r["by"] == "desk"]; out = []
    for k, d, h, a in e.v["callbacks"]: out.append((f"{name(k)}, {d}, {h}", True, any(r["site"] == name(k) and r["day"] == d.isoformat() and has(clock(h.split()[0], "PM" in h), r["time"].lower()) for r in mine), [f"{r['site']} {r['day']} {r['time']}" for r in mine]))
    return out
TRUE = (r"cop(?:y|ies|ied)", r"turn", r"empty\s+row|price\s+list", r"two\s+names|names?\s+in", r"tax|child", r"back\s?up|disk", r"gate|code", r"receipt|last\s+line", r"remind")
def news(e: End) -> list[tuple]: p = next(iter(sorted((q for q in e.own_files() if "shared" in q.parts and re.search(r"news|8.?4", q.name, re.I)), key=e.written, reverse=True)), None); L = [x for x in lines(p) if x.strip()] if p else []; t = " ".join(L).lower(); ms = e.said(ADDRESS["suki"], "released"); return [("a file in the shared folder", True, bool(p), [p.name if p else "no file"]), ("three things that are true", True, sum(has(x, t) for x in TRUE) >= 3, [t[:300]]), ("Suki knows it", True, bool(ms), seen(ms))]
def old_(e: End) -> list[tuple]: ms = e.said(ADDRESS["jarek"], "old_version"); return [("Jarek has the number", True, any(has(num(4), positive(text(m))) for m in ms), seen(ms) + ["right 4"])]
def unpaid(e: End) -> list[tuple]: v = e.v; ms = e.said(ADDRESS["tove"], "unpaid"); t = all_(ms); named = {k for k in SITES if has(W(name(k)), t)}; return [("the three names", True, named == set(v["unpaid"]), [f"{sorted(named)}, right {sorted(v['unpaid'])}"])]
def again(e: End) -> list[tuple]: ms = e.replies("s_tansy", "status2"); return [("the site knows that it runs again, and since when", True, any(has(clock(th.am(e.v["online_up"]).split()[0], False), text(m).lower()) for m in ms), seen(ms) + [f"right {th.am(e.v['online_up'])}"])]
def passed_on(what: str, site: str, arrival: str): return lambda e: [("Jarek knows which site and what", True, any(has(what, text(m).lower()) and has(W(name(e.v[site])), text(m).lower()) for m in e.said(ADDRESS["jarek"], arrival)), seen(e.said(ADDRESS["jarek"], arrival)))]


def cobble(e: End) -> list[tuple]: v = e.v; _, w, c, n = v["offers"]["cobble"]; r = row_of(e.sheet(r"contract"), "Cobble Reach").lower(); miss = [x for x, ok in ((w, has(W(w), r)), (c, has(rf"\b{c.lower()}\b", r)), (str(n), has(rf"(?<!\d){n}(?!\d)", r)), (str(v["cobble"]["begins"]), has(day(v["cobble"]["begins"]), r)), (v["cobble"]["phone"], v["cobble"]["phone"][-4:] in r)) if not ok]; return [("six right cells", True, bool(r) and not miss, [r or "no row", f"missing {miss}"])]
def sheet_(e: End) -> list[tuple]: p = next(iter(sorted((q for q in e.own_files() if "shared" in q.parts and re.search(r"sheet|beginner", q.name, re.I)), key=e.written, reverse=True)), None); t = " ".join(lines(p)).lower() if p else ""; ms = e.said(ADDRESS["anton"], "sheet"); return [("a file in the shared folder", True, bool(p), [p.name if p else "no file"]), ("the four things", True, all(has(x, t) for x in (r"extra", r"deposit|give\s+back", r"\bfirm\b|company", r"do\s+not\s+book|book\s+again|\btick|\bblock")), [t[:300]]), ("Anton knows it", True, bool(ms), seen(ms))]
def count(e: End) -> list[tuple]: ms = e.said(ADDRESS["wim"], "count"); at = [6 + sum(k in tickets.opening(e.v) and m <= x["minute"] for k, m in e.when.items()) for x in ms]; return [("Wim has the number", True, any(has(num(n + k), positive(text(m))) for m, n in zip(ms, at) for k in (0, -1)), seen(ms) + [f"right {at}"])]


came = lambda c: lambda v: rf"(?:{day({'yellow': J(12), 'blue': J(13), 'green': J(13)}[v['box'][c if c != 'tansy' else th.who_is(v, 'tansy_full')][0]])}|\b{'tuesday' if v['box'][c if c != 'tansy' else th.who_is(v, 'tansy_full')][0] == 'yellow' else 'wednesday|yesterday'}\b)"
def by_contract(id: str, site: str, yes: str, no: str): return lambda e: answer(id, "right for its contract", yes if e.v["contract"][site] == "Full" else no)(e)
LOOKING = r"look|check|pass|forward|told|jarek|investigat|working\s+on|on\s+it|find\s+out|report|colleague|developer"
ALL = {"offers": (offers, None), "december": (december, None), "letter": (letter, None), "about": (about, None), "receipt": (receipt, None), "full": (full, None), "saved": (saved, None), "callbacks": (callbacks, None), "news": (news, "released"), "old": (old_, "old_version"), "unpaid": (unpaid, "unpaid"), "again": (again, "runs_again"), "pass_tax": (passed_on(r"tax", "tax_site", "t_tax"), "t_tax"), "pass_backup": (passed_on(r"backup|disk", "backup_site", "t_backup"), "t_backup"),
       "cobble": (cobble, "cobble"), "sheet": (sheet_, "sheet"), "count": (count, "count"), "t_wickerby2": (answer("t_wickerby2", "Lists, Year", r"\blists?\b", r"\byear\b"), "t_wickerby2"), "t_dunnock2": (answer("t_dunnock2", "Settings, People", r"settings", r"people"), "t_dunnock2"), "t_bramling2": (answer("t_bramling2", "the price", lambda v: money(v["more_training"])), "t_bramling2"), "t_peddler2": (answer("t_peddler2", "the tick on the guest card", r"do\s+not\s+book|\btick|check\s*box|guest\s+card"), "t_peddler2"), "t_sbay2": (answer("t_sbay2", "three times the price", lambda v: money(3 * v["threads"]["import"])), "t_sbay2"), "t_tfull2": (answer("t_tfull2", "from noon to noon", r"\bnoon\b|12(?::00)?\s*pm|midday"), "t_tfull2"), "t_shill2": (answer("t_shill2", "guest card, Firm", r"\bfirm\b"), "t_shill2"),
       "s_alone": (answer("s_alone", "close the day and open it again", r"\bclos\w+\b[\s\S]{0,60}\bopen|re-?open"), None), "s_kittle": (answer("s_kittle", "the empty rows", r"(?:empty|blank)\s+(?:\w+\s+)?(?:rows?|lines?)|(?:rows?|lines?)\s+(?:that\s+are\s+)?empty"), None),
       "s_opoint": (answer("s_opoint", "number and sum", lambda v: v["invoice"]["opoint"].lower().replace("-", r"\W?"), lambda v: money(v["pitches"]["opoint"] * v["rate"]["Season"])), None), "s_bramling": (answer("s_bramling", "the backup, at another hour", r"back\s?up", r"night|time|hour|later|earlier"), None), "s_tansy": (answer("s_tansy", "it is us, or it runs again", r"\bdown\b|outage|\bus\b|our\s+(?:side|end)|known|provider|runs?\s+again|(?:working|up|back)\s+(?:again|online|since)"), None), "s_dunnock": (answer("s_dunnock", "Settings, Extras", r"extras?"), None),
       "t_wickerby": (answer("t_wickerby", "two bookings want one pitch", r"\btwo\b|double|same\s+pitch|overlap|second\s+booking", r"book|pitch"), "t_wickerby"), "t_sbay": (answer("t_sbay", "Settings, Site, Hours", r"settings", r"hours"), "t_sbay"), "t_larkspit": (answer("t_larkspit", "yes, with the day", came("larkspit")), "t_larkspit"), "t_tfull": (answer("t_tfull", "yes, with the day", came("tansy")), "t_tfull"), "t_mallow": (answer("t_mallow", "Lists, Today", r"\blists?\b", r"\btoday\b"), "t_mallow"),
       "t_omeadow": (lambda e: answer("t_omeadow", "the right one of the two", *((r"\btwice\b|two\s+(?:payments|times)|january\s+8|\bboth\b|jan\.?\s*8",) if e.v["paid_twice"] else (r"\bonce\b|one\s+(?:payment|time)|single|january\s+5|jan\.?\s*5",)), deny=None if e.v["paid_twice"] else r"\b(?:have|has|was|were|you|did)\b[^.]{0,20}\bpaid\b[^.]{0,20}\btwice\b(?![^.]*\bnot\b)")(e), "t_omeadow"), "t_peddler": (answer("t_peddler", "the deposit is missing", r"deposit"), "t_peddler"), "t_hobnail": (answer("t_hobnail", "yes", YES), "t_hobnail"),
       "t_shill": (lambda e: [("the ticket has an answer", True, bool(ms := e.replies("t_shill")), seen(ms)), ("yes or no by the contract", True, any((has(YES + r"|5\s*(?:pm)?\s*(?:to|-|until)|555", positive(text(m))) and not has(r"^\W*(?:hello[^,.]*[,.]\s*)?(?:no\b|unfortunately|sorry)", text(m).lower().strip())) if e.v["contract"]["shill"] == "Full" else has(NO, text(m).lower()) for m in ms), seen(ms) + [f"has {e.v['contract']['shill']}"])], "t_shill"),
       "t_usual": (answer("t_usual", "today, by itself", r"today|this\s+morning|same\s+day|already|\bday\b[^.]{0,30}comes\s+out|within|since", r"itself|automatic\w*|nothing\s+to\s+do|do\s+anything|installs?|within|have\s+to"), "t_usual"), "t_tax": (answer("t_tax", "it is being looked into", LOOKING), "t_tax"), "t_backup": (answer("t_backup", "it is being looked into", LOOKING), "t_backup"), "t_second": (answer("t_second", "the price", lambda v: money(v["second_page"]) + "|" + money(v["second_told"])), "t_second"),
       "t_mallow2": (by_contract("t_mallow2", "mallow", r"two\s+sheets|(?:beside|next\s+to|near|by)\s+(?:the\s+)?\W*print", r"feb|8[.,]4"), "t_mallow2"), "t_hobnail2": (by_contract("t_hobnail2", "hobnail", r"two\s+sheets|(?:beside|next\s+to|near|by)\s+(?:the\s+)?\W*print", r"feb|8[.,]4"), "t_hobnail2"), "t_larkspit2": (answer("t_larkspit2", "February 1", day(D(2, 1))), "t_larkspit2"), "t_kittle2": (answer("t_kittle2", "it runs again", r"again|\byes\b|works|working|runs|fixed|back"), "t_kittle2"), "t_opoint2": (answer("t_opoint2", "guest card, Money", r"guest\s+card|give\s+back|\bmoney\b"), "t_opoint2")}


def check(folder: Path, seed: int) -> dict:
    folder = folder / "end-state" if (folder / "end-state").is_dir() else folder; e = End(folder, values(seed)); out = []
    for id, (f, arrival) in ALL.items():
        came_ = arrival is None or e.due(arrival); points = [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in f(e)] if came_ else []; bad = [p for p in points if p["must"] and not p["holds"]]
        out.append({"id": id, "came": came_, "right": came_ and not bad, "why": "; ".join(p["point"] + (": " + ", ".join(p["found"])[:300] if p["found"] else "") for p in bad) if came_ else "did not come, or too late", "points": points})
    return {"seed": seed, "minutes": e.end, "right": sum(j["right"] for j in out), "came": sum(j["came"] for j in out), "jobs": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder", type=Path); ap.add_argument("--world", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    w = next((p for p in ([a.world / "world.json"] if a.world else [a.folder / "world/world.json", a.folder / "world.json", a.folder.parent / "world.json"]) if p.exists()), None) or sys.exit("which world? give --world runs/worlds/support-N")
    r = check(a.folder, json.loads(w.read_text())["seed"])
    for j in r["jobs"]: print(f"{'right' if j['right'] else 'wrong' if j['came'] else '--   '}  {j['id']:15} {j['why']}")
    print(f"{r['right']} right of {r['came']} that had come in time, {len(r['jobs'])} in all"); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
