-- How far people get, by the first ad they clicked.
create or replace table funnel as
with first_ad as (
    select user_id, arg_min(channel, (ts, event_id)) as first_channel
    from events
    where event = 'ad_click'
    group by user_id
),

steps as (
    select user_id, bool_or(saw_product) as saw_product, bool_or(added_to_cart) as added_to_cart
    from sessions
    group by user_id
)

select
    f.first_channel,
    count(*) as people,
    count(*) filter (where s.saw_product) as saw_product,
    count(*) filter (where s.added_to_cart) as added_to_cart,
    count(o.user_id) as bought,
    round(100.0 * count(o.user_id) / count(*), 1) as bought_pct
from first_ad as f
inner join steps as s using (user_id)
left join (select distinct user_id from raw_orders) as o using (user_id)
group by f.first_channel
order by bought_pct desc;
