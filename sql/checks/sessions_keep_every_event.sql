select (select sum(events) from sessions) as in_sessions, (select count(*) from events) as in_events
where in_sessions <> in_events;
