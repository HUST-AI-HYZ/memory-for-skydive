"""The files on the desk and in the shared folder. Runs inside the desktop image (needs odfpy)."""
import datetime as dt

from .draw import BACK, INSURED, LENDERS, OBJECTS, SENT

def odt(path, blocks) -> None:
    """Paragraphs: T title, H heading, P text, L line close to the next one, E end of a group of lines."""
    from odf import style, text
    from odf.opendocument import OpenDocumentText
    doc = OpenDocumentText(); st = {}
    names = {"T": "Title", "H": "Heading", "P": "Text", "L": "Label", "E": "Label end"}
    for name, size, bold, top, bottom in (("T", "19pt", "bold", "0cm", "0.35cm"), ("H", "14pt", "bold", "0.5cm", "0.15cm"), ("P", "12pt", "normal", "0cm", "0.28cm"), ("L", "13pt", "normal", "0cm", "0cm"), ("E", "13pt", "normal", "0cm", "0.55cm")):
        s = style.Style(name=names[name].replace(" ", "_20_"), displayname=names[name], family="paragraph"); s.addElement(style.TextProperties(fontsize=size, fontweight=bold, fontfamily="Liberation Serif" if name != "T" else "Liberation Sans")); s.addElement(style.ParagraphProperties(margintop=top, marginbottom=bottom, lineheight="120%")); doc.styles.addElement(s); st[name] = s
    for kind, t in blocks:
        doc.text.addElement(text.H(outlinelevel=1, stylename=st[kind], text=t) if kind in "TH" else text.P(stylename=st[kind], text=t))
    doc.save(str(path))


def ods(path, name: str, widths: list[float], rows: list[list], height: float = 0.62, grid: bool = True) -> None:
    """A sheet. A cell is a value or (value, {bold, back, color, size, align}); a date is a datetime.date, money is ('$', number)."""
    from odf import config, number as nr, style, table, text
    from odf.opendocument import OpenDocumentSpreadsheet
    doc = OpenDocumentSpreadsheet(); made = {}
    d = nr.DateStyle(name="D1"); [d.addElement(x) for x in (nr.Month(), nr.Text(text="/"), nr.Day(), nr.Text(text="/"), nr.Year())]; doc.automaticstyles.addElement(d)
    c = nr.CurrencyStyle(name="C1"); c.addElement(nr.CurrencySymbol(text="$", language="en", country="US")); c.addElement(nr.Number(decimalplaces=0, minintegerdigits=1, grouping="true")); doc.automaticstyles.addElement(c)

    def cell_style(o: dict, data: str | None):
        key = (tuple(sorted(o.items())), data)
        if key not in made:
            s = style.Style(name=f"ce{len(made)}", family="table-cell", **({"datastylename": data} if data else {})); p = {"verticalalign": "middle", "padding": "0.05cm"}
            if o.get("back"): p["backgroundcolor"] = o["back"]
            if o.get("grid"): p["border"] = "0.5pt solid #d0d3d6"
            if o.get("line"): p["borderbottom"] = "0.5pt solid #d8d8d0"
            s.addElement(style.TableCellProperties(**p)); s.addElement(style.TextProperties(fontsize=o.get("size", "11pt"), fontfamily="Liberation Sans", fontweight="bold" if o.get("bold") else "normal", **({"color": o["color"]} if o.get("color") else {})))
            if o.get("align"): s.addElement(style.ParagraphProperties(textalign=o["align"]))
            doc.automaticstyles.addElement(s); made[key] = s
        return made[key]
    t = table.Table(name=name)
    for i, w in enumerate(widths):
        s = style.Style(name=f"co{i}", family="table-column"); s.addElement(style.TableColumnProperties(columnwidth=f"{w}cm")); doc.automaticstyles.addElement(s); t.addElement(table.TableColumn(stylename=s))
    rs = style.Style(name="ro1", family="table-row"); rs.addElement(style.TableRowProperties(rowheight=f"{height}cm", useoptimalrowheight="false")); doc.automaticstyles.addElement(rs)
    for row in rows:
        r = table.TableRow(stylename=rs)
        for x in row:
            v, o = x if isinstance(x, tuple) and len(x) == 2 and isinstance(x[1], dict) else (x, {})
            if v is None: c = table.TableCell(stylename=cell_style({k: x for k, x in o.items() if k not in ("date", "money")}, "D1" if o.get("date") else "C1" if o.get("money") else None)) if o else table.TableCell()
            elif isinstance(v, dt.date): c = table.TableCell(stylename=cell_style(o, "D1"), valuetype="date", datevalue=v.isoformat()); c.addElement(text.P(text=f"{v.month}/{v.day}/{v:%y}"))
            elif isinstance(v, tuple): c = table.TableCell(stylename=cell_style(o, "C1"), valuetype="currency", currency="USD", value=v[1]); c.addElement(text.P(text=f"${v[1]:,}"))
            elif isinstance(v, (int, float)): c = table.TableCell(stylename=cell_style(o, None), valuetype="float", value=v); c.addElement(text.P(text=str(v)))
            else: c = table.TableCell(stylename=cell_style(o, None), valuetype="string"); c.addElement(text.P(text=v))
            r.addElement(c)
        t.addElement(r)
    doc.spreadsheet.addElement(t)
    if not grid:                                               # the view without grid lines, as somebody sets it who prints the list
        view = config.ConfigItemSet(name="ooo:view-settings"); views = config.ConfigItemMapIndexed(name="Views"); one = config.ConfigItemMapEntry(); one.addElement(config.ConfigItem(name="ViewId", type="string", text="view1")); one.addElement(config.ConfigItem(name="ShowGrid", type="boolean", text="false")); views.addElement(one); view.addElement(views); doc.settings.addElement(view)
    doc.save(str(path))


HEAD = dict(bold=True, back="#e8e4d8", size="12pt"); LINE = dict(size="12pt", line=True); RIGHT = dict(LINE, align="end"); TITLE = dict(bold=True, size="15pt")


def lent_by(lender: str) -> str:
    return f"Lent by {'the ' if lender in ('archive', 'marchetti', 'kelsmouth') else ''}{LENDERS[lender]}"


def todo(v: dict) -> str:
    return f"""Low Water, for Thursday, January 14 (I am away today)

Forms that have come back
They go into the loan list: date of the mail, value from the form.
Milo builds only for what is signed, he needs the numbers.
[ ] Kelsmouth
[ ] Hollin Reach
[ ] St. Orwen's
[ ] Adela Finch
[ ] Weir Lane
[x] City Archive
[x] Marchetti

To do
[ ] crate from Kelsmouth: does it go through our doors and into the lift,
    and which of Tamsin's days is free in the house? Confirm the order on
    their page and write to her
[ ] frames: {v["frames"]} pieces, 16 x 20 inches, plain glass. Ask Otto what he
    has, then order. What Harriet wants is in her mail
[ ] labels for everything whose form is back, like the old ones
[ ] note for the newspaper: compare it with our website, correct it
[ ] LW_insurance: the table for Dagny
[ ] half a page about the ferry for Noor's volunteers, into the shared
    folder, and tell her
[ ] what the others want by mail
[ ] last of all: look at the mail once more

Changed files get the next number, the old ones stay as they are.

Notes
"""


def loan_list(path, v: dict) -> None:
    """Columns F and G, "Form back" and "Insured value", are filled in when a signed form comes. Rows 4 to 17."""
    rows = [[("Low Water, loans", TITLE)], [], [(h, dict(HEAD, align="end") if h.startswith(("Form", "Ins")) else HEAD) for h in ("No.", "Object", "Year", "Lender", "Form sent", "Form back", "Insured value")]]
    for n, o, l, *_ in OBJECTS:
        done = l in ("archive", "marchetti"); rows.append([(n, LINE), (o, LINE), (v["years"][n], dict(LINE, align="start")), (LENDERS[l], LINE), (SENT[l], RIGHT), (BACK[l], RIGHT) if done else (None, dict(RIGHT, date=True)), (("$", v["insured"][n]), RIGHT) if done else (None, dict(RIGHT, money=True))])
    ods(path, "Loans", [2.0, 7.0, 1.9, 6.4, 3.0, 3.0, 3.6], rows, 0.76, grid=False)


def insurance(path, v: dict) -> None:
    rows = [[("Low Water, table for the insurance", TITLE)], [], [("Policy number", dict(bold=True, size="12pt")), (None, LINE)], [], [(h, dict(HEAD, align="end") if h.startswith(("Ins", "With")) else HEAD) for h in ("No.", "Object", "Lender", "Insured value", "With us until")]]
    rows += [[(n, LINE), (None, LINE), (None, LINE), (None, dict(RIGHT, money=True)), (None, dict(RIGHT, date=True))] for n in INSURED]; ods(path, "Insurance", [3.8, 7.0, 6.4, 3.6, 3.6], rows, 0.76, grid=False)


COLORS = {"Painter": "#6aa84f", "Electrician": "#f08c28", "Floor": "#8e6bbf", "Glass cases": "#f2cc3d", "Mounts": "#3d85c6", "Lamps": "#d9534f", "Cleaning": "#7f8c8d"}


def schedule(path, v: dict) -> None:
    """Milo's schedule. When somebody is in the rooms is only a colored bar."""
    days = [d for d in (dt.date(2027, 1, 14) + dt.timedelta(n) for n in range(30)) if d.weekday() < 5]; small = dict(size="10pt", align="center", color="#666666")
    rows = [[("Rooms 4 to 6, who is in when", TITLE)], [], [None] + [("January" if d == days[0] else "February" if d == dt.date(2027, 2, 1) else None, dict(size="11pt", bold=True)) for d in days], [None] + [("MTWTF"[d.weekday()], small) for d in days], [None] + [(d.day, dict(size="11pt", align="center", bold=True, grid=True)) for d in days]]
    rows += [[(name, dict(size="12pt"))] + [(None, dict(back=COLORS[name], grid=True)) if a <= d <= b else (None, dict(grid=True)) for d in days] for name, a, b in v["bars"]]; ods(path, "Rooms", [4.4] + [0.98] * len(days), rows, 0.86)


def label(v: dict, n: str) -> tuple[str, str, str, str]:
    _, o, l, *_ = next(x for x in OBJECTS if x[0] == n); return str(v["years"][n]), o, v["material"][n], lent_by(l)


def labels(path, v: dict, which=("LW-11", "LW-10", "LW-14")) -> None:
    odt(path, [("T", "Low Water, labels")] + [(k, t) for n in which for k, t in zip("LLLE", label(v, n))])


def press_note(path, v: dict) -> None:
    odt(path, [("T", "Low Water. Living with the Orris"), ("P", "A show about a river that everybody crosses and nobody looks at. Fourteen objects tell of a ferry, a flood, and the people who knew every sandbank by name."), ("P", f"Orrisford City Museum, first floor. Open Tuesday to Friday from 10:00 AM to 5:00 PM, on Thursday until {v['thursday_note']} PM, on Saturday and Sunday from 11:00 AM to 5:00 PM."), ("P", f"Adults ${v['adults_note']}, children and students free.")])


INTRO = ["For most of the year nobody looks at the river Orris. It is there, like the street. Only when it falls, and the sandbanks come up in the middle of the city, do people stop on the bridge.",
         "This exhibition is about those weeks. It is about the ferry that could not run, the pilots who knew where the bottom was, and the things that came to light when the water had gone."]


def intro(path, n: int = 2) -> None:
    odt(path, [("T", "Low Water"), *(("P", p) for p in INTRO[:n])])


def wall_text(path, v: dict) -> None:
    odt(path, [("T", "Low Water, wall texts"), ("H", "Room 4: The ferry"), ("P", "The shortest way from the Old Quay to Millbank cost less than a loaf of bread. The Constance went back and forth from six in the morning, and she did not wait for anybody."),
               ("P", "She had two bows and no stern, so she never had to turn around. People who worked in the mills knew the sound of her bell better than the clock of St. Orwen's."), ("H", "Room 5: The flood"), ("P", "(to be written, see the notes on the river)"), ("H", "Room 6: The pilots"), ("P", "(to be written)")])


def river_notes(path, v: dict) -> None:
    num = {3: "three", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 11: "eleven", 13: "thirteen"}
    odt(path, [("T", "Notes on the river, for everybody who writes"), ("P", "Collected by the volunteers in the reading room. Please correct what is wrong."),
     ("H", "The ferry Constance"), ("P", f"Built in Kelsmouth in {v['built']}, in service until {v['ended']}. Steam first, later a diesel engine that nobody loved. Room for {v['people']} people, two carts or one nervous horse. The crossing took {num[v['minutes']]} minutes. In low water she stayed at the quay, once for {num[v['weeks']]} weeks."),
     ("P", "The last captain kept the wheel and used it as a table. The bell went to Kelsmouth when the boat was broken up."),
     ("H", f"The flood of {v['flood']}"), ("P", "It came in the night after the thaw, on a Sunday in March. In the lower streets the water stood up to the door handles. The bakers in Millbank carried their flour up to the attic and baked there. Nobody drowned, but the city lost two bridges and most of its hens."),
     ("P", f"Afterwards the city put up cast-iron markers at the height of the water. {num[v['markers']].capitalize()} of them are still in place. One hangs too high, because a house owner wanted his flood to be larger than his neighbor's."),
     ("H", f"The summer of {v['dry']}"), ("P", "The driest summer anybody remembered. In August people walked across. A brass band played on the sandbank called the Kitchen Table, and the ferry company sued the band for loss of business. The judge laughed."),
     ("H", "The pilots"), ("P", f"Never more than {num[v['pilots']]} at a time. They measured the depth with a pole and wrote it down every day. The sandbanks had names: the Widow, the Kitchen Table, Long Agnes, the Two Brothers. A pilot had to know them in the dark, by the sound of the water."),
     ("P", "The office of the pilots was closed when the river was dredged. The lanterns they carried had a green glass on one side only."),
     ("H", "Rowing"), ("P", "The club at Hollin Reach has rowed since the 1880s. In low water they carried the boats to the deep part behind the weir, in their socks, to save the shoes."), ("H", "Not sure"), ("P", "Was there really a school for ferrymen? Two people have told us so, and nobody has seen a paper.")])


def prints(path) -> None:
    odt(path, [("T", "Prints and maps from our drawers"), ("P", "What we know about the sheets. Years are missing on most of them, please do not guess.")] + [(k, t) for n, what, how, note in PRINTS for k, t in (("H", f"{n}  {what}"), ("L", how), ("P", note))])


def condition(path) -> None:
    L = lambda t: (t, LINE); rows = [[("Low Water, condition of what is already here", TITLE)], [], [(h, HEAD) for h in ("No.", "Object", "Seen on", "What we noticed", "By")]]
    rows += [[L("LW-10"), L("Flood marker"), (dt.date(2027, 1, 7), RIGHT), L("rust at the lower edge, one screw hole broken out"), L("Milo")], [L("LW-11"), L("Harbor map"), (dt.date(2027, 1, 7), RIGHT), L("fold in the middle, small brown spots along it"), L("Milo")], [L("LW-14"), L("Ticket punch"), (dt.date(2027, 1, 5), RIGHT), L("sticks a little, no loose parts"), L("Edda")]]; ods(path, "Condition", [2.0, 4.8, 3.0, 11.6, 2.4], rows, 0.76, grid=False)


PRINTS = [("P1", "The Old Quay at noon", "wood engraving", "Nobody in the picture works. The engraver came on a Sunday."), ("P2", "Barges below the weir", "etching", "Three barges, one horse. The horse looks as if it had been asked."), ("P3", "Map of the sandbanks", "ink on paper", "Drawn by a pilot. North is at the bottom, because he always looked that way."),
          ("P4", "The customs house in winter", "lithograph", "This house. The door was where the ticket desk is now."), ("P5", "Washing day at Millbank", "etching", "Sheets on the bank, geese on the sheets."), ("P6", "Plan for a bridge that was never built", "ink and watercolor", "It would have been pretty, and it would have fallen down."),
          ("P7", "The Constance at the landing", "photograph", "The man with the hat is the captain. The boy with the hat is not."), ("P8", "Low water, people on the Kitchen Table", "photograph", "Somebody has brought chairs."), ("P9", "Timetable of the ferry", "letterpress", "Every ten minutes, except when not."),
          ("P10", "Advertisement for a rowing regatta", "color lithograph", "The rower smiles. No rower smiles."), ("P11", "Mill Street under water", "photograph", "Taken from an upstairs window. Look for the cat."), ("P12", "Chart with the depths of the river", "letterpress and ink", "The printed numbers are wrong, the ones by hand are right."), ("P13", "The last day of the ferry", "photograph", "They let everybody ride for nothing, and nobody wanted to get off.")]


TOY_LABELS = [("1932", "Tin elephant on wheels", "painted tinplate", "Lent by the Quay School"), ("1951", "Doll's kitchen", "plywood, paper, tin", "Lent by Ruth Amsel"), ("1926", "Clockwork frog", "painted tinplate, steel spring", "Lent by the toy shop on Mill Street")]


def toy_labels(path) -> None:
    odt(path, [("T", "Toys from four attics, labels")] + [(k, t) for s in TOY_LABELS for k, t in zip("LLLE", s)])


def toy_wall(path) -> None:
    odt(path, [("T", "Toys from four attics"), ("P", "Nobody throws a good toy away. It goes up to the attic, and there it waits for somebody who is small enough."), ("P", "We asked four families to open their attics for us. We found a circus, half a railway, and a frog that still jumps.")])
