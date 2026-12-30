"""Put the team stats into SQLite, run queries.sql, and start the simulations."""
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

import simulation

HOME_EDGE = 2.0  # points the home team gets
ROUNDS = 50  # passes over the ratings. 1 pass = ignore strength of schedule


def load_queries():
    """Make a dictionary of {name: SQL} from queries.sql."""
    text = Path(__file__).with_name("queries.sql").read_text(encoding="utf-8")
    queries = {}
    for block in text.split("\n-- name: ")[1:]:  # [0] is the comment at the top
        name, sql = block.split("\n", 1)
        queries[name] = sql
    return queries


SQL = load_queries()


def connect(teams, games, edge=HOME_EDGE, rounds=ROUNDS):
    """Load the input tables and repeat the same rating query from zero."""
    conn = sqlite3.connect(":memory:")
    teams.to_sql("teams", conn, index=False)
    games.to_sql("games", conn, index=False)
    ratings = pd.read_sql_query(SQL["ratings_start"], conn)
    for i in range(rounds):
        ratings.to_sql("ratings", conn, if_exists="replace", index=False)
        ratings = pd.read_sql_query(SQL["ratings_step"], conn, params={"edge": edge})
    ratings.to_sql("ratings", conn, if_exists="replace", index=False)
    return conn


def query(teams, games, name, edge=HOME_EDGE, rounds=ROUNDS, injured=None, points=0.0, **values):
    """Run one SELECT from queries.sql and give back a table."""
    with closing(connect(teams, games, edge, rounds)) as conn:
        return pd.read_sql_query(SQL[name], conn, params={"team": injured, "points": points, **values})


def single_game(teams, games, home, away, edge=HOME_EDGE, neutral=False, injured=None, points=0.0,
                weather=0.0):
    """Chance the home team wins. weather: 0 = normal, 0.5 = rating gap cut in half."""
    table = query(teams, games, "team_table", edge, injured=injured, points=points)
    ratings = table.set_index("team").get("rating")
    gap = (ratings.loc[home] - ratings.loc[away]) * (1 - weather)
    return simulation.win_chance(gap, 0, 0 if neutral else edge)


def simulate_playoffs(teams, games, n=5_000, edge=HOME_EDGE, seed=1, injured=None, points=0.0):
    """Play all four playoff rounds, n times."""
    table = query(teams, games, "team_table", edge, injured=injured, points=points)
    np.random.seed(seed)
    return simulation.simulate_playoffs(table, n, edge)
