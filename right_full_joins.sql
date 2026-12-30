-- LESSON 6, the other two joins. Run after data.sql and bracket.sql.
-- RIGHT and FULL JOIN need SQLite 3.39 or newer. Check with: SELECT sqlite_version();

-- RIGHT JOIN keeps every row of the table on the right:
-- all 32 teams, with a semifinal seed only for the four in the bracket
SELECT s.team, b.seed AS bracket_seed
FROM bracket AS b
RIGHT JOIN seeds AS s ON s.team = b.team
ORDER BY b.seed IS NULL, s.team;

-- FULL JOIN keeps every row of both tables:
-- who played in week 16, and who is in the bracket?
SELECT b.team AS bracket_team, g.team AS played_week_16
FROM bracket AS b
FULL JOIN (SELECT team FROM games WHERE week = 16) AS g ON g.team = b.team;
