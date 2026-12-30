"""NFL Playoff Simulator: SQL (queries.sql) for the data, numpy (simulation.py) for the games."""
import sqlite3
from pathlib import Path

from contextlib import closing

import pandas as pd
import streamlit as st

import db
from data import load_data

COLORS = {"Super Bowl Odds": "#FFC0CB", "Single Game": "#FFE4AD",
          "Team Stats": "#E9E9E9", "SQL Queries": "#FAD7A0"}


@st.cache_data(ttl=3600)
def current_data():
    return load_data()


@st.cache_data
def playoffs(teams, games, edge, injured, points):
    return db.simulate_playoffs(teams, games, edge=edge, injured=injured, points=points)


def pick_two(teams, first, second):
    """Two dropdowns side by side. The second one leaves out the first pick."""
    names = sorted(teams["team"])
    left, right = st.columns(2)
    a = left.selectbox(first, names, index=names.index("Buffalo Bills"))
    others = [name for name in names if name != a]
    b = right.selectbox(second, others, index=others.index("San Francisco 49ers") if "San Francisco 49ers" in others else 0)
    return left, right, a, b


def super_bowl_page(teams, games, edge, injured, points):
    st.write("Seeds come from today's standings. 5,000 simulations using the DSC 10 approach: sample winners, then count them.")
    result = playoffs(teams, games, edge, injured, points)
    st.bar_chart(result.head(10), x="team", y="super_bowl", horizontal=True, sort="-super_bowl",
                 x_label="", y_label="Chance of winning the Super Bowl", color="#176A54")
    percent = {name: st.column_config.NumberColumn(format="percent")
               for name in ("win_conference", "super_bowl")}
    st.dataframe(result, hide_index=True, column_config=percent)


def single_game_page(teams, games, edge, injured, points):
    left, right, home, away = pick_two(teams, "Home team", "Away team")
    neutral = st.checkbox("Neutral field (like the Super Bowl)")
    weather = st.slider("Bad weather what-if: cut the rating gap by (%)", 0, 50, 0, 5)
    st.caption("A manual setting, not weather data. The size of the effect is my assumption: "
               "wind or snow is treated as pushing the game toward a coin flip. It only changes this page.")
    chance = db.single_game(teams, games, home, away, edge, neutral, injured, points, weather / 100)
    left.metric(f"{home} chance to win", f"{chance:.1%}")
    right.metric(f"{away} chance to win", f"{1 - chance:.1%}")


def team_stats_page(teams, games, edge, injured, points):
    st.dataframe(db.query(teams, games, "team_table", edge, injured=injured, points=points), hide_index=True,
                 column_config={"win_pct": st.column_config.NumberColumn(format="%.3f"),
                                "schedule": st.column_config.NumberColumn(format="%.2f"),
                                "rating": st.column_config.NumberColumn(format="%.2f")})
    st.caption("Source: ESPN standings and scores. schedule = average opponent rating, higher is harder.")


@st.cache_data
def mini_bracket():
    """Run data.sql, then bracket.sql one statement at a time. Keep each result table."""
    folder = Path(__file__).parent
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript((folder / "data.sql").read_text(encoding="utf-8"))
        steps, shown, statement = [], "", ""
        for line in (folder / "bracket.sql").read_text(encoding="utf-8").splitlines(keepends=True):
            statement += line
            if sqlite3.complete_statement(statement):
                cursor = conn.execute(statement)
                shown += statement
                statement = ""
                if cursor.description:  # only SELECTs give back rows
                    names = [column[0] for column in cursor.description]
                    steps.append((shown.strip(), pd.DataFrame(cursor.fetchall(), columns=names)))
                    shown = ""
    return steps


def queries_page(teams, games, edge, injured, points):
    st.write("A mini Monte Carlo written in SQL: Bills vs Broncos, 49ers vs Bears, and the winners meet. "
             "It uses results saved through week 16, so the sidebar settings do not change it. "
             "It is a simpler model than the Super Bowl Odds page, so its numbers are different.")
    for sql, table in mini_bracket():
        st.code(sql, language="sql")
        st.dataframe(table, hide_index=True)


PAGES = {"Super Bowl Odds": super_bowl_page, "Single Game": single_game_page,
         "Team Stats": team_stats_page, "SQL Queries": queries_page}

st.set_page_config(page_title="NFL Playoff Simulator", page_icon="🏈", layout="wide")
st.sidebar.title("NFL Playoff Simulator 🏈")
page = st.sidebar.radio("Page", list(PAGES))
edge = st.sidebar.slider("Home-field edge (points)", 0.0, 6.0, db.HOME_EDGE, 0.5)
st.markdown(f"<style>.stApp, [data-testid='stHeader'] {{ background-color: {COLORS[page]}; }}</style>",
            unsafe_allow_html=True)

teams, games, live = current_data()
if not live:
    st.warning("Live stats could not be loaded, so this uses a snapshot saved on Dec 29, 2026.")
injured = st.sidebar.selectbox("Injured QB (what-if)", ["Nobody"] + sorted(teams["team"]))
points = 0.0
if injured == "Nobody":
    injured = None
else:
    points = st.sidebar.slider("Points to take off", 0.0, 10.0, 4.0, 0.5)
    st.sidebar.caption("Your guess, not a measured value.")
st.title(page)
PAGES[page](teams, games, edge, injured, points)
st.caption("A student project by Param Patel. Simulated odds are not betting advice.")
