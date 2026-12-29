"""How things may be written: patterns for days, times, sums, numbers with their unit, and words with one wrong letter. The facts look
for them on frames and in transcripts, the rules of the questions in answers. All patterns are for text in small letters."""
import datetime as dt, re

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
ORDINAL = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}


def spell(n: int) -> str:
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10 - 2] + (r"[-\s]" + ONES[n % 10] if n % 10 else "")
    if n < 1000: return rf"(?:{ONES[n // 100]}{'|an?' if n < 200 else ''})\s+hundred" + (rf"\s+(?:and\s+)?{spell(n % 100)}" if n % 100 else "")
    return rf"{spell(n // 1000)}\s+thousand" + (rf",?\s+(?:and\s+)?{spell(n % 1000)}" if n % 1000 else "")


def ordinal(n: int) -> str:
    last = ONES[n] if n < 20 else ONES[n % 10] if n % 10 else ""; word = ORDINAL.get(last, last + "th") if last else TENS[n // 10 - 2][:-1] + "ieth"; return word if n < 20 or n % 10 == 0 else rf"{TENS[n // 10 - 2]}[-\s]{word}"


def one_wrong(word: str) -> str:
    """The word, also with one letter wrong, missing or too many."""
    return "(?:" + "|".join(dict.fromkeys([re.escape(word), *(re.escape(word[:i]) + r"\w{0,2}" + re.escape(word[i + 1 :]) for i in range(len(word)))])) + ")"


def W(phrase: str) -> str:
    """Words in their order; long ones may hold one wrong letter."""
    return r"\W+".join(one_wrong(w) if len(w) >= 6 and w.isalpha() else re.escape(w) for w in phrase.lower().split())


def loosen(pattern: str) -> str:
    """An older pattern in which every long word may hold one wrong letter."""
    return re.sub(r"\\.|\[[^\]]*\]|\{[^}]*\}|[a-z]{7,}", lambda m: one_wrong(m[0]) if m[0][0].isalpha() else m[0], pattern)


def num(n: int) -> str:
    """A number, also with a comma or in words."""
    t = f"{n:,}".replace(",", r"[,.\s]?"); return rf"(?:(?<![\d.,:/$-]){t}(?:\.00)?(?!\d|[.,:]\d|/\d)|\b{spell(n)}\b(?![-\s]+(?:{'|'.join(ONES[1:20])}|hundred|thousand)\b))"


def money(n: float) -> str:
    if n != int(n): a, b = f"{n:,.2f}".split("."); return rf"(?<![\d.,]){a.replace(',', '[,.]?')}[.,]{b}(?!\d)" + (rf"|(?<![\d.,]){a.replace(',', '[,.]?')}[.,]{b[0]}(?!\d)" if b[1] == "0" else "")
    t = f"{int(n):,}".replace(",", r"[,.\s]?"); return rf"(?:(?<![\d.,:/]){t}(?:\.00)?(?!\d|[.,:]\d|/\d|\s*(?:pm|am|%)\b)|\b{spell(int(n))}\s+dollars)"


def with_unit(n: int, units: str) -> str:
    return rf"(?:(?<![\d.,]){f'{n:,}'.replace(',', '[,.]?')}|\b{spell(n)})(?:\s|-)*(?:{units})"


def day(d: dt.date, bare: bool = True) -> str:
    """A day: January 27, Jan. 27th, 27 Jan, the 27th of January, 1/27, 27/1, 2027-01-27, 01/27/27, the twenty-seventh; as an end of "25 to 27 January"."""
    m, n = f"{d:%B}".lower(), d.day; s = "st" if n in (1, 21, 31) else "nd" if n in (2, 22) else "rd" if n in (3, 23) else "th"; month = rf"(?:{one_wrong(m)}|{m[:3]}\b\.?)" if len(m) > 5 else rf"(?:{m}|{m[:3]}\b\.?)"; w = ordinal(n); on = r"(?:st|nd|rd|th)?\s*(?:-|to|and|until|till|through|or)\s*(?:the\s+)?"
    out = [rf"\b{month}\s*(?:the\s+)?0?{n}(?:st|nd|rd|th)?(?!\d|:\d)", rf"(?<!\d)0?{n}(?:st|nd|rd|th)?\.?\s*(?:of\s+)?{month}", rf"(?<![\d/.])0?{d.month}/0?{n}(?:/(?:20)?27)?(?![\d/])", rf"2027-0?{d.month}-0?{n}(?!\d)", rf"(?<![-\w])(?<!twenty\s)(?<!thirty\s){w}\s+(?:day\s+)?(?:of\s+)?{month}", rf"\b{month}\s+(?:the\s+)?{w}\b", rf"(?<!\d){n}{on}\d{{1,2}}(?:st|nd|rd|th)?\s*(?:of\s+)?{month}"]
    if n > 12: out += [rf"\b{month}\s*(?:the\s+)?\d{{1,2}}{on}{n}(?!\d|:\d|/|\s*(?:[ap]\.?m|inch|pounds|people|children))", rf"(?<![\d/.]){n}/0?{d.month}(?![\d/])"]
    if bare: out += [rf"(?<!\d){n}{s}\b"] + ([rf"\bthe\s+{w}\b"] if n > 12 else [])
    return "(?:" + "|".join(out) + ")"


def clock(t: str, pm: bool = True, words: bool = True) -> str:
    """5:30 PM, 5.30, 17:30, half past five."""
    h, q = (int(x) for x in t.split(":")); H = "twelve one two three four five six seven eight nine ten eleven twelve".split(); late = h % 12 + 12 if pm else h; out = [rf"(?<![\d:.])0?{h}[:.]{q:02d}(?![\d:])", rf"(?<![\d:.]){late:02d}[:.]{q:02d}(?![\d:])"]
    if q == 0: out += [rf"(?<![\d:.])0?{h}\s*(?:[ap]\.?m\b|o'?clock)", rf"\b{H[h % 12]}\s+o'?clock"]
    if words and q: past, to = ("half" if q == 30 else "quarter" if q == 15 else spell(q)) if q <= 30 else "", ("quarter" if q == 45 else spell(60 - q)) if q > 30 else ""; out += [rf"\b{past}(?:\s+minutes)?\s+past\s+(?:{H[h % 12]}|{h})\b"] if past else [rf"\b{to}(?:\s+minutes)?\s+(?:to|before)\s+(?:{H[(h + 1) % 12]}|{h % 12 + 1})\b"]; out += [rf"\b{H[h % 12]}\s+{spell(q)}\b"]
    return "(?:" + "|".join(out) + ")"


def span(window: str) -> str:
    """Two times as a stretch: "8:30 to 10:30 AM"; the first one is enough if the second one follows."""
    a, b = (re.search(r"\d+(?::\d\d)?|noon", x)[0] for x in window.split(" to ")); f = lambda x: r"(?:noon|12(?::00)?)" if x == "noon" else rf"0?{x.split(':')[0]}(?:[:.]{x.split(':')[1]})" + ("" if x.split(":")[1] != "00" else "?") if ":" in x else rf"0?{x}(?::00)?"; h = lambda x: "" if x == "noon" else rf"|{int(x.split(':')[0]) % 12 + 12}:{x.split(':')[1] if ':' in x else '00'}"; mid = r"\s*(?:[ap]\.?m\.?)?\s*(?:to|and|until|till|-)\s*"
    return rf"(?<![\d:])(?:{f(a)}{h(a)}){mid}(?:{f(b)}{h(b)})(?!\d)"
