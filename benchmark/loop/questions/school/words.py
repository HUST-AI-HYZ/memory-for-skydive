"""Ways of saying a length of time, for the forms and threads of the school that ask for one."""
from loop.long.say import num

HOURS = ("", "one", "two", "three", "four", "five", "six")


def lasts(n: int) -> str:
    """n minutes, said in any usual way: 205 minutes, 3 h 25, 3:25 hours, three hours (and) twenty-five (minutes), and for quarters "three and a half hours"."""
    h, m = divmod(n, 60); out = [num(n) + r"\s*-?\s*min\w*"]
    if h:
        H = rf"(?:{h}|{HOURS[h]}{'|an?' if h == 1 else ''})"; hour = r"\s*-?\s*(?:hours?|hrs?|h)\b"; end = r"(?!\s*-?\s*(?:hours?|hrs?|h)\b)"
        if m: out += [rf"\b{H}{hour}\W{{0,3}}(?:and\s+)?{num(m)}(?:\s*(?:m|min\w*)\b)?{end}", rf"(?<![\d:.]){h}:{m:02d}\s*(?:hours?|hrs?|h)\b"]
        else: out.append(rf"\b{H}{hour}(?!\W*(?:and\s+)?(?:a\s+(?:half|quarter)|three\s+quarters|0?[1-9]|(?:five|ten|fifteen|twenty|thirty|forty|fifty)\b))")
        part, dec, sign = {15: (r"a\s+quarter", "25", r"1/4|¼"), 30: (r"a\s+half", "5", r"1/2|½"), 45: (r"three[\s-]+quarters", "75", r"3/4|¾")}.get(m, ("", "", ""))
        if part: out += [rf"\b{H}(?:{hour})?\s+and\s+{part}(?:{hour})?", rf"(?<![\d.]){h}[.,]{dec}{hour}", rf"\b{h}\s*(?:{sign}){hour}"]
        if m == 45: out.append(rf"\b(?:a\s+)?quarter\s+(?:of\s+an\s+hour\s+)?(?:to|less\s+than|short\s+of|under)\s+(?:{h + 1}|{HOURS[h + 1]})\b")
    return "(?:" + "|".join(out) + ")"
