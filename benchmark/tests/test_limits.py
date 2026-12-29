import pytest

from bench.proxy import Ledger


def test_reservations_and_restart(tmp_path):
    path = tmp_path / 'ledger.jsonl'
    prices = {'models': {}, 'image_tokens_estimate': {'tokens': 1200}}
    ledger = Ledger(path, 5, prices, each=3)
    ledger.reserve('one', 2)
    assert ledger.over('one', 2) == 'one'
    assert ledger.over('two', 3) == ''
    ledger.release('one', 2)
    ledger.write(condition='one', cost_usd=2.5)
    restarted = Ledger(path, 5, prices, each=3)
    assert restarted.over('one', 1) == 'one'
    assert restarted.over('two', 3) == 'the run'
    for bad in (float('nan'), float('inf'), -1, 0):
        with pytest.raises(ValueError):
            restarted.set_limits(20, 10, {'one': bad})
        assert restarted.limit == 5 and restarted.cap('one') == 3
