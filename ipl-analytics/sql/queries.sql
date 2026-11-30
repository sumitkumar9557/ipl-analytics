-- 1) Per-season batting view
DROP VIEW IF EXISTS bat_season;
CREATE VIEW bat_season AS
SELECT d.batter, m.season,
       SUM(d.batsman_runs) AS runs,
       SUM(CASE WHEN d.extras_type='wides' THEN 0 ELSE 1 END) AS balls,
       SUM(CASE WHEN d.player_dismissed=d.batter THEN 1 ELSE 0 END) AS outs
FROM deliveries d JOIN matches m ON m.match_id=d.match_id
GROUP BY d.batter, m.season;

-- 2) CORRELATED SUBQUERY: each batter's best season (by runs)
SELECT b.batter, b.season, b.runs, ROUND(100.0*b.runs/b.balls,2) AS strike_rate
FROM bat_season b
WHERE b.runs = (SELECT MAX(b2.runs) FROM bat_season b2 WHERE b2.batter=b.batter)
ORDER BY b.runs DESC LIMIT 20;

-- 3) Strike-rate leaderboard: HAVING = minimum balls faced cutoff
SELECT batter, SUM(runs) runs, SUM(balls) balls, ROUND(100.0*SUM(runs)/SUM(balls),2) AS strike_rate
FROM bat_season GROUP BY batter
HAVING SUM(balls) >= 500
ORDER BY strike_rate DESC LIMIT 20;

-- 4) Bowlers per season (wickets exclude run-outs etc.)
SELECT d.bowler, m.season,
  SUM(CASE WHEN d.is_wicket=1 AND d.dismissal_kind NOT IN ('run out','retired hurt','retired out','obstructing the field') THEN 1 ELSE 0 END) AS wickets,
  ROUND(6.0*SUM(d.total_runs - CASE WHEN d.extras_type IN ('byes','legbyes') THEN d.extra_runs ELSE 0 END)
        /SUM(CASE WHEN d.extras_type IN ('wides','noballs') THEN 0 ELSE 1 END),2) AS economy
FROM deliveries d JOIN matches m ON m.match_id=d.match_id
GROUP BY d.bowler, m.season
HAVING SUM(CASE WHEN d.extras_type IN ('wides','noballs') THEN 0 ELSE 1 END) >= 120
ORDER BY wickets DESC LIMIT 20;

-- 5) Venue analysis: JOIN matches+deliveries -> batting average (runs per dismissal)
SELECT m.venue, COUNT(DISTINCT m.match_id) matches,
       ROUND(1.0*SUM(d.total_runs)/NULLIF(SUM(d.is_wicket),0),2) AS runs_per_wicket,
       ROUND(6.0*SUM(d.total_runs)/SUM(CASE WHEN d.extras_type IN ('wides','noballs') THEN 0 ELSE 1 END),2) AS run_rate,
       CASE WHEN 1.0*SUM(d.total_runs)/NULLIF(SUM(d.is_wicket),0) >
            (SELECT 1.0*SUM(total_runs)/SUM(is_wicket) FROM deliveries) THEN 'Batting-friendly' ELSE 'Bowling-friendly' END AS verdict
FROM deliveries d JOIN matches m ON m.match_id=d.match_id
WHERE d.inning IN (1,2)
GROUP BY m.venue HAVING COUNT(DISTINCT m.match_id) >= 10
ORDER BY runs_per_wicket DESC;
