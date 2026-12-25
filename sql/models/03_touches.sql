-- Every ad click in the 30 days before an order, numbered from both ends.
create or replace table touches as
select
    o.order_id,
    o.revenue,
    e.channel,
    e.ts,
    date_diff('second', e.ts, o.ts) / 86400.0 as days_before,
    row_number() over (partition by o.order_id order by e.ts, e.event_id) as from_start,
    row_number() over (partition by o.order_id order by e.ts desc, e.event_id desc) as from_end,
    count(*) over (partition by o.order_id) as touch_count
from raw_orders as o
inner join events as e
    on o.user_id = e.user_id
    and e.event = 'ad_click'
    and e.ts <= o.ts
    and e.ts > o.ts - interval 30 day;
