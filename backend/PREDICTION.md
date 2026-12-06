# Prediction

POST /predict

Example input:

```json
{
    "home_team_id": 147,
    "away_team_id": 111,
    "market": "team_runs",
    "side": "home",
    "line": 3.5,
    "direction": "over",
    "sportsbook_odds": -110
}
```

Markets:
- total_runs
- team_runs
- team_hits
- team_errors
- moneyline
- extra_innings

Direction: over/under for totals, yes/no for extra innings.

Side: home/away for team specific bets and moneyline.

Defaults to 3 seasons. Optional recent_games limits the sample size.

Returns probabilities, fair odds, expected profit, and recommendation.