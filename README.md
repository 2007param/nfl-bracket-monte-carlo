# NFL Mini Bracket Monte Carlo (SQL)

Who would win a 4-team bracket with the top two seeds from each conference: Bills vs Broncos and 49ers vs Bears, winners meet in the final? [`bracket.sql`](bracket.sql) plays it 10,000 times in SQLite and counts the champions.

Run it: `sqlite3 < bracket.sql`, or paste it into any SQLite editor. Results move a little each run because the games are random.

## Model
The first team's chance to win a game is 50%, plus 3% per point of scoring-margin gap. In the semifinals the better seed gets 6% more for home field. The final is on a neutral field.

## Limitations
The 3% and 6% are assumed round numbers, not fitted to past games. No injuries, quarterback changes or schedule strength. Stats and seeds are a snapshot saved Dec 29, 2026, before the regular season ended, so the matchups are hypothetical.
