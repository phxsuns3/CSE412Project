# CSE 412 Project

Database Management Project for MLB Game, Inning, and Team Season Statistics.

## Configuration

Database settings are configured in `.env`(see `.env.example`). The credentials are not confidential, as docker compose will create a temporary Postgres database and load it, which persists until the container is removed. The only utility is to configure the name that appears in PGAdmin for database inspection or querying. Otherwise, just copy `.env.example`, rename to `.env` and proceed. 

This project uses Docker for easy and reliable setup. Please follow the instructions below to initialize the project's services. You will need to have Docker desktop installed and running on your machine.

## Running the App

### 1. Start the System - Docker Container that initializes Postgres DB, Backend, Frontend
```bash
docker compose up -d
```
The container is configured to initialize a Postgres database, load the database, and launch the backend
and frontend services. 
Verify status with:
```bash
docker compose ps
```

**You can load data with a custom date / season (Optional):**
```powershell
# Load a custom date range and season
python LoadData.py --start-date 2023-03-20 --end-date 2023-10-05 --season 2023
```

Access the frontend in any browser with http://localhost:3000/

### 2. Using the App
The UI features 4 tabs: Games (all historic matches), Standings (Regular Season Standings), Bets (User-inputted bets from their sportsbooks), and Predict (Predict Bet Outcomes)

Casual users can look at previous match histories dating back to 2022 (or otherwise specified by a LoadData command), and view the Regular Season Standings for the current season. 

Experienced users or betters can input betting odds from their Sportsbooks in the Bet tab. This will save each bet's Sportsbook name and Moneyline Odds to the database. They can then use Predict to estimate their odds of winning the bet.

The Prediction supports 6 types of bets: Moneyline (winner), Total Runs, Runs from a Team, Hits from a Team, Errors from a Team, and Extra Innings Played. The predictions for these bets come from a Poisson Model we have researched and identified. The user is able to compare the predicted Odds to the Odds they have saved previously or can temporarily input new Odds.

**DISCLAIMER: THIS IS NOT FINANCIAL ADVICE. ESTIMATED ODDS ARE PURELY MATHEMATICAL BASED ON HISTORICAL DATA AND DO NOT REPRESENT RANDOM VARIABLES AND EVENTS THAT OCCUR DURING GAMES.**

### 3. Stop and Teardown the Container
This kills the backend and frontend servers, and will remove the database.
```bash
docker compose down
```


---

