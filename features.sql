-- Daily rows are checked for continuity before these row offsets are used.
WITH lagged AS (
  SELECT day, requests, strftime('%w',day) AS weekday,
         lag(requests,7) OVER w AS last_week,
         lag(requests,14) OVER w AS week_2,
         lag(requests,21) OVER w AS week_3,
         lag(requests,28) OVER w AS week_4
  FROM daily WINDOW w AS (ORDER BY day)
)
SELECT day, requests, weekday, last_week,
       (last_week + week_2 + week_3 + week_4)/4.0 AS four_week
FROM lagged WHERE week_4 IS NOT NULL ORDER BY day;
