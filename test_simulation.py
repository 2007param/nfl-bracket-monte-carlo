import sqlite3
from pathlib import Path

import pandas as pd
import pytest

import backtest
import db
from data import GAMES_BACKUP, TEAMS_BACKUP

TEAMS = pd.read_csv(TEAMS_BACKUP)
GAMES = pd.read_csv(GAMES_BACKUP)


def test_game_probability_is_symmetric():
    home = db.single_game(TEAMS, GAMES, "Buffalo Bills", "Denver Broncos", edge=0)
    away = 1 - db.single_game(TEAMS, GAMES, "Denver Broncos", "Buffalo Bills", edge=0)
    assert home == pytest.approx(away)
    assert home > 0.5


def test_playoff_odds_add_up():
    result = db.simulate_playoffs(TEAMS, GAMES, n=2000)
    assert len(result) == 14
    assert result["super_bowl"].sum() == pytest.approx(1)
    assert result["win_conference"].sum() == pytest.approx(2)
    assert (result["super_bowl"] <= result["win_conference"]).all()


def test_same_seed_same_answer():
    assert db.simulate_playoffs(TEAMS, GAMES, n=500).equals(db.simulate_playoffs(TEAMS, GAMES, n=500))


def test_mini_bracket_adds_up_to_100_percent():
    conn = sqlite3.connect(":memory:")
    conn.executescript(Path("data.sql").read_text(encoding="utf-8"))
    for statement in Path("bracket.sql").read_text(encoding="utf-8").split(";")[:-1]:
        rows = conn.execute(statement).fetchall()
    assert len(rows) == 4
    assert sum(percent for team, percent in rows) == pytest.approx(100)


def test_schedule_ratings_have_settled():
    a = db.query(TEAMS, GAMES, "team_table", rounds=50)["rating"]
    b = db.query(TEAMS, GAMES, "team_table", rounds=51)["rating"]
    assert (a - b).abs().max() < 0.001


def test_every_game_has_two_matching_rows():
    assert len(GAMES) == TEAMS[["wins", "losses", "ties"]].sum().sum()
    assert (GAMES["points_for"] - GAMES["points_against"]).sum() == 0


def test_injury_lowers_only_that_team():
    healthy = db.query(TEAMS, GAMES, "team_table").set_index("team")["rating"]
    hurt = db.query(TEAMS, GAMES, "team_table", injured="Buffalo Bills", points=4).set_index("team")["rating"]
    change = healthy - hurt
    assert change["Buffalo Bills"] == pytest.approx(4)
    assert change.drop("Buffalo Bills").abs().max() == 0


def test_weather_moves_a_game_toward_the_coin_flip():
    teams = ("Buffalo Bills", "Miami Dolphins")
    normal = db.single_game(TEAMS, GAMES, *teams, neutral=True)
    windy = db.single_game(TEAMS, GAMES, *teams, neutral=True, weather=0.5)
    assert 0.5 < windy < normal


def test_backtest_moneyline_to_chance():
    assert backtest.implied_chance(100) == 0.5
    assert backtest.implied_chance(-300) == 0.75
