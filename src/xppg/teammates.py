"""What happens to teammates when a heavy-minute player sits (D24).

For each heavy-minute player-season, his possible games are split into games he
played and games he missed. Everything is compared across the two.
"""

import pandas as pd

SMALL_SAMPLE_MISSED = 10  # D24: fewer missed games than this is marked "small sample"


def split_games(stints, P, T, players):
    """One row per (season, player, team game) in his possible games, with played = True/False.

    players: DataFrame with season and player_id (the heavy-minute players).
    """
    keep = set(zip(players.season, players.player_id))
    st = stints[[(s, p) in keep for s, p in zip(stints.season, stints.player_id)]]
    played = set(zip(P.player_id, P.game_id))
    games = T[["season", "team_id", "game_id", "game_date", "plus_minus"]]
    rows = []
    for r in st.itertuples():
        g = games[(games.season == r.season) & (games.team_id == r.team_id)
                  & (games.game_date >= r.start) & (games.game_date < r.end)]
        rows.append(g.assign(player_id=r.player_id))
    out = pd.concat(rows, ignore_index=True)
    out["played"] = [(p, g) in played for p, g in zip(out.player_id, out.game_id)]
    return out


def compare(split, P):
    """Per heavy-minute player-season: team margin and teammates' scoring, games played against missed."""
    box = P[["game_id", "team_id", "player_id", "min", "pts"]]
    m = split.merge(box, on=["game_id", "team_id"], suffixes=("", "_mate"))
    m = m[m.player_id_mate != m.player_id]  # teammates only
    mates = m.groupby(["season", "player_id", "played"]).agg(mate_min=("min", "sum"), mate_pts=("pts", "sum"))
    team = split.groupby(["season", "player_id", "played"]).agg(games=("game_id", "size"), margin=("plus_minus", "mean"))
    x = team.join(mates)
    x["mate_pts36"] = x.mate_pts / x.mate_min * 36
    x["mate_ppg"] = x.mate_pts / x.games
    wide = x.unstack("played")
    out = pd.DataFrame({
        "games_played": wide[("games", True)], "games_missed": wide[("games", False)],
        "margin_played": wide[("margin", True)], "margin_missed": wide[("margin", False)],
        "mate_pts36_played": wide[("mate_pts36", True)], "mate_pts36_missed": wide[("mate_pts36", False)],
        "mate_ppg_played": wide[("mate_ppg", True)], "mate_ppg_missed": wide[("mate_ppg", False)],
    }).reset_index()
    out["games_missed"] = out.games_missed.fillna(0).astype(int)
    out["margin_change"] = out.margin_missed - out.margin_played          # + = team better without him
    out["mate_pts36_change"] = out.mate_pts36_missed - out.mate_pts36_played  # + = teammates score more per minute
    out["small_sample"] = out.games_missed < SMALL_SAMPLE_MISSED
    return out


def minutes_shared_out(split, P):
    """Per heavy-minute player-season: the teammate whose minutes per game rise most when he sits.

    A teammate's minutes per game are averaged over games he played himself (so his own
    injuries don't look like a smaller role), and he must have played at least half of
    the games in each set (games the star played, games the star missed).
    """
    box = P[["game_id", "team_id", "player_id", "player_name", "min"]]
    m = split.merge(box, on=["game_id", "team_id"], suffixes=("", "_mate"))
    m = m[m.player_id_mate != m.player_id]
    games = split.groupby(["season", "player_id", "played"]).game_id.nunique().rename("set_games")
    g = (m.groupby(["season", "player_id", "player_id_mate", "player_name", "played"])
          .agg(mins=("min", "sum"), apps=("game_id", "nunique")).join(games))
    g = g[g.apps >= g.set_games / 2]
    g["mpg"] = g.mins / g.apps
    mpg = g.mpg.unstack("played").reindex(columns=[True, False]).dropna()
    mpg.columns = ["mpg_played", "mpg_missed"]
    mpg["gain"] = mpg.mpg_missed - mpg.mpg_played
    best = mpg.reset_index().sort_values("gain", ascending=False).drop_duplicates(["season", "player_id"])
    return best.rename(columns={"player_id_mate": "mate_id", "player_name": "mate_name"})


def weighted_mean(values, weights):
    ok = values.notna() & (weights > 0)
    return (values[ok] * weights[ok]).sum() / weights[ok].sum()
