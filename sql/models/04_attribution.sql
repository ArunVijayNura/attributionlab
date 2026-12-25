-- Share each order between its touches, five ways. Weights for one order always add up to 1.
create or replace table attribution as
with scored as (
    select
        *,
        case when from_start = 1 then 1.0 else 0 end as first_click,
        case when from_end = 1 then 1.0 else 0 end as last_click,
        1.0 as linear,
        -- A touch loses half its credit every 7 days.
        pow(0.5, days_before / 7.0) as time_decay,
        -- 40% to the first touch, 40% to the last, the rest shared by the middle.
        case
            when touch_count <= 2 then 1.0
            when from_start = 1 or from_end = 1 then 0.4
            else 0.2 / (touch_count - 2)
        end as position_based
    from touches
),

long as (
    unpivot scored
    on first_click, last_click, linear, time_decay, position_based
    into name method value score
)

select
    order_id,
    channel,
    method,
    score / sum(score) over (partition by order_id, method) as orders,
    revenue * score / sum(score) over (partition by order_id, method) as revenue
from long;
