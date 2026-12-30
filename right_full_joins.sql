-- The rest of LESSON 6 and LESSON 8. Run after data.sql.
-- RIGHT and FULL JOIN need SQLite 3.39 or newer. Check with: SELECT sqlite_version();

-- LEFT JOIN: every team in seeds, with its week 7 score.
-- A team with a bye that week gets NULL, so this lists the 4 teams on a bye
SELECT s.team, g.points_for
FROM seeds AS s
LEFT JOIN games AS g ON g.team = s.team AND g.week = 7
WHERE g.points_for IS NULL;

-- RIGHT JOIN: keeps every row of the table on the right (seeds)
SELECT s.team, g.points_for
FROM games AS g
RIGHT JOIN seeds AS s ON s.team = g.team AND g.week = 7;

-- FULL JOIN: keeps every row from both tables
SELECT s.team, g.points_for
FROM seeds AS s
FULL JOIN games AS g ON g.team = s.team AND g.week = 7;
