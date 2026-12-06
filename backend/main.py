from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from Database.InitializeDB import executeQuery
from backend.prediction import router as prediction_router

# FastAPI by default runs on http://localhost:8000/
# See Swagger docs at http://localhost:8000/docs
app = FastAPI()
app.include_router(prediction_router)

# Allows the Vite dev server (npm run dev) to call the API directly.
# In Docker the frontend's nginx proxies /api -> backend, so CORS isn't needed there.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------- models
class BetIn(BaseModel):
    sportsbook: str = Field(min_length=1, max_length=100)
    odds: int

    @field_validator("sportsbook")
    @classmethod
    def strip_book(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("sportsbook cannot be blank")
        return v

    @field_validator("odds")
    @classmethod
    def valid_moneyline(cls, v: int) -> int:
        # Mirrors chk_moneyline_odds in ERSchema.sql
        if not (100 <= v <= 10000 or -10000 <= v <= -100):
            raise ValueError("odds must be between +100 and +10000 or -100 and -10000")
        return v


class PredictIn(BaseModel):
    home_team_id: int
    away_team_id: int
    season: Optional[int] = None  # defaults to the newest season with stats
    home_odds: Optional[int] = None  # optional sportsbook moneylines to compare against
    away_odds: Optional[int] = None


# ---------------------------------------------------------------- basics
@app.get("/")
def GetRootPage():
    return {"root": "hello"}


@app.get("/teams")
def GetTeams():
    return executeQuery("SELECT team_id, team_name FROM team ORDER BY team_name")


@app.get("/seasons")
def GetSeasons():
    rows = executeQuery("SELECT DISTINCT season FROM game ORDER BY season DESC")
    return [r["season"] for r in rows]


# ---------------------------------------------------------------- games
@app.get("/games")
def GetAllGames(
    season: Optional[int] = None,
    team_id: Optional[int] = None,
    date: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    where, params = [], {}
    if season is not None:
        where.append("g.season = %(season)s")
        params["season"] = season
    if team_id is not None:
        where.append("%(team_id)s IN (g.home_team_id, g.away_team_id)")
        params["team_id"] = team_id
    if date:
        where.append("g.official_date = %(date)s::date")
        params["date"] = date
    if status:
        where.append("g.status = %(status)s")
        params["status"] = status
    clause = ("WHERE " + " AND ".join(where)) if where else ""

    total = executeQuery(f"SELECT COUNT(*) AS n FROM game g {clause}", params)[0]["n"]
    items = executeQuery(
        f"""
        SELECT g.game_pk, g.season, g.official_date, g.game_type, g.status,
               g.home_team_id, ht.team_name AS home_team, g.home_score, g.home_winner,
               g.away_team_id, at.team_name AS away_team, g.away_score, g.away_winner,
               g.venue_name
        FROM   game g
        JOIN   team ht ON ht.team_id = g.home_team_id
        JOIN   team at ON at.team_id = g.away_team_id
        {clause}
        ORDER  BY g.official_date DESC, g.game_date DESC, g.game_pk
        LIMIT  %(limit)s OFFSET %(offset)s
        """,
        {**params, "limit": limit, "offset": offset},
    )
    return {"total": total, "items": items}


@app.get("/standings")
def GetStandings(season: int):
    return executeQuery(
        """
        WITH results AS (
            SELECT home_team_id AS team_id, COALESCE(home_winner, FALSE) AS won,
                   home_score AS rs, away_score AS ra FROM game
            WHERE  season = %(s)s AND game_type = 'R' AND status = 'Final'
            UNION ALL
            SELECT away_team_id, COALESCE(away_winner, FALSE), away_score, home_score FROM game
            WHERE  season = %(s)s AND game_type = 'R' AND status = 'Final'
        )
        SELECT t.team_id, t.team_name,
               COUNT(*)                              AS games_played,
               COUNT(*) FILTER (WHERE r.won)         AS wins,
               COUNT(*) FILTER (WHERE NOT r.won)     AS losses,
               ROUND(COUNT(*) FILTER (WHERE r.won)::numeric / COUNT(*), 3) AS win_pct,
               SUM(r.rs) AS runs_scored, SUM(r.ra) AS runs_allowed
        FROM   team t JOIN results r ON r.team_id = t.team_id
        GROUP  BY t.team_id, t.team_name
        ORDER  BY win_pct DESC, wins DESC
        """,
        {"s": season},
    )


# ---------------------------------------------------------------- bets
@app.get("/bets")
def GetAllBets():
    return executeQuery("SELECT id, sportsbook, odds FROM bet ORDER BY id")


@app.post("/bets", status_code=201)
def CreateBet(bet: BetIn):
    return executeQuery(
        "INSERT INTO bet (sportsbook, odds) VALUES (%s, %s) RETURNING id, sportsbook, odds",
        (bet.sportsbook, bet.odds),
    )[0]


@app.put("/bets/{bet_id}")
def UpdateBet(bet_id: int, bet: BetIn):
    updated = executeQuery(
        "UPDATE bet SET sportsbook = %s, odds = %s WHERE id = %s RETURNING id, sportsbook, odds",
        (bet.sportsbook, bet.odds, bet_id),
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Bet {bet_id} not found")
    return updated[0]


@app.delete("/bets/{bet_id}")
def DeleteBet(bet_id: int):
    deleted = executeQuery(
        "DELETE FROM bet WHERE id = %s RETURNING id, sportsbook, odds",
        (bet_id,),
    )
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Bet {bet_id} not found")
    return deleted[0]


# ---------------------------------------------------------------- prediction
PYTHAG_EXP = 1.83  # standard baseball Pythagorean exponent
HOME_FIELD_ODDS_MULT = 0.54 / 0.46  # even teams -> home side wins ~54%


def american_to_prob(odds: int) -> float:
    return 100 / (odds + 100) if odds > 0 else -odds / (-odds + 100)


def prob_to_american(p: float) -> int:
    p = min(max(p, 0.001), 0.999)
    return round(-100 * p / (1 - p)) if p >= 0.5 else round(100 * (1 - p) / p)


def american_profit(odds: int) -> float:
    """Profit on a $1 stake."""
    return odds / 100 if odds > 0 else 100 / -odds


def predict_home_win_probability(home: dict, away: dict) -> float:
    """
    PLACEHOLDER MODEL -- swap this function for Andrew's formula.
    home / away are dicts with 'rs' (runs scored) and 'ra' (runs allowed).
    Pythagorean win% -> log5 head-to-head -> home-field adjustment.
    """
    def pyth(t):
        return t["rs"] ** PYTHAG_EXP / (t["rs"] ** PYTHAG_EXP + t["ra"] ** PYTHAG_EXP)

    a, b = pyth(home), pyth(away)
    log5 = (a - a * b) / (a + b - 2 * a * b)
    odds = log5 / (1 - log5) * HOME_FIELD_ODDS_MULT
    return odds / (1 + odds)


def side_summary(prob: float, offered):
    out = {"probability": prob, "fair_odds": prob_to_american(prob)}
    if offered is not None:
        implied = american_to_prob(offered)
        out.update(
            offered_odds=offered,
            implied_probability=implied,
            edge=prob - implied,
            expected_value_per_dollar=prob * american_profit(offered) - (1 - prob),
        )
    return out


@app.post("/predict")
def Predict(req: PredictIn):
    if req.home_team_id == req.away_team_id:
        raise HTTPException(400, "Home and away team must be different")
    for o in (req.home_odds, req.away_odds):
        if o is not None and not (100 <= o <= 10000 or -10000 <= o <= -100):
            raise HTTPException(400, "Odds must be a valid moneyline (e.g. -150 or +130)")

    season = req.season
    if season is None:
        season = executeQuery("SELECT MAX(season) AS s FROM team_season_stats")[0]["s"]
    if season is None:
        raise HTTPException(404, "No team season stats loaded")

    rows = executeQuery(
        """
        SELECT ts.team_id, t.team_name, LOWER(ts.stat_group) AS grp, ts.runs, ts.games_played
        FROM   team_season_stats ts JOIN team t ON t.team_id = ts.team_id
        WHERE  ts.season = %s AND ts.team_id IN (%s, %s)
          AND  LOWER(ts.stat_group) IN ('hitting', 'pitching')
        """,
        (season, req.home_team_id, req.away_team_id),
    )

    teams = {}
    for r in rows:
        t = teams.setdefault(r["team_id"], {"name": r["team_name"]})
        if r["grp"] == "hitting":
            t["rs"], t["games"] = r["runs"], r["games_played"]
        else:
            t["ra"] = r["runs"]

    for tid in (req.home_team_id, req.away_team_id):
        t = teams.get(tid)
        if not t or not t.get("rs") or not t.get("ra"):
            raise HTTPException(404, f"No hitting/pitching stats for team {tid} in season {season}")

    home, away = teams[req.home_team_id], teams[req.away_team_id]
    p_home = predict_home_win_probability(home, away)

    return {
        "season": season,
        "home": {"team_id": req.home_team_id, "team_name": home["name"], "runs_scored": home["rs"],
                 "runs_allowed": home["ra"], **side_summary(p_home, req.home_odds)},
        "away": {"team_id": req.away_team_id, "team_name": away["name"], "runs_scored": away["rs"],
                 "runs_allowed": away["ra"], **side_summary(1 - p_home, req.away_odds)},
    }
