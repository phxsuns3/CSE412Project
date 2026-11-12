from fastapi import FastAPI

from Database.InitializeDB import executeQuery

#FastAPI by default runs on http://localhost:8000/
#See Swagger docs at http://localhost:8000/docs
app = FastAPI()

@app.get('/')
def GetRootPage():
    return {"root":"hello"}

@app.get("/games")
def GetAllGames():
    return executeQuery("SELECT * FROM game")
