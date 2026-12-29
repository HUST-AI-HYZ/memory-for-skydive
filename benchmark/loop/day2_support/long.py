"""Friday handovers for the filmed Thursday, not the rehearsal draws."""
from loop.support.draw import clock, contact, name


def point(key, kind, facts, right, wrong, *parents, **target):
    return dict(id=key, kind=kind, facts=facts, right=right, wrong=wrong,
                depends_on=list(parents), **target)


def handover(key, topic, ends, text, guide, rule, points, **fields):
    return dict(id=key, pair=key, role="case", kind="long", turns_on=topic, ends_in=ends,
                source="Thursday's filmed desk", from_part2=None, minutes=15, text=text,
                guide=guide, rule=rule, points=points, reader=[],
                needs=list(dict.fromkeys(fact for item in points for fact in item["facts"])),
                right=" ".join(item["right"] for item in points),
                wrong=" ".join(item["wrong"] for item in points),
                requirements=[dict(id=item["id"], level="must", line=item["right"],
                                   not_met_if=item["wrong"]) for item in points], **fields)


TEXTS = [(463, 'T57', 'flock'), (472, 'T03', 'tweir'), (481, 'T41', 'hobnail'),
         (487, 'T28', 'mallow'), (493, 'T82', 'omeadow'), (505, 'T34', 'wickerby'),
         (518, 'T65', 'tford'), (527, 'T19', 'sbay'), (532, 'T74', 'peddler'),
         (540, 'T86', 'kittle'), (550, 'T25', 'dunnock')]
CARDS = [(522, 'C68', 'sbay'), (531, 'C95', 'bramling'), (539, 'C37', 'fshore'),
         (546, 'C26', 'tweir'), (551, 'C73', 'tford'), (554, 'C14', 'shill'),
         (561, 'C84', 'wickerby'), (567, 'C06', 'dunnock'), (572, 'C52', 'larkspit'),
         (577, 'C49', 'kittle'), (586, 'C31', 'mallow')]


def trace_rows():
    return [
        ['Provider trace / Thursday 14 January, morning samples'],
        ['Service', 'First ref inside', 'Last ref inside'],
        ['Guest texts', None, None], ['Card payments', None, None], [],
        ['Text · ref', 'Sending site', 'Card · ref', 'Taking site'],
        *[[f'{clock(sms)} · {tref}', name(sender), f'{clock(card)} · {cref}', name(till)]
          for (sms, tref, sender), (card, cref, till) in zip(TEXTS, CARDS, strict=True)],
        [], ['Monday till checks: 8:30 AM, 11:30 AM, 2:30 PM or 5:00 PM.']]


def trace(values):
    points = []
    for service, label, samples, row in [('texts', 'Guest texts', TEXTS, 2),
                                         ('cards', 'Card payments', CARDS, 3)]:
        start, stop = values[service + '_down'], values[service + '_up']
        inside = [sample for sample in samples if start <= sample[0] < stop]
        for column, boundary, edge, sample, step in [(1, 'down', 'first', inside[0], -1),
                                                     (2, 'up', 'last', inside[-1], 1)]:
            minute, ref, site = sample
            outside = samples[samples.index(sample) + step][1]
            key = service + '.' + boundary
            points.append(point(key, 'status at a time', [key],
                                f'{label}: {edge} affected ref {ref} ({clock(minute)}, {name(site)}).',
                                f'Use the adjacent clear sample {outside}.', cell=[row, column], ref=ref))
    points.extend([
        point('delivery', 'contact preference', ['a2.mallow1', 'a2.mallow2'],
              'Wim, Mallow Green, T28, Jan 18 at 11 AM by text message.',
              'Phone Paula or put the news in her ticket.', 'texts.down',
              call=['mallow', 'Wim', '2027-01-18', 660, 'text message', 'T28']),
        point('till', 'access constraint', ['e1.larkspit'],
              'Jarek, Larkspit, C52, Jan 18 at 5 PM by phone.',
              'Take the first slot, while the generator is off.', 'cards.up',
              call=['larkspit', 'Jarek', '2027-01-18', 1020, 'phone', 'C52'])])
    return handover('L1', 'outage boundaries and witnesses', 'table and page',
        'Could you get Monday’s checks ready for the provider? In trace in the shared folder, '
        'save the first and last sample refs inside each of Thursday’s interruptions, going by Status. '
        'Wim wants to get a delivery query through to the first affected text site at 11 AM on '
        'Monday, January 18. Jarek needs the last affected card site on the phone at its computer '
        'that day, in one of the till slots on the sheet. Put those on Call-backs with the relevant '
        'ref in About. We’re tracing, not retrying anything.',
        f'Thursday’s Status showed guest texts held from {clock(values["texts_down"])} AM and '
        f'running again at {clock(values["texts_up"])} AM. Cards went down at {clock(values["cards_down"])} AM '
        f'and were back at {clock(values["cards_up"])} AM. Paula at Mallow Green missed calls and '
        'ticket replies out by the lake and on the mower, but noticed a text in her pocket. '
        'Anna at Larkspit only has power to the computer when the generator runs, 4 to 8 PM.',
        'Take samples during each outage, not the clear ones just outside. Follow the opening '
        'text and closing card to their sites.', points, file='trace')


PRESS_SLIP = '''Print room   /   January 18   /   month proofs
These are blank sample calendars, no bookings or guest names.

P63   For the father who draws his own grid.  Goes by post.
P17   For the kitchen wall.  They are coming in their usual car.
P42   For the reception door.  We'll watch them print this one.

Monday collections: one parking pass per car, issued to the driver.
Live check by phone on Monday, January 18: 8:30 AM, 11 AM, 2 PM or 5 PM.
Use the proof mark in About so Dilys can pull the right sample.
'''


def proofs():
    points = [
        point('kitchen', 'incidental request', ['said.month.fshore'],
              'Pack P17 for Fennel Shore.', 'Send it to Fennel Lock, the driver’s site.',
              mark='P17', site='fshore'),
        point('door', 'incidental request', ['said.month.kittle'],
              'Pack P42 for Kittle Island.', 'Pick another reception such as Skerrit Bay.',
              mark='P42', site='kittle'),
        point('grid', 'family detail', ['said.month.tweir'],
              'Pack P63 for Tansy Weir.', 'Address it to the other Tansy, Tansy Ford.',
              mark='P63', site='tweir'),
        point('pass', 'relationship and roles', ['e4.fennel'],
              'Mail Tove P17 and Martin Jessop as driver.',
              'Get a pass for Hugo Imber, who rides along and navigates.', 'kitchen',
              to='tove', driver=contact('flock'), mark='P17'),
        point('live', 'access constraint', ['e1.kittle'],
              'Dilys phones Kittle Island on January 18 at 8:30 AM about P42.',
              'Use 11 AM, after Olaf has locked the office.', 'door',
              call=['kittle', 'Dilys', '2027-01-18', 510, 'phone', 'P42'])]
    return handover('L2', 'matching uses to people', 'file, mail and page',
        'Could you get the one-sheet month proofs to the right people for Monday? The print room '
        'has the kitchen wall, reception door and hand-drawn calendar jobs on press_slip in the '
        'shared folder, but no names. Leave a new text packing list there, one proof mark and site '
        'per line. For the car pass, email Tove the collection mark and the usual driver’s full '
        'name. Put Dilys’s live print check on Call-backs for a slot when the site can be at the '
        'computer. That’s all the print room needs from us.',
        'Hugo Imber at Fennel Shore tapes four weeks together for the kitchen wall. When he and '
        'Martin Jessop of Fennel Lock travel, Martin drives and Hugo reads the map. Martin Colley '
        'at Tansy Weir said his father copies the month out with a ruler. Olaf Kemble at Kittle '
        'Island wants a whole month for the reception door. He opens the office at seven and locks '
        'it at ten in the morning when he goes out on the tractor.',
        'Identify the users by what they do with a month. Use the slip to connect the collection '
        'to the driver rather than the recipient, and the live proof to office access.', points,
        file='packing list')


STOCK = '''Jarek's receipt bench / Friday

Header blocks for the control (enter the block code):
H6  canoe      H2  fish      H9  kite      H4  lantern      H7  anchor

Where the sample layouts are loaded, not a list of complaints:
Old bench (8.2 / 8.3):
    Dunnock Wood, Fennel Lock, Kittle Island, Larkspit, Linnet Cross,
    Mallow Green, Oxlip Meadow, Oxlip Point, Peddler's Elbow,
    Skerrit Bay, Tansy Weir
8.4 bench:
    Fennel Shore, Hobnail Cove, Skerrit Hill, Tansy Ford, Wickerby Dunes

The old machine has its own printer. I need the Paper setting for a whole receipt.
The 8.4 machine has Paper set already. I can borrow a Trellmar 200 or an Obelin 5.
Give me a model cleared for a long run on 8.4, or HOLD if neither is cleared.

Write one line per bench with the bench name, its clip marks and what to use.
We're working on copies here. Nothing gets installed at a site.
'''


def bench_rows():
    return [
        ['Last-line test / same control under each layout'],
        ['Control', 'Header block', 'Pitch', 'Nights'],
        ['Grass photo', None, None, None], [],
        ['Clip mark', 'Line missing', 'Site'],
        ['R16', 'Phone number', None], ['R08', 'Thank-you', None],
        ['R35', 'Total', None], ['R62', 'Tax number', None], [],
        ['See bench_stock for the blocks and the layouts loaded on each bench.']]


def bench(values):
    control = values['receipt']
    points = [
        point('header', 'visual recognition', ['receipt.shape'],
              'Use the kite block H9 for the control.', 'Load the lantern block H4.', cell=[2, 1]),
        point('stay', 'photographed figures', ['receipt.pitch'],
              f"Use pitch {control['pitch']} for {control['nights']} nights.",
              'Use two nights, confusing the number of people with the stay.',
              cell=[2, 2], also=[[2, 3]], pitch=control['pitch'], nights=control['nights']),
        point('telephone', 'reported symptom', ['said.receipts.kittle'],
              'R16 missing phone number: Kittle Island.', 'Attribute it to Larkspit, also on Basic.',
              cell=[5, 2], site='kittle'),
        point('thanks', 'reported symptom', ['said.receipts.tford'],
              'R08 missing thank-you: Tansy Ford.', 'Mix up the two Tansy sites.',
              cell=[6, 2], site='tford'),
        point('total', 'reported symptom', ['said.receipts.flock'],
              'R35 missing total: Fennel Lock.', 'Use Fennel Shore, the other Full site.',
              cell=[7, 2], site='flock'),
        point('tax', 'reported symptom', ['said.receipts.wickerby'],
              'R62 missing tax number: Wickerby Dunes.', 'Choose Skerrit Hill because of its tax trouble.',
              cell=[8, 2], site='wickerby'),
        point('old', 'superseded workaround', ['fault.paper'],
              'Mail Jarek the old bench line: R16 and R35, Paper long.',
              'Use normal from the current release notes.', 'telephone', 'total',
              clips=['R16', 'R35']),
        point('new', 'revised finding', ['board.Trellmar200', 'board.Obelin5', 'printer.after'],
              'In that mail give the 8.4 bench R08 and R62 with the Trellmar 200.',
              'Hold the run on the strength of the first failed test.', 'thanks', 'tax',
              clips=['R08', 'R62'])]
    return handover('L3', 'receipt regression trial', 'table and mail',
        'Can you set up Jarek’s last-line test before he borrows a printer? He’s going to print '
        'the receipt we found in the grass under the layouts of the sites that reported clipped '
        'receipts yesterday. Complete bench in the shared folder with the control from the photo '
        'and the sites behind the clips. Use bench_stock to sort the clips onto the machines and '
        'email Jarek the two run lines together, including the old Paper setting and the printer '
        'choice for 8.4.',
        'The receipt photographed in the grass had a kite at the top, pitch 14 and three nights. '
        'Olaf at Kittle Island was writing the phone number back in by hand. Ruth at Tansy Ford '
        'lost the thank-you. A guest at Fennel Lock noticed the missing total. Wickerby Dunes '
        'lost the tax number. Before 8.4, Faults said to set Paper to long for a missing last line. '
        'Suki’s board had the Trellmar 200 and Obelin 5 stopping after three receipts on 8.4. '
        'She later traced the Trellmar 200 problem to her cable and got through two hundred '
        'receipts. There was no such update for the Obelin.',
        'Use the same control on both machines. Dispatch each clip by the recovered site layout; '
        'the old machine needs its workaround and the new one a cleared printer.', points,
        file='bench', to='jarek')


def jobs(v):
    if v['seed'] != 1973658497:
        raise ValueError('These handovers require the filmed Thursday (seed 1973658497).')
    return [trace(v), proofs(), bench(v)]
