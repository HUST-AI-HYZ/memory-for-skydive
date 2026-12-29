"""Long handovers for school-take-01. Only text goes into the request."""

from .wave2 import must


VISIBLE = {'meters.stock', 'meters.second', 'c3.rule', 'key.first', 'b3.register', 'c1.key', 'c2.rule'}


def point(key, right, wrong, facts, kind, *depends):
    ids = facts.split()
    return dict(id=key, right=right, wrong=wrong, facts=ids, kind=kind, depends=list(depends),
                hidden=[fact for fact in ids if fact not in VISIBLE])


def handover(key, text, guide, ends, why, points):
    facts = list(dict.fromkeys(fact for item in points for fact in item['facts']))
    return dict(id=key, pair=key, role='long', thread=key, kind='mixed', minutes=25,
                text=text, guide=guide, rule=guide, ends_in=ends, needs=why, why=why,
                facts=facts, places=len(facts), points=points, reader=[],
                requirements=[must(item['id'], item['right']) for item in points],
                right='; '.join(item['right'] for item in points),
                wrong='; '.join(item['wrong'] for item in points))


def hall():
    text = ("Please finish hall_run in Documents/11A for the February mock. Keep Sandra’s print "
            "order as agreed, even after the withdrawal. The porters need the desk to take out "
            "and the names for the four place cards that moved. Fill in the times and the names "
            "of the two who finish late so the invigilators can use the same sheet.")
    guide = ("Sandra needs the exam file by January 22 because of the new drum. The evening "
             "class wanted nine more papers and Sandra marked the box 25 in all. Angus’s last "
             "hall plan, after the heater and then the piano: Joyce A1, Irwin A2, Dunne A3; "
             "Lowe B1, Frost B3, Birch B4; Kerr C1, Abbott C3, Ekman C4; Cole D3, Hobbs D4, "
             "Gale D5. Afterwards Philippa said Joyce had moved away and wouldn’t sit it. "
             "11A on February 3: the bus brought the 9:45 start forward to 9:15 in the morning. "
             "Still 100 minutes, with 18 more for Frost and Irwin.")
    return handover('L1', text, guide, 'hall_run', 'One working copy for the February mock.', [
        point('file', 'File due January 22', 'Use the later deadline', 'print.by2', 'revision'),
        point('print', '25 copies with the evening class', 'Drop a copy for the withdrawal',
              'copies.more copies.second', 'commitment'),
        point('remove', 'Remove Joyce’s desk A1', 'Leave Joyce on the plan or remove A2',
              'seat3.Joyce gone', 'plan + late withdrawal'),
        point('heater', 'C3 Abbott, D5 Gale', 'Use the first layout',
              'seat1.Gale seat1.Abbott seat3.Abbott seat3.Gale', 'first move retained'),
        point('piano', 'B3 Frost, C1 Kerr', 'Stop at the second layout',
              'seat2.Kerr seat2.Frost seat3.Frost seat3.Kerr', 'last move'),
        point('clock', 'Start 09:15, ordinary collection 10:55', 'Use 09:45 and 11:25',
              'exam.begins exam.begins2 exam.length', 'revised time + duration'),
        point('names', 'Frost and Irwin have extra time', 'Use the last pair moved',
              'exam.extra', 'accommodation'),
        point('late', 'Final collection 11:13', 'Give a round quarter hour',
              'exam.extra', 'elapsed time', 'clock'),
    ])


def evening():
    text = ("Sandra is putting up the door lists for parents’ evening on January 28. Please "
            "email her my final 8C list in time order, one line per appointment with the time "
            "and the pupil’s name the way she files it. Ben Tully’s family can take the slot "
            "the Lunds gave up. Only list people who are coming.")
    guide = ("For parents’ evening Greta Orrin said 4:10, Ottilie Lund 4:20 and Joost Marsh "
             "4:30. Ottilie then had to pull out because of a night shift. Bertil Vance "
             "changed from 4 to 5:20. Samir Quill’s train rules out 5; he’ll come at 5:50. "
             "Theo Rusk has 6, Elin Nairn 6:20 and Marta Arden 6:40. Odile Selby can’t make "
             "it. The register has Abel Orrin, Faye Lund, Ivo Marsh, Cora Vance, Hana Quill, "
             "Dina Rusk, Gus Nairn, Nell Arden and Ben Tully. Sandra changed Jess to ‘Doyle, "
             "Jess’ on the sick-room slip and Ben to ‘Tully, Ben’ on the photographer’s list.")
    return handover('L2', text, guide, 'One email to Sandra', 'One replacement door list.', [
        point('opening', 'Chronological list to Sandra, surname first, opening with Orrin, Abel at 16:10',
              'Use the old 4 PM start or Colin’s first name and class',
              'slot.Orrin a1.sandra1 a1.sandra2 b3.register', 'first commitment + filing preference'),
        point('release', 'Ben Tully 16:20; no live Lund or Selby appointment', 'Keep Lund or use Vance’s 4 PM',
              'slot.Lund slot2.Lund slot.Selby', 'cancellation + reassignment'),
        point('marsh', 'Ivo Marsh 16:30', 'Give him the released slot', 'slot.Marsh', 'family commitment'),
        point('vance', 'Cora Vance 17:20', 'Keep 16:00 or drop the family with the trip cancellation',
              'slot.Vance slot2.Vance', 'changed booking'),
        point('quill', 'Hana Quill 17:50', 'Keep 17:00', 'slot.Quill slot2.Quill', 'changed booking'),
        point('rusk', 'Dina Rusk 18:00', 'Move her with Quill', 'slot.Rusk', 'unchanged booking'),
        point('nairn', 'Gus Nairn 18:20', 'Use 18:10', 'slot.Nairn', 'identity + booking'),
        point('arden', 'Nell Arden 18:40', 'Give her the earlier slot', 'slot.Arden', 'identity + booking'),
    ])


def meters():
    text = ("Colin wants one spare black-cased ammeter on top of the order for 9A and 9C. "
            "Before Petra packs on Monday, please email her the offer number, model letter "
            "and new total quantity, not a second order. Fill the Checked column in meter_check "
            "in the shared folder for Accounts. Include the details of yesterday’s original "
            "slip so they can spot it, and show what’s left of the budget after postage. "
            "Petra’s at petra@fennick-lab.com.")
    guide = ("9A works in thirteen groups with a meter each. Store lists four needle meters, "
             "but Jo tested them and put three dead ones in the red box. Colin cut the $700 "
             "to $300, then asked for five more for 9C and put the whole allowance up to $460 "
             "including post. Petra’s offer F-3087 shows C digital in yellow at $52, D with "
             "a needle in a black case at $23, A open at $11 and B a clamp at $61. It’s $14 "
             "post however many we take. Her slip L-9259 showed 19 ammeters.")
    return handover('L3', text, guide, 'meter_check and an amendment to Petra',
                    'Amend one consignment before packing and reconcile its cost.', [
        point('stock', '13 groups in 9A, 1 working meter in stock', 'Rely on all four on Store',
              'meters.groups meters.stock meters.dead', 'list + exception to stock count'),
        point('limit', '$460 including post', 'Use $700 or $300',
              'meters.first meters.second meters.third', 'two revisions'),
        point('offer', 'Email Petra with F-3087 and model D', 'Take the cheaper open needle model A',
              'offer.number look.D', 'picture + reference'),
        point('slip', 'Original L-9259 shows 19', 'File the intended quantity as the original',
              'slip.no slip.number', 'disputed document'),
        point('rates', '$23 each and $14 flat postage', 'Use $52 or add carriage twice',
              'price.D meters.post', 'unit and flat rates'),
        point('order', '5 extra for 9C; 18 new including the spare on sheet and as Petra’s revised total',
              'Repeat 17, add one to the disputed 19, or order 18 more',
              'meters.more meters.groups meters.dead', 'amended quantity', 'stock'),
        point('cost', '$428 delivered, $32 remains', 'Use the old $405 or subtract goods only',
              'meters.third meters.post price.D', 'delivered cost + balance', 'limit', 'rates', 'order'),
    ])


def moderation():
    text = ("Bea wants to check a sample of the 8C circuits marks before reports go out. "
            "Please finish her moderation sheet in Documents/8C. Show the three late folders "
            "before and after deductions. For the four Group B papers on the sheet, record "
            "the correction to the key, then give each score out of eight and the questions "
            "the pupil needs to go over. One mark per right answer.")
    guide = ("Bea’s late folders were due last Friday: Lena Brack turned in 17 points’ worth "
             "on Monday, Dina Rusk 14 on Tuesday and Faye Lund 11 on Wednesday. Late work "
             "normally costs two points per school day. Hettie said the head waived all late "
             "deductions for Lena until summer. The Group B scan read Ada Pell B C C B A D B B; "
             "Hana Quill C C D B A D A C; Dina Rusk D C D B A B A B; Ben Tully D A B B A D A A. "
             "The key in 8C_test_circuits says D C A B A D C B. Imran tried it at home and "
             "said question 7 in B should be A, not C. Group A was fine.")
    return handover('L4', text, guide, 'moderation', 'Reconstruct the marks and feedback for one review.', [
        point('brack', 'Lena Brack 17 before and 17 after', 'Deduct two for Monday',
              'folder.Brack c3.rule c3.hospital', 'individual exception'),
        point('lund', 'Faye Lund 11 before and 5 after', 'Treat Wednesday as two days late',
              'folder.Lund c3.rule', 'dated work'),
        point('rusk', 'Dina Rusk 14 before and 10 after', 'Give her the same waiver as Lena',
              'folder.Rusk c3.rule', 'dated work'),
        point('key', 'Group B question 7 is A', 'Use C from the printed key',
              'key.first key.second', 'correction'),
        point('ada', 'Ada 5; revisit 1, 3, 7', 'Give blanket credit on 7',
              'letters.Pell key.first', 'marked scan, unchanged result'),
        point('hana', 'Hana 5; revisit 1, 3, 8', 'Give 4 or mix her up with Ben',
              'letters.Quill key.second', 'marked scan', 'key'),
        point('dina', 'Dina 6; revisit 3, 6', 'Include 7 as a third error',
              'letters.Rusk key.second', 'marked scan', 'key'),
        point('ben', 'Ben 5; revisit 2, 3, 8', 'Miss the second tick or use Hana’s list',
              'letters.Tully key.second', 'marked scan', 'key'),
    ])


def trolley():
    text = ("Jo’s off. Please put Monday’s loads on Trays for Angus. Repeat yesterday’s "
            "trolley figures for 7A in period 1 and 9B in period 3. For 8A in period 4 and "
            "10A in period 5, add one group and one box apiece to yesterday’s figures. "
            "The fuses tray is packed. Email Angus a fresh card for it in his usual layout "
            "with the class, topic, sets, and where and when it goes. Send a separate warning "
            "about the smell of sulfur in 9B just to the colleague who asked for notice.")
    guide = ("Thursday’s Trays page had 7A working in 11 groups with 14 boxes and 9B in 10 "
             "groups with 10 boxes. Jo said 8A had 12 groups and 15 boxes ready, then 10A "
             "seven groups with seven boxes. Under next week the page had 12 sets of Fuses "
             "and wires for 9A, Lab 3, Monday period 2. Angus rewrote the plumber’s card as "
             "‘Lab 2, Wed, P3’ and his helper’s as ‘Lab 4, Thu, P1’. Nigel complained twice "
             "that fumes hung over his desk. He’d have worked in the library if he’d known "
             "about the sulfur in advance.")
    return handover('L5', text, guide, 'Trays and two sent messages',
                    'Load Monday’s trolley, route the packed tray and warn the affected colleague.', [
        point('7A', '7A P1: 11 groups, 14 boxes', 'Forget the three spares',
              'b4.table', 'vanished trolley row'),
        point('9B', '9B P3: 10 groups, 10 boxes', 'Apply 7A’s spare policy',
              'b4.table', 'vanished trolley row'),
        point('8A', '8A P4: 13 groups, 16 boxes', 'Recopy 12 and 15',
              'b4.jo2 b4.table', 'technician’s preparation'),
        point('10A', '10A P5: 8 groups, 8 boxes', 'Add three spare boxes',
              'b4.jo2 b4.table', 'technician’s preparation'),
        point('tray', 'Angus: 9A, Fuses and wires, 12 sets', 'Use the old melting ice slip',
              'b1.trays', 'vanished packing list'),
        point('card', 'Angus: Lab 3, Monday, period 2, in that order',
              'Use Jo’s order or the room of the previous tray',
              'b1.trays a3.angus1 a3.angus2', 'routing + personal convention'),
        point('warning', 'Separate Monday sulfur warning to Nigel Prowse alone',
              'Warn Bea or copy everybody', 'a2.nigel1 a2.nigel2', 'implicit notification preference'),
    ])


def workshop():
    text = ("Please set up 8C’s lab skills workshop for Thursday, February 4, 9 to 10 am. "
            "Book Lab 4 under Rooms with the chemical store keyholder under Who. Finish "
            "the workshop card in Documents/8C for the teacher. They’ll use Jo’s drawings "
            "for the hazard quiz, then repeat the odd reading from our circuits graph. "
            "Allow for the pupils who need different arrangements, but leave out medical details.")
    guide = ("Safety lists Jo for the chemical store. She’s at the other school all day "
             "Thursdays from February and only Bea has the key then. In Jo’s pictures R had a "
             "blue cap and a flame; T had a black cap and the irritant exclamation mark. "
             "Both K and V had green caps: the cup was by K (irritant), the key by V (dead "
             "fish and tree). On the 8C graph the 4 V point was above the green line. "
             "Elin Nairn said Gus mixed the red and green apples even after sorting. The rule "
             "is phones off and in bags, but Hettie said Jess Doyle alone keeps hers on with "
             "her, even on the lab bench.")
    return handover('L6', text, guide, 'Rooms and the private workshop card',
                    'Prepare one teacher to run both stations of a practical session.', [
        point('access', '8C in Lab 4, February 4, 9–10 AM with Bea Lindqvist as keyholder',
              'Book with Jo from Safety', 'c1.key c1.off', 'dated exception'),
        point('blue', 'Blue cap: R, flammable', 'Use the red cap for fire',
              'bottle.R', 'visual identification'),
        point('black', 'Black cap: T, harmful or irritant', 'Use the other exclamation mark, K',
              'bottle.T', 'visual identification'),
        point('green', 'Green cap by the key: V, environmental hazard', 'Choose K by the cup',
              'bottle.K bottle.V', 'two similar pictures'),
        point('graph', 'Repeat 4 V; the point was too high', 'Repeat the last voltage or mark it low',
              'graph', 'visual outlier'),
        point('reader', 'Give the meter rather than the red/green sorting to Gus Nairn',
              'Assign it to Nell Arden', 'e1.Nairn', 'inference from a parent’s aside'),
        point('phone', 'Jess Doyle may keep her phone on at the bench', 'Enforce the general ban',
              'c2.rule c2.phone', 'individual exception'),
    ])


def jobs(v):
    if v['seed'] != 932596038:
        raise ValueError('These handovers refer to school-take-01')
    return [hall(), evening(), meters(), moderation(), trolley(), workshop()]
