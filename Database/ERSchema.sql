DROP TABLE IF EXISTS team_season_stats CASCADE;
DROP TABLE IF EXISTS inning CASCADE;
DROP TABLE IF EXISTS game CASCADE;
DROP TABLE IF EXISTS team CASCADE;
DROP TABLE IF EXISTS bet CASCADE;

CREATE TABLE bet (
    id SERIAL PRIMARY KEY,
    sportsbook VARCHAR NOT NULL,
    odds INT NOT NULL,
    CONSTRAINT chk_moneyline_odds
        CHECK (
            (Odds >= 100 AND Odds <= 10000)OR (Odds <= -100 AND Odds >= -10000)
        )
);

-- Strong entity: Team
CREATE TABLE team (
    team_id    INTEGER      PRIMARY KEY,
    team_name  VARCHAR(100) NOT NULL UNIQUE
);

-- Strong entity: Game
CREATE TABLE game (
    game_pk           INTEGER      PRIMARY KEY,
    season            SMALLINT     NOT NULL,
    game_date         TIMESTAMPTZ  NOT NULL,
    official_date     DATE         NOT NULL,
    game_type         VARCHAR(5)   NOT NULL,
    status            VARCHAR(50)  NOT NULL,
    home_team_id      INTEGER      NOT NULL REFERENCES team(team_id),
    away_team_id      INTEGER      NOT NULL REFERENCES team(team_id),
    home_score        SMALLINT     CHECK (home_score >= 0),
    away_score        SMALLINT     CHECK (away_score >= 0),
    home_winner       BOOLEAN,
    away_winner       BOOLEAN,
    scheduled_innings SMALLINT     CHECK (scheduled_innings > 0),
    current_inning    SMALLINT     CHECK (current_inning >= 0),
    venue_name        VARCHAR(150),
    CONSTRAINT chk_game_distinct_teams CHECK (home_team_id <> away_team_id)
);

-- indexes to quicken the time queries take 
CREATE INDEX idx_game_home_team ON game(home_team_id);
CREATE INDEX idx_game_away_team ON game(away_team_id);

-- Weak entity: Inning (identified by Game via has_inning)
CREATE TABLE inning (
    game_pk                INTEGER     NOT NULL REFERENCES game(game_pk) ON DELETE CASCADE,
    inning_num             SMALLINT    NOT NULL CHECK (inning_num > 0),
    ordinal_num            VARCHAR(10) NOT NULL,
    home_runs              SMALLINT    CHECK (home_runs >= 0),
    home_hits              SMALLINT    CHECK (home_hits >= 0),
    home_errors            SMALLINT    CHECK (home_errors >= 0),
    home_left_on_base      SMALLINT    CHECK (home_left_on_base >= 0),
    away_runs              SMALLINT    CHECK (away_runs >= 0),
    away_hits              SMALLINT    CHECK (away_hits >= 0),
    away_errors            SMALLINT    CHECK (away_errors >= 0),
    away_left_on_base      SMALLINT    CHECK (away_left_on_base >= 0),
    PRIMARY KEY (game_pk, inning_num)
);

-- Weak entity: Team_Season_Stats (identified by Team via records)
CREATE TABLE team_season_stats (
    team_id                  INTEGER     NOT NULL REFERENCES team(team_id) ON DELETE CASCADE,
    season                   SMALLINT    NOT NULL,
    stat_group               VARCHAR(20) NOT NULL,
    games_played             SMALLINT    CHECK (games_played >= 0),
    runs                     INTEGER     CHECK (runs >= 0),
    doubles                  INTEGER     CHECK (doubles >= 0),
    triples                  INTEGER     CHECK (triples >= 0),
    home_runs                INTEGER     CHECK (home_runs >= 0),
    ground_outs              INTEGER     CHECK (ground_outs >= 0),
    air_outs                 INTEGER     CHECK (air_outs >= 0),
    throwing_errors          INTEGER     CHECK (throwing_errors >= 0),
    triple_plays             INTEGER     CHECK (triple_plays >= 0),
    double_plays             INTEGER     CHECK (double_plays >= 0),
    passed_ball              INTEGER     CHECK (passed_ball >= 0),
    games                    SMALLINT    CHECK (games >= 0),
    innings                  NUMERIC(8,1) CHECK (innings >= 0),
    chances                  INTEGER     CHECK (chances >= 0),
    fielding                 NUMERIC(5,4) CHECK (fielding BETWEEN 0 AND 1),
    range_factor_per_game    NUMERIC(6,2) CHECK (range_factor_per_game >= 0),
    range_factor_per_9_inn   NUMERIC(6,2) CHECK (range_factor_per_9_inn >= 0),
    PRIMARY KEY (team_id, season, stat_group)
);
