# NFL Mini Bracket Monte Carlo (SQL)

Who wins a 4-team bracket with the top two seeds from each conference (Bills vs Broncos, 49ers vs Bears, winners meet in the final)? SQLite plays it 10,000 times and counts the champions.

Run `data.sql` first, then `bracket.sql`.

## Files
- `data.sql`: every 2026 result through week 16 and the seeds, from ESPN, saved Dec 29, 2026
- `bracket.sql`: the project
- `right_full_joins.sql`: LEFT, RIGHT and FULL JOIN examples (RIGHT and FULL need SQLite 3.39+)

## How it works
- A team's rating is its average point margin.
- A team's chance to win a game is 50%, plus 3 for each point its margin is better. The 3 is a round number I assumed, not tested against real games.
- Home field, strength of schedule and injuries are not included.
