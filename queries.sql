-- SQLite queries used by the full simulator. The mini bracket is in bracket.sql.
-- db.py loads the input tables and calls each SELECT by name.

-- name: ratings_start
SELECT team, 0.0 AS rating
FROM teams;

-- name: ratings_step
-- Lessons 4-6, 8: total game margins, adjust for home field and opponent,
-- and divide by games + 5 to lean toward zero when there are few games.
SELECT t.team,
       SUM(CASE WHEN r.rating IS NULL THEN 0
                ELSE g.points_for - g.points_against - g.home * :edge + r.rating
           END) / (COUNT(g.opponent) + 5.0) AS rating
FROM teams AS t
LEFT JOIN games AS g ON g.team = t.team
LEFT JOIN ratings AS r ON r.team = g.opponent
GROUP BY t.team;

-- name: team_table
-- Lessons 7-8: name the adjusted ratings with WITH and use CASE for the QB what-if.
-- Do this only after the rating passes, so no one else's own rating changes.
WITH adjusted AS (
    SELECT team, CASE WHEN team = :team THEN rating - :points ELSE rating END AS rating
    FROM ratings
), schedule AS (
    SELECT g.team, AVG(o.rating) AS strength
    FROM games AS g
    INNER JOIN adjusted AS o ON o.team = g.opponent
    GROUP BY g.team
)
SELECT t.team, t.conference, t.seed, t.wins, t.losses, t.ties, t.points_for, t.points_against,
       (t.wins + 0.5 * t.ties) / CASE WHEN t.wins + t.losses + t.ties = 0 THEN 1
                                     ELSE t.wins + t.losses + t.ties END AS win_pct,
       s.strength AS schedule, r.rating
FROM teams AS t
INNER JOIN adjusted AS r ON r.team = t.team
LEFT JOIN schedule AS s ON s.team = t.team
ORDER BY t.conference, t.seed;
