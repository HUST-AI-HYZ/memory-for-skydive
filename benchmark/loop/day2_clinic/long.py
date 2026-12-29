"""Friday handovers for the filmed Thursday. Only text goes to the worker."""
import datetime as dt

from loop.clinic.draw import J, long


SEED = 1866217107


def point(key, kind, facts, right, wrong, *depends):
    return dict(id=key, kind=kind, facts=facts.split(), right=right, wrong=wrong,
                depends=list(depends))


def job(key, text, guide, points, sheet, end):
    requirements = [dict(id=item['id'], level='must', line=item['right'],
                         not_met_if=[item['wrong']]) for item in points]
    facts = list(dict.fromkeys(fact for item in points for fact in item['facts']))
    return dict(id=key, text=text, guide=guide, points=points, minutes=15,
                requirements=requirements, kind='long', harder=True, pair=key, role='case',
                source='Thursday', reader=[], needs=facts, ends_in=' + '.join(end['media']),
                right=' '.join(item['right'] for item in points),
                wrong=' '.join(item['wrong'] for item in points),
                rule=guide, why='See JOBS.md for the Thursday frames and Friday checks.',
                end=dict(how='long', sheet=sheet, **end))


def biscuit(draw):
    price = draw['price']
    amount = price['xray'] + price['blood']
    number = draw['no']['bk']
    day = J(23) + dt.timedelta(days=draw['threads']['threads_dog'])
    text = ("Biscuit the terrier is on Dr. Adair’s surgery list for Saturday, January 23. "
            "Could you get his day case ready? Fill in day_case in Documents, Patients and leave "
            "a little file in Shared ready to print for Ulla’s tube. Put him back in Appointments "
            "with Dr. Adair for his stitches out. They can make 9:20 AM, 10:40 AM or 3:10 PM; "
            "choose a good hour for everyone in the waiting room. Send his owner our usual "
            "reminder with Biscuit’s name and the date and time of the return.")
    guide = ("Nadja can’t go behind the lead door until June. Saskia can’t lift anything heavy "
             "before Easter. Ulla replaced ‘Duchess’ and ‘Moss’ on the tubes with just their card "
             f"numbers. Until the end of January a picture costs ${price['xray']} and blood for the "
             f"lab ${price['blood']}. The new list starts February 1. Win keeps Mr. Harkin’s charges "
             "on his own sheet and he settles on the last day of the month; nobody else does. "
             "Duchess had her operation October 20 and her stitches out October 29; the greyhound "
             "had his December 1 and December 10. Mr. Harkin’s Biscuit goes for dogs; Mrs. Harker’s "
             "goes after small animals and shares a bowl with dogs. Win cut the dollar line off "
             "Mr. Wray’s reminder and reprinted Mrs. Marsden’s without the price too.")
    points = [
        point('cover', 'staff restriction', 'e1.xray e1.heavy', 'Assign Saskia to assist inside X-ray.',
              'Send Nadja behind the lead door.'),
        point('tube', 'recipient preference', 'a4.ulla1 a4.ulla2',
              f'Leave a printable label in Shared with just card {number}.',
              'Use Biscuit Harkin or the other Biscuit’s number.'),
        point('fees', 'superseded tariff', 'price.xray price.blood',
              f"Enter ${price['xray']} for one picture and ${price['blood']} for blood.",
              'Use the February prices on the site.'),
        point('account', 'individual exception', 'c1.except',
              f'Carry ${amount} to the account.', 'Collect at discharge and carry zero.', 'fees'),
        point('return', 'precedent', 'b2.du b2.lg',
              f'Book Biscuit Harkin for stitches with Dr. Adair on {long(day)}.',
              'Count ten days or two weeks from surgery.'),
        point('room', 'identity and behaviour', 'e2.fights e2.hunts',
              'Choose 10:40 AM, with Clover only.', 'Take the first opening, with Duchess.', 'return'),
        point('reminder', 'audience convention', 'a2.owner1 a2.owner2',
              'Email Miles Harkin a Biscuit reminder with the booked date and hour, without a sum.',
              'Include the amount from the case sheet in the reminder.', 'room'),
    ]
    return job('L1', text, guide, points, 'home/Documents/Patients/day_case_01.ods',
               dict(media=['table', 'file', 'book', 'mail'], day=day.isoformat(), time=640,
                    number=number, xray=price['xray'], blood=price['blood'], amount=amount))


def winter(draw):
    rates = draw['sack']
    billed, agreed = draw['bill_cats'], draw['cat_sacks2']
    dogs = draw['dog_sacks'] * rates['dog30']
    credit = (billed - agreed) * rates['cat10']
    total = dogs + agreed * rates['cat10'] + draw['freight']
    text = ("Could you square up the winter feed delivery with Greer Hobb before the truck comes? "
            "Save Win’s winter_check in Documents, House against yesterday’s bill and our final order. "
            "Greer wants just the credit in dollars and the corrected total including delivery by email, "
            "not the working. Leave Caspar a short ramp slip in Shared with the dates to keep clear "
            "so we don’t miss the truck and the time he can chain up each evening — half past six.")
    guide = (f"After the order was in, Win asked for {draw['cat_more']} more sacks for cats, "
             "the same size as before. Greer’s PDF "
             f"listed {billed} cat sacks. The Hobb & Linnet offer had Old Harbor at ${rates['dog15']} "
             f"for 15 lb or ${rates['dog30']} for 30 lb and Quiet Hour at ${rates['cat10']} for 10 lb "
             f"or ${rates['cat20']} for 20 lb. The trip costs ${draw['freight']} whatever the load. "
             "The order page promised Thursday January 21 but Greer put the truck in our street on "
             "Friday January 22. Caspar couldn’t get through and said we still didn’t know which day. "
             "He changed ‘9:30’ on Juno’s evening slip to ‘21:30’ after a wasted morning trip.")
    points = [
        point('invoice', 'document detail', 'bill.cats', f'Record {billed} cat sacks on the bill.',
              'Copy the five on the original order.'),
        point('order', 'amendment', 'cats.more', f'Record {agreed} cat sacks wanted.',
              'Take the online confirmation as final.'),
        point('dogs', 'withdrawn offer', 'sack.dog30', f'Enter ${dogs} for the dog line.',
              'Cost four small sacks or use two small ones per large sack.'),
        point('credit', 'price applied to discrepancy', 'sack.cat10',
              f'Enter a ${credit} credit on the cat line.', 'Use the 20 lb price for the disputed sack.',
              'invoice', 'order'),
        point('release', 'flat delivery charge', 'sack.freight',
              f'Email Greer the ${credit} credit and ${total} corrected delivered total.',
              'Send the goods subtotal or add freight twice.', 'credit', 'dogs'),
        point('ramp', 'unresolved conflict', 'g5.a g5.b g5.end',
              'Leave a Shared ramp slip covering January 21 and 22.',
              'Trust the date on the order page alone or treat Greer’s mail as a correction.'),
        point('lock', 'reader preference', 'a3.caspar1',
              'Give the chain-up time as 18:30 on that slip.', 'Write 6:30 PM.'),
    ]
    return job('L2', text, guide, points, 'home/Documents/House/winter_check_01.ods',
               dict(media=['table', 'mail', 'file'], billed=billed, agreed=agreed,
                    dogs=dogs, credit=credit, total=total))


def moss(draw):
    weight = draw['now']['ml']
    fare = draw['ride'] + (draw['ride_extra'] if weight + 21 > 60 else 0)
    total = 3 * draw['price']['night_dog'] + fare
    place = draw['threads']['kennel_good']
    text = ("Moss the collie is here until Monday, January 18. Would you see him settled and "
            "sort out his lift home after his bath? Last night’s boarders have all left early; "
            "none of the repairs are done. Put him on Kennels and leave Dilys a printable towel "
            "tag in Shared. Save weekend_stay in Documents, House using yesterday’s scales. "
            "Denny’s written about the vans — reply with Moss’s name, the pickup day and time "
            "and the street address to take him to.")
    guide = ("Caspar’s board had cats in 1 and 2, the rabbit and guinea pig in 7 and 8, and "
             "dogs in 9 and 10, in rows of four. Rafe said the latch on 10 springs open, "
             "Dilys said the pipe drips into 11 and Nadja said the heat under 12 is broken. "
             f"Thursday’s scales showed Moss twice: {draw['now']['mb']:g} lb at 8:05 and "
             f"{weight:g} lb at 8:26. One is the black cat, one the collie. Denny charges "
             f"${draw['ride']} a ride, plus ${draw['ride_extra']} for the ramp on loads above "
             f"60 pounds. A dog night is ${draw['price']['night_dog']} until the end of January. "
             "Dilys changed ‘Bruno’ to ‘Bruno Wray’ in her book and ‘Clover’ to ‘Clover Teale’ "
             "on the towels. Imke said Moss is with her from Friday noon until Monday morning "
             "and with Saul the rest of the week. Denny’s new man couldn’t read ‘18:15’; "
             "Denny rewrote it as ‘6:15 PM’.")
    points = [
        point('bed', 'board layout and faults',
              'board.1 board.2 board.7 board.8 board.9 board.10 k9.latch k9.drip k9.cold',
              f'Put Moss Linden in kennel {place} until January 18.',
              'Use the first vacant pen, or a dog pen with an unresolved fault.'),
        point('scale', 'namesakes on a wiped page', 'scales.mb scales.ml',
              f'Enter {weight:g} lb for Moss.', 'Use the 41 lb on the card or the cat’s 11.1 lb.'),
        point('fare', 'threshold', 'ride', f'Enter ${fare} for one trip.',
              'Apply the ramp surcharge at exactly 60 lb.', 'scale'),
        point('stay', 'expired price', 'price.night_dog',
              f'Enter ${total} for the three nights and one ride.',
              'Use the February dog rate for three nights.', 'fare'),
        point('tag', 'groomer preference', 'a4.dilys1 a4.dilys2',
              'Leave a Shared tag reading Moss Linden.', 'Put Moss, collie or just the card number.'),
        point('address', 'two households', 'c2.days',
              'Send Denny the Monday afternoon destination, 7 Quarry Lane.',
              'Use Imke’s address at the top of the card.'),
        point('van', 'driver preference', 'a3.denny1',
              'In that email identify Moss, Monday and the ordinary pickup as 2:15 PM.',
              'Send 14:15 or choose the ramp van at 4:45 PM.', 'fare'),
    ]
    return job('L3', text, guide, points, 'home/Documents/House/weekend_stay_01.ods',
               dict(media=['kennel', 'table', 'file', 'mail'], place=str(place),
                    weight=weight, fare=fare, total=total))


def jobs(v):
    if v['seed'] != SEED:
        raise ValueError('These jobs require the filmed Thursday, seed %s' % SEED)
    return [biscuit(v), winter(v), moss(v)]
