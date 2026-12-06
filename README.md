# CSE 412 Project

Database Management Project for MLB Game, Inning, and Team Season Statistics.

---

### 1. Start the System - Docker Container that initializes Postgres DB, Backend, Frontend
```bash
docker compose up -d
```
The container is configured to load the database on start as well
Verify status with:
```bash
docker compose ps
```

### 2. Stop and Teardown the Database
```bash
docker compose down
```
open frontend in browser with http://localhost:3000/

```


**You can load data with a custom date / season (Optional):**
```powershell
# Load a custom date range and season
python LoadData.py --start-date 2023-03-20 --end-date 2023-10-05 --season 2023
```

---

## Configuration

Database settings are configured in `.env`:
```env
DB_HOST=localhost
DB_PORT=5433
DB_NAME=cse412
DB_USER=postgres
DB_PASSWORD=postgres
```
