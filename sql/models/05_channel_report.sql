-- One row per channel and method, with cost per order and rank, next to the true effect.
create or replace table channel_report as
with credited as (
    select channel, method, sum(orders) as orders, sum(revenue) as revenue
    from attribution
    group by channel, method

    union all

    select t.channel, 'truth', t.true_orders, null
    from truth as t
)

select
    c.method,
    c.channel,
    s.spend,
    round(c.orders, 1) as orders,
    round(c.revenue, 0) as revenue,
    round(s.spend / nullif(c.orders, 0), 2) as cost_per_order,
    rank() over (partition by c.method order by s.spend / nullif(c.orders, 0) asc nulls last) as rank_best_first
from credited as c
inner join raw_spend as s using (channel)
order by c.method, rank_best_first;
