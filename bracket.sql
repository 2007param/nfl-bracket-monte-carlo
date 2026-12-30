-- Who wins a 4-team NFL bracket? A Monte Carlo simulation in SQLite.
-- Run data.sql first:   cat data.sql bracket.sql | sqlite3
-- The whole file is LESSON 10 (a real data project). Lessons 1-9 are labeled below.

DROP TABLE IF EXISTS teams;
DROP TABLE IF EXISTS injuries;
DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS bracket;
DROP TABLE IF EXISTS semifinals;
DROP TABLE IF EXISTS digits;
DROP TABLE IF EXISTS semi_winners;
DROP TABLE IF EXISTS champions;

-- LESSON 1 (SELECT, FROM, DISTINCT): every team appears in many games, list each once
CREATE TABLE teams AS
SELECT DISTINCT team
FROM games;

-- WHAT IF: take points off a team with an injured quarterback. Your own guess.
-- Empty means everyone is healthy. To try it, remove the two dashes on the INSERT line.
CREATE TABLE injuries (team TEXT, points REAL);
-- INSERT INTO injuries VALUES ('Buffalo Bills', 4);

-- LESSON 3 (ORDER BY, LIMIT): the 5 biggest wins of the season
SELECT '--- 5 biggest wins';
SELECT week, team, opponent, points_for, points_against
FROM games
ORDER BY points_for - points_against DESC, week
LIMIT 5;

-- LESSON 4 (COUNT, SUM, AVG, MIN, MAX): the season in one row
SELECT '--- season: games, total points, average, lowest, highest score';
SELECT COUNT(*) / 2 AS games,
       SUM(points_for) AS total_points,
       ROUND(AVG(points_for), 1) AS average_score,
       MIN(points_for) AS lowest,
       MAX(points_for) AS highest
FROM games;

-- LESSON 5 (GROUP BY, HAVING): who wins by 6 points or more on average?
SELECT '--- teams winning by 6+ on average';
SELECT team, ROUND(AVG(points_for - points_against), 1) AS margin
FROM games
GROUP BY team
HAVING AVG(points_for - points_against) >= 6
ORDER BY margin DESC;

-- THE RATINGS
-- LESSON 7 (CTE with WITH): build the rating in two small steps
CREATE TABLE ratings AS
WITH first_try AS (
    -- point margin, minus 2 for playing at home (plus 2 away).
    -- Dividing by games + 5 pulls teams toward 0 because a season is short
    SELECT team, SUM(points_for - points_against - 2 * home) / (COUNT(*) + 5.0) AS rating
    FROM games
    GROUP BY team
),
with_schedule AS (
    -- STRENGTH OF SCHEDULE: add the opponent's first rating to every game
    -- LESSON 6 (INNER JOIN): match each game with its opponent's row
    SELECT g.team,
           SUM(g.points_for - g.points_against - 2 * g.home + f.rating) / (COUNT(*) + 5.0) AS rating
    FROM games AS g
    INNER JOIN first_try AS f ON f.team = g.opponent
    GROUP BY g.team
)
-- LESSON 6 (LEFT JOIN): keep every team, even with no injury
-- LESSON 8 (NULL): no injury means i.points is NULL, COALESCE turns it into 0
SELECT w.team, w.rating - COALESCE(i.points, 0) AS rating
FROM teams AS t
INNER JOIN with_schedule AS w ON w.team = t.team
LEFT JOIN injuries AS i ON i.team = w.team;

-- LESSON 9 (window function): rank the teams inside each conference
SELECT '--- top 4 ratings in each conference';
SELECT conference, ranking, team, rating
FROM (
    SELECT s.conference, r.team, ROUND(r.rating, 2) AS rating,
           RANK() OVER (PARTITION BY s.conference ORDER BY r.rating DESC) AS ranking
    FROM ratings AS r
    INNER JOIN seeds AS s ON s.team = r.team
)
WHERE ranking <= 4
ORDER BY conference, ranking;

-- LESSON 2 (WHERE, AND, OR, IN, BETWEEN): how have the top seeds done lately?
SELECT '--- 49ers and Bills, weeks 13 to 16';
SELECT week, team, opponent, points_for, points_against
FROM games
WHERE (team = 'San Francisco 49ers' OR team = 'Buffalo Bills')
  AND week BETWEEN 13 AND 16
ORDER BY team, week;

-- THE BRACKET
-- LESSON 2 (IN): the top 2 seeds in each conference
CREATE TABLE bracket AS
SELECT s.team, s.conference, s.seed, r.rating
FROM seeds AS s
INNER JOIN ratings AS r ON r.team = s.team
WHERE s.seed IN (1, 2);

-- LESSON 7 (subquery): are the bracket teams better than the league average?
SELECT '--- bracket teams rated above the league average';
SELECT team, seed, ROUND(rating, 2) AS rating
FROM bracket
WHERE rating > (SELECT AVG(rating) FROM ratings);

-- Semifinals: seed 1 hosts seed 2
CREATE TABLE semifinals AS
SELECT one.conference, one.team AS home, two.team AS away
FROM bracket AS one
INNER JOIN bracket AS two ON two.conference = one.conference
WHERE one.seed = 1 AND two.seed = 2;

-- The digits 0 to 9, used to make 10,000 simulations
CREATE TABLE digits (d INTEGER);
INSERT INTO digits VALUES (0), (1), (2), (3), (4), (5), (6), (7), (8), (9);

-- Play both semifinals 10,000 times
--    home team's chance to win, in percent:
--      50, plus 3 for each point of rating gap, plus 6 for home field
--    LESSON 8 (CASE WHEN): RANDOM() picks a number from 0 to 100.
--    Below the chance means the home team won.
CREATE TABLE semi_winners AS
SELECT d1.d * 1000 + d2.d * 100 + d3.d * 10 + d4.d AS sim,
       s.conference,
       CASE
           WHEN ABS(RANDOM() % 10000) / 100.0 < 50 + 3 * (h.rating - a.rating) + 6
           THEN s.home
           ELSE s.away
       END AS team
FROM digits AS d1
CROSS JOIN digits AS d2
CROSS JOIN digits AS d3
CROSS JOIN digits AS d4
CROSS JOIN semifinals AS s
INNER JOIN bracket AS h ON h.team = s.home
INNER JOIN bracket AS a ON a.team = s.away;

-- The final: the two winners from the same simulation, on a neutral field
CREATE TABLE champions AS
SELECT afc.sim,
       CASE
           WHEN ABS(RANDOM() % 10000) / 100.0 < 50 + 3 * (x.rating - y.rating)
           THEN afc.team
           ELSE nfc.team
       END AS champion
FROM semi_winners AS afc
INNER JOIN semi_winners AS nfc ON nfc.sim = afc.sim
INNER JOIN bracket AS x ON x.team = afc.team
INNER JOIN bracket AS y ON y.team = nfc.team
WHERE afc.conference = 'AFC'
  AND nfc.conference = 'NFC';

-- THE ANSWER
SELECT '--- chance of winning the bracket (percent)';
SELECT champion, COUNT(*) / 100.0 AS chance_percent
FROM champions
GROUP BY champion
ORDER BY chance_percent DESC;
