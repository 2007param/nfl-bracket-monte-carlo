# NFL Playoff Simulator

A Streamlit app that plays the NFL playoffs thousands of times (Monte Carlo) to estimate Super Bowl and single-game odds. SQL (SQLite) prepares the data and rates the teams, numpy plays the games.

## How it works
1. **Data:** standings and every finished game from ESPN (saved copy from Dec 29, 2026 as backup).
2. **Rating with strength of schedule:** one game is worth the point margin, minus 2 for home field, plus the opponent's rating. A team's rating is the total divided by (games + 5). SQL repeats this 50 times until the ratings stop moving.
3. **One game:** the margin is normal with mean `rating_A - rating_B`, plus 2 for the home team, and standard deviation 13.5.
4. **Playoffs:** the real 14-team bracket. Seed 1 rests in round one, the best seed left plays the worst, and the Super Bowl is on a neutral field.

**Extras:** Injured QB takes points you choose off one team. **Bad weather** on Single Game is a manual guess that shrinks the rating gap, not weather data.

The **SQL Queries** page is a separate 4-team mini bracket Monte Carlo written in SQL (`data.sql`, then `bracket.sql`).

`right_full_joins.sql` has extra LEFT, RIGHT and FULL JOIN examples (run after `data.sql`; RIGHT and FULL need SQLite 3.39+).

Code: `queries.sql` (ratings), `db.py`, `simulation.py`, `streamlit_app.py`.

## Where to start
- **Python (`simulation.py`):** `play_game` uses `np.random.choice` to choose one winner from two teams. `play_conference` sets up the games and reseeds after the wild card. `simulate_playoffs` repeats the bracket in a `for` loop, saves winners with `np.append`, counts them with `np.count_nonzero`, and puts the fractions into a BabyPandas table.
- **SQL (`queries.sql`):** `ratings_step` joins team, game, and opponent tables and adds up the adjusted scores. `team_table` uses `WITH` and `CASE` to build the final ratings and injury what-if without changing saved data. Python runs the same SELECT 50 times and handles the normal probability calculation.
- **SQL mini bracket (`bracket.sql`):** read the labeled queries in order. The final `WITH` query finds the teams, picks both semifinal winners, then counts titles. `RANDOM()` supplies independent dice rolls; saving those rolls in a table keeps each roll fixed for that trial. The `CREATE`, `INSERT`, and `DROP` statements are setup, not analysis queries.

The Streamlit pages, ESPN download, SQLite hookup, and exact normal win formula are outside the introductory simulation. Regular pandas is still used where the app needs to talk to SQLite or display results.

## Test on the 2025 season
`python backtest.py` predicts each game from week 5 through the Super Bowl using only earlier games (221 games). The settings were fixed before the test.

| | Picked the winner | Brier score (lower is better) |
|---|---|---|
| Vegas closing lines | 63.8% | 0.215 |
| This model | 62.4% | 0.221 |
| Without strength of schedule | 64.3% | 0.219 |
| Just pick the better record | 67.4% | |
| Always pick the home team | 51.1% | |
| Coin flip | 50% | 0.250 |

2025 closing lines are from [nflverse](https://github.com/nflverse/nfldata).

The model beats a coin flip, but it trails Vegas, it picked fewer winners than simply taking the better record, and strength of schedule did not help in 2025. Before the 2025 playoffs it had the eventual champion, Seattle, first at 31.7%. That is one season and one champion, so it proves little.

## Run it
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```
Tests: `pip install pytest && pytest`

## Limits
Injuries are not predicted (the QB slider is your own guess). Home edge (2), spread (13.5) and shrink (5) are assumed round numbers, not fitted. Seeds are frozen at today's standings while the regular season is still going. Not betting advice.
