# 🔀 AttributionLab

**Which channel would you cut?** The same clicks and orders, credited five ways in SQL, next to the one thing real data never shows: the truth.

**[▶ Try it live](https://attributionlab.streamlit.app/)** · [![CI](https://github.com/ArunVijayNura/attributionlab/actions/workflows/ci.yml/badge.svg)](https://github.com/ArunVijayNura/attributionlab/actions/workflows/ci.yml)

![Last click against the truth](docs/img/cut.png)

> Last click says brand search costs **$2** per order, one of the best deals in the account. In this shop the true cost is **$70**, the worst. Most of those buyers were coming anyway.
>
> The shop is simulated: 60,000 people over 60 days. That is the only way to know the truth.

## What I found

**1. Last click hides the channels that create demand.** Video looks like $77 per order. Its true cost is $14.

**2. A cleverer formula doesn't fix it.** I built two kinds of shop. In World A, brand search mostly catches people who had already decided. In World B, it really wins the sale. Across 20 shops of each kind, every method gave **the same advice in both worlds**:

| Method | Says to cut | Right in World A? | Right in World B? |
|---|---|:-:|:-:|
| Last click | Social | ❌ | ✅ |
| Equal credit | Social | ❌ | ✅ |
| Time decay | Social | ❌ | ✅ |
| 40 / 20 / 40 | Social | ❌ | ✅ |
| First click | Brand search | ✅ | ❌ |

A method that is right only when the world happens to suit it isn't measuring anything. Clicks show who was *there*, not who was *persuaded*.

**3. So the product decision is not "which attribution model?"** It is "which channel do we test first?" My answer is the one where the methods disagree most and the spend is large enough to matter. The test itself is the sister project, [LiftLab](https://github.com/ArunVijayNura/liftlab).

## The SQL

Plain SQL files on [DuckDB](https://duckdb.org), run in order:

| Model | What it does | Worth a look |
|---|---|---|
| [01_events](sql/models/01_events.sql) | Removes duplicates, missing ids and a bot | `qualify`, `anti join` |
| [02_sessions](sql/models/02_sessions.sql) | Groups events into visits, 30-minute gap | `lag` + running `sum` |
| [03_touches](sql/models/03_touches.sql) | Finds ad clicks in the 30 days before each order | time-window join, two-way `row_number` |
| [04_attribution](sql/models/04_attribution.sql) | Shares each order five ways | `unpivot`, normalised weights |
| [05_channel_report](sql/models/05_channel_report.sql) | Cost per order and rank, next to the truth | `rank`, `nullif` |
| [06_funnel](sql/models/06_funnel.sql) | How far people get, by first ad | `filter`, `bool_or` |

Six [data checks](sql/checks) run after every build. For example: each order is credited exactly once, no click after the order gets credit, and no revenue is invented.

## Try it

```bash
git clone https://github.com/ArunVijayNura/attributionlab && cd attributionlab
pip install -e ".[app,dev]"
python -m attributionlab.pipeline    # builds warehouse.duckdb and prints the reports
streamlit run app/app.py             # make the cut yourself
pytest                               # 13 tests, most on tables small enough to check by hand
```

After the first command you can open `warehouse.duckdb` in any DuckDB client and write your own queries.

## Product docs

- [One-page brief](docs/BRIEF.md): who it is for, the decision it supports, metrics
- [Decisions and limits](docs/DECISIONS.md): choices, and what this does not prove

MIT licence.
