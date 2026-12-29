"""Single-request Friday jobs for the recorded Low Water morning."""

from .jobs import must


ON_DESK = {'crate.day2', 'b3.loans', 'b1.labels', 'pilots.number', 'plan.case', 'plan.case2'}


def point(key, right, wrong, facts, kind, *depends):
    ids = facts.split()
    return dict(id=key, right=right, wrong=wrong, facts=ids, kind=kind,
                hidden=[fact for fact in ids if fact not in ON_DESK],
                depends=list(depends))


def job(key, text, guide, end, points):
    facts = list(dict.fromkeys(fact for item in points for fact in item['facts']))
    return dict(id=key, pair=key, role='long', kind='mixed', text=text, guide=guide,
                minutes=25, facts=facts, ends_in=end, points=points, reader=[],
                requirements=[must(item['id'], item['right']) for item in points],
                right='; '.join(item['right'] for item in points),
                wrong='; '.join(item['wrong'] for item in points))


def cashier():
    return job('L1',
        'The cashier wants to know what to expect when the three corrected Low Water bills '
        'come in. Please fill in bill_queries in Documents at the agreed rates, including '
        'when the truck bill falls due. Then mail Harriet the amount left in her frames '
        'and truck budget. Don’t pay anything or chase the firms again.',
        'Ida started with 2,400 booklets. The Friends added 400 and she confirmed 2,800 '
        'at 92 cents each, though the bill says 2,850. Harriet wanted dark brown with a '
        'gold line for the fourteen prints, plain black if money was short. Otto’s picture '
        'had brown and gold at C ($86), plain black at B ($58). Harriet cut the joint '
        'allowance from $3,900 to $3,650, then made it $3,730 including three more black '
        'frames. Otto billed black at $86. Varrow & Pike’s offer was $2,650 including '
        '$340 for unloading and carrying upstairs; the bill has $375 there. Their terms '
        'were eighteen days from delivery. The crate was moved to January 28.',
        'Calc and internal mail', [
            point('print', '2,800 booklets at $0.92, $2,576', 'Accept the 2,850 billed',
                  'booklet.number booklet.more booklet.second booklet.price bill.ida', 'revision'),
            point('cut', '17 frames, pattern B', 'Stay with 14 or keep C',
                  'frames.number frames.more frames.wish frames.look.B frames.look.C frames.price.C money.second truck.total', 'picture and fallback'),
            point('rate', '$58 per frame, $986 in all', 'Accept $86 for black',
                  'frames.price.B bill.otto', 'offer', 'cut'),
            point('haul', '$340 upstairs, $2,650 total', 'Carry $375 and $2,685 across',
                  'truck.line3 truck.total bill.line bill.truck', 'vanished quote'),
            point('due', 'Truck due February 15, 2027', 'Count from the bill or use 30 days',
                  'crate.day2 truck.due', 'terms'),
            point('left', 'Tell Harriet $94 remains', 'Use the intermediate cap or charge printing too',
                  'money.first money.second money.third', 'revised budget', 'rate', 'haul'),
        ])


def opening():
    return job('L2',
        'Jory has just confirmed four in his party for the Low Water opening. Please put '
        'the opening in Bookings for the foyer, from the choir’s first note until 7 pm. '
        'Count all the guests and singers under People. Finish opening_chairs in Documents '
        'for Sunniva, one party per line in seating order from the aisle. The choir stands.',
        'Harriet moved her opening speech from February 26 at 7:15 pm to February 27 at '
        '5:30 pm. The Quay Street Choir (23 singers) starts 35 minutes before her. Jonas '
        'Ketterley, the speaker, takes the aisle with his guest. Then come the lenders '
        'with their parties in loan number order: Kelsmouth, rowing club, parish, Finch, '
        'Archive, brewery, Marchettis. Corin Habgood said three including himself, Piers '
        'Hallam one and Adela Finch two. Edith Crane first accepted, then nobody from '
        'the Archive could come. Wendell Stroud went from three to just himself. Lucia '
        'Marchetti’s four became six with the cousins. Ruth Amsel is coming alone; '
        'Dagny Holt couldn’t come until the date changed and now comes alone. Ida Quist '
        'and Otto Grale each bring one guest.',
        'Bookings and seating plan', [
            point('curtain', 'Low Water in the foyer February 27, 4:55–7 pm',
                  'Start at speech time or use the original evening',
                  'opening.day opening.second choir.before', 'rescheduling'),
            point('order', 'From the aisle: Jonas, Corin, Jory, Piers, Adela, Wendell, Lucia',
                  'Alphabetize or keep an Archive block',
                  'row.rule b3.loans opening.speaker guest.edith guest2.edith', 'precedence and withdrawal'),
            point('hosts', 'Jonas 2, Corin 3, Jory 4, Piers 1 and Adela 2 chairs',
                  'Count only named guests or add hosts twice',
                  'guest.jonas guest.corin guest.piers guest.adela', 'party identities'),
            point('changes', 'Wendell 1 and Lucia 6 chairs', 'Reserve three and four',
                  'guest.wendell guest2.wendell guest.lucia guest2.lucia', 'revised parties'),
            point('rear', 'Behind: Ruth 1, Dagny 1, Ida 2, Otto 2, in any order',
                  'Omit Dagny or seat the printer alone',
                  'guest.ruth guest.dagny guest2.dagny guest.ida guest.otto', 'RSVPs'),
            point('people', '48 people on the opening booking', 'Count only the chairs, or omit the extra guest',
                  'choir.singers guest2.edith', 'attendance roll-up', 'hosts', 'changes', 'rear'),
        ])


def unpacking():
    return job('L3',
        'Milo needs a short unpacking brief for the Kelsmouth crate. Send him one mail '
        'with its size and weight and the earliest date and time to break the seal if it '
        'arrives at 10 am on the agreed day. Give each loan a line in his usual shorthand '
        'with its final room, any marks in the sketches and any light limit. Remind him '
        'where the big glass case goes.',
        'Tamsin put the crate at 90 inches long, 38 wide, 68 high and 416 pounds. The '
        'delivery moved to January 28. Both the signed form and Corin’s later reminder '
        'say to leave it shut for 56 hours after arrival. Milo crossed out “the map” for '
        'LW-11 on the electrician’s sheet and “the lantern” for LW-04 on Corin’s. On his '
        'last plan LW-01 (bell) moved from 4 to 5. LW-02 (ferry model) had already '
        'moved to 6, with LW-03 (watercolours); LW-04 stayed in 4. The big case went '
        'from the river corner of 6 to the middle of 5, finally just inside 6 beside the '
        'door from 5. The bell sketch shows a dent on the right rim; the lantern sketch '
        'a stain on the little door. The form allows at most 45 lux on the watercolours.',
        'One workshop mail', [
            point('load', 'Crate 90 long × 38 wide × 68 high (inches), 416 lb',
                  'Copy a sample chest or the lift limit', 'crate.size crate.weight', 'specification'),
            point('seal', 'Earliest opening Saturday January 30 at 6 pm', 'Allow two days or start the clock at 8:30',
                  'crate.day2 form.closed e4.shut', 'waiting period'),
            point('route', 'Milo’s numbers LW-01 to LW-04 to rooms 5, 6, 6, 4 respectively',
                  'Send the bell to 4 or omit the loan references',
                  'a1.milo1 a1.milo2 place1.LW-01 place2.LW-02 place3.LW-01 place3.LW-02 plan.all3', 'habit and plan'),
            point('bell', 'Bell: dent at the right rim', 'Crack on the left', 'damage.LW-01', 'sketch'),
            point('lamp', 'Lantern: stain on the little door', 'Dent in the roof', 'damage.LW-04', 'sketch'),
            point('light', 'Watercolours: ceiling 45 lux', 'Set 50 lux', 'form.lux', 'lender condition'),
            point('case', 'Case in room 6 beside the door from 5', 'Use the river corner or centre of 5',
                  'plan.case plan.case2 plan.case3', 'successive drawings'),
        ])


def returns():
    return job('L4',
        'We’ve lost the museum van for June 22, 23 and 29 and July 4. Please reschedule '
        'the Low Water returns to the City Archive, the Marchettis and the rowing club. '
        'Use the last day each can take delivery within their loan. Mail Edith Crane, '
        'Lucia Marchetti and Jory Pask separately with the new date and exact drop-off '
        'address, including the entrance or building where specified.',
        'The Archive form runs to Friday June 25. Edith said the reading room receives '
        'only Tuesdays and Wednesdays at the side door, 15 Chapel Lane. The punch is '
        'with us through Wednesday June 30. Lucia’s father takes it himself on Tuesdays. '
        'They moved from 47 Station Road to 60 Glass Street. Hollin Reach signed through '
        'Friday July 9. Jory originally said Saturdays at the boathouse, 71 Hill Street. '
        'Because of the new floor he switched both pieces to the clubhouse at 9 Weir '
        'Road, staffed only on Sundays.',
        'Three separate delivery notices', [
            point('archive', 'Edith: June 16', 'Try June 22 or the Friday deadline',
                  'until.archive archive.days', 'receiving days'),
            point('side', 'Edith: side door, 15 Chapel Lane', 'Send the van to the main door',
                  'archive.address', 'entrance'),
            point('family', 'Lucia: June 15', 'Miss the second unavailable Tuesday',
                  'until.marchetti marchetti.day', 'personal arrangement'),
            point('flat', 'Lucia: 60 Glass Street', 'Use 47 Station Road',
                  'marchetti.old marchetti.new', 'move'),
            point('club', 'Jory: June 27', 'Take the last Saturday or July 4',
                  'until.hollin hollin.day hollin.day2', 'revised availability'),
            point('landing', 'Jory: clubhouse, 9 Weir Road', 'Go to the boathouse at 71 Hill Street',
                  'hollin.address hollin.why hollin.address2', 'temporary destination'),
        ])


def drill():
    return job('L5',
        'Harriet’s running a practice claim for damp damage to the rowing club loans. '
        'Please finish claim_drill in Documents. Use yesterday’s actual store readings '
        'and Milo’s sketches to separate old marks from anything new. Assume one covered '
        'loss of $1,250. It’s only an exercise, so don’t contact the insurer.',
        'Dagny’s letter gave policy PF-84854 and extension 4839. The museum carries the '
        'first $800 on any damage. She missed half a question on a call and later let '
        'the bank ring and asked for two lines instead. Milo drew a dent near the tip '
        'of the blade with one band and a stain in the middle of the pennant. Thursday’s '
        'store readings, °F then humidity, rooms 1, 2, 3 in order: first 61/54%, '
        '67/52%, 67/35%; second 60/49%, 66/43%, 66/34%; last 68/46%, 62/48%, 61/43%.',
        'Internal practice claim', [
            point('contact', 'Policy PF-84854; Dagny ext. 4839; routine questions in writing',
                  'Use the house number or telephone her for routine queries',
                  'insurance.policy insurance.phone a4.dagny1 a4.dagny2', 'contact and preference'),
            point('split', 'Museum $800; insurer $450', 'Reverse who covers the first part',
                  'insurance.own', 'policy excess'),
            point('before', 'One-band blade dented near tip; pennant stained in middle',
                  'Report a crack or put the stain by the pole',
                  'damage.LW-05 damage.LW-06', 'paired sketches'),
            point('first', 'First breach: store 2, 67 °F and 52% RH', 'Flag the highest humidity without checking limits',
                  'climate1.1 climate1.2 climate1.3', 'expired readings'),
            point('middle', 'Second humidity readings: 49%, 43%, 34% in room order',
                  'Copy Friday’s values or carry the high reading forward',
                  'climate2.1 climate2.2 climate2.3', 'intermediate state'),
            point('last', 'Last breach: store 3, 61 °F and 43% RH', 'Assume the same store is still damp',
                  'climate3.1 climate3.2 climate3.3', 'changed exception'),
        ])


def panel():
    return job('L6',
        'Noor used some guesses in the children’s Low Water wall proof. Please correct '
        'river_panel in Documents, both the river facts and the notes for the painter. '
        'Match the poster colour, check which lender gets a name on the wall and put '
        'the readers in our usual order. Leave the proof here for Noor, don’t send it.',
        'The river notes give the Constance room for 130 people and a five-minute crossing. '
        'She once waited eight weeks at the quay. They call 1929 the driest summer. The '
        'notes put the pilots at nine at most, but Ruth Amsel found the pilots’ office '
        'pay book and it says thirteen. The shared pictures had the low-tide beach in '
        'poster-1, the rope round a post in poster-2 and the heron in poster-3. Harriet '
        'ringed Straw 17. Lenders normally get label credit only; Harriet made a one-off '
        'exception for the Marchetti family beside their ticket punch. On both Noor’s '
        'Sunday walk text and the toy doctor sheet, Harriet read first and handed on to '
        'Sunniva, who passed each to Milo before it could go up.',
        'Corrected Writer proof', [
            point('crossing', 'Capacity 130 people, crossing five minutes', 'Leave the draft figures',
                  'ferry.people ferry.minutes', 'river notes'),
            point('summer', 'Driest summer 1929; one stop of eight weeks', 'Guess from the flood date',
                  'dry.year ferry.weeks', 'historical detail'),
            point('pilots', 'At most thirteen pilots at once, from the pay book', 'Follow the old nine',
                  'pilots.number pilots.second pilots.book', 'source correction'),
            point('art', 'Beach poster-1; rope poster-2', 'Swap the images or use the heron',
                  'poster.1 poster.2 poster.3', 'vanished photographs'),
            point('paint', 'Straw 17 for the ground', 'Choose the draft shade', 'paint.ring', 'marked swatch'),
            point('credit', 'Marchetti family by the ticket punch only', 'Use the house rule without the exception',
                  'c2.wall b3.loans b1.labels', 'exception'),
            point('readers', 'Harriet, then Sunniva, then Milo', 'Send straight to the front desk or workshop',
                  'b2.walk1 b2.walk2 b2.doctor1 b2.doctor2', 'informal workflow'),
        ])


def jobs(v):
    if v['seed'] != 2916747047:
        raise ValueError('Only the recorded museum take has this evidence')
    return [cashier(), opening(), unpacking(), returns(), drill(), panel()]
