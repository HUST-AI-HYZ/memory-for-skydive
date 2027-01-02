import importlib
import json
from types import SimpleNamespace

import pytest

import friday
import evaluate
from bench.scan import findings
from loop.record.many import table


def test_jobs_without_questions(tmp_path):
    path = tmp_path / 'jobs.json'
    path.write_text('{"day2":[{"id":"L1","text":"Save a file.","guide":"private"}]}')
    rounds = list(evaluate.requests(tmp_path, [path], jobs_only=True))
    assert rounds == [('1-jobs', {'as_of': '2027-01-15T08:30:00Z',
                                  'questions': [{'id': 'L1', 'question': 'Save a file.'}]})]


def test_private_store_files(tmp_path):
    for name in ('backup/access.json', 'store/access', 'secret/other'):
        path = tmp_path / name
        path.parent.mkdir()
        path.touch()
    assert {path for rule, path, *_ in findings(tmp_path, []) if rule == 'private file'} == {
        'backup/access.json', 'store/access', 'secret/other'}


def test_catalogs():
    sizes = []
    seeds = {'teacher': 932596038, 'museum': 2916747047, 'support': 1973658497,
             'clinic': 1866217107, 'books': 26842122}
    for scene, seed in seeds.items():
        package = 'loop.' + friday.PACKAGES[scene]
        values = importlib.import_module(package + '.draw').values(seed)
        for kind in (['long'] if scene in ('teacher', 'museum') else ['long', 'long2']):
            jobs = importlib.import_module(package + '.' + kind).jobs(values)
            importlib.import_module(package + '.' + kind + '_check')
            for job in jobs:
                if (scene, job['id']) != ('books', 'L5'):
                    sizes.append(len(job['points']))
    assert (len(sizes), sum(sizes)) == (29, 195)


def test_prepare(tmp_path, monkeypatch):
    monkeypatch.setattr(friday, 'RUNS', tmp_path)
    args = SimpleNamespace(scene='support', world=tmp_path, kind='long', jobs=['L1'],
                           search=tmp_path, row='example', batch='new', round='2-jobs', memory_port=None)
    (tmp_path / 'world.json').write_text('{"package":"loop.day2_support"}')
    (tmp_path / 'jobs.json').write_text('{"day2":[{"id":"L1","text":"Save a file."}]}')
    (tmp_path / 'ask').mkdir()
    request = tmp_path / 'ask/2-jobs.json'
    request.write_text('{"as_of":"2027-01-15T08:30:00Z","questions":[{"id":"L1","question":"Save a file."}]}')
    folder = tmp_path / 'example/r1/asked/2-jobs'
    folder.mkdir(parents=True)
    (folder / 'state.json').write_text('{"changed_by_asking":false}')
    (folder / 'contexts.jsonl').write_text(json.dumps({'id': 'L1', 'context': friday.OLD + 'note' + friday.TAIL}))
    path, module = friday.prepare(args)
    assert module == 'loop.day2_support.long_check'
    row, = table(path)
    assert row['minutes'] == 25 and row['job'] == 'l1'
    assert row['memory'].read_text() == friday.HEAD + 'note' + friday.TAIL
    args.batch, args.memory_port = 'live', 18900
    row, = table(friday.prepare(args)[0])
    assert row['memory'].read_text() == friday.HEAD + 'note' + friday.TAIL + friday.MORE
    request.write_text(request.read_text().replace('Save', 'Send'))
    with pytest.raises(ValueError, match='texts must match'):
        friday.prepare(args)
