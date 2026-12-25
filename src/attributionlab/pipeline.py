"""Loads the raw tables into DuckDB, runs the SQL models in order, then runs the data checks.

    python -m attributionlab.pipeline            # builds warehouse.duckdb and prints the report
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from attributionlab.simulate import raw_tables

SQL = Path(__file__).resolve().parents[2] / "sql"


class CheckFailed(Exception):
    pass


def load(con: duckdb.DuckDBPyConnection, tables: dict[str, pd.DataFrame]) -> None:
    for name, df in tables.items():
        con.register("incoming", df)
        con.execute(f"create or replace table {name} as select * from incoming")  # names come from our own code
        con.unregister("incoming")


def run_models(con: duckdb.DuckDBPyConnection) -> list[str]:
    files = sorted((SQL / "models").glob("*.sql"))
    for f in files:
        con.execute(f.read_text())
    return [f.stem for f in files]


def run_checks(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Each check is a query that returns the bad rows. No rows means it passed."""
    passed = []
    for f in sorted((SQL / "checks").glob("*.sql")):
        bad = con.execute(f.read_text()).df()
        if len(bad):
            raise CheckFailed(f"{f.stem}: {len(bad)} bad rows, for example {bad.iloc[0].to_dict()}")
        passed.append(f.stem)
    return passed


def build(path: str = ":memory:", tables: dict[str, pd.DataFrame] | None = None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(path)
    load(con, tables or raw_tables())
    run_models(con)
    run_checks(con)
    return con


def cost_per_order(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute("""
        pivot (select channel, method, cost_per_order from channel_report)
        on method in ('truth', 'last_click', 'first_click', 'linear', 'time_decay', 'position_based')
        using first(cost_per_order) order by truth
    """).df()


if __name__ == "__main__":
    db = build("warehouse.duckdb")
    print("Checks passed:", ", ".join(run_checks(db)))
    print("\nOrders credited\n", db.execute("pivot channel_report on method using first(orders) group by channel, spend").df().to_string(index=False))
    print("\nCost per order\n", cost_per_order(db).to_string(index=False))
    print("\nFunnel\n", db.execute("from funnel").df().to_string(index=False))
