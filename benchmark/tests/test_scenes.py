import importlib

import pytest

from tables import load


@pytest.mark.parametrize('package,seed,count', [
    ('long', 2916747047, 106), ('school', 932596038, 106), ('support', 1973658497, 108),
    ('clinic', 1866217107, 108), ('books', 26842122, 108),
])
def test_unrecorded_catalog(package, seed, count, tmp_path):
    builder = importlib.import_module(f'loop.{package}.build')
    builder.build(seed, tmp_path, lists_only=True)
    assert load(tmp_path / 'world.json')['seed'] == seed
    assert not (tmp_path / 'desk').exists()
    spec = importlib.import_module(f'loop.questions.{package}.fill').fill(seed, look=False)
    score = importlib.import_module(spec['scorer']).score
    questions = spec['questions']
    assert len(questions) == len({item['id'] for item in questions}) == count
    assert all(score(item, item['answer'])['correct'] for item in questions)
