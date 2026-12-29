"""Count a new row from completed Friday runs, after blind review."""
import argparse
import csv
from pathlib import Path
from statistics import mean

from bench.paths import RUNS
from tables import SCENES, check, load, long_score, short_verdict


def score(scene, world, batch, review, policy, provisional):
    catalog = {job['id'].lower(): job for job in load(world / 'jobs.json')['day2']}
    folder = RUNS / batch
    with (folder / 'table.tsv').open() as stream:
        expected = {item['job'] for item in csv.DictReader(stream, delimiter='\t')}
    scores = {}
    with (folder / 'results.tsv').open() as stream:
        for item in csv.DictReader(stream, delimiter='\t'):
            if item.get('counts as') == 'disturbed':
                continue
            run = item['run']
            path = RUNS / run / 'judged.json'
            if not path.exists():
                continue
            name = item['job']
            job = catalog[name.lower()]
            judged = load(path)
            check(name not in scores and judged['job'].lower() == name.lower(), run)
            if job['id'].startswith('L'):
                check(provisional or item['row'] == 'none' or review is not None, 'supply --review, or use --program-only')
                reading = None if provisional or item['row'] == 'none' else review[run]
                right, alone, size = long_score(scene, job, judged, reading, policy)
                print(name, right, 'of', size, 'alone', alone)
                scores[name] = right / size
            else:
                check(provisional or review is not None, 'supply --review, or use --program-only')
                scores[name] = short_verdict(judged, {} if provisional else review, run)
                print(name, int(scores[name]))
    check(scores and scores.keys() == expected, f'incomplete batch: {expected - scores.keys()}')
    print('program only' if provisional else 'reviewed', batch, len(scores), 'jobs', f'{mean(scores.values()):.1%}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', choices=SCENES)
    parser.add_argument('world', type=Path)
    parser.add_argument('batch')
    parser.add_argument('--review', type=Path)
    parser.add_argument('--policy', type=Path)
    parser.add_argument('--program-only', action='store_true')
    args = parser.parse_args()
    score(args.scene, args.world, args.batch, load(args.review) if args.review else None,
          load(args.policy) if args.policy else {}, args.program_only)
