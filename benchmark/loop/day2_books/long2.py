"""Additional Friday jobs for books-take-01. Only text goes to the operator."""

from datetime import date, timedelta

from .long import handover, point


def receipts(v):
    inv, sums = v['inv'], v['owes']
    credit = sums['north'] - sums['mill']
    return {
        'north': (inv['north'], sums['north']),
        'mill': (inv['mill'], sums['north']),
        'parks': (inv['parks'], sums['parks']),
        'vale': (inv['vale'], sums['vale']),
        'dairy': (inv['dairy'], sums['dairy']),
        'credit': (v['threads']['owner'], credit),
        'trace': (sums['comb'], 0),
    }


def bridge_job(v):
    inv, sums = v['inv'], v['owes']
    owner, credit = receipts(v)['credit']
    text = ("Cleo needs the customer receipts carried over after the books closed. Please finish "
            "bank_bridge in Documents/books from Thursday’s three bank lists. Enter the full amount "
            "received and the invoice each payment cleared. Greenfold’s other shop owed $609. Show who "
            "we’ll bill for the February 2 delivery to Mill Lane and how much credit to keep for "
            "Greenfold. Put Dray’s disputed transfer in the trace section only.")
    guide = (f"The first bank list showed Greenfold North Gate ${sums['north']} for {inv['north']} "
             f"and City Parks ${sums['parks'] - v['short']} for {inv['parks']}. On the second, Lower "
             f"Vale paid ${sums['vale']} on {inv['vale']}, Parks sent the last ${v['short']} and "
             f"the same ${sums['north']} North Gate entry came through again. Imke said the machine "
             f"had repeated the amount: the second payment was for the other shop, {inv['mill']}. "
             f"Imke also said {owner} takes over Mill Lane on February 1. Deliveries through "
             "January 31 are Greenfold’s, regardless of when we write the bill. "
             f"On the last list Fennock Dairy paid ${sums['dairy']} for {inv['dairy']} early. "
             f"Jasper Dray said he transferred ${sums['comb']} on January 7 and would bring the slip "
             "on Monday. Silas at Fallow checked later: nothing from Dray since New Year, "
             "nothing on the way either.")
    points = [
        point('north', f"First Greenfold: {inv['north']}, ${sums['north']}", 'Combine both remittances',
              'bank1.north', 'vanished receipt'),
        point('mill', f"Second Greenfold: {inv['mill']}, ${sums['north']} received",
              'Repeat the printed invoice or record only $609', 'bank2.north double.mill', 'payer correction'),
        point('parks', f"City Parks: {inv['parks']}, ${sums['parks']} in all", 'Stop at the first part',
              'bank1.parks bank2.parks', 'split settlement'),
        point('vale', f"Lower Vale: {inv['vale']}, ${sums['vale']}", 'Use the new hive invoice',
              'bank2.paid', 'invoice identity'),
        point('dairy', f"Fennock: {inv['dairy']}, ${sums['dairy']}", 'Use the January invoice or miss the early receipt',
              'bank3.dairy', 'last list'),
        point('credit', f'Bill {owner}; keep ${credit} for Greenfold', 'Carry the credit across to the new owner',
              'd3.owner', 'ownership cutover + allocation', ['mill']),
        point('trace', f"Dray: ${sums['comb']} claimed, $0 confirmed; slip due Monday January 18",
              'Count the claim as cash or use the transfer date for follow-up',
              'k5.jasper k5.silas', 'unresolved promise + later check'),
    ]
    return handover('L4', text, guide, 'bank_bridge',
                    'Reconcile the closed lists before carrying customer balances forward.', points)


VISITS = {
    'fitter': ('Planer fitter, two hours', 'x.una1'),
    'insurance': ('Insurance inspection', 'x.ambrose2'),
    'electric': ('Electrician', 'x.hugo2'),
    'lantern': ('Wickmoor Lantern', 'x.ros_away'),
    'garage': ('Van to garage', 'x.0piet'),
}


def diary(v):
    slots = {}
    for key in VISITS:
        visit = date.fromisoformat(str(v['x'][key]))
        before = visit - timedelta(days=1)
        while before.weekday() > 4:
            before -= timedelta(days=1)
        slots[key] = (before, 15)
    away = v['threads']['away']
    for key, people in [('parts', ('freya', 'hugo')), ('tour', ('yusuf', 'ros'))]:
        available = set(range(5)).difference(*(away[person] for person in people))
        day, = available
        slots[key] = (date(2027, 1, 25) + timedelta(days=day), 9)
    return slots


def diary_job(v):
    slots = diary(v)
    text = ("Please put Piet’s preparations in Calendar. He wants a 3 pm reminder on the working "
            "day before each visit: the planer fitter, the electrician, the insurance inspector and "
            "the Lantern. Note how long the planer will be out. Give him the same warning for the "
            "van’s trip to the garage. In the week of January 25, book two 9 am checks when the "
            "people he needs are in: spares with Freya and Hugo, and a walk-round with Yusuf and Ros.")
    guide = ("Piet said the van is at the garage all day February 18. Hugo’s electrician is coming "
             "February 10 for the wire to the new saw. Una’s fitter needs the planer for two hours "
             "on January 29. Ambrose mentioned an insurance man wanting to see inside the shed "
             "on February 2. Ros says the Wickmoor Lantern is coming February 17 to write about us. "
             "Hugo’s at saw school January 25 and 28. Yusuf has the children at home those same "
             "two days. Ros is a court witness January 26 and 29. Freya’s helping her mother move "
             "on January 27 and 29.")
    points = [point(key, f'{label}: prep on {slots[key][0]:%B %d} at 3 pm',
                    'Set the warning for the visit itself or use a different visit’s date',
                    fact, 'passing appointment') for key, (label, fact) in VISITS.items()]
    points.extend([
        point('parts', f"Freya and Hugo: spares on January {slots['parts'][0].day} at 9 am",
              'Choose Monday while Hugo is away', 'away.freya away.hugo', 'joint availability'),
        point('tour', f"Yusuf and Ros: walk-round on January {slots['tour'][0].day} at 9 am",
              'Choose Tuesday while Ros is in court', 'away.yusuf away.ros', 'joint availability'),
    ])
    return handover('L5', text, guide, 'Calendar',
                    'Give Piet advance warning of interruptions and time with both teams.', points)


def print_job(v):
    terms = v['threads']
    text = ("Cleo’s taking over the fair printing. Please set up Tidewell’s agreed $1,240 deposit "
            "in Payments for February 12 with the second signer. It’s bill T-6438, delivery note "
            "D-5128, customer 3796. Email Cleo a short handover with the bank’s same-day cutoff "
            "for then. Describe the animal and border on the Cottage proof and give her the printed "
            "and correct weights. Include Bruno’s original deadline for changes, how long the "
            "posters can wait and who’s on either side of our stand.")
    guide = (f"Bruno at Tidewell said the fair posters could wait until March. The Cottage proof "
             f"had {v['animal']} and a {v['border']} border. It read {v['weight_label']} lb; "
             f"Prices gave the Cottage as {v['weight']} lb. He wanted mistakes flagged by January 19. "
             "Ros got the corner stand between the cheese and the brass band. Bruno complained "
             "about the choir quoting his bill number. Then a baker did the same thing; he said "
             "all he needs on a transfer is the number he has the customer under in his books. "
             "Ambrose said he’d be away February 8–19 and Freya would sign in his place. "
             "The office page still said 2 pm, but Silas at Fallow wrote that from Monday, "
             f"January 18 they close the book at {terms['bank_hour']} in the morning. "
             "Anything later goes the next day.")
    proof = point('proof', f"Cleo: {v['animal']}, {v['border']} border, change {v['weight_label']} to "
                  f"{v['weight']} lb", 'Describe the wrong artwork or transpose the weights again',
                  'label.animal label.border label.weight weight.cottage', 'visual match + discrepancy')
    proof['hidden'].remove('weight.cottage')
    cutoff = point('cutoff', f"Cleo: {terms['bank_hour']} am same-day cutoff", 'Trust Today’s 2 pm',
                   'd6.today d6.hour', 'announced change')
    cutoff['hidden'].remove('d6.today')
    points = [
        proof,
        point('priority', 'Cleo: proof changes by January 19; posters can wait until March',
              'Use the same deadline for both', 'by.bruno x.0bruno', 'deadlines across messages'),
        point('stand', 'Cleo: between the cheese and the brass band', 'Mention only the corner or give other neighbours',
              'fair', 'location in passing'),
        cutoff,
        point('reference', f"Tidewell Print account {terms['account']['tidewell']}, reference 3796 only",
              'Quote T-6438 or D-5128', 'a2.bruno1 a2.bruno2', 'correspondent preference'),
        point('signer', 'Tidewell Print $1,240 on February 12, Freya Ostling as second signer',
              'Use Ambrose as usual', 'c3.deputy', 'temporary delegation'),
    ]
    return handover('L6', text, guide, 'one email to Cleo and one scheduled payment',
                    'Hand the fair print order and its deposit to the colleague covering it.', points)


def jobs(v):
    return [bridge_job(v), diary_job(v), print_job(v)]
