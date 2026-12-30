# NFL Mini Bracket Monte Carlo (SQL)

Who wins a 4-team bracket with the top two seeds from each conference (Bills vs Broncos, 49ers vs Bears, winners meet in the final)? SQLite plays it 10,000 times and counts the champions.

Run it: `cat data.sql bracket.sql | sqlite3`. In a notebook or other editor, run `data.sql` first, then `bracket.sql`.

## Files
- `data.sql`: every 2026 result through week 16 and the seeds, from ESPN, saved Dec 29, 2026
- `bracket.sql`: the project
- `right_full_joins.sql`: RIGHT and FULL JOIN examples (needs SQLite 3.39+)

## Lessons used
| Lesson | Where |
|---|---|
| 1 SELECT, FROM, DISTINCT | list of teams |
| 2 WHERE, AND, OR, IN, BETWEEN | recent games, picking seeds 1 and 2 |
| 3 ORDER BY, LIMIT | 5 biggest wins |
| 4 COUNT, SUM, AVG, MIN, MAX | season summary |
| 5 GROUP BY, HAVING | teams winning by 6+ |
| 6 JOINs | ratings and bracket (INNER, LEFT), extra file (RIGHT, FULL) |
| 7 Subqueries and CTEs | ratings (CTE), above-average check (subquery) |
| 8 CASE WHEN, NULL | each game, injury penalty |
| 9 Window functions | conference rankings |
| 10 Project | all of it |

## Model
A team's rating is its point margin (2 points removed for home field), divided by games + 5. For strength of schedule, the opponent's first rating is then added to each game, once. The chance to win a game is 50%, plus 3% per point of rating gap, plus 6% at home. The final is on a neutral field.

To try an injured quarterback, edit the `injuries` line near the top of `bracket.sql`.

## Limits
The 2, 5, 3% and 6% are assumed round numbers, not fitted to past games. Schedule strength uses one pass, so ratings differ from my NFL simulator. No weather or real injury data. The regular season is not over, so the matchups are hypothetical. This SQL version has not been tested on a past season.
