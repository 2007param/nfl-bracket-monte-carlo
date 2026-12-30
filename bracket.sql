-- Who wins a 4-team NFL bracket? A Monte Carlo simulation in SQLite.
-- Run data.sql first. This whole file is LESSON 10, a real data project.

DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS sims;

-- LESSON 1: SELECT DISTINCT. Which conferences are there?
SELECT DISTINCT conference
FROM seeds;

-- LESSON 2: WHERE, AND, IN, BETWEEN. Recent games for the two top seeds
SELECT week, team, opponent, points_for, points_against
FROM games
WHERE team IN ('Buffalo Bills', 'San Francisco 49ers')
  AND week BETWEEN 13 AND 16;

-- LESSON 3: ORDER BY, LIMIT. The 5 highest scoring performances
SELECT week, team, points_for
FROM games
ORDER BY points_for DESC
LIMIT 5;

-- LESSON 4: COUNT, SUM, AVG, MIN, MAX. The season in one row
SELECT COUNT(*) AS team_games,
       SUM(points_for) AS total_points,
       AVG(points_for) AS average_score,
       MIN(points_for) AS lowest,
       MAX(points_for) AS highest
FROM games;

-- LESSON 5: GROUP BY, HAVING. Teams that win by 6 or more on average
SELECT team, AVG(points_for - points_against) AS margin
FROM games
GROUP BY team
HAVING AVG(points_for - points_against) >= 6;

-- Each team's rating is its average point margin. Save it as a table
CREATE TABLE ratings AS
SELECT team, AVG(points_for - points_against) AS margin
FROM games
GROUP BY team;

-- LESSON 6: INNER JOIN matches ratings to seeds by team.
-- LESSON 9: RANK numbers teams inside their own conference.
SELECT s.conference, r.team, r.margin,
       RANK() OVER (PARTITION BY s.conference ORDER BY r.margin DESC) AS ranking
FROM ratings AS r
INNER JOIN seeds AS s ON s.team = r.team;

-- THE SIMULATION
-- 10,000 rows. Each row is one try at the bracket, with 3 random numbers
-- from 0 to 99, one for each game. Joining games from the same week gives
-- enough rows. Saving the rolls in a table keeps them fixed during a trial.
CREATE TABLE sims AS
SELECT ABS(RANDOM() % 100) AS roll1,
       ABS(RANDOM() % 100) AS roll2,
       ABS(RANDOM() % 100) AS roll3
FROM games AS a
INNER JOIN games AS b ON a.week = b.week
LIMIT 10000;

-- A team's chance to win is 50%, plus 3 for each point its margin is better.
-- LESSON 7: CTEs (the WITH parts)
WITH bracket AS (
    -- the top 2 seeds in each conference
    SELECT s.team, s.conference, s.seed, r.margin
    FROM seeds AS s
    INNER JOIN ratings AS r ON r.team = s.team
    WHERE s.seed IN (1, 2)
),
semis AS (
    -- one row per conference: seed 1 against seed 2
    SELECT one.conference, one.team AS team1, two.team AS team2,
           50 + 3 * (one.margin - two.margin) AS chance1
    FROM bracket AS one
    INNER JOIN bracket AS two ON two.conference = one.conference
    WHERE one.seed = 1 AND two.seed = 2
),
finals AS (
    -- LESSON 8: CASE WHEN. A roll below the chance means team1 wins
    SELECT sims.roll3,
           CASE WHEN sims.roll1 < afc.chance1 THEN afc.team1 ELSE afc.team2 END AS afc_winner,
           CASE WHEN sims.roll2 < nfc.chance1 THEN nfc.team1 ELSE nfc.team2 END AS nfc_winner
    FROM sims
    INNER JOIN semis AS afc ON afc.conference = 'AFC'
    INNER JOIN semis AS nfc ON nfc.conference = 'NFC'
), champions AS (
    -- Join the two winners to their ratings and play the final.
    SELECT CASE WHEN f.roll3 < 50 + 3 * (x.margin - y.margin)
                THEN f.afc_winner
                ELSE f.nfc_winner
           END AS champion
    FROM finals AS f
    INNER JOIN bracket AS x ON x.team = f.afc_winner
    INNER JOIN bracket AS y ON y.team = f.nfc_winner
)
-- 10,000 trials: divide the win count by 100 for the percentage.
SELECT champion, COUNT(*) / 100.0 AS chance_percent
FROM champions
GROUP BY champion
ORDER BY chance_percent DESC;
