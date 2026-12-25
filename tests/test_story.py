"""The headline claims in the README, so they can't quietly stop being true."""

import pytest

from attributionlab.evaluate import advice
from attributionlab.pipeline import build
from attributionlab.simulate import CHANNELS, raw_tables, truth


@pytest.fixture(scope="module")
def con():
    return build()


def test_all_channels_reach_the_report_for_every_method(con):
    assert con.execute("select count(*), count(distinct method) from channel_report").fetchone() == (6 * len(CHANNELS), 6)


def test_last_click_flatters_brand_search(con):
    cost = dict(con.execute("select method, cost_per_order from channel_report where channel = 'brand_search'").fetchall())
    assert cost["last_click"] < 3 and cost["truth"] > 50


def test_same_advice_in_both_worlds_but_a_different_truth():
    a, b = (advice(200, w).set_index("method")["cut"].sort_index() for w in ("free_rider", "works"))
    assert a["truth"] != b["truth"]
    assert a.drop("truth").equals(b.drop("truth"))


def test_runs_are_repeatable():
    assert truth(seed=5).equals(truth(seed=5))
    assert raw_tables(5_000)["raw_events"].equals(raw_tables(5_000)["raw_events"])
