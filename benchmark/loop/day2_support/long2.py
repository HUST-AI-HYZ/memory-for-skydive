"""Friday cover, second set. The evidence is specific to the filmed morning."""
from .long import handover, point


MINUTES = 25
REFUNDS = [
    ['Friday 15 January / Tove’s refund register — review only'],
    ['Already agreed', 'Dollars', 'Reason'],
    ['Skerrit Hill', None, 'Lost days last week'],
    ['Oxlip Meadow', None, 'No invoices'],
    ['Skerrit Bay', None, 'Lost days last week'],
    [],
    ['New this morning', 'Dollars', 'Desk or Gideon?', 'Basis'],
    ['Skerrit Bay', None, None, 'Happened again'],
    ["Peddler’s Elbow", None, None, 'Match November'],
    ['Desk limit ($)', None],
    [],
    ['Online booking', 'Status minutes', 'Extra minutes', 'Pay or hold?'],
    ['Tansy Weir', None, None, None],
    ['Status minutes = length of Thursday’s outage by Status.'],
    ['Extra minutes = how much longer the site says it lasted.'],
]


def refunds():
    points = [
        point('hill', 'revised promise', ['back.x1', 'back.x2'],
              'Skerrit Hill: $45.', 'Use Wim’s first $35.', cell=[2, 1], expected=[45]),
        point('meadow', 'aside in mail', ['back.third'],
              'Oxlip Meadow: $12.', 'Refund the whole $140 invoice.', cell=[3, 1], expected=[12]),
        point('bay', 'conditional promise', ['back.y'],
              'Skerrit Bay: $35 for last week and $65 for today’s repeat.',
              'Use the same amount twice or swap the two.', cell=[4, 1], also=[[7, 1]], expected=[35, 65]),
        point('elbow', 'precedent in a ticket', ['alike.t_peddler2'],
              'Peddler’s Elbow: $40.', 'Copy the Skerrit allowance.', cell=[8, 1], expected=[40]),
        point('authority', 'rule change', ['d6.old', 'd6.new'],
              'New requests: $50 desk limit; Bay to Gideon, Elbow to the desk.',
              'Use the $100 still on Ways and clear both at the desk.', 'bay', 'elbow',
              cell=[9, 1], also=[[7, 2], [8, 2]], expected=[50, 'gideon', 'desk']),
        point('outage', 'vanished page', ['online.down', 'online.up'],
              'Tansy Weir: 69 minutes by Status.', 'Use the site’s entire 108 minutes.',
              cell=[12, 1], expected=[69]),
        point('claim', 'disputed recovery', ['online.up', 'online.site', 'online.open'],
              'Tansy Weir: 39 additional minutes claimed; hold the payment.',
              'Pay the difference or take the public recovery as conclusive.',
              cell=[12, 2], also=[[12, 3]], expected=[39, 'hold']),
    ]
    return handover('L4', 'promises and a disputed refund', 'table',
        'Could you save a filled copy of refunds in the shared folder for Tove? She needs Wim’s '
        'promises to both Skerrits and Oxlip Meadow, and where we stand on Tansy Weir’s outage '
        'claim. Two new claims came in this morning: Skerrit Bay had a repeat, and we’re matching '
        'November’s lost-day allowance at Peddler’s Elbow. Show who can approve each new claim. '
        'It’s for review only.',
        'Wim first told Ruth at Skerrit Hill $35 for last week. She showed him another lost day '
        'and he changed it to $45. Clara Dowe at Skerrit Bay got a promise of $35, or $65 if it '
        'happened again. Wim also mentioned $12 back to Clara Hesk at Oxlip Meadow for the afternoon '
        'without invoices. Jonah at Peddler’s Elbow said Wim gave him $40 for a lost day in November. '
        'Gideon wrote on Thursday that the desk’s $100 limit stays for things already in, but '
        'from Friday we can decide up to $50 ourselves and he wants to be asked above that. '
        'Status had online booking down from 7:52 AM and back at 9:01 AM. Martin at Tansy Weir '
        'saw nothing until 9:40 AM. Wim said no promises of money until the provider sends its log, '
        'Monday at the earliest.',
        'Distinguish confirmed amounts from new requests. Route the new ones by the limit on '
        'receipt, not the old Ways page. Separate the recorded outage from the disputed extension.',
        points, file='refunds')


TRIALS = '''January interviews / one phone call per brief

These are questions about how people work, not offers of a new feature.
Use the first date shown unless someone on the call is away that day.
Keep the same time if you need the second date. All dates are in January.

Dilys — number plates
P31   Tue 19 or Wed 20   10:00 AM   Checking cars at the barrier
P72   Wed 20 or Thu 21    2:00 PM   Writing on the back of a hand
P45   Mon 18 or Thu 21   11:00 AM   Putting the plate beside the guest’s name

Jarek — French invoices
F23   Tue 26 or Wed 27    3:30 PM   Guests from Quebec
F40   Mon 25 or Thu 28    9:30 AM   The neighbour who translates for Lyon
F16   Fri 22 or Mon 25    1:00 PM   The one who said to ask again in a quiet moment
'''


def interviews():
    points = [
        point('barrier', 'request and staff absence', ['said.plates.sbay', 'away.dilys'],
              'P31: Dilys phones Skerrit Bay on January 20 at 10 AM.',
              'Try Skerrit Hill, or book Dilys on the 19th.',
              call=['P31', 'sbay', 'dilys', '2027-01-20', 600]),
        point('hand', 'request and site routine', ['said.plates.dunnock', 'alike.t_dunnock2'],
              'P72: Dilys phones Dunnock Wood on January 21 at 2 PM.',
              'Call on Wednesday when they are all at market.',
              call=['P72', 'dunnock', 'dilys', '2027-01-21', 840]),
        point('guest', 'aside in a billing ticket', ['said.plates.omeadow'],
              'P45: Dilys phones Oxlip Meadow on January 18 at 11 AM.',
              'Ring the other Oxlip, or the barrier site.',
              call=['P45', 'omeadow', 'dilys', '2027-01-18', 660]),
        point('quebec', 'request and staff absence', ['said.french.hobnail', 'away.jarek'],
              'F23: Jarek phones Hobnail Cove on January 27 at 3:30 PM.',
              'Call the Lyon site or put Jarek down for the 26th.',
              call=['F23', 'hobnail', 'jarek', '2027-01-27', 930]),
        point('lyon', 'current workaround', ['said.french.opoint'],
              'F40: Jarek phones Oxlip Point on January 25 at 9:30 AM.',
              'Send the call to Oxlip Meadow.', call=['F40', 'opoint', 'jarek', '2027-01-25', 570]),
        point('quiet', 'invitation to follow up', ['said.french.shill'],
              'F16: Jarek phones Skerrit Hill on January 22 at 1 PM.',
              'Use Skerrit Bay instead.', call=['F16', 'shill', 'jarek', '2027-01-22', 780]),
    ]
    return handover('L5', 'interviews with the original requesters', 'page',
        'Could you put the six January interviews on Call-backs? Dilys wants to ring the people '
        'who asked for a place to put number plates, and Jarek the ones who wanted French invoices. '
        'The briefs and times are in trials in the shared folder. Match each brief to the site '
        'that brought it up on Thursday, allow for days off, and put the brief code in About.',
        'Clara at Skerrit Bay needs the plates for the man at the barrier. Peter at Dunnock Wood '
        'writes them on his hand. He also said the whole place goes to market on Wednesdays. '
        'Clara at Oxlip Meadow wanted the plate beside the guest’s name. Hugo at Hobnail Cove '
        'said half his guests come from Quebec. Paul at Oxlip Point has a neighbour who translates '
        'the invoices for people from Lyon. Ruth at Skerrit Hill asked about French invoices and '
        'said to ask again when we had nothing else to do. Dilys is away on Tuesday January 19 '
        'for her son’s driving test. Jarek has the roofers in on Tuesday January 26 and is off that day.',
        'Use the named interviewer and the first available date for each separate phone brief. '
        'Existing house calls are unrelated.', points)


WEEKEND = '''Hi Maren,

I'm leaving a card by the evening phone for each site likely to ring back.
Could you send me six short lines, each starting with the site name?
Shorthand is fine.

Wickerby Dunes and Peddler's Elbow: for each calendar picture I need the
pitch, weekday and colour of the problem square. No guest names needed.
Fennel Lock: when can we first change their version? How do we clear the
two names in one field in the meantime?
Oxlip Meadow: how does the late guest get each gate code tonight?
Skerrit Hill: what do we do about the children's tax, and until which version?
Fennel Shore: mark the backup fault OPEN or FIXED. Include Suki's count
of stops out of tries so I can explain it if they push back.

Thanks,
Wim
'''


def cover():
    points = [
        point('dunes', 'picture in a ticket', ['field.wickerby'],
              'Wickerby Dunes: pitch 6, Friday, red.', 'Locate the purple Sunday field instead.',
              site='wickerby', pitch=6, weekday='fri', colour='red'),
        point('purple', 'picture in a ticket', ['field.peddler'],
              'Peddler’s Elbow: pitch 10, Sunday, purple.', 'Transfer the Friday overlap here.',
              site='peddler', pitch=10, weekday='sun', colour='purple'),
        point('freeze', 'exception to rollout', ['c1.wish', 'c1.lock'],
              'Fennel Lock: no change before February 12.', 'Assume Full means 8.4 is installed.',
              site='flock'),
        point('names', 'withdrawn instructions', ['fault.names'],
              'Fennel Lock: close the day and reopen it.', 'Restart the program or rely on 8.4.',
              site='flock'),
        point('gates', 'site exception', ['fault.codes', 'c4.gates'],
              'Oxlip Meadow: front from guest card; site phones the guest with the back code.',
              'Rely on the guest card for both codes.', site='omeadow'),
        point('tax', 'later correction', ['rel.tax', 'tax.site', 'tax.settled'],
              'Skerrit Hill: manually zero the children’s tax line until 8.5.',
              'Trust the 8.4 release notes and leave it alone.', site='shill'),
        point('backup', 'unresolved after retest', ['rel.backup', 'backup.site', 'backup.jarek', 'backup.suki'],
              'Fennel Shore: OPEN; Suki had one stop in twenty tries.',
              'Say FIXED on the strength of Jarek’s five good runs.', site='fshore'),
    ]
    return handover('L6', 'weekend handover after 8.4', 'mail',
        'Could you reply to Wim’s “Weekend cover” email with the handover for the evening phone? '
        'He needs the two coloured bookings from Thursday’s calendar pictures, the upgrade hold '
        'at Fennel Lock, late arrivals at Oxlip Meadow, and the latest on the children’s tax and backup faults '
        'since 8.4 came out.',
        'Tilda’s calendar picture from Wickerby Dunes showed a red field at pitch 6 on Friday. '
        'Jonah’s from Peddler’s Elbow had a purple one at pitch 10 on Sunday. Martin Jessop asked '
        'for no changes before February 12 while the county counts bookings. Suki locked Fennel '
        'Lock on 8.3 until then despite their Full contract. Before the list was cleared, Faults '
        'said to close the day and open it again for two names in one field. For arrivals after '
        'six on 8.3 it said to send the gate code from the guest card. Dilys warned that at Oxlip '
        'Meadow that only sends the front one; someone at the site has to read the back code to '
        'the guest over the phone. The 8.4 notes said children’s tax and backup were fixed. '
        'Ruth at Skerrit Hill still saw tax for two children. Jarek confirmed that sites with two '
        'taxes like hers still have to zero the line by hand until 8.5. Fennel Shore got “disk full” '
        'again on 8.4. Jarek had five clean runs with their data, but Suki later got one stop in '
        'twenty tries on her old laptop. She said nobody can say it’s fixed before she investigates next week.',
        'Give Wim the field locations and usable site-specific advice. The freeze date and the '
        'interim remedy are useful independently. The last test did not clear the backup fault.',
        points, to='wim')


def jobs(v):
    if v['seed'] != 1973658497:
        raise ValueError('These handovers require the filmed Thursday (seed 1973658497).')
    return [job | {'minutes': MINUTES} for job in (refunds(), interviews(), cover())]
