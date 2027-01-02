"""Exercise the two evaluation paths with invented frames, not a scored take."""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

from PIL import Image
import pytest

import friday
from bench.paths import ROOT
from loop.day2_support import draw, long
from loop.questions.support.fill import fill
from tables import exam, load


def small_take(tmp_path):
    """An invented recording of 12 pictures with two questions, and a function that runs a module or script on it."""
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
    return take, runs, world, env, run


def test_example(tmp_path):
    take, runs, world, _, run = small_take(tmp_path)
    assert load(take / 'batches/summary.json')['total']['images_sent'] == 12
    run('evaluate.py', 'search', take, 'example', 'trial', '--stub', '--jobs', world / 'jobs.json', '--timeout', '80')
    run('evaluate.py', 'answer', take, 'example', 'trial', '--stub')
    assert exam(runs / 'trial-q', 'example', provisional=True)[1][1] == 2
    run('friday.py', 'prepare', 'support', world, 'example', 'work', '--kind', 'long', '--search', runs / 'trial')
    assert 'Example' in (runs / 'work-jobs/l1.memory.txt').read_text()


def test_memory_answers_while_the_agent_works(tmp_path):
    take, runs, _, env, _ = small_take(tmp_path)
    with socket.socket() as free:
        free.bind(('127.0.0.1', 0))
        port = free.getsockname()[1]
    process = subprocess.Popen([sys.executable, 'evaluate.py', 'serve', take, 'example', 'served', '--stub', '--port', str(port)],
                               env=env, cwd=ROOT)
    try:
        end = time.monotonic() + 90
        while not (runs / 'served/example/r1/live-port').exists():
            assert process.poll() is None and time.monotonic() < end
            time.sleep(.2)
        request = urllib.request.Request(f'http://127.0.0.1:{port}/v1/memory/search',
                                         json.dumps({'query': 'Example', 'task': 'a job'}).encode())
        found = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=30))
        assert found['context'].startswith(friday.HEAD) and 'Example' in found['context'] and found['tokens'] > 0
    finally:
        (runs / 'served/ask').mkdir(parents=True, exist_ok=True)
        (runs / 'served/ask/stop').touch()
        assert process.wait(timeout=60) == 0
    assert json.loads((runs / 'served/example/r1/live.jsonl').read_text())['task'] == 'a job'


def test_questions_while_the_memory_writes(tmp_path):
    take, runs, _, _, run = small_take(tmp_path)
    questions = load(take / 'questions/questions_v2.json')['questions']
    plan = tmp_path / 'plan.json'
    plan.write_text(json.dumps({'questions': [
        {'id': item['id'], 'question': item['question'], 'evidence_minute': .1,
         'moments': [{'label': label, 'minute': minute} for label, minute in (('1', .1), ('5', .2), ('30', .3), ('final', None))]}
        for item in questions]}))
    run('evaluate.py', 'clock', take, 'example', 'timed', '--stub', '--plan', plan, '--speed', '20')
    asked = [json.loads(line) for line in (runs / 'timed/example/r1/clock.jsonl').open()]
    assert len(asked) == 8 and all('error' not in row for row in asked)
    assert all(row['evidence_written'] for row in asked if row['moment'] == 'final')
    run('evaluate.py', 'answer', take, 'example', 'timed', '--stub', '--at', '5', '--questions', take / 'questions')
    assert exam(runs / 'timed-at-5-q', 'example', provisional=True)[1][1] == 2
