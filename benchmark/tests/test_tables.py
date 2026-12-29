import json

import pytest

import tables
from select_jobs import select
from bench import opinion
from bench.systems import BROKEN, get


def test_rows_load():
    assert not BROKEN
    for adapter in ('example', 'no_memory', 'mirix', 'hindsight_pictures', 'everos_pictures',
                    'memos', 'mem0_pictures', 'omni_simplemem_repaired', 'mempalace_pictures', 'frame_search'):
        assert not get(adapter).transcribed


def test_ruling_and_void(tmp_path):
    spec = {'scorer': 'loop.questions.long.rules', 'questions': [
        {'id': 'keep', 'kind': 'fact', 'mode': 'abstain', 'needs_memory': True}, {'id': 'void'}]}
    (tmp_path / 'questions_v2.json').write_text(json.dumps(spec))
    (tmp_path / 'void.json').write_text('{"void":"unseen"}')
    key = opinion.key('keep', ' no ')
    (tmp_path / 'rulings.jsonl').write_text('\n'.join(json.dumps(row) for row in [
        {'key': key, 'verdict': 'correct'}, {'key': key, 'verdict': 'incorrect', 'second_look': True}]))
    answers = tmp_path / 'example/r1/answers.jsonl'
    answers.parent.mkdir(parents=True)
    answers.write_text('{"id":"keep","wording":"natural","answer":"no"}\n')
    assert tables.exam(tmp_path, 'example')[1] == (1, 1, 0, 0, 1, 1, 1)
    answers.write_text('')
    with pytest.raises(ValueError, match='missing answers'):
        tables.exam(tmp_path, 'example')


def test_dependencies_follow_blind_resolution():
    job = {'id': 'L1', 'points': [{'id': 'root'}, {'id': 'next', 'depends': ['root']},
                                   {'id': 'end', 'depends_on': ['next']}]}
    judged = {'points': [{'id': 'root', 'local': False, 'met': False},
                         {'id': 'next', 'local': None, 'met': False}, {'id': 'end', 'local': True, 'met': False}]}
    review = {item: ['right', ''] for item in ('root', 'next', 'end')}
    assert tables.long_score('test', job, judged, None, {}) == (0, 1, 3)
    assert tables.long_score('test', job, judged, review, {'test l1 root': 'program'}) == (0, 2, 3)
    assert tables.long_score('test', job, judged, review, {'test l1 root': 'reading'}) == (3, 3, 3)
    with pytest.raises(KeyError):
        tables.long_score('test', job, judged, review, {})


def test_controls_select_pairs_before_counting_halves():
    jobs = [{'id': name, 'pair': name[:2]} for name in ('n5a', 'n5b', 'n6a', 'n6b')]
    results = {(number, row, job['id']): row == 'notes' or job['id'].endswith('b')
               for job in jobs for row in ('notes', 'none') for number in tables.PASSES}
    assert select(jobs, results, {}, True) == {'kept': ['n5'], 'out': ['n6']}
    assert select(jobs, results, {'n5': 'unseen'}, False) == {
        'kept': ['n6a', 'n6b'], 'need': ['n6a'], 'usual': ['n6b']}
    results[2, 'none', 'n6a'] = True
    results[3, 'notes', 'n5a'] = False
    assert not select(jobs, results, {}, False)['kept']


def test_summary_requires_every_group(tmp_path, capsys):
    path = tmp_path / 'summary.txt'
    rows = [f'{row} share of decisions 0.0% rest' for row in tables.ROWS]
    rows.extend(f'{row} [0, 1, 2] mean 1.0 of {size} = ...' for row in tables.ROWS for size in (21, 12, 14))
    path.write_text('\n'.join(rows))
    with pytest.raises(ValueError, match='incomplete short group'):
        tables.summary(path)
    rows.append(json.dumps({row: [[0, 1, 2], 1] for row in tables.ROWS}))
    path.write_text('\n'.join(rows))
    tables.summary(path)
    assert 'none [0, 4, 8] 4.3% 0.0%' in capsys.readouterr().out
