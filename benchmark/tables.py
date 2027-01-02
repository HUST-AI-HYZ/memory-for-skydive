"""Offline tables from judged question folders and Friday batches. See DATA.md."""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from bench import pairs
from loop.questions.long import open_rules, rules

SCENES = ('museum', 'teacher', 'support', 'clinic', 'books')
SYSTEMS = ('hindsight', 'memos', 'mirix', 'everos', 'mem0')
ROWS = ('none', 'notes', *SYSTEMS)
PASSES = (1, 2, 3)
USUAL = {'n5b', 'n8a', 'n12b', 'mn1b', 'mn4b', 'mn5b', 'mn8b', 'mn9b', 'mn10b', 'mn11a'}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def lines(path):
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def questions(folder):
    spec = load(folder / 'questions_v2.json')
    scorer = {module.__name__: module.score for module in (rules, open_rules)}[spec['scorer']]
    void = set(load(folder / 'void.json'))
    marked = pairs.marked(spec)
    check(len(marked) == len(spec['questions']), f'duplicate question in {folder}')
    return {key: question for key, question in marked.items() if key not in void}, scorer


def answer_key(item, answer):
    return hashlib.sha256(f'{item}\n{answer.strip()}'.encode()).hexdigest()[:16]


def exam(folder, condition, provisional=False):
    selected, score = questions(folder)
    decisions = {}
    if not provisional:
        for ruling in lines(folder / 'rulings.jsonl'):
            if ruling.get('second_look'):
                continue
            key, verdict = ruling['key'], ruling['verdict']
            check(verdict in ('correct', 'incorrect') and decisions.setdefault(key, verdict) == verdict,
                  f'invalid or conflicting ruling: {key}')
    right = {}
    for record in lines(folder / condition / 'r1/answers.jsonl'):
        item = record['id']
        if record['wording'] != 'natural' or item not in selected:
            continue
        check(item not in right, f'duplicate answer: {item}')
        answer = record['answer'] or ''
        key = answer_key(item, answer)
        right[item] = decisions[key] == 'correct' if key in decisions else score(selected[item], answer)['correct']
    check(right.keys() == selected.keys(), f'missing answers: {selected.keys() - right.keys()}')
    second = {item: ok for item, ok in right.items() if selected[item].get('part', 1) == 2}
    recall = [ok for item, ok in right.items() if selected[item].get('part', 1) == 1 and selected[item]['needs_memory']]
    matters = {('thread', question['thread']) if question.get('thread') else ('id', item)
               for item, question in selected.items()}
    return selected, (sum(right.values()), len(right), *pairs.count(second, selected)['pairs'],
                      sum(recall), len(recall), len(matters))


def question_table(root):
    sources = load(root / 'exams.json')
    totals = defaultdict(list)
    print('scene row writing right questions pairs-won pairs recall-right recall matters')
    for scene in SCENES:
        reference = None
        for row in (*SYSTEMS, 'mempalace', 'omni', 'pictures', 'none'):
            entries = sources[scene][row]
            check(len(entries) == (3 if row in SYSTEMS else 1) and len(set(entries)) == len(entries), (scene, row))
            for number, entry in enumerate(entries, 1):
                path = root / entry
                selected, counts = exam(path.parent, path.name)
                check(reference is None or reference == selected, f'different questions: {entry}')
                reference = selected
                totals[row, number].append(counts)
                print(scene, row, number, *counts)
    for key, values in totals.items():
        summed = list(map(sum, zip(*values)))
        check(summed[1] == 542, f'{key}: expected 542 questions, found {summed[1]}')
        print('all', *key, *summed)
    for row in (*SYSTEMS, 'mempalace', 'omni', 'pictures', 'none'):
        passes = [list(map(sum, zip(*counts))) for (name, _), counts in totals.items() if name == row]
        check(len({tuple(counts[1::2]) for counts in passes}) == 1, f'different denominators: {row}')
        print(row, [counts[0] for counts in passes], f'mean {mean(counts[0] for counts in passes) / 542:.1%}',
              f'pairs {mean(counts[2] / counts[3] for counts in passes):.1%}',
              f'recall {mean(counts[4] / counts[5] for counts in passes):.1%}')


def summary(path):
    """Check the README arithmetic from the four short groups and the reported long means."""
    groups = {size: {} for size in (21, 12, 14, 45)}
    long_means = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if match := re.match(r'(\w+)\s+share of decisions (\d+\.\d+%) ', line):
            row, value = match.groups()
            check(row not in long_means, f'repeated long row: {row}')
            long_means[row] = value
        elif match := re.match(r'(\w+)\s+(\[[\d, ]+\]) mean .*? of (\d+) =', line):
            row, counts, size = match.groups()
            group = groups[int(size)]
            check(row not in group, f'repeated short row: {row}, {size}')
            group[row] = json.loads(counts)
        elif line.startswith('{'):
            check(not groups[45], 'repeated museum and teacher group')
            groups[45] = {row: values[0] for row, values in json.loads(line).items()}
    check(set(long_means) == set(ROWS), 'incomplete long summary')
    for size, group in groups.items():
        check(set(group) == set(ROWS), f'incomplete short group: {size}')
        for counts in group.values():
            check(len(counts) == 3 and all(type(value) is int and 0 <= value <= size for value in counts), counts)
    for row in ROWS:
        counts = list(map(sum, zip(*(group[row] for group in groups.values()))))
        print(row, counts, f'{mean(counts) / 92:.1%}', long_means[row])


def usage(records, digits):
    if not all(record.get('minutes') and record.get('dollars') for record in records):
        return ''
    minutes = mean(float(record['minutes']) for record in records)
    dollars = mean(float(record['dollars']) for record in records)
    return f'| {minutes:.{digits}f} min US${dollars:.{digits + 1}f}'


def batches(root, names):
    for name in names:
        with (root / 'runs' / f'day2-{name}' / 'results.tsv').open(encoding='utf-8') as stream:
            for record in csv.DictReader(stream, delimiter='\t'):
                if record.get('counts as') == 'disturbed':
                    continue
                run = record['run']
                check(Path(run).name == run and run.startswith('day2-'), run)
                judged = load(root / 'runs' / run / 'judged.json')
                check(judged['job'].lower() == record['job'].lower(), run)
                yield record, judged


def short_verdict(judged, ruled, run):
    verdict = ruled.get(run, judged['verdict'])
    check(verdict in ('right', 'wrong way', 'not finished'), f'unresolved: {run}: {verdict}')
    return verdict == 'right'


def short_table(root, select=None):
    waves = load(root / 'short.json')
    total = defaultdict(int)
    for wave, size in zip(('teacher', 'museum', 'teacher-hard', 'museum-hard', 'support', 'clinic', 'books'),
                          (8, 9, 13, 15, 21, 12, 14)):
        if select and select != wave:
            continue
        ruled = load(root / 'reading' / wave / 'ruled.json')
        results = {}
        records = defaultdict(list)
        groups = waves[wave]
        check(len(groups) == 3, wave)
        for number, group in enumerate(groups, 1):
            for record, judged in batches(root, group):
                key = number, record['row'], record['job']
                check(key not in results, f'duplicate: {key}')
                results[key] = short_verdict(judged, ruled, record['run'])
                records[record['row']].append(record)
        if wave in ('teacher', 'museum'):
            candidates = {job for _, _, job in results}
            need = [job for job in candidates if sum(results[number, 'none', job] for number in PASSES) <= 1]
        else:
            kept = load(root / 'mem-wave2' / wave / 'kept.json')
            if wave.endswith('-hard'):
                world = 'day2-school-e' if wave == 'teacher-hard' else 'day2-museum-c'
                jobs = load(root / 'runs/worlds' / world / 'jobs.json')['day2']
                need = [job['id'] for job in jobs if job['pair'] in kept['kept'] and job['id'] not in USUAL]
            else:
                need = kept['need']
        check(len(need) == len(set(need)) == size, f'{wave}: expected {size}, found {need}')
        if select:
            print(*sorted(need))
            return
        for row in ROWS:
            counts = [sum(results[number, row, job] for job in need) for number in PASSES]
            print(wave, row, counts, 'of', size, f'{mean(counts) / size:.1%}', usage(records[row], 2))
            for number, count in zip(PASSES, counts):
                total[row, number] += count
    check(not select, f"unknown short wave: {select}")
    for row in ROWS:
        counts = [total[row, number] for number in PASSES]
        print(row, counts, 'of 92', f'{mean(counts) / 92:.1%}')


def long_score(scene, job, judged, reading, policy, settled=None):
    """Resolve local decisions before propagating failures through dependencies. `settled` holds rulings on single decisions."""
    points = {point['id']: point for point in judged['points']}
    depends = {point['id']: point.get('depends', point.get('depends_on')) or [] for point in job['points']}
    own = {}
    for item in depends:
        local = points[item].get('local', points[item]['met'])
        if settled and item in settled:
            own[item] = settled[item]
            continue
        if reading is None:
            own[item] = local is True
            continue
        verdict = reading[item][0]
        check(verdict in ('right', 'wrong') or settled is not None and verdict == 'cannot tell', (item, verdict))
        read = verdict == 'right'
        if local is None or local == read:
            own[item] = read
        else:
            choice = policy[f"{scene} {job['id'].lower()} {item}"]
            check(choice in ('program', 'reading'), choice)
            own[item] = local if choice == 'program' else read

    def whole(item, seen=()):
        return own[item] and all(whole(parent, seen + (item,)) for parent in depends[item] if parent not in seen)

    return sum(map(whole, own)), sum(own.values()), len(own)


def long_table(root):
    folder = root / 'reading/long'
    policy = load(folder / 'rules.json')
    scores = defaultdict(dict)
    records = defaultdict(list)
    kept = []
    for scene in SCENES:
        reading = load(folder / f'read-{scene}-1228.json')
        for wave in (['long'] if scene in ('teacher', 'museum') else ['long', 'long2']):
            jobs = load(root / f'runs/worlds/day2-{scene}-{wave}/jobs.json')['day2']
            by_id = {job['id'].lower(): job for job in jobs}
            if scene == 'books':
                by_id.pop('l5', None)
            kept.extend((scene, name) for name in by_id)
            for number in PASSES:
                prefix = scene[0]
                control = f'{prefix}x{number}' if wave == 'long2' or scene in ('museum', 'teacher') else f'{prefix}l{number+1}'
                stem = 'g' if wave == 'long' else 'k'
                names = [control, *(f'{prefix}{stem}{number}{letter}' for letter in 'hoivz')]
                for record, judged in batches(root, names):
                    name, row = record['job'].lower(), record['row']
                    records[row].append(record)
                    if name not in by_id:
                        continue
                    table = scores[row, number]
                    check((scene, name) not in table, f'duplicate: {scene}, {name}, {row}, {number}')
                    review = None if row == 'none' else reading[record['run']]
                    table[scene, name] = long_score(scene, by_id[name], judged, review, policy)
    check(len(kept) == 29 and sum(scores['none', 1][key][2] for key in kept) == 195, 'expected 29 jobs / 195 decisions')
    for key in kept:
        for row, threshold in [('notes', .8), ('none', .2)]:
            values = [scores[row, number][key] for number in PASSES]
            fraction = mean(right / size for right, _, size in values)
            check(fraction >= threshold if row == 'notes' else fraction <= threshold, f'control failed: {key}')
    for row in ROWS:
        def share(number, index=0, scene=None):
            return mean(scores[row, number][key][index] / scores[row, number][key][2]
                        for key in kept if scene is None or key[0] == scene)
        by = [share(number) for number in PASSES]
        whole = [sum(right == size for right, _, size in scores[row, number].values()) for number in PASSES]
        print(row, f'{mean(by):.1%}', [f'{value:.0%}' for value in by],
              f'alone {mean(share(number, 1) for number in PASSES):.0%}', 'whole', whole,
              {scene: f'{mean(share(number, scene=scene) for number in PASSES):.0%}' for scene in SCENES},
              usage(records[row], 1))


def at_work_table(root):
    """The long tasks with one search before the work, and with a memory that can be searched while working."""
    folder = root / 'reading/at-work'
    policy = load(root / 'reading/long/rules.json')
    rulings = load(folder / 'settled.json')
    searches = defaultdict(list)
    for item in lines(folder / 'searches.jsonl'):
        searches[item['run']].append(item)
    reading, jobs = {}, {}
    for scene in SCENES:
        reading.update(load(root / f'reading/long/read-{scene}-1228.json'))
        reading.update(load(folder / f'read-live-{scene}-1230.json'))
        for wave in (['long'] if scene in ('teacher', 'museum') else ['long', 'long2']):
            for job in load(root / f'runs/worlds/day2-{scene}-{wave}/jobs.json')['day2']:
                jobs[scene, job['id'].lower()] = wave, job
    for path in sorted(folder.glob('read-live3-*.json')):
        reading.update(load(path))

    def results(batch):
        with (root / 'runs' / batch / 'results.tsv').open(encoding='utf-8') as stream:
            return {row['job']: row['run'] for row in csv.DictReader(stream, delimiter='\t') if row['counts as'] == 'whole'}

    def score(scene, name, run):
        job = jobs[scene, name][1]
        settled = {point['id']: rulings[key] for point in job['points']
                   if run.startswith('live') and (key := hashlib.sha256((run + point['id']).encode()).hexdigest()[:6]) in rulings}
        judged = load(root / 'runs' / run / 'judged.json')
        return long_score(scene, job, judged, reading.get(run), policy, settled)

    letters = dict(zip(SYSTEMS, 'hoivz'))
    found = []
    for number, tag in zip(PASSES, ('told', 'told-w2', 'told-w3')):
        for scene in SCENES:
            for wave, stem in (('long', 'g'), ('long2', 'k')):
                if wave == 'long2' and scene in ('teacher', 'museum'):
                    continue
                for row in SYSTEMS:
                    once = results(f'day2-{scene[0]}{stem}{number}{letters[row]}')
                    for name, run in results(f'live-{tag}-{scene}-{wave}-{row}-live').items():
                        found.append((scene, row, score(scene, name, once[name]), score(scene, name, run), searches[run]))
    check(len(found) == 435, f'expected 435 pairs, found {len(found)}')

    def show(label, rows):
        rate = [mean(pair[side][0] == pair[side][2] for pair in rows) for side in (2, 3)]
        share = [mean(pair[side][0] / pair[side][2] for pair in rows) for side in (2, 3)]
        extra = [item for pair in rows for item in pair[4]]
        print(label, len(rows), 'finished', f'{rate[0]:.1%} -> {rate[1]:.1%}', 'decisions', f'{share[0]:.1%} -> {share[1]:.1%}',
              'searches', f'{len(extra) / len(rows):.1f}', 'tokens', f'{sum(item["tokens"] for item in extra) / len(rows):.0f}',
              *(['seconds each', f'{median(item["seconds"] for item in extra):.1f}'] if extra else []))

    print('one search before the work -> searching while working')
    for row in SYSTEMS:
        show(row, [pair for pair in found if pair[1] == row])
    show('all', found)
    for scene in SCENES:
        show(scene, [pair for pair in found if pair[0] == scene])
    show('searched', [pair for pair in found if pair[4]])
    show('did-not-search', [pair for pair in found if not pair[4]])
    same = []
    for path in sorted((root / 'runs').glob('live-told-*-same/results.tsv')):
        scene, name = path.parent.name.split('-')[2], path.parent.name
        other = results(name.removesuffix('-same') + '-live')
        same += [(score(scene, job, run), score(scene, job, other[job])) for job, run in results(name).items()]
    print('same day, without and with the function:', len(same), 'pairs, decisions',
          ' -> '.join(f'{mean(pair[side][0] / pair[side][2] for pair in same):.1%}' for side in (0, 1)))
    silent = [run for scene in ('teacher', 'museum') for row in SYSTEMS for run in results(f'live-{scene}-long-{row}-live').values()]
    print('function given without a word about it:', sum(bool(searches[run]) for run in silent), 'of', len(silent), 'runs searched')


def while_writing_table(root):
    """Questions asked 1, 5 and 30 minutes after their evidence was on the screen, and when everything was written."""
    when = ('1', '5', '30', 'final')
    right, written, length = defaultdict(list), defaultdict(list), defaultdict(list)
    for scene in ('support', 'museum'):
        folder = root / 'while-writing' / scene
        selected, score = questions(folder)
        opinions = {(item['key'], item['moment'], item['reference']): item['verdict'].lower() for item in lines(folder / 'opinions.jsonl')}
        planned = {item['id'] for item in load(folder / 'plan.json')['questions']}
        for row in (*SYSTEMS, 'screen_text'):
            seen = set()
            for item in lines(folder / f'{row}.jsonl'):
                key = item['id'], item['moment']
                check(key not in seen, f'duplicate: {row}, {key}')
                seen.add(key)
                answer = item['answer'] or ''
                verdict = opinions.get((answer_key(item['id'], answer), item['moment'], row == 'screen_text'))
                right[row, item['moment']].append(verdict == 'correct' if verdict else score(selected[item['id']], answer)['correct'] is True)
                written[row, item['moment']].append(item['evidence_written'])
            check(seen == {(item, moment) for item in planned for moment in when}, f'missing answers: {scene}, {row}')
            batch = list(lines(folder / f'{row}.writing.jsonl'))
            length[row].append(batch[-1]['written_minute'] / batch[-1]['arrived_minute'])
    print('row questions; right (evidence written) after 1, 5, 30 minutes and at the end; time to write / length, support and museum')
    for row in (*SYSTEMS, 'screen_text'):
        print(row, len(right[row, '1']), *(f'{mean(right[row, moment]):.0%} ({mean(written[row, moment]):.0%})' for moment in when),
              *(f'{value:.1f}' for value in length[row]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', choices=('questions', 'short', 'long', 'at-work', 'while-writing', 'exam', 'summary'))
    parser.add_argument('root', type=Path)
    parser.add_argument('--condition')
    parser.add_argument('--ids', help='print the short job IDs for one wave instead of scores')
    parser.add_argument('--rules-only', action='store_true')
    args = parser.parse_args()
    if args.ids:
        if args.table != 'short':
            parser.error('--ids goes with short')
        short_table(args.root, args.ids)
    elif args.table == 'exam':
        if not args.condition:
            parser.error('exam requires --condition')
        print('rules only' if args.rules_only else 'with rulings', 'right questions pairs-won pairs recall-right recall matters')
        print(*exam(args.root, args.condition, args.rules_only)[1])
    else:
        {'questions': question_table, 'short': short_table, 'long': long_table, 'at-work': at_work_table,
         'while-writing': while_writing_table, 'summary': summary}[args.table](args.root)
