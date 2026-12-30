"""Get NFL standings and game scores from ESPN's public feeds, with a saved backup."""
from pathlib import Path

import pandas as pd
import requests

SEASON = 2026
STANDINGS_URL = "https://site.api.espn.com/apis/v2/sports/football/nfl/standings?level=2&seasontype=2"
SCORES_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
FOLDER = Path(__file__).parent
TEAMS_BACKUP = FOLDER / "team_stats.csv"
GAMES_BACKUP = FOLDER / "games.csv"


def fetch_teams(season=SEASON):
    response = requests.get(STANDINGS_URL, params={"season": season}, timeout=10)
    response.raise_for_status()
    rows = []
    for conference in response.json()["children"]:
        for entry in conference["standings"]["entries"]:
            stats = {s["name"]: s.get("value") for s in entry["stats"]}
            games = stats["wins"] + stats["losses"] + stats["ties"]
            rows.append({
                "team": entry["team"]["displayName"],
                "conference": conference["name"].split()[0],  # American or National
                "seed": int(stats["playoffSeed"]),
                "wins": int(stats["wins"]),
                "losses": int(stats["losses"]),
                "ties": int(stats["ties"]),
                "points_for": round(stats["pointsFor"] / games, 2),  # per game
                "points_against": round(stats["pointsAgainst"] / games, 2),
            })
    if len(rows) != 32:
        raise ValueError(f"expected 32 teams, got {len(rows)}")
    return pd.DataFrame(rows)


def fetch_week(season, season_type, week):
    """Finished games of one week, two rows per game (one for each team).

    season_type is 2 for the regular season and 3 for the playoffs.
    home is 1 at home, -1 away and 0 on a neutral field.
    """
    params = {"dates": season, "seasontype": season_type, "week": week}
    response = requests.get(SCORES_URL, params=params, timeout=10)
    response.raise_for_status()
    rows = []
    for event in response.json()["events"]:
        game = event["competitions"][0]
        if not event["status"]["type"]["completed"]:
            continue
        if event["season"]["year"] != season or event["season"]["type"] != season_type:
            continue
        one, two = game["competitors"]
        for us, them in ((one, two), (two, one)):
            home = 1 if us["homeAway"] == "home" else -1
            if game.get("neutralSite"):
                home = 0
            rows.append({
                "week": week if season_type == 2 else 18 + week,
                "team": us["team"]["displayName"],
                "opponent": them["team"]["displayName"],
                "points_for": int(us["score"]),
                "points_against": int(them["score"]),
                "home": home,
            })
    return rows


def fetch_games(season=SEASON):
    """Every finished regular season game."""
    rows = []
    for week in range(1, 19):
        rows += fetch_week(season, 2, week)
    if not rows:
        raise ValueError("no finished games")
    return pd.DataFrame(rows)


def load_data():
    """Give back (teams, games, True) for live data or (..., False) for the saved copy."""
    try:
        return fetch_teams(), fetch_games(), True
    except (requests.RequestException, KeyError, ValueError, TypeError, ZeroDivisionError):
        return pd.read_csv(TEAMS_BACKUP), pd.read_csv(GAMES_BACKUP), False
