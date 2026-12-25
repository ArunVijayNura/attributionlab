-- Clean events: one row per event, tidy channel names, no missing ids, no bots.
create or replace table events as
with tidy as (
    select
        event_id,
        user_id,
        ts,
        event,
        coalesce(lower(trim(cast(channel as varchar))), 'direct') as channel
    from raw_events
    where user_id is not null
    -- The tracker sometimes sends an event twice.
    qualify row_number() over (partition by event_id order by ts) = 1
),

bots as (
    -- Nobody clicks ads more than 50 times in two months.
    select user_id
    from tidy
    where event = 'ad_click'
    group by user_id
    having count(*) > 50
)

select t.*
from tidy as t
anti join bots using (user_id);
