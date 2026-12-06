from fastapi import FastAPI, HTTPException

from Database.InitializeDB import executeQuery
from backend.prediction import router as prediction_router

#FastAPI by default runs on http://localhost:8000/
#See Swagger docs at http://localhost:8000/docs
app = FastAPI()
app.include_router(prediction_router)

@app.get('/')
def GetRootPage():
    return {"root":"hello"}

@app.get("/games")
def GetAllGames():
    return executeQuery("SELECT * FROM game")

@app.get("/bets")
def GetAllBets():
    return executeQuery("SELECT id, sportsbook, odds FROM bet ORDER BY id")

@app.delete("/bets/{bet_id}")
def DeleteBet(bet_id: int):
    deleted = executeQuery(
        "DELETE FROM bet WHERE id = %s RETURNING id, sportsbook, odds",
        (bet_id,),
    )
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Bet {bet_id} not found")
    return deleted[0]
