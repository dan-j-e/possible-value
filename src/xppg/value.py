"""Model 2: from availability to wins (D20 to D23).

- On/off points added, converted to wins (D20), from NBA.com on/off summaries.
- VORP from Basketball-Reference, as a check only (D20).
- Share of team minutes (D21) and team minute concentration (D22).
"""

import re
import time
import unicodedata

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup
from nba_api.stats.endpoints import teamplayeronoffsummary

from xppg.raw import RAW_DIR, fetch

SMALL_SAMPLE_MIN = 500  # D23: under this many minutes is marked "small sample"
HOG_TOP_N = 50          # D22: top 50 by share of team minutes each season
TOP_K = 2               # D22: team concentration = share taken by its top 2

BREF_DIR = RAW_DIR / "bref"
BREF_URL = "https://www.basketball-reference.com/leagues/NBA_{year}_advanced.html"
BREF_HEADERS = {"User-Agent": "Mozilla/5.0 (personal research project; low request rate)"}
BREF_PAUSE = 4.0
BREF_TEAMS = {"BRK": "BKN", "CHO": "CHA", "PHO": "PHX"}  # Basketball-Reference code -> NBA.com code


# ---------- on/off (D20) ----------

def on_off(season, team_ids, refresh=False):
    """Per player and team: minutes and team plus-minus with him on court and off."""
    frames = []
    for team_id in team_ids:
        r = fetch(teamplayeronoffsummary.TeamPlayerOnOffSummary, refresh=refresh, team_id=int(team_id),
                  season=season, season_type_all_star="Regular Season",
                  measure_type_detailed_defense="Base", per_mode_detailed="Totals")
        on = r["PlayersOnCourtTeamPlayerOnOffSummary"][["VS_PLAYER_ID", "MIN", "PLUS_MINUS"]]
        off = r["PlayersOffCourtTeamPlayerOnOffSummary"][["VS_PLAYER_ID", "MIN", "PLUS_MINUS"]]
        x = on.merge(off, on="VS_PLAYER_ID", how="outer", suffixes=("_on", "_off")).fillna(0)
        x.insert(0, "team_id", int(team_id))
        frames.append(x)
    df = pd.concat(frames, ignore_index=True)
    df.columns = ["team_id", "player_id", "min_on", "pm_on", "min_off", "pm_off"]
    df.insert(0, "season", season)
    return df


def points_added(oo):
    """(margin per minute on - margin per minute off) x minutes on, summed over a player's teams.

    NBA.com's PLUS_MINUS here is the team margin per 48 minutes of court time, not a total:
    for every player, on x minutes on + off x minutes off adds up to the team's season margin.
    """
    rate_on = oo.pm_on / 48
    rate_off = (oo.pm_off / 48).where(oo.min_off > 0, 0)
    oo = oo.assign(points_added=((rate_on - rate_off) * oo.min_on).where(oo.min_on > 0, 0))
    return oo.groupby(["season", "player_id"]).points_added.sum()


def wins_per_point(T, seasons):
    """Fit wins above half the games against season point margin, team-seasons, through the origin."""
    t = T[T.season.isin(seasons)].groupby(["season", "team_id"]).agg(
        games=("game_id", "size"), wins=("wl", lambda x: (x == "W").sum()), margin=("plus_minus", "sum"))
    y, x = t.wins - t.games / 2, t.margin
    b = (x * y).sum() / (x * x).sum()
    r2 = 1 - ((y - b * x) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return b, r2, t


# ---------- VORP from Basketball-Reference (D20) ----------

def _bref_page(year):
    path = BREF_DIR / f"NBA_{year}_advanced.html"
    if not path.exists():
        r = requests.get(BREF_URL.format(year=year), headers=BREF_HEADERS, timeout=30)
        r.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(r.content)  # raw bytes: r.text can guess the wrong encoding and garble accents
        time.sleep(BREF_PAUSE)
    return path.read_text(encoding="utf-8")


def vorp(season, refresh=False):
    """VORP per player and team row for one season ("2023-24" -> NBA_2024_advanced)."""
    year = int(season[:4]) + 1
    if refresh:
        (BREF_DIR / f"NBA_{year}_advanced.html").unlink(missing_ok=True)
    soup = BeautifulSoup(_bref_page(year), "html.parser")
    table = soup.find("table", id="advanced")
    rows = []
    for tr in table.tbody.find_all("tr"):
        cells = {td.get("data-stat"): td.get_text(strip=True) for td in tr.find_all(["td", "th"])}
        if not cells.get("name_display") and not cells.get("player"):
            continue
        rows.append(cells)
    df = pd.DataFrame(rows)
    name = "name_display" if "name_display" in df else "player"
    team = "team_name_abbr" if "team_name_abbr" in df else "team_id"
    out = pd.DataFrame({
        "season": season,
        "bref_name": df[name],
        "bref_team": df[team].replace(BREF_TEAMS),
        "games": pd.to_numeric(df.get("games", df.get("g")), errors="coerce"),
        "vorp": pd.to_numeric(df["vorp"], errors="coerce"),
        "bpm": pd.to_numeric(df.get("bpm"), errors="coerce"),   # box plus/minus: per-100-possession rating
        "mp": pd.to_numeric(df.get("mp"), errors="coerce"),
        "pos": df.get("pos"),
    })
    return out.dropna(subset=["vorp"])


# Same player, different spelling: NBA.com name -> Basketball-Reference name
NAME_ALIASES = {"Ronald Holland II": "Ron Holland", "Adama Bal": "Adama-Alpha Bal", "Matt Hurt": "Matthew Hurt",
                "Ruben Nembhard Jr.": "RJ Nembhard Jr.", "Cam Reynolds": "Cameron Reynolds"}


def name_key(name):
    """Accent-free, lower-case, no punctuation or suffixes: 'Luka Dončić' -> 'luka doncic'."""
    name = NAME_ALIASES.get(name, name)
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z ]", "", s.lower())
    s = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", s)
    return " ".join(s.split())


def is_total_row(team):
    return team == "TOT" or bool(re.fullmatch(r"\d+TM", str(team)))


# ---------- minutes (D21, D22) ----------

def team_minutes_in_stints(stints, T):
    """His team's total player-minutes over his possible games (overtime included)."""
    mins = {(s, t): g.set_index("game_date")["min"].sort_index() for (s, t), g in T.groupby(["season", "team_id"])}
    out = []
    for r in stints.itertuples():
        m = mins[(r.season, r.team_id)]
        out.append(m[(m.index >= r.start) & (m.index < r.end)].sum())
    st = stints.assign(team_min=out)
    return st.groupby(["season", "player_id"]).team_min.sum()


def concentration(P, T, k=TOP_K):
    """Per team-season: share of the team's player-minutes taken by its top k players, and win %."""
    pm = P.groupby(["season", "team_id", "player_id"])["min"].sum()
    top = pm.groupby(["season", "team_id"]).apply(lambda x: x.nlargest(k).sum())
    team = T.groupby(["season", "team_id"]).agg(team_min=("min", "sum"), games=("game_id", "size"),
                                                wins=("wl", lambda x: (x == "W").sum()))
    team["top_share"] = top / team.team_min
    team["win_pct"] = team.wins / team.games
    return team.reset_index()


def ols(y, X):
    """Least squares with an intercept: coefficients, standard errors, R squared."""
    X = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(y) - X.shape[1]
    cov = resid @ resid / dof * np.linalg.inv(X.T @ X)
    r2 = 1 - resid @ resid / ((y - y.mean()) @ (y - y.mean()))
    return beta, np.sqrt(np.diag(cov)), r2


def on_off_check(oo, T):
    """Largest gap, in points, between on + off margin and the team's season margin.

    Off-court time only covers games while he was on that team's roster, so the
    check uses players whose on + off minutes cover the whole team season.
    """
    team = T.groupby(["season", "team_id"]).agg(margin=("plus_minus", "sum"), mins=("min", "sum"))
    x = oo.join(team, on=["season", "team_id"])
    full = (x.min_on + x.min_off - x.mins / 5).abs() <= 1
    gap = ((x.pm_on * x.min_on + x.pm_off * x.min_off) / 48 - x.margin)[full].abs()
    return gap.max(), int(full.sum())


def vorp_by_player(V):
    """One VORP per player-season: the total row for traded players, otherwise the single row."""
    total = V[V.bref_team.map(is_total_row)]
    seen = set(zip(total.season, total.bref_name))
    single = V[[(s, n) not in seen for s, n in zip(V.season, V.bref_name)]]
    out = pd.concat([total, single])
    out["key"] = out.bref_name.map(name_key)
    return out.drop_duplicates(["season", "key"])[["season", "key", "vorp"]]


def vorp_by_team(V, T):
    """Total VORP of each team-season's players (team rows only), for the talent control (D22)."""
    ids = T.drop_duplicates("team_abbreviation").set_index("team_abbreviation").team_id
    rows = V[~V.bref_team.map(is_total_row)].copy()
    rows["team_id"] = rows.bref_team.map(ids)
    assert rows.team_id.notna().all(), sorted(rows[rows.team_id.isna()].bref_team.unique())
    return rows.groupby(["season", "team_id"]).vorp.sum().rename("team_vorp")


def build(ps, P, T, stints, seasons, refresh_season=None):
    """Player table (wins added, VORP, share of team minutes) and team table (concentration, wins)."""
    oo = pd.concat([on_off(s, sorted(T[T.season == s].team_id.unique()), refresh=(s == refresh_season))
                    for s in seasons], ignore_index=True)
    V = pd.concat([vorp(s, refresh=(s == refresh_season)) for s in seasons], ignore_index=True)
    b, r2, _ = wins_per_point(T, [s for s in seasons if s != refresh_season])

    p = ps[ps.season.isin(seasons)].copy()
    p = p.merge(points_added(oo).reset_index(), on=["season", "player_id"], how="left").fillna({"points_added": 0})
    p["wins_added"] = p.points_added * b
    p["wins_pg"] = p.wins_added / p.gp.where(p.gp > 0)
    p["wins_ppg"] = p.wins_added / p.possible_games
    p["key"] = p.player_name.map(name_key)
    p = p.merge(vorp_by_player(V), on=["season", "key"], how="left")
    p["vorp_pg"] = p.vorp / p.gp.where(p.gp > 0)
    p["vorp_ppg"] = p.vorp / p.possible_games
    p = p.merge(team_minutes_in_stints(stints[stints.season.isin(seasons)], T).reset_index(),
                on=["season", "player_id"], how="left")
    p["min_share"] = p["min"] / p.team_min
    p["small_sample"] = p["min"] < SMALL_SAMPLE_MIN

    team = concentration(P[P.season.isin(seasons)], T[T.season.isin(seasons)])
    team = team.join(vorp_by_team(V, T), on=["season", "team_id"])
    return p, team, dict(wins_per_point=b, r2=r2, on_off_gap=on_off_check(oo, T))
