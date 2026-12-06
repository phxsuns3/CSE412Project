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
