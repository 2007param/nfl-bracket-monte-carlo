-- Who wins the Super Bowl in a 4-team mini bracket? A Monte Carlo simulation in SQLite.
-- Play two semifinals and a final 10,000 times and count how often each team wins.

DROP TABLE IF EXISTS teams;
DROP TABLE IF EXISTS semifinals;
DROP TABLE IF EXISTS digits;
DROP TABLE IF EXISTS semi_winners;
DROP TABLE IF EXISTS champions;

-- 1. The top 2 seeds in each conference. margin = average points scored minus allowed
--    (2026 season, 15 games each, from ESPN, saved Dec 29, 2026)
CREATE TABLE teams (team TEXT, margin REAL);
INSERT INTO teams VALUES
    ('Bills',   (448 - 329) / 15.0),
    ('Broncos', (357 - 323) / 15.0),
    ('49ers',   (436 - 299) / 15.0),
    ('Bears',   (406 - 317) / 15.0);

-- 2. The two semifinals. The better seed is at home
CREATE TABLE semifinals (conference TEXT, home TEXT, away TEXT);
INSERT INTO semifinals VALUES ('AFC', 'Bills', 'Broncos'), ('NFC', '49ers', 'Bears');

-- 3. The digits 0 to 9, used to make 10,000 simulations
CREATE TABLE digits (d INTEGER);
INSERT INTO digits VALUES (0), (1), (2), (3), (4), (5), (6), (7), (8), (9);

-- 4. Play both semifinals 10,000 times
--    home team's chance to win, in percent:
--      50, plus 3 for each point of margin gap, plus 6 for home field
--    RANDOM() picks a number from 0 to 100. Below the chance means the home team won.
CREATE TABLE semi_winners AS
SELECT d1.d * 1000 + d2.d * 100 + d3.d * 10 + d4.d AS sim,
       s.conference,
       CASE
           WHEN ABS(RANDOM() % 10000) / 100.0 < 50 + 3 * (h.margin - a.margin) + 6
           THEN s.home
           ELSE s.away
       END AS team
FROM digits AS d1
CROSS JOIN digits AS d2
CROSS JOIN digits AS d3
CROSS JOIN digits AS d4
CROSS JOIN semifinals AS s
JOIN teams AS h ON h.team = s.home
JOIN teams AS a ON a.team = s.away;

-- 5. The final: the two winners from the same simulation play on a neutral field,
--    so nobody gets the home boost
CREATE TABLE champions AS
SELECT afc.sim,
       CASE
           WHEN ABS(RANDOM() % 10000) / 100.0 < 50 + 3 * (x.margin - y.margin)
           THEN afc.team
           ELSE nfc.team
       END AS champion
FROM semi_winners AS afc
JOIN semi_winners AS nfc ON nfc.sim = afc.sim
JOIN teams AS x ON x.team = afc.team
JOIN teams AS y ON y.team = nfc.team
WHERE afc.conference = 'AFC'
  AND nfc.conference = 'NFC';

-- 6. The answer
SELECT champion, COUNT(*) / 100.0 AS chance_percent
FROM champions
GROUP BY champion
ORDER BY chance_percent DESC;
