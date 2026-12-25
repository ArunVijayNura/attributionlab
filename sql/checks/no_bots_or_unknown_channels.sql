select user_id, channel
from events
where user_id = 'u_bot' or (channel <> 'direct' and channel not in (select channel from raw_spend));
