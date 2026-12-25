-- Group events into sessions. A gap of more than 30 minutes starts a new one.
create or replace table sessions as
with gaps as (
    select
        *,
        ts - lag(ts) over (partition by user_id order by ts, event_id) as gap
    from events
),

numbered as (
    select
        *,
        sum(case when gap is null or gap > interval 30 minute then 1 else 0 end)
            over (partition by user_id order by ts, event_id) as session_no
    from gaps
)

select
    user_id,
    session_no,
    min(ts) as started_at,
    max(ts) as ended_at,
    arg_min(channel, (ts, event_id)) as channel,
    count(*) as events,
    bool_or(event = 'product_view') as saw_product,
    bool_or(event = 'add_to_cart') as added_to_cart
from numbered
group by user_id, session_no;
