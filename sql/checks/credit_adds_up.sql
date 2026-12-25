-- Each order with at least one touch is credited exactly once by every method.
select order_id, method, sum(orders) as credit
from attribution
group by order_id, method
having abs(sum(orders) - 1) > 1e-9;
