# Possible Value: points per possible game

How much is a great scorer worth if he often doesn't play?

Points per game only counts the games a player plays. This project also counts the games he **could** have played: every game his team played while he was on the roster, from the draft on (a rookie injured before his first game still counts). Missed games count whatever the reason: injury, rest or suspension.

## The measure

**PPPG (points per possible game)** = a player's points for the season ÷ his possible games.

| Measure | What it means | Counts missed games? |
|---|---|---|
| PPG | Points per game he played | No |
| PPPG | Points per game his team played while he was on the roster | Yes |
| PPM | Points per minute he played | No |
| PPPM | Points per minute he could have played (48 a game, every possible game) | Yes |

A player who plays every game has the same PPG and PPPG. The more he misses, the further his PPPG falls below his PPG. The idea works for any stat (rebounds, assists and so on), so the project calls the family **XPPG**.

## Findings: Model 1 (points only)

*24 November 2026, updated 29 November 2026 (possible games now count from the draft, not the debut; no headline changed). Regular seasons 2020-21 to 2025-26, whole league, no minimum games.*

**1. Joel Embiid won three straight scoring titles, but none of the three points-per-possible-game titles.**

| Season | PPG leader | PPG | PPPG leader | PPPG | Embiid's PPPG rank |
|---|---|---|---|---|---|
| 2021-22 | Joel Embiid | 30.6 | Trae Young | 26.3 | 3rd |
| 2022-23 | Joel Embiid | 33.1 | Jayson Tatum | 27.1 | 2nd |
| 2023-24 | Joel Embiid | 34.7 | Luka Dončić | 28.9 | 48th |

In 2023-24 he played 39 of the 76ers' 82 games. Over those 82 games he gave them 16.5 points a game, 48th in the league. In 2024-25 he played 19 games: 23.8 points per game, but 5.5 per possible game (253rd).

![Joel Embiid: points per game against points per possible game](outputs/figures/2_embiid.png)

**2. In 2025-26, four of the top 12 scorers fell outside the top 50 once missed games counted.**

| Player | Played | PPG (rank) | PPPG (rank) |
|---|---|---|---|
| Giannis Antetokounmpo | 36 of 82 | 27.6 (9th) | 12.1 (85th) |
| Joel Embiid | 38 of 82 | 26.9 (10th) | 12.5 (81st) |
| Lauri Markkanen | 42 of 82 | 26.7 (11th) | 13.7 (65th) |
| Stephen Curry | 43 of 82 | 26.6 (12th) | 13.9 (60th) |

Kevin Durant went the other way: 15th by points per game, 4th by points per possible game, from playing 78 of 82 games.

![2025-26: the top 15 scorers, re-ranked](outputs/figures/2_rerank_2025-26.png)

**3. The biggest fall in the six seasons:** Kyrie Irving in 2021-22. He was 8th in points per game (27.4) but 127th in points per possible game (9.7), after playing 29 of 82 games.

**4. When the scoring leader plays most of the season, nothing changes.** Stephen Curry (2020-21), Shai Gilgeous-Alexander (2024-25) and Luka Dončić (2025-26) led both lists.

![2025-26: points per game against points per possible game](outputs/figures/2_scatter_2025-26.png)

**5. Points per minute adds little.** Points per possible minute puts players in exactly the same order as points per possible game. Points per minute played is topped by players with a handful of minutes.

## Findings: Model 2 (from availability to wins)

*29 November 2026. Regular seasons 2020-21 to 2025-26, whole league, no minimum minutes (players under 500 minutes are marked as small samples).*

**How wins added is measured.** For each player: how much better his team did per 48 minutes with him on the court than off it, times the minutes he played. That gives points added. Across these six seasons, about 37 points of season margin make one extra win, so points added become wins added. VORP (value over replacement player, from Basketball-Reference) is used as a check.

![Points margin and wins](outputs/figures/4_points_to_wins.png)

**1. Embiid's value depends on whether he plays.** In 2023-24 the 76ers were +9.8 per 48 minutes with him on court and -0.3 without him: 7.5 wins added. That is 15.9 wins per 82 games he played, but 7.5 per 82 possible games, because he played 39.

| Season | Played | Wins added per 82 games played | Wins added per 82 possible games |
|---|---|---|---|
| 2021-22 | 68 of 82 | 19.1 | 15.8 |
| 2022-23 | 66 of 82 | 17.6 | 14.2 |
| 2023-24 | 39 of 82 | 15.9 | 7.5 |
| 2024-25 | 19 of 82 | 2.3 | 0.5 |
| 2025-26 | 38 of 82 | 13.4 | 6.2 |

**2. The two measures agree only in part.** For players with 500+ minutes, the correlation between wins added and VORP is 0.55. On/off can credit a player for the teammates beside him; VORP is estimated from box scores, not results.

**3. Heavy minutes do not guarantee impact.** Of each season's 50 players with the biggest share of their team's minutes, between 14 and 20 had teams that did worse with them on the court than off it. The most negative: RJ Barrett in 2022-23 (12.4% of the Knicks' minutes, -15.2 wins added).

**4. Leaning on two players goes with winning, but talent explains it.** When a team's top two players take 5 more percentage points of its minutes, it wins about 11.8 more games per 82 (plus or minus 3.0). With team talent held constant (the roster's total VORP), that drops to 0.7 (plus or minus 1.1): no clear effect. Good teams play their stars more; concentrating minutes is not, on its own, what wins. Caveat: VORP grows with minutes, so holding it constant may absorb part of the effect being tested; a per-minute talent measure would be a cleaner control.

![Minutes in the top two players, and winning](outputs/figures/4_concentration_vs_wins.png)

These are patterns, not proof of cause: a player's on/off depends on who he shares the court with and who he faces.

## Findings: when a heavy-minute player sits

*29 November 2026. Each season's 50 biggest minute-takers, 2020-21 to 2025-26: games they played against games they missed while on the roster. Comparisons, not proof of cause: missed games are not random.*

| All heavy-minute players (weighted by games missed) | Games he played | Games he missed | Change |
|---|---|---|---|
| Team margin per game | +1.8 | -0.6 | -2.3 |
| Teammates' points per 36 minutes | 16.1 | 16.8 | +0.6 |

**1. Heavy-minute players do take scoring from teammates, and the team is still better with them.** Among the 70 who missed 10+ games, teammates scored more per minute without them in 89% of cases, but 46 of the 70 teams had a worse margin.

**2. The exceptions are the thesis candidates.** Teams with a clearly better margin without their heavy-minute player: Anfernee Simons 2024-25 (+9.8 points a game), Paolo Banchero 2025-26 (+9.4), Anthony Edwards 2021-22 (+9.1). With 10 to 12 missed games each, these are leads, not verdicts. The other end: Luka Dončić 2023-24 (-14.2), Brandon Ingram 2020-21 (-10.7), Kevin Durant 2024-25 (-10.1).

**3. A bigger minute share does not mean more scoring freed up.** Share of team minutes explains none of the spread in how much more teammates score when he sits.

![When a heavy-minute player sits](outputs/figures/5_sits_quadrants.png)

## Findings: simulating a season (hindsight exercise)

*29 November 2026. Golden State 2025-26 (37 wins; Curry missed 39 games, Butler 44) against an "efficient twin": same positions, three players per position, each replaced by a league player at the same position within 1 point of box plus/minus (a per-minute rating) who was more available. Golden State's 2025-26 schedule, 10,000 seasons each. This uses what we now know about 2025-26.*

| | Golden State | Efficient twin |
|---|---|---|
| Strength when healthy (points per game better than average) | 9.2 | 8.2 |
| Availability of the rotation | 68% | 96% |
| Games missed by the 15 players | 359 | 39 |

| Average wins | Golden State | Efficient twin | Twin's advantage |
|---|---|---|---|
| Model as written | 44.9 | 55.1 | +10.2 |
| Adjusted so Golden State averages its actual 37 | 36.8 | 47.2 | +10.4 |

**The twin is slightly weaker on paper and wins about 10 more games.** Golden State's absences cost it about 14 wins; the twin's cost about 2. In the adjusted version Golden State finishes with a winning record in 14% of seasons, the twin in 91%.

**Caveat: the model does not yet reproduce the real season** (it gives Golden State 44.9 wins against an actual 37), so both versions are shown and the fix is the next step. Players are available or not independently each game; real injuries come in runs.

![Golden State 2025-26 against its efficient twin](outputs/figures/6_twin_seasons.png)

## Caveats

- **Points are not wins.** Model 1 measures scoring only. Whether missed games cost wins is the next model.
- **Every missed game counts,** including rest days, suspensions and COVID-19 protocol absences (2020-21 and 2021-22).
- **Two-way players** are included but marked: their contracts limit how many NBA games they can play.
- **Traded players** can have more than 82 possible games, when their new team had played fewer games than their old one at the time of the trade.
- **18 of 3,989 player-seasons** (2020-21 to 29 November 2026) have a join or leave date NBA.com doesn't record. They are marked, and their possible games stop at their last game.

Every rule, with its reason, is in [docs/DECISIONS.md](docs/DECISIONS.md).

## Notebooks

| Notebook | What it shows |
|---|---|
| [0_data](notebooks/0_data.ipynb) | The data, checked: team games, Embiid's seasons, players who missed whole seasons, and how player moves are dated |
| [1_possible_games](notebooks/1_possible_games.ipynb) | Possible games for every player, checked against well-known cases |
| [2_model_1](notebooks/2_model_1.ipynb) | Points per game against points per possible game, every season |
| [3_all_stats](notebooks/3_all_stats.ipynb) | Points, assists, rebounds, steals, blocks and stocks: top 10 per game against top 10 per possible game, every season |
| [4_model_2](notebooks/4_model_2.ipynb) | Wins added per game and per possible game, VORP as a check, and who takes the most minutes |
| [5_teammates](notebooks/5_teammates.ipynb) | When a heavy-minute player sits: team margin, teammates' scoring, and who takes his minutes |
| [6_simulation](notebooks/6_simulation.ipynb) | Golden State 2025-26 against its efficient twin, 10,000 simulated seasons each (hindsight exercise) |

## Data and reproducing

All data comes from NBA.com: game logs, rosters and team schedules through [nba_api](https://github.com/swar/nba_api), plus NBA.com's player-movement feed for the dates of trades, signings and waivers, and on/off summaries. VORP comes from Basketball-Reference's advanced-stats pages (one page per season, fetched politely and cached). Downloads are cached under `data/`, which is not in git.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e .
```

Then run the notebooks in order.

## What's next

- A simulation that reproduces the real season, then more teams; Team 31 once salaries are in.
- Salaries: value for money.
