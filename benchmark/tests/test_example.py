"""Exercise the two evaluation paths with invented frames, not a scored take."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

from PIL import Image
import pytest

from bench.paths import ROOT
from loop.day2_support import draw, long
from loop.questions.support.fill import fill
from tables import exam, load


def test_example(tmp_path):
    if shutil.disk_usage(tmp_path).free < 10e9:
        pytest.skip('below runner disk reserve')
    take = tmp_path / 'take'
    runs = tmp_path / 'runs'
    world = tmp_path / 'world'
    questions = take / 'questions'
    frames = take / 'frames'
    for path in (questions, frames, world):
        path.mkdir(parents=True)
    seed = 1973658497
    spec = fill(seed, look=False)
    spec['questions'] = spec['questions'][:2]
    (questions / 'questions_v2.json').write_text(json.dumps(spec))
    (questions / 'void.json').write_text('{}')
    (questions / 'captured_v2.json').write_text('{}')
    (questions / 'task.txt').write_text('Read the screen.')
    (world / 'world.json').write_text('{"package":"loop.day2_support"}')
    (world / 'jobs.json').write_text(json.dumps({'day2': long.jobs(draw.values(seed))}))
    ticks = []
    for number in range(12):
        path = frames / f'{number}.jpg'
        Image.new('RGB', (1280, 800), 'white' if number % 2 else 'black').save(path)
        ticks.append({'frame': f'frames/{path.name}', 'title': f'Example {number}', 'n': number,
                      't': f'2027-01-14T08:30:{2 * number:02}Z', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    (take / 'ticks.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in ticks))
    (take / 'FRAMES.sha256').write_text(''.join(f"{row['sha256']}  {row['frame']}\n" for row in ticks))
    env = {key: value for key, value in os.environ.items() if not key.startswith(('BENCH_', 'OPENAI_', 'WATCH_'))}
    env.update(BENCH_STREAM=str(take), BENCH_RUNS=str(runs), BENCH_DOCKER_HOST='', WATCH_DIR=str(tmp_path / 'watch'))

    def run(*args):
        subprocess.run([sys.executable, *args], env=env, cwd=ROOT, check=True, timeout=120)

    run('-m', 'bench.realtime')
    assert load(take / 'batches/summary.json')['total']['images_sent'] == 12
    run('evaluate.py', 'search', take, 'example', 'trial', '--stub', '--jobs', world / 'jobs.json', '--timeout', '80')
    run('evaluate.py', 'answer', take, 'example', 'trial', '--stub')
    assert exam(runs / 'trial-q', 'example', provisional=True)[1][1] == 2
    run('friday.py', 'prepare', 'support', world, 'example', 'work', '--kind', 'long', '--search', runs / 'trial')
    assert 'Example' in (runs / 'work-jobs/l1.memory.txt').read_text()
