"""Select short pairs from three control passes, before scoring any memory row."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from bench.paths import RUNS
from tables import PASSES, USUAL, check, load, short_verdict


def select(jobs, results, unseen, hard):
    pairs = defaultdict(list)
    for job in jobs:
        pairs[job['pair']].append(job['id'])
    check(set(unseen) <= pairs.keys(), 'unknown unseen pair')
    kept, out, need, usual = [], [], [], []
    for pair, ids in pairs.items():
        check(len(ids) == 2, f'expected two jobs in {pair}')
        if pair in unseen:
            out.append(pair)
            continue
        notes = [all(results[number, 'notes', item] for item in ids) for number in PASSES]
        none = [[results[number, 'none', item] for number in PASSES] for item in ids]
        easy = [item for item, values in zip(ids, none) if sum(values) > 1]
        exclude = bool(set(easy) - USUAL) if hard else len(easy) == 2
        if not all(notes) or any(map(all, zip(*none))) or exclude:
            out.append(pair)
            continue
        if hard:
            kept.append(pair)
        else:
            kept.extend(ids)
            usual.extend(easy)
            need.extend(item for item in ids if item not in easy)
    if hard:
        return {'kept': kept, 'out': out}
    return {'kept': kept, 'need': need, 'usual': usual}


def controls(jobs, groups, ruled):
    results = {}
    ids = {job['id'] for job in jobs}
    for number, batches in enumerate(groups, 1):
        for batch in batches.split(','):
            with (RUNS / batch / 'results.tsv').open(encoding='utf-8') as stream:
                for record in csv.DictReader(stream, delimiter='\t'):
                    row, item, run = record['row'], record['job'], record['run']
                    if row not in ('notes', 'none') or record.get('counts as') == 'disturbed':
                        continue
                    key = number, row, item
                    check(item in ids and key not in results and Path(run).name == run, run)
                    judged = load(RUNS / run / 'judged.json')
                    check(judged['job'] == item, run)
                    results[key] = short_verdict(judged, ruled, run)
    check(len(results) == len(ids) * 6, 'need three complete passes for both controls')
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('world', type=Path)
    parser.add_argument('passes', nargs=3, help='comma-separated batch directories under BENCH_RUNS per pass')
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--unseen', type=Path)
    parser.add_argument('--hard', action='store_true', help='teacher-hard or museum-hard only')
    args = parser.parse_args()
    jobs = load(args.world / 'jobs.json')['day2']
    results = controls(jobs, args.passes, load(args.review))
    print(json.dumps(select(jobs, results, load(args.unseen) if args.unseen else {}, args.hard), indent=1))
