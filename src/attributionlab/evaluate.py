"""Follows each method's advice in 20 simulated shops: cut the channel it calls most expensive. What happens to orders?

    python -m attributionlab.evaluate   # writes data/results.csv
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from attributionlab.pipeline import build
from attributionlab.simulate import WORLDS, raw_tables

RESULTS = Path(__file__).resolve().parents[2] / "data" / "results.csv"


def advice(seed: int, world: str) -> pd.DataFrame:
    con = build(tables=raw_tables(seed=seed, world=world))
    out = con.execute("""
        with worst as (
            from channel_report
            select method, arg_max(channel, coalesce(spend / nullif(orders, 0), 1e9)) as cut
            group by method
        )
        select w.method, w.cut, s.spend as saved, t.true_orders as orders_lost,
               (from channel_report r select r.cost_per_order where r.method = w.method and r.channel = 'brand_search') as brand_cost
        from worst as w
        join raw_spend as s on s.channel = w.cut
        join truth as t on t.channel = w.cut
    """).df()
    con.close()
    return out.assign(seed=seed, world=world)


def evaluate(seeds: range = range(100, 120)) -> pd.DataFrame:
    return pd.concat([advice(s, w) for w in WORLDS for s in seeds], ignore_index=True)


def summarise(df: pd.DataFrame) -> pd.DataFrame:
    best = df[df["method"] == "truth"].set_index(["world", "seed"])["cut"].rename("right_cut")
    df = df.join(best, on=["world", "seed"])
    df["right"] = df["cut"] == df["right_cut"]
    g = df.groupby(["world", "method"])
    return g.agg(usual_cut=("cut", lambda x: x.mode()[0]), picks_right_cut=("right", "mean"), saved=("saved", "mean"),
                 orders_lost=("orders_lost", "mean"), brand_cost_per_order=("brand_cost", "median")).round(2).reset_index()


if __name__ == "__main__":
    table = summarise(evaluate())
    RESULTS.parent.mkdir(exist_ok=True)
    table.to_csv(RESULTS, index=False)
    print(table.to_string(index=False))
