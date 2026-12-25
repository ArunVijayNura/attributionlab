# Decisions and limits

## Decisions

**Simulate people, not totals.** Each person is simulated twice with the same random draws, once with a channel on and once with it off. The difference in orders is caused by that channel alone.

**Make the raw data messy.** Duplicates, missing ids, mixed-case names and a bot are included, because cleaning is where real reports usually go wrong. The bot alone would add 4,000 fake clicks to social.

**Test with tiny tables.** Most tests use one order and two or three clicks, so anyone can check the expected answer by hand.

**DuckDB, not a cloud warehouse.** It runs on a laptop with no account. Most of the SQL would move to a warehouse such as BigQuery or Snowflake with small changes; `unpivot` and `anti join` differ most.

## What this does not prove

- **It does not show that brand search is a waste of money.** I chose how each channel works. World B exists to show the opposite is just as possible. The finding is that reports can't tell the two apart.
- "Truth" is the effect of switching off one channel while the others stay on. Channels overlap, so these numbers don't add up to total orders.
- People click each channel at most once here. Real journeys are longer and messier.
- Real reports also miss people who switch devices or decline tracking. That would make attribution look worse, not better.
- Data-driven attribution, as offered by large ad platforms, is not included. It is still built from observed journeys, so it deserves the same question, but I have not tested it.
- Prices, conversion rates and order values are invented.
