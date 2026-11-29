"""Season simulation (D25): a real roster against its "efficient twin". Hindsight exercise (D8).

Each simulated game: margin = our strength that night - opponent strength + home advantage + luck.
Our strength that night = sum of BPM x minutes / 48 over the players who play.
"""

import numpy as np
import pandas as pd

from xppg import value

POSITIONS = ["PG", "SG", "SF", "PF", "C"]
PER_POSITION = 3
STARTER_MIN, BACKUP_MIN = 36, 12
REPLACEMENT_BPM = -2.0
TWIN_MIN_MINUTES = 1000
TWIN_BPM_WINDOW = 1.0


def player_table(ps, P, season):
    """One row per player in the season: BPM, position, minutes (Basketball-Reference) and availability."""
    V = value.vorp(season)
    total = V[V.bref_team.map(value.is_total_row)]
    seen = set(total.bref_name)
    bref = pd.concat([total, V[~V.bref_name.isin(seen)]])
    bref["key"] = bref.bref_name.map(value.name_key)
    bref = bref.drop_duplicates("key")[["key", "bpm", "mp", "pos"]]
    x = ps[ps.season == season].copy()
    x["key"] = x.player_name.map(value.name_key)
    x = x.merge(bref, on="key", how="left")
    x["availability"] = x.gp / x.possible_games
    teams = P[P.season == season].groupby("player_id").team_abbreviation.agg(lambda t: set(t))
    x["teams"] = x.player_id.map(teams)
    return x


def real_roster(players, P, season, team):
    """The team's 15 players with the most minutes for it, balanced to 3 per position."""
    mins = P[(P.season == season) & (P.team_abbreviation == team)].groupby("player_id")["min"].sum()
    r = players.set_index("player_id").loc[mins.nlargest(15).index].reset_index()
    r["minutes_for_team"] = r.player_id.map(mins)
    r["pos"] = r.pos.where(r.pos.isin(POSITIONS))
    assert r.pos.notna().all() and r.bpm.notna().all(), r[r.pos.isna() | r.bpm.isna()].player_name.tolist()
    r["listed_pos"] = r.pos
    while (r.pos.value_counts().reindex(POSITIONS, fill_value=0) != PER_POSITION).any():
        counts = r.pos.value_counts().reindex(POSITIONS, fill_value=0)
        over = [p for p in POSITIONS if counts[p] > PER_POSITION]
        short = [p for p in POSITIONS if counts[p] < PER_POSITION]
        src = over[0]
        dst = min(short, key=lambda p: (abs(POSITIONS.index(p) - POSITIONS.index(src)), POSITIONS.index(p)))
        idx = r[r.pos == src].bpm.idxmin()
        r.loc[idx, "pos"] = dst
    return order(r)


def order(roster):
    roster = roster.copy()
    roster["pos_order"] = roster.pos.map(POSITIONS.index)
    roster = roster.sort_values(["pos_order", "bpm"], ascending=[True, False])
    roster["depth"] = roster.groupby("pos").cumcount() + 1
    return roster.drop(columns="pos_order").reset_index(drop=True)


def efficient_twin(roster, players, team):
    """For each real player: same position, not on the team, 1,000+ minutes, BPM within 1.0, most available."""
    pool = players[(players.mp >= TWIN_MIN_MINUTES) & players.pos.isin(POSITIONS)
                   & players.bpm.notna() & ~players.teams.map(lambda t: team in t if isinstance(t, set) else False)]
    used, rows = set(), []
    for _, r in roster.sort_values("bpm", ascending=False).iterrows():
        cand = pool[(pool.pos == r.pos) & ~pool.player_id.isin(used)].copy()
        cand["gap"] = (cand.bpm - r.bpm).abs()
        close = cand[cand.gap <= TWIN_BPM_WINDOW]
        pick = (close.sort_values(["availability", "gap"], ascending=[False, True]).iloc[0] if len(close)
                else cand.sort_values("gap").iloc[0])
        used.add(pick.player_id)
        rows.append(pick.to_frame().T.assign(pos=r.pos, replaces=r.player_name, within_window=len(close) > 0))
    twin = pd.concat(rows, ignore_index=True)
    twin[["bpm", "availability", "mp"]] = twin[["bpm", "availability", "mp"]].astype(float)
    return order(twin)


def league_game_model(T, season):
    """Team strength (margin per game), home advantage and the size of the luck, from the season's games."""
    t = T[T.season == season].copy()
    rating = t.groupby("team_abbreviation").plus_minus.mean()
    t["home"] = np.where(t.matchup.str.contains(" vs. "), 1, -1)
    t["opp"] = t.matchup.str.split(r" vs\. | @ ", regex=True).str[-1]
    expected = t.team_abbreviation.map(rating) - t.opp.map(rating)
    resid = t.plus_minus - expected
    home_adv = (resid * t.home).mean()
    luck_sd = (resid - home_adv * t.home).std()
    return rating, home_adv, luck_sd, t


def schedule(games, team):
    g = games[games.team_abbreviation == team].sort_values("game_date")
    return g.opp.values, g.home.values


def strength_draws(roster, n_seasons, n_games, rng, healthy=False):
    """Our strength in every simulated game, shape (n_seasons, n_games)."""
    total = np.zeros((n_seasons, n_games))
    for pos in POSITIONS:
        g = roster[roster.pos == pos].sort_values("depth")
        bpm = g.bpm.to_numpy(float)
        if healthy:
            avail = np.ones((len(g), n_seasons, n_games), bool)
        else:
            p = g.availability.to_numpy(float)[:, None, None]
            avail = rng.random((len(g), n_seasons, n_games)) < p
        first = np.full((n_seasons, n_games), REPLACEMENT_BPM)
        second = np.full((n_seasons, n_games), REPLACEMENT_BPM)
        have_first = np.zeros((n_seasons, n_games), bool)
        have_second = np.zeros((n_seasons, n_games), bool)
        for k in range(len(g)):
            a = avail[k]
            take_first = a & ~have_first
            take_second = a & have_first & ~have_second
            first = np.where(take_first, bpm[k], first)
            second = np.where(take_second, bpm[k], second)
            have_second |= take_second
            have_first |= take_first
        total += (STARTER_MIN * first + BACKUP_MIN * second) / 48
    return total


def simulate(roster, opp_rating, home, home_adv, luck_sd, n_seasons=10_000, seed=0, healthy=False):
    """Wins in each simulated season."""
    rng = np.random.default_rng(seed)
    strength = strength_draws(roster, n_seasons, len(home), rng, healthy=healthy)
    margin = strength - opp_rating[None, :] + home_adv * home[None, :] + rng.normal(0, luck_sd, strength.shape)
    return (margin > 0).sum(axis=1)
