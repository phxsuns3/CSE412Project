import pandas as pd
import requests
from psycopg2.extras import execute_values

from InitializeDB import getConnection


API_URL = "https://statsapi.mlb.com/api/v1"
SEASONS = [2022,2023,2024,2025]

TABLE_KEYS = {
    "team": ["team_id"],
    "game": ["game_pk"],
    "inning": ["game_pk", "inning_num"],
    "team_season_stats": ["team_id", "season", "stat_group"],
}

GAME_COLUMNS = {
    "gamePk": "game_pk",
    "season": "season",
    "gameDate": "game_date",
    "officialDate": "official_date",
    "gameType": "game_type",
    "status.detailedState": "status",
    "teams.home.team.id": "home_team_id",
    "teams.away.team.id": "away_team_id",
    "teams.home.score": "home_score",
    "teams.away.score": "away_score",
    "teams.home.isWinner": "home_winner",
    "teams.away.isWinner": "away_winner",
    "linescore.scheduledInnings": "scheduled_innings",
    "linescore.currentInning": "current_inning",
    "venue.name": "venue_name",
}

INNING_COLUMNS = {
    "game_pk": "game_pk",
    "num": "inning_num",
    "ordinalNum": "ordinal_num",
    "home.runs": "home_runs",
    "home.hits": "home_hits",
    "home.errors": "home_errors",
    "home.leftOnBase": "home_left_on_base",
    "away.runs": "away_runs",
    "away.hits": "away_hits",
    "away.errors": "away_errors",
    "away.leftOnBase": "away_left_on_base",
}

STATS_COLUMNS = {
    "team_id": "team_id",
    "season": "season",
    "stat_group": "stat_group",
    "gamesPlayed": "games_played",
    "runs": "runs",
    "doubles": "doubles",
    "triples": "triples",
    "homeRuns": "home_runs",
    "groundOuts": "ground_outs",
    "airOuts": "air_outs",
    "throwingErrors": "throwing_errors",
    "triplePlays": "triple_plays",
    "doublePlays": "double_plays",
    "passedBall": "passed_ball",
    "games": "games",
    "innings": "innings",
    "chances": "chances",
    "fielding": "fielding",
    "rangeFactorPerGame": "range_factor_per_game",
    "rangeFactorPer9Inn": "range_factor_per_9_inn",
}

INTEGER_COLUMNS = {
    "team_id",
    "game_pk",
    "season",
    "home_team_id",
    "away_team_id",
    "home_score",
    "away_score",
    "scheduled_innings",
    "current_inning",
    "inning_num",
    "home_runs",
    "home_hits",
    "home_errors",
    "home_left_on_base",
    "away_runs",
    "away_hits",
    "away_errors",
    "away_left_on_base",
    "games_played",
    "runs",
    "doubles",
    "triples",
    "ground_outs",
    "air_outs",
    "throwing_errors",
    "triple_plays",
    "double_plays",
    "passed_ball",
    "games",
    "chances",
}

DECIMAL_COLUMNS = {
    "innings",
    "fielding",
    "range_factor_per_game",
    "range_factor_per_9_inn",
}


def get_json(path, **params):
    response = requests.get(f"{API_URL}/{path}", params=params, timeout=60)
    response.raise_for_status()
    return response.json()


def make_dataframe(records, columns):
    return pd.json_normalize(records).reindex(columns=columns).rename(columns=columns)


def fetch_team_stats(team_ids, seasons):
    rows = []

    for season in seasons:
        for team_id in team_ids:
            data = get_json(
                f"teams/{team_id}/stats",
                season=season-1,
                stats="season",
                group="hitting,pitching,fielding",
            )

            for group in data.get("stats", []):
                for split in group.get("splits", []):
                    rows.append(
                        {
                            "team_id": team_id,
                            "season": season,
                            "stat_group": group["group"]["displayName"],
                            **split.get("stat", {}),
                        }
                    )

    return make_dataframe(rows, STATS_COLUMNS)


def clean_dataframe(table, dataframe):
    for column in dataframe.columns.intersection(INTEGER_COLUMNS):
        dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce").astype(
            "Int64"
        )

    for column in dataframe.columns.intersection(DECIMAL_COLUMNS):
        dataframe[column] = pd.to_numeric(dataframe[column], errors="coerce")

    keys = TABLE_KEYS[table]
    return dataframe.dropna(subset=keys).drop_duplicates(subset=keys)


def fetch_dataframes(seasons):
    if isinstance(seasons, int):
        seasons = [seasons]

    games_json = []
    for season in seasons:
        schedule = get_json(
            "schedule",
            sportId=1,
            season=season,
            gameType="R",
            hydrate="linescore",
        )
        games_json.extend(
            game
            for date in schedule.get("dates", [])
            for game in date.get("games", [])
        )

    teams = pd.DataFrame(
        [
            {
                "team_id": game["teams"][side]["team"]["id"],
                "team_name": game["teams"][side]["team"]["name"],
            }
            for game in games_json
            for side in ("home", "away")
        ],
        columns=["team_id", "team_name"],
    )
    games = make_dataframe(games_json, GAME_COLUMNS)

    innings_json = [
        {"game_pk": game["gamePk"], **inning}
        for game in games_json
        for inning in game.get("linescore", {}).get("innings", [])
    ]
    innings = make_dataframe(innings_json, INNING_COLUMNS)

    team_ids = teams["team_id"].drop_duplicates().tolist() if not teams.empty else []
    print(f"Fetching season stats for {len(team_ids)} teams...")
    stats = fetch_team_stats(team_ids, seasons)

    dataframes = {
        "team": teams,
        "game": games,
        "inning": innings,
        "team_season_stats": stats,
    }
    return {
        table: clean_dataframe(table, dataframe)
        for table, dataframe in dataframes.items()
    }


def database_value(value):
    if pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


def insert_dataframe(connection, table, dataframe):
    if dataframe.empty:
        print(f"Loaded 0 rows into {table}.")
        return

    columns = dataframe.columns.tolist()
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES %s"
    rows = [
        tuple(database_value(value) for value in row)
        for row in dataframe.itertuples(index=False, name=None)
    ]

    with connection.cursor() as cursor:
        execute_values(cursor, query, rows, page_size=1000)

    print(f"Loaded {len(dataframe)} rows into {table}.")


def load_all_mlb_data():
    dataframes = fetch_dataframes(SEASONS)

    connection = getConnection()
    try:
        with connection:
            for table, dataframe in dataframes.items():
                insert_dataframe(connection, table, dataframe)
    finally:
        connection.close()


if __name__ == "__main__":
    load_all_mlb_data()
