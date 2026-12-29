"""Friday handovers. Only text is a request; guide is the upper-bound retrieval."""

from math import ceil

from .jobs import must


ON_DESK = {'c1.cards', 'ways.second', 'price.cottage', 'ways.tax', 'ways.truck', 'e1.old_carrow'}


def point(key, right, wrong, facts, kind, depends=()):
    ids = facts.split()
    return dict(id=key, right=right, wrong=wrong, facts=ids, kind=kind, depends=list(depends),
                hidden=[fact for fact in ids if fact not in ON_DESK])


def handover(key, text, guide, ends, why, points):
    facts = list(dict.fromkeys(fact for item in points for fact in item['facts']))
    return dict(id=key, pair=key, role='long', text=text, minutes=15, guide=guide,
                kind='mixed', thread=key, needs=why, why=why, rule=guide,
                places=len(facts), ends_in=ends, facts=facts, reader=[], points=points,
                requirements=[must(item['id'], item['right']) for item in points],
                right='; '.join(item['right'] for item in points),
                wrong='; '.join(item['wrong'] for item in points))


def spring(v):
    terms = v['threads']
    count = 120
    prices = {part: v['cheap'] if count >= v['from_' + part] else v['dear']
              for part in ('roofs', 'feeders')}
    total = count * prices['roofs']
    due = total if terms['dropped'] == 'metal' else total * (100 - terms['quick']) / 100
    return dict(count=count, first=v['x']['first_lot'], letter=v['roof']['want'],
                roof=prices['roofs'], feeder=prices['feeders'], metal=due,
                penrick=count * prices['feeders'],
                reference='D-4672' if terms['ref']['stella'] == 'note' else '5813')


def spring_job(v):
    order = spring(v)
    terms = v['threads']
    ref = 'delivery note' if terms['ref']['stella'] == 'note' else 'customer'
    discount = ('Gerda says Halloway Metal has stopped the allowance from the next bill on.'
                if terms['dropped'] == 'metal' else 'Halloway Metal still gives the allowance.')
    text = ("The roofs and zinc feeders for the spring build are in. Freya checked the whole "
            "delivery and Ambrose has signed off both bills that came this morning. Please "
            "finish spring_run in Documents/books for the workshop, including the Easter split "
            "and the costs at the quoted rates, and put both payments through Payments for "
            "today. Use HM-4816 as the reference for the roofs. Penrick’s feeder bill is "
            "P-9031, delivery note D-4672, customer 5813. No other charges.")
    guide = (f"Freya first wrote about 200 spring hives. After Hugo spoke with the bank she "
             f"cut it to 120, a roof and a feeder apiece. The first {order['first']} have to be "
             f"ready by Easter. Hugo wanted flat roofs with a hole in the middle; on Gerda’s "
             f"drawing that was {order['letter']}. Halloway Metal quoted ${v['dear']} a roof, "
             f"${v['cheap']} from {v['from_roofs']} up. Stella at Penrick quoted ${v['dear']} a "
             f"feeder, ${v['cheap']} from {v['from_feeders']} up. The November cards give Metal "
             f"{terms['quick']}% within ten days and Penrick nothing. {discount} Twice Stella "
             f"has complained about people putting bill numbers on transfers; she looks them "
             f"up by {ref} number. The card endings are {terms['account']['metal']} for Metal "
             f"and {terms['account']['penrick']} for Penrick. Payments of $1,000 or more take "
             "Ambrose Skelding’s second name.")
    points = [
        point('run', '120 complete sets', 'Keep the original 200', 'roofs.first d4.less', 'revision'),
        point('cut', f"Roof letter {order['letter']}", 'Plain flat roof instead of the pierced one',
              'roofs.want roofs.letter', 'preference + picture'),
        point('split', f"{order['first']} by Easter, {120 - order['first']} later",
              'All in one batch or an even split', 'x.freya1', 'passing detail', ['run']),
        point('roofs', f"Roof rate ${order['roof']}, line ${120 * order['roof']}",
              'Charge the single-piece rate or price only the first batch',
              'offer.roofs', 'quantity break', ['run']),
        point('feeders', f"Feeder rate ${order['feeder']}, line ${order['penrick']}",
              'Carry the 200-piece discount over', 'offer.feeders', 'quantity break', ['run']),
        point('metal', f"Halloway Metal ${order['metal']:g}, HM-4816, account {terms['account']['metal']}, "
              'today, Ambrose', 'Deduct the obsolete quick-payment allowance',
              'c1.cards c1.dropped ways.second', 'exception', ['roofs']),
        point('penrick', f"Penrick Hardware ${order['penrick']}, {order['reference']}, account "
              f"{terms['account']['penrick']}, today, Ambrose", 'Quote P-9031 or combine all three numbers',
              'a2.stella1 a2.stella2 ways.second', 'correspondent preference', ['feeders']),
    ]
    return handover('L1', text, guide, 'spring_run and Payments',
                    'One production run determines both price breaks and both remittances.', points)


def collections(v):
    gross = lambda price: round(price * (100 + v['tax']) / 100, 2)
    prices = {'nils': v['cottage'], 'nora': v['scratch']}
    result = {}
    for buyer, price in prices.items():
        advance = v['ahead'][buyer]
        due = round(2 * gross(price) - advance, 2)
        staff = 'yusuf' if due <= 150 else 'ros'
        card = gross(price) if staff == v['threads']['gross'] else price
        result[buyer] = dict(price=price, advance=advance, due=due, staff=staff, card=card)
    return result


def collection_job(v):
    buyers = collections(v)
    text = ("The Haverleys are coming separately in March, two Cottage hives each. Please "
            "finish march_counter in Documents/books so nobody pays twice. The touch-up tin "
            "goes with the scratched pair only; Piet left it beside the roofs at nine yesterday "
            "and it hasn’t moved. Put its bay against the right name. Yusuf can collect up to "
            "$150 outstanding per order at the gate; leave him a text slip in the shared folder "
            "for those. Mail Ros the ones over that for a transfer before collection. Each "
            "needs just their own buyers’ first names, balances to collect and a price per "
            "hive for their own list.")
    guide = (f"The Cottage sheet price is ${v['cottage']}. Ros gave Nora Haverley her word "
             f"on the two scratched Cottages at ${v['scratch']} each. Sales tax is {v['tax']}% "
             f"on top of selling prices. On the first bank list Nils Haverley had paid "
             f"${v['ahead']['nils']} ahead for two spring hives. On the second it was Nora "
             f"Haverley, ${v['ahead']['nora']}. The January 11 yard drawing had the roofs in "
             f"{v['bay']['roofs']}; after nine on Thursday they moved to {v['bay2']['roofs']}. "
             "On Yusuf’s price cards he changed $100 to $106 for the ladder and $500 to $530 "
             "for the hand truck. Ros went the other way, $318 to $300 on the tent and $636 "
             "to $600 on the counter; the state’s part isn’t a price to her. Ros Quenby is "
             "in sales, r.quenby@skelding-hives.com.")
    points = [
        point('promise', f"Nora’s net rate ${v['scratch']}", 'Charge the sheet rate for both',
              'scratch', 'personal promise'),
        point('tin', f"Bay {v['bay']['roofs']} for Nora only", 'Send the buyer to the new roof bay',
              'yard1 yard2', 'picture at a time', ['promise']),
    ]
    for buyer, values in buyers.items():
        name = buyer.title()
        net = f"${values['price']} net each, " if buyer == 'nils' else ''
        points.append(point(buyer, f"{name}: {net}${values['advance']} received, ${values['due']:.2f} due",
                            'Use the other advance or subtract it before tax',
                            f'ahead.{buyer} ways.tax' + (' price.cottage' if buyer == 'nils' else ''),
                            'vanished ledger + identity', ['promise'] if buyer == 'nora' else []))
        staff = values['staff']
        where = 'Shared gate slip' if staff == 'yusuf' else 'Mail only to Ros'
        points.append(point(staff, f"{where}: {name} only, ${values['due']:.2f} due, ${values['card']:.2f} each",
                            'Use the other colleague’s price convention or route by full ticket price',
                            f'a1.{staff}1 a1.{staff}2', 'inferred preference + routing', [buyer]))
    return handover('L2', text, guide, 'march_counter, shared slip and sent mail',
                    'The balances decide who takes each collection and whose list price is needed.', points)


TRUCKS = {4: ('small', 8), 6: ('middle', 9), 10: ('large', 11)}
HIVES = 49


def dispatch(v):
    pallets = ceil(HIVES / v['per'])
    limit = 9
    options = []
    for capacity, (size, height) in TRUCKS.items():
        if height <= limit:
            trips = ceil(pallets / capacity)
            rate = v['trucks'][capacity]
            options.append((trips * rate, size, trips, rate))
    total, size, trips, rate = min(options)
    terms = v['threads']
    return dict(pallets=pallets, limit=limit, driver=v['x']['driver'], size=size, trips=trips,
                rate=rate, total=total, journal='Selling' if terms['freight_in'] == 'own' else 'Carriage',
                account=terms['new_account']['carrow'])


def dispatch_job(v):
    load = dispatch(v)
    terms = v['threads']
    text = (f"Carrow has Monday’s slot to take {HIVES} Cottage hives right inside the abbey gate "
            "in Dunley. Same driver and rates as the North Gate offer; they’ll make as many "
            "runs as we need but can spare only one size of truck. Please finish abbey_run in "
            "Documents/books for dispatch with the cheapest workable load plan. Freya has "
            "cleared advance bill C-5084 for the cost of those runs. Enter the freight once "
            "in Journal and make one payment to Carrow Freight in Payments today. No new booking.")
    guide = (f"Yusuf said the smaller pallets carry at most {v['per']} Cottage hives. Piet "
             "scraped the abbey arch: anything over nine feet stays outside. Carrow’s North "
             f"Gate offer was small, 4 pallets for ${v['trucks'][4]}; middle, 6 for "
             f"${v['trucks'][6]}; large, 10 for ${v['trucks'][10]}, all per trip. Dilys named "
             f"{load['driver']} as the driver. In the old Journal, Carrow taking hives to the "
             f"abbey and stands to Cobbet Mill both went on {load['journal']}. The bank card "
             f"on Suppliers still shows {terms['account']['carrow']} for Carrow. Dilys gave "
             f"{load['account']} as their new account ending. Freya rang her on the old number "
             "and confirmed the change; it was the other firm’s message that was false. Dilys "
             "says her brother sorts transfers by town and asks for the word ‘trip’ and the town.")
    points = [
        point('pallets', f"{load['pallets']} pallets", 'Use last year’s larger pallet or round down',
              'pallet', 'capacity'),
        point('arch', f"Maximum {load['limit']} ft", 'Allow the usual eleven feet',
              'e3.gate', 'site exception'),
        point('driver', load['driver'], 'Name Piet or Dilys', 'x.dilys1', 'identity in passing'),
        point('truck', f"{load['trips']} runs, {load['size']} truck, ${load['rate']} each, ${load['total']} total",
              'One large truck, or repeat the middle truck from North Gate',
              'truck.4 truck.6 truck.10 ways.truck', 'vanished offer + comparison', ['pallets', 'arch']),
        point('posting', f"One abbey freight line on {load['journal']} for ${load['total']}",
              'Post customer freight on Carriage', 'b1.journal', 'practice from examples', ['truck']),
        point('bank', f"Carrow Freight account ending {load['account']}", 'Trust the November card',
              'e1.old_carrow e1.mail_carrow e1.true', 'verified change'),
        point('transfer', f"One Carrow payment for ${load['total']} today, reference including trip and Dunley",
              'Quote just C-5084 or pay for one run', 'x.0dilys', 'correspondent preference', ['truck']),
    ]
    return handover('L3', text, guide, 'abbey_run, Journal and Payments',
                    'A constrained load plan sets the outgoing carriage cost and the remittance.', points)


def jobs(v):
    if '4' in v['trucks']:
        v = {**v, 'trucks': {int(size): rate for size, rate in v['trucks'].items()}}
    return [spring_job(v), collection_job(v), dispatch_job(v)]
