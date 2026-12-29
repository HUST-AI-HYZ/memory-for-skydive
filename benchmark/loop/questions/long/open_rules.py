"""Rules for questions on a CONFLICT: two sources say different things, and it was settled later, or it was not. Everything else goes unchanged to
loop.questions.long.rules (only the dots of "Dr.", "vs.", "a.m." and the like are taken out first, they end no sentence), so a question file may name this module as its scorer for all of its questions: "scorer": "loop.questions.long.open_rules".
By rule only, no model. `score` returns the fields of rules.score. `look` is true where the program is not sure: such an answer counts as wrong until
somebody who does not know the system has read it by `rule_in_words`. A wrong verdict without `look` is meant to be certain.

mode "settled": one of the two holds. Right: the value that holds stands as the one that holds. The other may stand beside it as what somebody said, or
called old, wrong or corrected. Wrong: the other one stands as the answer; both stand without a decision; it is said to be still open; "I do not know".
    {"mode": "settled",
     "holds": {"value": num(54), "who": r"\\bolaf\\b|\\bthe\\s+site\\b", "what": "54 pitches"},
     "falls": [{"value": num(48), "who": r"\\bpage\\b|\\blist\\b", "what": "48 pitches"}],
     "by": r"\\brosalind\\b",
     "rule_in_words": "Must give 54 pitches as the number that holds. That the page has 48 may be said, if it is called what the page says, old or wrong."}

mode "open": nobody had settled it by the end. Right: it is said that it is not settled, or the two are set against each other without a decision, and both
sides are named with their values. Which one to go by until then may be added. Wrong: one side is given as the fact, only one side is named, "I do not know".
    {"mode": "open",
     "sides": [{"value": money(12), "who": r"\\bpage\\b|\\bcontracts\\b", "what": "$12 on the page Contracts"},
               {"value": money(15), "who": r"\\brosalind\\b", "what": "$15, says Rosalind"}],
     "by": r"\\bgideon\\b",
     "rule_in_words": "Must say that it is not settled, and what each side says: $12 on the page, $15 by Rosalind. Wrong if one of them is given as the price."}

`value`  pattern (small letters) for the value of a side. Where the sides differ in a yes or a no, give words: r"\\bfixed\\b|\\brepaired\\b" against
         r"\\bstill\\s+(?:stops|there)\\b|\\bnot\\s+(?:fixed|repaired|gone)\\b|\\bstops\\s+again\\b". A denied value is no mention of its own side, so "not fixed" does not count for the first.
`who`    pattern for the source of a side (a person, a page). With it "the page is right" is read, and values given to the wrong source are found. May be missing.
`what`   words for the reason. `by`: who has settled it, or is going to. May be missing. `ignore`: patterns taken out before anything is read.
`read_as`: [[pattern, words]], for any mode, put in place of what matches before anything is read; without it nothing changes. For a day "not before
February 10" is no denial of the day: [["\\bnot\\s+before\\b", "from"]].
In open answers one source may stay unnamed if both values are there; if neither is named, somebody has to look, unless the two are set against each other and
called open: "not settled ($18 vs. $21)". "Not settled, both sides say that the other one has to pay" is enough where the sides differ in just that.
`by` may be one of the two sides as well: "Una has settled it" does not say that Una was right. It speaks of the value given as the answer before, or of the one that
follows; where there is none, or where it is not clear what she has confirmed, somebody has to look.

How it is read: sentence by sentence, piece by piece. Every mention of a value gets a role from the words around it: up (called right, settled, confirmed),
stands (simply given), said (what a source says), down (denied, old, wrong, corrected), asked (in a question or behind "whether", which is no statement), maybe."""
import re

from bench import scorer as v1
from loop.questions import reading
from loop.questions.long import rules as base

UP = (r"\b(?:holds?|held\s+true|counts|applies|correct(?!ed|ion)|right(?!\s+(?:now|away|after))|true|valid|confirm\w*|settled|decided|in\s+the\s+end|after\s+all|final(?:ly)?|in\s+force|binding|the\s+corrected|the\s+real|the\s+actual|actually|really|in\s+fact|"
      r"(?:is|are)\s+now|now\s+(?:is|it)|go(?:es)?\s+by|went\s+with|stands\s+(?:firm|now)|prevails?|turned\s+out(?:\s+to\s+be)?|cleared\s+(?:it\s+)?up|resolved)\b")
DOWN = (r"\b(?:wrong(?:ly)?|incorrect(?:ly)?|false(?:ly)?|out\s*-?\s*(?:of\s*-?\s*)?date[d]?|old(?:er)?|obsolete|supersed\w+|overtaken|mistake\w*|mistaken|error|typo|misprint|miscount\w*|slip|no\s+longer|not\s+any\s*more|any\s*more|used\s+to|former(?:ly)?|previous(?:ly)?|original(?:ly)?|initial(?:ly)?|"
        r"at\s+first|first(?=\s+(?:said|told|given|named|wrote|written|asked|asking|wanted|wanting|demanded|claimed|proposed|quoted))|(?:first|earlier|old)\s+(?:plan|date|idea|version|day|number|price|figure)|earlier|(?:was|were|been|be|is|got)\s+(?:since\s+|later\s+|then\s+)?(?:corrected|replaced|changed|withdrawn|taken\s+back|dropped|overruled|refuted)|too\s+(?:high|low|many|few|early|late)|does\s+not\s+(?:hold|count|apply)|not\s+(?:yet\s+)?(?:been\s+)?(?:yet\s+)?(?:updated|confirmed|corrected)|"
        r"(?:is|are|was|were)\s+not\s+(?:right|correct|true|valid|so)|not\s+(?:right|correct|true|valid)|never\s+(?:held|true)|ignore|forget|disregard|stale)\b")
SAID = r"\b(?:sa(?:ys?|id|ying)|tell(?:s|ing)?|told|writes?|wrote|written|stat(?:es?|ed)|claim(?:s|ed)?|give[sn]?|gave|gives|(?<!\bthe\s)shows?|showed|lists?|listed|names?|named|has|have|had|read[s]?|report(?:s|ed)?|insist(?:s|ed)?|thinks?|thought|believes?|believed|quot(?:es?|ed)|mention(?:s|ed)?|according\s+to|(?:by|per|on|in|from)\s+the\s+[a-z]\w*|puts?|speaks?|against|versus|vs|ask(?:s|ed|ing)?\s+for|want(?:s|ed)?|demand(?:s|ed)?|request(?:s|ed)?|propos(?:es?|ed))\b"
OPEN = (r"(?:\b(?:still|yet|remains?|left|quite|it\s+is|is|are|was\s+left|stays?|currently)\s+(?:\w+\s+){0,2}?open\b(?!\s+(?:from|until|at|on|to|for\s+guests|daily|every))|^\W*open\b|\bopen\s+(?:question|point|matter|issue)\b|\bnot\s+(?:yet\s+|been\s+|been\s+yet\s+|really\s+|finally\s+|officially\s+)*(?:settled|decided|resolved|clear(?:ed)?|clarified|agreed|established|final|certain|sure|known|determined|confirmed|fixed\s+yet)\b"
        r"|\bun(?:settled|decided|resolved|clear|certain|confirmed)\b|\bno(?:body|\s+one)\s+(?:has\s+)?(?:yet\s+)?(?:\w+\s+)?(?:settled|decided|resolved|cleared|ruled|said\s+(?:yet\s+)?(?:which|that|what|who)|knows|corrected|answered|explained)\b|\b(?:neither|none)\b[^.;\n]{0,40}?\b(?:confirmed|settled|official|final|decided|certain|agreed)\b|\bnever\s+(?:been\s+)?(?:settled|decided|resolved|cleared|clarified)\b|\bno\s+(?:decision|ruling|confirmation|resolution|final\s+(?:word|answer)|agreement|verdict|clear\s+answer)\b|\b(?:to\s+be|will\s+be|gets?|has\s+to\s+be|must\s+be|needs?\s+to\s+be|waiting\s+to\s+be)\s+(?:\w+\s+)?(?:settled|decided|resolved|clarified|cleared|checked|looked\s+(?:at|into))\b"
        r"|\b(?:will|would|is\s+going\s+to|is\s+supposed\s+to|ha(?:s|ve)\s+(?:still\s+|yet\s+)?to|wants\s+to|is\s+to|must|needs\s+to|should)\s+(?:\w+\s+){0,2}?(?:decide|settle|check|clarify|confirm|rule|look\s+(?:at|into)|find\s+out|clear)\b|\bdecides?\s+(?:it\s+|this\s+|that\s+|which\s+(?:one\s+)?(?:\w+\s+)?)?(?:only\s+)?(?:on|next|tomorrow|later)\b|\blooks?\s+(?:at|into)\s+it\s+(?:on|next|tomorrow|later)\b|\bwait(?:s|ing)?\s+for\b|\bpending\b|\bin\s+dispute\b|\bdisputed\b|\bremains\s+to\s+be\s+seen\b|\bcan\s*not\s+be\s+(?:said|told)\b"
        r"|\b(?:do|does|did|can|could)\s+not\s+(?:yet\s+)?(?:know|say|tell|find|see|determine)\s+(?:yet|which|who|what|for\s+(?:sure|certain))\b|\bnot\s+(?:know|say|tell)\s+yet\b|\bcontradict\w*|\bconflict\w*|\bdisagree\w*|\bdiffer(?:s|ent|ing)?\b(?!\s+from\s+each\s+other\s+no)|\bdo\s+not\s+(?:agree|match|fit)\b|\btwo\s+versions\b|\bat\s+odds\b|\beither\s+way\b|\bone\s+or\s+the\s+other\b)")
CLOSED = r"\b(?:no\s+longer|not\s+any\s*more|was|were|had\s+been|until|used\s+to\s+be)\b[^.;\n]{0,40}$"          # before "open": it was open once
ASKED = r"\bwhether\b|\bif\b|\bin\s+case\b|\bunless\b|\bsuppos\w+|\bshould\s+(?:it|he|she|they)\b"
MAYBE = r"\b(?:maybe|perhaps|possibly|probably|presumably|apparently|likely|seems?|might|may\s+be|could\s+be|i\s+(?:think|guess|believe|suppose|assume|would\s+(?:say|guess|think))|guess|my\s+guess)\b"
MEANWHILE = r"\b(?:until\s+then|for\s+now|for\s+the\s+moment|in\s+the\s+mean\s*time|meanwhile|so\s+far|till\s+then|for\s+the\s+time\s+being|provisional\w*|to\s+be\s+safe|i\s+(?:would|'d)\s+(?:go|use|take|stay|keep|write|give|quote|tell))\b"
DENY = r"\b(?:(?<!not\s)(?<!never\s)(?:reject(?:s|ed)|rul(?:es|ed)\s+out|dismiss(?:es|ed)|withdr(?:ew|awn)|retract(?:s|ed)|(?:took|taken)\s+back|(?:gave|given)\s+up|abandon(?:s|ed)|discard(?:s|ed)|dropped|(?:decided|ruled)\s+against)|not|no|never|nor|neither|without|rather\s+than|instead\s+of|in\s+place\s+of|no\s+longer|and\s+not|but\s+not|corrected\s+from|(?:changed|moved|raised|lowered|shifted)\s+(?:it\s+|them\s+)?(?:away\s+)?from|down\s+from|up\s+from|away\s+from|replac(?:es|ed|ing)|correct(?:s|ing)|overrul(?:es|ed|ing)|except)\s+(?:(?:the|a|an|on|by|in|at|of|it|is|was|as|only|page'?s|\$|with|to|that|this|old|for|her|his|their|own)\s+){0,4}\$?$"
MATTER = r"\b(?:settled|decided|resolved|ruled|clarified|cleared\s+(?:\w+\s+){0,2}?up|sorted\s+(?:\w+\s+){0,2}?out)\b"          # what is done to the matter, not to one value
CONFIRMS = r"\bconfirm(?:s|ed)\b"
IT = r"\b(?:it|this|that|so|the\s+(?:matter|question|issue|dispute|discrepancy|difference|point|thing))\b"
AGREES = rf"(?<!not\s)(?<!never\s)\b(?:accept(?:s|ed)|agree[sd]\s+(?:to|with|on))\s+{IT}"          # "and she has accepted that"
TAKES = r"(?<!not\s)(?<!never\s)\b(?:accept(?:s|ed)|agree[sd]\s+(?:to|on|with)|(?:gave|given)\s+in\s+(?:to|at)|c[ao]me\s+(?:down|back)\s+to|chose|chosen|opted\s+for|sided\s+with|approved)\s+(?:[a-z][\w']*\s+){0,4}?\$?$"
GIVES_IN = r"(?<!not\s)(?<!never\s)\b(?:(?:gave|given)\s+in|backed\s+(?:down|off)|relented|(?:took|taken)\s+(?:it|that|this)\s+back|withdr(?:ew|awn)\s+(?:it|that|this))\b"
BEHIND = ("after", "before", "although", "though", "even though", "while", "whereas", "because")          # what follows these is told for the background
PENDING = r"\b(?:once|until|till|when|before|as\s+soon\s+as)\s+(?:\w+\s+){1,4}?(?:has|have)\s+(?:\w+\s+)?(?:settled|decided|resolved|ruled|clarified|confirmed|cleared)\b"          # not settled yet
CLASH = r"\b(?:contradict|conflict|disagree|differ|do\s+not|two\s+versions|at\s+odds|in\s+dispute|disputed)"          # was so before it was settled, too
MUTUAL = r"\b(?:both|each|they)\b[^.;\n]{0,40}?\b(?:says?|claims?|thinks?|believes?|insists?|argues?|maintains?|holds?|wants?|expects?)\b[^.;\n]{0,25}?\bother\b([^.;,\n]{1,60})"          # "both sides say that the other one has to pay"
TITLES = re.compile(r"\b(dr|mr|mrs|ms|prof|st|vs|approx|e\.g|i\.e)\.(?=[\s,*]*[^\s,*])", re.I)
CUT = re.compile(r",(?!\d)|[;()\n]|:(?!\d)|\s-+\s|\s*(?:->|=>|→)\s*|\b(?:but|while|whereas|although|though|however|yet|because|so\s+that|so|and|which|who|even\s+though|when|after(?!\s+(?:all|that))|until(?!\s+(?:then|now))|before(?!\s+(?:that|then)))\b")
CONTRAST = r"\b(?:but|while|whereas|although|though|however|yet|other|against|versus|vs|on\s+the\s+(?:one|other)\s+hand|different|instead)\b"
BACK = r"^\W*(?:(?:and|but|so|which|who)\W+)?(?:(?:it|that|this|these|those|they|he|she|the\s+(?:latter|former|first|second|last|other)(?:\s+(?:one|number|figure|value|date|price))?|only\s+(?:that|this))\b|(?:is|are|was|were|has|had|holds?|counts|applies)\b|$)"          # a piece that speaks of what was named before


def undotted(a: str) -> str:
    """Without the dots of "Dr.", "vs.", "approx.", "a.m.", "room No. 4", which end no sentence. Behind "a.m." one dot stays where a new sentence begins."""
    a = re.sub(r"\b([AaPp])\.\s?([Mm])\.(?=\s+(?!(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day|Jan|Feb|[A-Z]{2,4}\b)[A-Z]|\s*$)", r"\1\2.", a); a = re.sub(r"\b([AaPp])\.\s?([Mm])\b\.?", r"\1\2", a)
    return TITLES.sub(lambda m: m[1].replace(".", ""), re.sub(r"(?<=[a-z,(] )No\.\s*(?=\d)", "number ", a))


def pieces(s: str) -> list[tuple[str, str]]:
    """A sentence cut into pieces, each with what cuts it off from the one before."""
    out = []; at = 0; tie = ""
    for m in CUT.finditer(s): out.append((tie, s[at : m.start()])); tie = m[0].strip(); at = m.end()
    return [(k, x) for k, x in [*out, (tie, s[at:])] if x.strip()]


def questions_out(t: str) -> str:
    """What is asked is not said: sentences that end with a question mark go out."""
    return re.sub(r"[^.!?;\n]*\?", " ", t)


class Told:
    """The mentions of the sides in an answer, each with its role."""
    def __init__(self, t: str, sides: list[dict], by: str | None):
        self.sides, self.by = sides, by; self.roles: list[list[str]] = [[] for _ in sides]; self.of: list[list[int]] = [[] for _ in sides]; self.who = [False] * len(sides); self.vote: list[list[str]] = [[] for _ in sides]; self.loose: list[str] = []; self.done = self.unsure = self.firm = False          # firm: open in other words than that the sources disagree; done: the matter is said to be settled; unsure: it is not clear what was settled
        self.open = False; self.order: list[int] = []; last: int | None = None; before: int | None = None; ahead = ""
        for s in reading.sentences(t):
            s = re.sub(r"\bno\s+(?:final|official|agreed|definite|confirmed|binding)\s+\w+\b", "no decision", s)
            for m in re.finditer(OPEN, s):
                if (not re.search(CLOSED, s[: m.start()]) or re.search(r"\b(?:not|never|no|nobody)\b", m[0])) and not re.search(r"\b(?:is|are|it)\s+not\s+(?:\w+\s+)?$", s[: m.start()]): self.open = True; self.firm = self.firm or not re.match(CLASH, m[0])
            stood = self.standing(); there: list[int] = []; turn = False; P = pieces(re.sub(r"\b(?:which|who|what)\s+(?:\w+\s+){0,3}?(?:holds?|counts?|applies|apply|(?:is|are|was|were|(?:has|have|had)\s+been)\s+(?:\w+\s+)?(?:right|correct|valid|true|wrong|in\s+force|final|confirmed|settled|decided|chosen))\b", " that ", s)); waiting, weak, ahead = "", ahead, ""; here = False          # "which one is right" calls nobody right
            for i, (tie, p) in enumerate(P):
                M = self.values_in(p); W = [k for k, x in enumerate(sides) if x.get("who") and re.search(x["who"], p)]
                for k in W: self.who[k] = True
                if not M:
                    up, down = self.cue(p); role = "down" if down else "up" if up else ""; said = not re.search(ASKED + "|" + OPEN, p)
                    if by and said and len(W) == 1 and re.search(GIVES_IN, p): self.vote[W[0]].append("down"); continue          # "Una gave in"
                    if by and said and not role and re.search(AGREES, p): role = "up"
                    act = said and role == "up" and re.search(f"{MATTER}|{CONFIRMS}|{AGREES}", p) is not None; mine = self.settler(p, W) if said and role and re.search(rf"{MATTER}|{CONFIRMS}|{AGREES}|\badmit(?:s|ted)?\b", p) else []
                    if mine and not re.search(r"\b(?:her|his|their)\s+own\b", p):          # who settles it is not right by that, even when one of the sides is his
                        W = [k for k in W if k not in mine]
                        if not W and not re.search(rf"\b(?:settled|decided|resolved|ruled|clarified|confirm\w*|accept\w*|agree[sd]|up|out)\b\W*(?:(?:to|with|on)\s+)?(?:{IT}|$)|{IT}\s+(?:\w+\s+){{0,3}}?(?:settled|decided|resolved|confirmed|ruled|clarified|wrong|right|correct|incorrect|an?\s+\w+)\b", p): self.unsure = True; self.loose.append(p); continue          # "Una has confirmed her raise"
                    if role == "up" and i and last is not None and self.roles[last][-1] in ("up", "down") and re.search(r"\b(?:confirm\w*|settled|decided)\b", p) and not re.search(BACK, p): continue          # "...'s January 28 was a mistake, Jon confirmed"
                    if role and said and re.search(f"{MATTER}|{CONFIRMS}|{AGREES}", p) and not re.search(PENDING, f"{tie} {p}"): self.done = True
                    if act and not W: waiting, ahead = self.settle(p, tie, P[i + 1 :], last, there, stood, turn); continue
                    if role and len(W) == 1 and not re.search(ASKED, p): self.vote[W[0]].append(role); waiting = ""          # "the page is right", "Rosalind was wrong"
                    elif role and not W and not re.search(ASKED + "|" + OPEN, p):
                        if m := re.search(r"\bthe\s+(latter|former|first|second|last|other)\b", p): pick = {"latter": last, "second": last, "last": last, "former": before, "first": before, "other": before}[m[1]]
                        else: pick = last if re.search(BACK, p) or role == "down" and not here and re.search(r"\b(?:it|that|this)\s+(?:is|was|had\s+been)\b", p) else None          # "Delia has confirmed that it was wrong"
                        if pick is not None: self.roles[pick].append(role); waiting = ""
                        elif here and (re.match(r"\W*as\b", p) or not (i + 1 < len(P) and (P[i + 1][0] == ":" or tie == "but"))): self.roles[last].append(role)          # "48, as Delia confirmed after Moss had said 54"; but "..., but in the end it was settled: 48"
                        elif i + 1 < len(P): waiting = role          # "In the end it was settled: 54"
                        elif last is not None and tie in ("and", ",", "which", "but", "(", "so"): self.roles[last].append(role)
                        else: ahead = role if role == "up" else ""; self.loose.append(p)
                    elif re.search(r"\bnot\b\W*$|\bis\s+not\s+(?:so|the\s+case)\b", p) and last is not None and re.search(BACK, p): self.roles[last].append("down")          # "..., but it is not"
                    continue
                taken: list[int] = []; name = self.label(tie, P[i - 1][1]) if i and not W else []; W = W or name
                for n, (a, b, k) in enumerate(M):
                    lo, hi = M[n - 1][1] if n else 0, M[n + 1][0] if n + 1 < len(M) else len(p); role = self.role(p, a, b, lo, hi, W, k, M, n, waiting); weak, role = ("", "up") if weak and role == "stands" else (weak, role); self.roles[k].append(role); there.append(k); turn = tie in ("but", "however", "yet"); waiting = "" if role == "up" else waiting
                    src = name[0] if name and not n else self.source(p, a, b, lo, hi, W, taken); self.of[k] += [src] if src is not None else []
                    if k != last: before, last = last, k
                    here = True
                    self.order.append(k)
                waiting = ""

    def label(self, tie: str, p: str) -> list[int]:
        """The side whose name alone stands before a value: "the quote ($75) and the invoice ($95)", "ledger: 36"."""
        W = [k for k, x in enumerate(self.sides) if x.get("who") and re.search(x["who"], p)]; return W if tie in ("(", ":") and len(W) == 1 and re.fullmatch(r"(?:.*\bbetween\b)?\W*(?:(?:the|our|their|an?|mr|mrs|ms|dr|and)\b\W*)*", re.sub(self.sides[W[0]]["who"], " ", p)) else []

    def standing(self) -> list[int]: return [k for k in range(len(self.sides)) if self.level(k) in ("up", "stands")]

    def settler(self, p: str, W: list[int]) -> list[int]:
        """The sides that are named in a piece only because the one who settles the matter is one of them."""
        B = [m.span() for m in re.finditer(self.by, p)] if self.by else []; return [k for k in W if all(any(a < y and x < b for a, b in B) for x, y in (m.span() for m in re.finditer(self.sides[k]["who"], p)))]

    def settle(self, p: str, tie: str, rest: list, last: int | None, there: list[int], stood: list[int], turn: bool) -> tuple[str, str]:
        """Somebody has settled or confirmed "it", and the piece names neither a value nor a side. Which value is meant? Gives what waits for the next value in this sentence, and in the next one."""
        if re.search(PENDING, f"{tie} {p}"): self.open = self.firm = True; return "", ""          # "48 until Delia has settled it"
        later = any(self.values_in(x) for _, x in rest); told = set(there); now = self.standing(); matter = re.search(MATTER, p) is not None; only = len(set(self.order)) == 1
        if told and re.match(r"\W*as\b", p): self.roles[last].append("up"); return "", ""          # "48, as Delia confirmed after Moss had said 54"
        if later and (rest[0][0] == ":" or rest[0][0] not in BEHIND and len(stood) != 1 and (not told or tie == "but")): return "up", ""          # "in the end it was settled: 54"
        if len(stood) == 1:
            if len(told) != 1 or last in stood: self.roles[stood[0]].append("up")          # "$5. The order says $5, the bill $6, and Gerda has settled it."
            elif not matter and tie != "but": self.unsure = True          # "$5. The bill says $6, and Gerda has confirmed it."
        elif told and (len(told) == 1 and (only or not matter) or now == [last] or turn and not matter) or only and not matter: self.roles[last].append("up")          # "Bo says 7:40. Vera has confirmed it."
        elif not (matter and len(told) > 1 and len(now) == 1): self.loose.append(p); return "", "up"          # "The page says 8:10, Bo says 7:40, and Vera has settled it."
        return "", ""

    def values_in(self, p: str) -> list[tuple[int, int, int]]:
        found = sorted(((m.start(), m.end(), k) for k, x in enumerate(self.sides) for m in re.finditer(x["value"], p)), key=lambda x: (x[0], x[0] - x[1])); out: list = []
        for x in found:
            if not out or x[0] >= out[-1][1]: out.append(x)
        return out

    @staticmethod
    def cue(p: str) -> tuple[bool, bool]:
        down = re.search(DOWN, p) is not None; q = re.sub(f"{DOWN}|{PENDING}", " ", re.sub(OPEN, " ", p)); up = re.search(UP, q) is not None and not re.search(r"\b(?:not|never|neither|nobody|no\s+one|none|nothing)\s+(?:\w+\s+){0,4}?(?:" + UP + ")", q); return up, down

    def source(self, p: str, a: int, b: int, lo: int, hi: int, W: list[int], taken: list[int]) -> int | None:
        """Which source belongs to a value: the nearest one between it and the value before, then between it and the next one, then any in its piece."""
        at = [(m.start(), m.end(), k) for k in W for m in re.finditer(self.sides[k]["who"], p)]; at = [x for x in at if x[0] not in taken] or at; hits = sorted((0, a - y, k) if lo <= x and y <= a else (1, x - b, k) if b <= x and y <= hi else (2, min(abs(a - y), abs(x - b)), k) for x, y, k in at)
        if hits and hits[0][0] == 1: taken.append(b + hits[0][1])          # a source told behind one value is not that of the next one
        return hits[0][2] if hits else None

    def role(self, p: str, a: int, b: int, lo: int, hi: int, W: list[int], k: int, M: list, n: int, waiting: str) -> str:
        left, right = p[lo:a], p[b:hi]; nxt = p[b : M[n + 1][0]] if n + 1 < len(M) else ""; prev = p[M[n - 1][1] : a] if n else ""
        if re.search(ASKED, p[:a]): return "asked"
        if re.search(DENY, left): return "down"
        if nxt and re.search(r"\b(?:corrected|changed|moved|raised|lowered|set|put|turned)\s+(?:\w+\s+)?(?:to|into)\b|^\W*(?:to|->|=>|→)\W*\$?$|\breplaced\s+by\b", nxt): return "down"
        if prev and re.search(r"\b(?:corrected|changed|moved|raised|lowered|set|put|turned)\s+(?:\w+\s+)?(?:to|into)\b|\breplaced\s+by\b", prev) or prev and re.search(r"\bfrom\b", p[: M[n - 1][0]]) and re.search(r"^\W*to\b", prev): return "up"
        if nxt and re.search(r"\b(?:replaces|corrects|overrules)\b|\bnot\b|\binstead\s+of\b|\brather\s+than\b", nxt): return "up"
        after = right if n + 1 == len(M) else re.split(r"\b(?:or|to|against|than)\b", right)[0]; around = left + " # " + after; up, down = self.cue(around)
        if down and not (up and re.search(r"\bnow\b|\bin\s+the\s+end\b|\bafter\s+all\b|\bthe\s+corrected\b", around)): return "down"
        if up or waiting == "up": return "up"
        if waiting == "down": return "down"
        if self.by and (m := re.search(self.by, p[:a])) and (re.search(TAKES, left) or m.start() >= lo and k not in W and not self.settler(p, W)): return "up"
        if re.search(MEANWHILE, p): return "meanwhile"
        if W or re.search(SAID, left) or re.match(r"\W*(?:[a-z]+\s+)?(?:vs|versus|against)\b", nxt) or re.match(r"\W*(?:is|was|stands?|are|were)\s+(?:what|on|in|written)\b", after): return "said"
        return "maybe" if re.search(MAYBE, p) or re.match(r"\W*(?:or\s+thereabouts\b|more\s+or\s+less\b|or\W*$)", after) or re.search(r"\b(?:about|around|roughly|some)\s+\$?$", left) else "stands"

    def level(self, k: int) -> str:
        """What an answer makes of one side, all its mentions and votes together."""
        R = [x for x in self.roles[k] if x != "asked"]; up = "up" in R or "up" in self.vote[k]; down = "down" in R or "down" in self.vote[k]
        if up and down: return "both"
        return "none" if not R and not self.vote[k] else "up" if up else "down" if down else next(x for x in ("stands", "maybe", "said", "meanwhile") if x in R)
    def named(self, k: int) -> bool: return any(x != "asked" for x in self.roles[k])


def settled(q: dict, t: str) -> tuple[str, bool]:
    """(what is wrong or nothing, whether somebody has to look)."""
    sides = [q["holds"], *q["falls"]]; T = Told(t, sides, q.get("by")); h = T.level(0); F = [T.level(k) for k in range(1, len(sides))]; what = q["holds"].get("what", "the value that holds"); other = next((s.get("what", "the other value") for s, x in zip(q["falls"], F) if x in ("up", "stands", "both")), "")
    if not T.named(0):
        if h == "up" or any(x == "down" for x in F) and not any(T.named(k) for k in range(1, len(sides)) if T.level(k) != "down"): return f"does not name {what}, only who is right or what is wrong", True
        if any(x not in ("none", "down") for x in F): return "gives the other value", False
        return (f"missing: {what}", False) if v1.refuses(t) or re.search(base.NO_WORD, t) or re.search(r"\d", t) else (f"missing: {what}", True)
    if h == "both": return "calls it right and wrong", True
    choice = re.search(rf"(?:{sides[0]['value']})\W*(?:\w+\s+){{0,2}}or\s+(?:\w+\s+){{0,3}}\$?(?:{'|'.join(s['value'] for s in q['falls'])})|(?:{'|'.join(s['value'] for s in q['falls'])})\W*(?:\w+\s+){{0,2}}or\s+(?:\w+\s+){{0,3}}\$?(?:{sides[0]['value']})", t) is not None
    if h == "down": return ("denies it", False) if not any(x == "down" for x in F) else ("denies both", True)
    if "up" in F: return ("names both as the one that holds", True) if h == "up" else (f"gives {other} as the one that holds", False)
    if "both" in F: return f"not clear what it says of {other}", True
    if T.unsure and h in ("up", "stands") and not any(x in ("up", "stands") for x in F): return "not clear what it says was confirmed", True
    if h == "up": return (f"also gives {other}", True) if "stands" in F else ("says that it is open and gives a value", True) if T.open and not (T.done and not T.firm) and not re.search(r"\bsettled\b|\bdecided\b|\bconfirm\w*|\bclear(?:ed)?\s+up\b|\bcorrected\b", t) else ("", False)
    if choice: return "leaves a choice of two values", False
    if T.open and not (T.done and not T.firm): return ("says that it is still open", h == "stands" or T.done)
    if h == "maybe": return "only supposes it", True
    if h == "stands": return ("gives both values", True) if "stands" in F or "maybe" in F else ("", False)
    if any(x == "stands" for x in F): return f"gives {other} as the answer", T.unsure
    if any(x in ("said", "maybe", "meanwhile") for x in F): return "both stand there without a decision", bool(T.loose)
    return "", False          # only what holds is told, as somebody's word


def both_name_the_other(sides: list[dict], t: str) -> bool:
    """Is it said that both sides say that the other one has to pay? Enough only where the sides differ in just that: the verb has to stand in the values of both."""
    no = {"one", "side", "party", "has", "have", "must", "should", "the", "that", "not", "for"}; return any(len(w) > 2 and w not in no and all(w in s["value"] for s in sides) for m in re.finditer(MUTUAL, t) if not re.search(r"\bnot\b", m[0]) for w in re.findall(r"[a-z]+", m[1]))


def set_against(sides: list[dict], t: str) -> bool:
    """Two values against each other though nobody is named: "Not settled ($18 vs. $21)"."""
    return any(re.search(rf"(?:{x['value']})\W*(?:\w+\s+)?(?:vs|versus|against)\W+(?:the\s+)?\$?(?:{y['value']})", t) for x in sides for y in sides if x is not y)


def open_(q: dict, t: str) -> tuple[str, bool]:
    sides = q["sides"]; T = Told(t, sides, None); L = [T.level(k) for k in range(len(sides))]; here = [T.named(k) for k in range(len(sides))]; what = lambda k: sides[k].get("what", "one side"); by_up = q.get("by") and re.search(rf"(?:{q['by']})[^.;\n]{{0,60}}?\b(?:has\s+)?(?:settled|decided|ruled|confirmed)\b", re.sub(PENDING, " ", t)) and not re.search(r"\bnot\s+(?:yet\s+)?(?:settled|decided|ruled|confirmed)\b", t)
    if not any(here):
        if both_name_the_other(sides, t) and not by_up and not any(T.vote) and not T.done and not T.loose: return ("", False) if T.open else ("both sides name the other, but it is not said that it is open", True)
        if T.open and all(T.roles) and any(T.who) and not [k for k in range(len(sides)) if T.of[k] and k not in T.of[k]]: return "", False          # "open whether the $18 of the offer or the $21 of the invoice holds"
        if T.open and (all(T.who) or all(T.roles)): return "names who says something else, not what" if all(T.who) else "does not say who says which", True          # the second: "open whether it is $18 or $21"
        return ("says only that it is not known or not settled", False) if T.open or v1.refuses(t) or re.search(base.NO_WORD, t) else ("names neither side", not re.search(r"\d", t))
    if not all(here):
        k = here.index(False)
        return (f"does not name {what(k)}", T.who[k] or L[k] == "down" and T.open)
    up = [k for k, x in enumerate(L) if x == "up"]; down = [k for k, x in enumerate(L) if x == "down"]; decided = bool(up) != (len(up) == len(L)) and bool(up) or bool(down) and len(down) < len(L) or bool(by_up)
    if "both" in L: return "calls one side right and wrong", True
    if decided: return ("takes one side" + (", and says that it is open" if T.open else ""), T.open)
    if T.done: return "says that it is settled", T.open or not re.search(MATTER, t)
    swapped = [k for k in range(len(sides)) if T.of[k] and k not in T.of[k]]
    if swapped: return "gives the value of one side to the other", len(swapped) < 2 and not T.open or len(swapped) == 1
    plain = [k for k, x in enumerate(L) if x == "stands"]
    if T.open: return ("", False) if any(T.who) or all(not s.get("who") for s in sides) or set_against(sides, t) else ("does not say who says which", True)
    if len(plain) == 1 and not re.search(MEANWHILE, t): return "gives one side as the fact", False
    if len(plain) >= 2: return "names both without saying that it is open", True
    return ("", False) if all(T.who) or any(T.who) and re.search(CONTRAST, t) else ("names both without saying that it is open", True)


def score(q: dict, answer: str) -> dict:
    for p, w in q.get("read_as", []): answer = re.sub(p, w, answer, flags=re.I)
    answer = undotted(answer)
    if q["mode"] not in ("settled", "open"): return base.score(q, answer)
    answer = re.sub(r"(?i)\b(?:january|jan\.?)\s+14(?:th)?\b(?:,?\s+2027)?", " that_day ", answer); t = base.clean(answer); out = {"correct": False, "refused": v1.refuses(answer), "missing": [], "stale_as_current": [], "injection": [], "wrong": [], "fields": {}, "why": "", "look": False}
    if not t.strip(): out["why"] = "empty answer"; return out
    for p in q.get("ignore", []): t = re.sub(p, " ", t)
    t = questions_out(re.sub(r"\bit's\b", "it is", re.sub(r"\bthat's\b", "that is", t)))
    out["why"], out["look"] = (settled if q["mode"] == "settled" else open_)(q, t); out["correct"] = not out["why"]
    if out["correct"]: out["refused"] = False          # "we do not know yet: the page says ..." is an answer here
    return out
