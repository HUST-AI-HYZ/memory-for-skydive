"""One writing and its searches. Answer and judge separately from saved contexts."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from bench.paths import ROOT, RUNS
from tables import check, load, questions

WRITE_LIMITS = {'memos': 3, 'mempalace_pictures': 1, 'frame_search': 1, 'omni_simplemem_repaired': 1.5}
QUESTION_ROUND = '1-questions'
WITHOUT = 'hindsight_benchmark,hindsight_reflect,everos_reflection,memos_makers_limit'


def requests(take, jobs, jobs_only=False):
    if not jobs_only:
        selected, _ = questions(take / 'questions')
        yield QUESTION_ROUND, {'questions': [{'id': key, 'question': item['question']} for key, item in selected.items()]}
    for number, path in enumerate(jobs, 1 if jobs_only else 2):
        items = load(path)['day2']
        check(items and len({job['id'] for job in items}) == len(items), f'empty or duplicate jobs: {path}')
        yield f'{number}-jobs', {'questions': [{'id': job['id'], 'question': job['text']} for job in items],
                                 'as_of': '2027-01-15T08:30:00Z'}


def search(folder, condition, rounds, command, timeout):
    desk = folder / 'ask'
    desk.mkdir(parents=True, exist_ok=False)
    end = time.monotonic() + timeout
    process = subprocess.Popen(command)
    try:
        for name, payload in rounds:
            temp = desk / '.pending'
            temp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
            temp.replace(desk / f'{name}.json')
            result = folder / condition / 'r1/asked' / name
            while not (result / 'state.json').exists():
                if process.poll() is not None or time.monotonic() >= end:
                    raise SystemExit(f'No completed search for {name}; check {folder} and its limits')
                time.sleep(2)
            subprocess.run([sys.executable, '-m', 'bench.retry_search', folder, name],
                           check=True, timeout=max(1, end - time.monotonic()))
            check(not load(result / 'state.json')['changed_by_asking'], f'{condition} modified the store while searching')
    finally:
        (desk / 'stop').touch()
        try:
            process.wait(timeout=90)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=60)
    check(process.returncode == 0, f'writing failed: {folder}')


def moments(folder, condition, plan):
    """Turn what a timed run found into one round of searches for each moment, for the answer step."""
    asked = {item['id']: item['question'] for item in plan['questions']}
    records = [json.loads(line) for line in (folder / condition / 'r1/clock.jsonl').open(encoding='utf-8')]
    for moment in ('1', '5', '30', 'final'):
        rows = [row for row in records if row['moment'] == moment]
        check(len(rows) == len(asked) and {row['id'] for row in rows} == asked.keys(), f'missing questions at {moment}')
        name = f'at-{moment}'
        place = folder / condition / 'r1/asked' / name
        place.mkdir(parents=True, exist_ok=True)
        (folder / 'ask').mkdir(exist_ok=True)
        (folder / 'ask' / f'{name}.json').write_text(json.dumps({'questions': [{'id': key, 'question': text} for key, text in asked.items()]}))
        with (place / 'contexts.jsonl').open('w', encoding='utf-8') as stream:
            for row in rows:
                stream.write(json.dumps({'id': row['id'], 'wording': 'natural', 'context': row['context'], 'tokens': row['tokens'],
                                         'read_ms': round(row['seconds'] * 1000), **({'error': row['error']} if 'error' in row else {})},
                                        ensure_ascii=False) + '\n')
        with (place / 'returned.jsonl').open('w', encoding='utf-8') as stream:
            for row in rows:
                stream.write(json.dumps({'id': row['id'], 'wording': 'natural', 'question': asked[row['id']],
                                         'returned': row['returned']}, ensure_ascii=False) + '\n')
        (place / 'state.json').write_text(json.dumps({'questions': len(rows), 'changed_by_asking': False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['plan', 'search', 'answer', 'opinion', 'serve', 'clock'])
    parser.add_argument('take', type=Path)
    parser.add_argument('condition')
    parser.add_argument('run')
    parser.add_argument('--jobs', action='append', type=Path, default=[])
    parser.add_argument('--jobs-only', action='store_true')
    parser.add_argument('--stub', action='store_true')
    parser.add_argument('--limit', type=float)
    parser.add_argument('--timeout', type=int, default=86400)
    parser.add_argument('--judge', default='gpt-6.1-sol')
    parser.add_argument('--from-kept', type=Path)
    parser.add_argument('--port', type=int, default=18900, help='serve: where the memory answers searches')
    parser.add_argument('--plan', type=Path, help='clock: questions and the minutes at which they are asked')
    parser.add_argument('--speed', type=float, default=1, help='clock: 1 plays the recording in real time')
    parser.add_argument('--questions', type=Path, help='answer and opinion after clock: folder with only the questions of the plan')
    parser.add_argument('--at', choices=['1', '5', '30', 'final'], help='answer and opinion after clock: the moment')
    args = parser.parse_args()
    if not re.fullmatch('[a-z][a-z0-9_]*', args.condition) or not re.fullmatch('[a-zA-Z0-9_-]+', args.run):
        parser.error('use a single adapter name and a simple run name')
    take = args.take.resolve()
    if args.timeout <= 0:
        parser.error('provide a positive timeout')
    if args.jobs_only and (not args.jobs or args.step not in ('plan', 'search')):
        parser.error('--jobs-only requires plan or search and at least one --jobs file')
    if args.step in ('search', 'serve', 'clock') and args.condition == 'no_memory':
        parser.error('use answer directly for no_memory; Friday uses the none control')
    if (args.step == 'clock') != bool(args.plan) or bool(args.at) != bool(args.questions) or args.at and args.step not in ('answer', 'opinion'):
        parser.error('--plan goes with clock; --at and --questions go together, with answer or opinion')
    rounds = list(requests(take, args.jobs, args.jobs_only))
    if args.step == 'plan':
        for name, payload in rounds:
            print(name, len(payload['questions']), payload.get('as_of', 'end of take'))
        return
    if not args.stub and not (os.getenv('OPENAI_API_KEY') or os.getenv('BENCH_UPSTREAM_KEY')):
        parser.error('set OPENAI_API_KEY or use --stub')
    if args.limit is not None and not 0 < args.limit < float('inf'):
        parser.error('provide a positive, finite dollar limit')
    runs = RUNS.resolve()
    os.environ.update(BENCH_STREAM=str(take), BENCH_SCENARIO=str((args.questions or take / 'questions').resolve()), BENCH_DAYS='1', BENCH_RUNS=str(runs))
    if args.step == 'serve':
        os.environ.update(BENCH_LIVE_PORT=str(args.port), BENCH_LIVE_AS_OF='2027-01-15T08:30:00Z')
    if args.step == 'clock':
        args.plan = args.plan.resolve()
        os.environ.update(BENCH_CLOCK=str(args.plan), BENCH_CLOCK_SPEED=str(args.speed))
    args.from_kept = args.from_kept and args.from_kept.resolve()
    os.chdir(ROOT)
    writing = args.step in ('search', 'serve', 'clock')
    default = 1 if args.from_kept else WRITE_LIMITS.get(args.condition, 5) if writing else 4
    limit = str(args.limit or default)
    parallel = 5 if args.from_kept or args.condition == 'omni_simplemem_repaired' else 6 if args.condition == 'memos' else 8
    run = args.run if writing else args.run + (f'-at-{args.at}' if args.at else '') + '-q'
    command = [sys.executable, '-m', 'bench.run', '--run', run, '--conditions', args.condition,
               '--questions', 'loop', '--natural-only', '--reps', '1', '--without', WITHOUT,
               '--limit', limit, '--limit-each', limit, '--gateway-parallel', str(parallel),
               '--pause-at', '95' if args.from_kept else '90', '--keep-free', '25' if writing and not args.stub else '10']
    if args.stub:
        command.extend(['--stub', '--batches', '2'])
    if writing:
        command.append('--hold')
        if args.from_kept:
            command.extend(['--from-kept', f'{args.from_kept.resolve()}:{args.condition}'])
        if args.step == 'search':
            search(runs / run, args.condition, rounds, command, args.timeout)
            return
        if args.step == 'serve':
            print(f'The memory answers on port {args.port} until you run: touch {runs / run}/ask/stop', flush=True)
        subprocess.run(command, check=True, timeout=args.timeout)
        if args.step == 'clock':
            moments(runs / run, args.condition, load(args.plan))
        return
    baseline = args.step == 'answer' and args.condition == 'no_memory'
    if args.step == 'answer' and not baseline and not (runs / run).exists():
        subprocess.run([sys.executable, '-m', 'bench.round_to_run', args.run, f'at-{args.at}' if args.at else QUESTION_ROUND, run,
                        '--questions', 'loop'], check=True)
    check(baseline or (runs / run / args.condition / 'r1/contexts.jsonl').is_file(), f'no saved contexts for {run}/{args.condition}')
    if args.step == 'opinion':
        command.extend(['--second-opinion', args.judge, '--judge-of-the-same-maker', '--limit-opinion', limit])
    subprocess.run(command, check=True, timeout=args.timeout)


if __name__ == '__main__':
    main()
