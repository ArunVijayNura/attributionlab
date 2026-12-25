-- Credited revenue must equal the revenue of the orders that had a touch.
with real as (
    select sum(revenue) as revenue
    from raw_orders
    where order_id in (select order_id from touches)
)

select a.method, sum(a.revenue) as credited, any_value(r.revenue) as real_revenue
from attribution as a
cross join real as r
group by a.method
having abs(sum(a.revenue) - any_value(r.revenue)) > 0.01;
