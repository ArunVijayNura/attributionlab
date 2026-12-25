"""The SQL models, checked on tiny tables small enough to work out by hand."""

import duckdb
import pandas as pd
import pytest

from attributionlab.pipeline import CheckFailed, build, load, run_checks, run_models

T = pd.Timestamp("2026-07-01 10:00")


def day(n, minutes=0):
    return T + pd.Timedelta(days=n, minutes=minutes)


ORDER = [("o1", "a", day(10), 100.0)]


def tables(events, orders=ORDER):
    ev = pd.DataFrame(events, columns=["event_id", "user_id", "ts", "channel", "event"])
    return {
        "raw_events": ev, "raw_orders": pd.DataFrame(orders, columns=["order_id", "user_id", "ts", "revenue"]),
        "raw_spend": pd.DataFrame({"channel": ["video", "social", "email"], "spend": [50.0, 20.0, 5.0]}),
        "truth": pd.DataFrame({"channel": ["video", "social", "email"], "true_orders": [1, 0, 0]}),
    }


THREE = [(1, "a", day(0), "video", "ad_click"), (2, "a", day(3), "social", "ad_click"), (3, "a", day(10, -60), "email", "ad_click")]


def credit(con, method):
    return dict(con.execute("select channel, sum(orders) from attribution where method = ? group by channel", [method]).fetchall())


def test_credit_for_a_three_click_order():
    con = build(tables=tables(THREE))
    assert credit(con, "first_click") == {"video": 1, "social": 0, "email": 0}
    assert credit(con, "last_click") == {"video": 0, "social": 0, "email": 1}
    assert credit(con, "linear") == pytest.approx({"video": 1 / 3, "social": 1 / 3, "email": 1 / 3})
    assert credit(con, "position_based") == pytest.approx({"video": 0.4, "social": 0.2, "email": 0.4})


def test_time_decay_halves_every_seven_days():
    con = build(tables=tables([(1, "a", day(3), "video", "ad_click"), (2, "a", day(10), "email", "ad_click")]))
    got = credit(con, "time_decay")
    assert got["email"] == pytest.approx(2 * got["video"])


@pytest.mark.parametrize("channels, want", [(["video"], {"video": 1}), (["video", "email"], {"video": 0.5, "email": 0.5})])
def test_position_based_with_one_or_two_clicks(channels, want):
    con = build(tables=tables([(i, "a", day(i), c, "ad_click") for i, c in enumerate(channels)]))
    assert credit(con, "position_based") == pytest.approx(want)


def test_messy_events_are_cleaned():
    messy = [(1, "a", day(0), " VIDEO ", "ad_click"), (1, "a", day(0), "video", "ad_click"), (2, None, day(1), "email", "ad_click")]
    bot = [(100 + i, "bot", day(0, i), "social", "ad_click") for i in range(51)]
    con = build(tables=tables(messy + bot))
    assert con.execute("select user_id, channel from events").fetchall() == [("a", "video")]


def test_clicks_after_the_order_or_too_old_get_no_credit():
    clicks = [(1, "a", day(-21), "video", "ad_click"), (2, "a", day(5), "social", "ad_click"), (3, "a", day(11), "email", "ad_click")]
    con = build(tables=tables(clicks))
    assert con.execute("select channel from touches").fetchall() == [("social",)]


def test_a_gap_over_thirty_minutes_starts_a_session():
    visits = [(i, "a", day(0, m), None, "visit") for i, m in enumerate((0, 30, 61))]
    con = build(tables=tables(visits))
    assert con.execute("select session_no, events from sessions order by 1").fetchall() == [(1, 2), (2, 1)]


def test_a_file_with_no_channel_names_still_works():
    t = tables([(1, "a", day(0), None, "visit")])
    t["raw_events"]["channel"] = pd.Series([None], dtype="Int32")  # how some pandas versions hand over an empty column
    assert build(tables=t).execute("select channel from events").fetchall() == [("direct",)]


def test_checks_catch_a_broken_table():
    con = duckdb.connect()
    load(con, tables(THREE))
    run_models(con)
    con.execute("insert into events select * from events limit 1")
    with pytest.raises(CheckFailed, match="events_are_unique"):
        run_checks(con)
