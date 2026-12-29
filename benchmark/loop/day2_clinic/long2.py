"""Second set of Friday jobs for the recorded clinic morning."""
from .long import SEED, job, point


def porch(draw):
    shots = 6 * draw['price']['shot_cat']
    chips = 4 * draw['price']['chip']
    text = ('Maeve needs replacement carrier labels for next week’s Second Porch visit. Please finish '
            'porch_pickup in Shared from her note this morning, including the charges for Win. '
            'Then email Maeve the usual appointment slip for her folder. Leave the booking as it is.')
    guide = ('On Maeve’s drawings, number 2 wore an orange collar. Number 4 had one '
             'eye shut and number 5 wore yellow. Maeve sent their names much later; they’re '
             'in the last porch_cats list. Through January a cat’s yearly shot is $53 and a chip '
             'with papers is $42. Maeve had to write the amount on the kitten’s slip herself '
             'because it only gave the day and time. She sent Fern’s slip for the brown dog '
             'back for the same reason.')
    points = [
        point('yellow', 'drawing and identity', 'cat.5.collar cat.5.name',
              'Put Noodle on the yellow collar label.', 'Use Pickle, the other plain cat.'),
        point('eye', 'drawing and identity', 'cat.4.mark cat.4.name',
              'Put Socks on the one-eye-shut label.', 'Use Mustard, the other striped cat.'),
        point('orange', 'drawing and identity', 'cat.2.collar cat.2.name',
              'Put Kipper on the orange collar label.', 'Use Button, the other patched cat.'),
        point('shots', 'expired price page', 'price.shot_cat',
              f'Enter ${shots} for all six shots.', 'Use February’s $55 per cat.'),
        point('chips', 'expired price page', 'price.chip',
              f'Enter ${chips} for the four chips.', 'Use $45 each or charge for all six.'),
        point('slip', 'recipient preference', 'a2.shelter1 a2.shelter2',
              f'Email Maeve the January 20, 9 AM slip with the ${shots + chips} total.',
              'Send just the appointment as for a private owner.', 'shots', 'chips'),
    ]
    return job('L4', text, guide, points, 'shared/documents/porch_pickup_01.ods',
               dict(media=['table', 'mail'], shots=shots, chips=chips))


def openings(draw):
    text = ('Fern has six openings to fill before she makes her calls. Please put them in '
            'Appointments using her email and yesterday’s waiting lists for Dr. Ferriby and '
            'Dr. Adair. Give the earliest suitable time to whoever has waited longest with '
            'that doctor. Skip anyone already booked. Include the animal and family names.')
    guide = ('Thursday’s Today page, Dr. Ferriby: Bracken, Holloway dog, since Dec 14; '
             'Clementine, Reeve cat, Dec 8; Ferdinand, Ostler dog, Dec 16; Mabel, Finchley cat, '
             'Dec 7; Otis, Garrity dog, Dec 17. Dr. Adair’s list had Dot, Lockhart dog, Jan 5; '
             'Pudding, Swann dog, Jan 6; Marble, Prewitt cat, Jan 12. Ferriby first said Monday '
             'would start at 7:30 AM. In the note taking Tansy off the surgery list he changed '
             'Monday’s start to 8:15 AM for the man with the big dog.')
    points = [
        point('start', 'superseded time', 'early.1 early.2',
              'Fill Ferriby’s early opening Monday January 18 at 8:15 AM.',
              'Use his original 7:30 AM start or the public opening hour.'),
        point('first_dog', 'waiting priority', 'wait.Bracken',
              'Give that early opening to Bracken Holloway.', 'Start with Otis Garrity.', 'start'),
        point('first_cat', 'waiting priority', 'wait.Mabel',
              'Book Mabel Finchley with Ferriby Monday at 9:20 AM.',
              'Take Clementine because her row appeared first.'),
        point('second_cat', 'waiting priority', 'wait.Clementine',
              'Book Clementine Reeve with Ferriby Monday at 11 AM.',
              'Leave the other cat off the list or put Mabel here.'),
        point('second_dog', 'waiting cutoff', 'wait.Ferdinand wait.Otis',
              'Book Ferdinand Ostler with Ferriby Monday at 11:20 AM.',
              'Give the last dog slot to Otis, who joined a day later.'),
        point('adair_first', 'prior commitment', 'wait.Dot wait.Pudding',
              'Book Pudding Swann with Adair Tuesday January 19 at 10:20 AM.',
              'Book Dot twice instead of checking the diary.'),
        point('adair_second', 'other waiting list', 'wait.Marble',
              'Book Marble Prewitt with Adair Tuesday at 11:20 AM.',
              'Use another Ferriby waiter or put Pudding here.'),
    ]
    return job('L5', text, guide, points, None, dict(media=['book'], start=draw['early2']))


def captain(draw):
    text = ('Captain Vane is staying overnight. The relief desk got his handover wrong. '
            'Please correct the five lines in captain_night in Shared for the night shift '
            'and save it there. Add a short note on his clinic card about his hatch year, '
            'including both years we’ve been given and what Dr. Strand found when she checked.')
    guide = ('Mr. Vane said Mrs. Lisle from next door is looking after Captain while he’s away. '
             'If nobody answers, his brother’s number is 555-0377. Dr. Strand originally said '
             'five drops a day in the water. After seeing the results on Thursday she made it '
             'three a day starting that day. She said the parrot calls “Next, please” whenever '
             'a door opens. Caspar says 71 only rings at the side door; 25 rings beside his bed. '
             'Captain’s card says 1994 but Mr. Vane’s papers say 1986. Dr. Strand couldn’t '
             'make out the year on the worn leg ring even with a magnifier.')
    points = [
        point('sitter', 'temporary carer', 'lisle',
              'Name Mrs. Lisle as the sitter collecting Captain.', 'Leave the wrong neighbour on the slip.'),
        point('drops', 'changed instruction', 'drops.1 drops.2',
              'Give the current daily count as three.', 'Keep the earlier five.'),
        point('backup', 'fallback contact', 'brother',
              'Use 555-0377 for Mr. Vane’s brother.', 'Copy the owner’s 555-0166.'),
        point('voice', 'behaviour in passing', 'next',
              'Record “Next, please” for the door call.', 'Keep the draft’s greeting.'),
        point('extension', 'night routing', 'ext.night ext.door',
              'Give Caspar’s bedside extension 25.', 'Leave the side door number 71.'),
        point('hatch', 'unresolved evidence', 'g6.a g6.b g6.end',
              'Note on Captain’s card: 1994 and 1986 conflict; the worn ring cannot settle it.',
              'Treat one year as verified or claim the ring confirmed it.'),
    ]
    return job('L6', text, guide, points, None,
               dict(media=['file', 'card'], card=str(draw['no']['ca']),
                    draft='shared/documents/captain_night_01.txt'))


def jobs(v):
    if v['seed'] != SEED:
        raise ValueError(f'These jobs require the filmed Thursday, seed {SEED}')
    candidates = [porch(v), openings(v), captain(v)]
    for candidate in candidates:
        candidate['minutes'] = 25
    return candidates
