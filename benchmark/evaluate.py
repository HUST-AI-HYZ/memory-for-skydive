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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['plan', 'search', 'answer', 'opinion'])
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
    args = parser.parse_args()
    if not re.fullmatch('[a-z][a-z0-9_]*', args.condition) or not re.fullmatch('[a-zA-Z0-9_-]+', args.run):
        parser.error('use a single adapter name and a simple run name')
    take = args.take.resolve()
    if args.timeout <= 0:
        parser.error('provide a positive timeout')
    if args.jobs_only and (not args.jobs or args.step not in ('plan', 'search')):
        parser.error('--jobs-only requires plan or search and at least one --jobs file')
    if args.step == 'search' and args.condition == 'no_memory':
        parser.error('use answer directly for no_memory; Friday uses the none control')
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
    os.environ.update(BENCH_STREAM=str(take), BENCH_SCENARIO=str(take / 'questions'), BENCH_DAYS='1', BENCH_RUNS=str(runs))
    os.chdir(ROOT)
    writing = args.step == 'search'
    default = 1 if args.from_kept else WRITE_LIMITS.get(args.condition, 5) if writing else 4
    limit = str(args.limit or default)
    parallel = 5 if args.from_kept or args.condition == 'omni_simplemem_repaired' else 6 if args.condition == 'memos' else 8
    run = args.run if args.step == 'search' else args.run + '-q'
    command = [sys.executable, '-m', 'bench.run', '--run', run, '--conditions', args.condition,
               '--questions', 'loop', '--natural-only', '--reps', '1', '--without', WITHOUT,
               '--limit', limit, '--limit-each', limit, '--gateway-parallel', str(parallel),
               '--pause-at', '95' if args.from_kept else '90', '--keep-free', '25' if writing and not args.stub else '10']
    if args.stub:
        command.extend(['--stub', '--batches', '2'])
    if args.step == 'search':
        command.append('--hold')
        if args.from_kept:
            command.extend(['--from-kept', f'{args.from_kept.resolve()}:{args.condition}'])
        search(runs / run, args.condition, rounds, command, args.timeout)
        return
    baseline = args.step == 'answer' and args.condition == 'no_memory'
    if args.step == 'answer' and not baseline and not (runs / run).exists():
        subprocess.run([sys.executable, '-m', 'bench.round_to_run', args.run, QUESTION_ROUND, run,
                        '--questions', 'loop'], check=True)
    check(baseline or (runs / run / args.condition / 'r1/contexts.jsonl').is_file(), f'no saved contexts for {run}/{args.condition}')
    if args.step == 'opinion':
        command.extend(['--second-opinion', args.judge, '--judge-of-the-same-maker', '--limit-opinion', limit])
    subprocess.run(command, check=True, timeout=args.timeout)


if __name__ == '__main__':
    main()
