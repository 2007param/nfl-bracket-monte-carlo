"""Test the model on last season (2025): python backtest.py

The settings (home edge 2, spread 13.5, shrink 5) were chosen before this test
was run and were not changed afterwards.
"""
from pathlib import Path

import numpy as np
import pandas as pd

import db
from simulation import simulate_playoffs, win_chance

FOLDER = Path(__file__).parent
TEAMS = pd.read_csv(FOLDER / "backtest_teams_2025.csv")  # final 2025 standings
GAMES = pd.read_csv(FOLDER / "backtest_games_2025.csv")  # weeks 19-22 = playoffs


def implied_chance(american_odds):
    """+260 means bet 100 to win 260, so the break-even chance is 100 / 360."""
    if american_odds > 0:
        return 100 / (american_odds + 100)
    return -american_odds / (-american_odds + 100)


def predict_games(rounds, first_week=5):
    """Predict every game using only the games from earlier weeks."""
    rows = []
    for week in range(first_week, 23):
        past = GAMES[GAMES["week"] < week]
        table = db.query(TEAMS, past, "team_table", rounds=rounds)
        rating = dict(zip(table["team"], table["rating"]))
        wins = past.assign(win=(past["points_for"] > past["points_against"]) * 1.0)
        record = wins.groupby("team")["win"].mean().to_dict()

        this_week = GAMES[GAMES["week"] == week]
        # keep one row per game: the home team, or either one on a neutral field
        neutral = (this_week["home"] == 0) & (this_week["team"] < this_week["opponent"])
        for g in this_week[(this_week["home"] == 1) | neutral].itertuples():
            if g.points_for == g.points_against:
                continue  # a tie has no winner to predict
            chance = win_chance(rating[g.team], rating[g.opponent], g.home * db.HOME_EDGE)
            won = int(g.points_for > g.points_against)
            rows.append({
                "week": week,
                "chance": chance,
                "won": won,
                "correct": int((chance >= 0.5) == (won == 1)),
                "better_record": int((record[g.team] >= record[g.opponent]) == (won == 1)),
            })
    return pd.DataFrame(rows)


def vegas_games():
    """The same games, predicted by the closing Vegas lines.

    Source: nflverse games file, https://github.com/nflverse/nfldata
    """
    v = pd.read_csv(FOLDER / "vegas_2025.csv")
    v = v[v["home_points"] != v["away_points"]]
    home = v["home_moneyline"].apply(implied_chance)
    away = v["away_moneyline"].apply(implied_chance)
    chance = home / (home + away)  # remove the sportsbook's profit
    won = (v["home_points"] > v["away_points"]).astype(int)
    return pd.DataFrame({"chance": chance, "won": won, "correct": ((chance >= 0.5) == (won == 1))})


def playoff_odds(rounds):
    """Super Bowl odds as they looked before the 2025 playoffs."""
    regular = GAMES[GAMES["week"] <= 18]
    table = db.query(TEAMS, regular, "team_table", rounds=rounds)
    np.random.seed(1)
    return simulate_playoffs(table, 20_000, db.HOME_EDGE)


if __name__ == "__main__":
    last = GAMES[GAMES["week"] == 22].sort_values("points_for", ascending=False)
    champion = last["team"].iloc[0]
    v = vegas_games()
    print(f"\nVegas closing lines: {len(v)} games")
    print(f"  picked the winner   {v['correct'].mean():.1%}")
    print(f"  Brier score         {((v['chance'] - v['won']) ** 2).mean():.4f}")
    for label, rounds in [("WITH strength of schedule", db.ROUNDS), ("WITHOUT strength of schedule", 1)]:
        p = predict_games(rounds)
        brier = ((p["chance"] - p["won"]) ** 2).mean()
        print(f"\n{label}: {len(p)} games, week 5 through the Super Bowl")
        print(f"  picked the winner   {p['correct'].mean():.1%}")
        print(f"  better record       {p['better_record'].mean():.1%}")
        print(f"  always home team    {p['won'].mean():.1%}")
        print(f"  Brier score         {brier:.4f}  (coin flip = 0.25, lower is better)")

        favorite = p["chance"].where(p["chance"] >= 0.5, 1 - p["chance"])
        groups = pd.cut(favorite, [0.5, 0.6, 0.7, 0.8, 1.0], include_lowest=True)
        print(p.assign(favorite=favorite).groupby(groups, observed=True)
              .agg(games=("correct", "size"), model_said=("favorite", "mean"), actually_won=("correct", "mean"))
              .round(2).to_string())

        odds = playoff_odds(rounds).reset_index(drop=True)
        place = odds.index[odds["team"] == champion][0] + 1
        print(f"  Super Bowl winner {champion}: {odds['super_bowl'][place - 1]:.1%} before the playoffs, #{place} of 14")
        print(odds[["team", "seed", "super_bowl"]].head(5).to_string(index=False))
