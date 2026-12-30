"""The Monte Carlo simulation, written with numpy and tables like in DSC 10."""
import babypandas as bpd
import numpy as np
from scipy.stats import norm


def normal_cdf(z):
    """Area under the standard normal curve to the left of z."""
    return norm.cdf(z)


def win_chance(rating_a, rating_b, edge):
    """Chance team a wins one game. edge is team a's home-field points (0 if neutral)."""
    return normal_cdf((rating_a - rating_b + edge) / 13.5)


def play_game(home, away, chance):
    """Draw one winner. The two probabilities add to 1."""
    return np.random.choice([home, away], p=[chance, 1 - chance])


def play_conference(chances, seeds):
    """Three rounds for one conference. seeds[0] is the 1 seed.

    Numbers 0 to 6 below are places in the seeding, so a smaller number
    is a better seed and plays at home.
    """
    def game(high, low):
        home, away = seeds[high], seeds[low]
        winner = play_game(home, away, chances[home, away])
        if winner == seeds[high]:
            return high
        return low

    # wild card round: the 1 seed rests, 2 vs 7, 3 vs 6, 4 vs 5
    left = sorted([game(1, 6), game(2, 5), game(3, 4)])

    # divisional round: the 1 seed plays the worst seed left
    first = game(0, left[2])
    second = game(left[0], left[1])

    # conference championship
    champion = game(min(first, second), max(first, second))
    return seeds[champion]


def simulate_playoffs(standings, n, edge):
    """Play the whole postseason n times and count how often each team wins."""
    if not isinstance(standings, bpd.DataFrame):
        standings = bpd.DataFrame(data=standings)
    ratings = np.array(standings.get("rating"))
    conference = np.array(standings.get("conference"))
    seed = np.array(standings.get("seed"))
    # The table is sorted by seed; take the row numbers of the playoff teams.
    afc = np.where((conference == "American") & (seed <= 7))[0]
    nfc = np.where((conference == "National") & (seed <= 7))[0]

    # Matchup odds do not change during a run. Compute them once, not each game.
    gaps = ratings.reshape(-1, 1) - ratings
    home_chances = win_chance(gaps, 0, edge)
    neutral_chances = win_chance(gaps, 0, 0)

    afc_winners = np.array([], dtype=int)
    nfc_winners = np.array([], dtype=int)
    champions = np.array([], dtype=int)
    for i in range(n):
        afc_winner = play_conference(home_chances, afc)
        nfc_winner = play_conference(home_chances, nfc)
        chance = neutral_chances[afc_winner, nfc_winner]
        champion = play_game(afc_winner, nfc_winner, chance)

        afc_winners = np.append(afc_winners, afc_winner)
        nfc_winners = np.append(nfc_winners, nfc_winner)
        champions = np.append(champions, champion)

    conference_odds = np.array([])
    title_odds = np.array([])
    for team in range(len(ratings)):
        wins = np.count_nonzero(afc_winners == team) + np.count_nonzero(nfc_winners == team)
        conference_odds = np.append(conference_odds, wins / n)
        title_odds = np.append(title_odds, np.count_nonzero(champions == team) / n)

    table = standings.assign(rating=np.round(ratings, 2),
                             win_conference=conference_odds, super_bowl=title_odds)
    table = table[table.get("seed") <= 7]
    table = table.sort_values(by=["super_bowl", "win_conference", "rating"], ascending=False)
    columns = ["team", "conference", "seed", "wins", "losses", "ties", "rating",
               "win_conference", "super_bowl"]
    # Streamlit and the existing reporting code consume regular pandas tables.
    return table.get(columns).to_df()
