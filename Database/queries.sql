-- SELECT #1: Game results for one day, with team names
SELECT g.game_pk, g.official_date, ht.team_name  AS home_team, g.home_score, at.team_name  AS away_team, g.away_score, g.venue_name, g.status
FROM   game g
JOIN   team ht ON ht.team_id = g.home_team_id
JOIN   team at ON at.team_id = g.away_team_id
WHERE  g.official_date = '2023-03-30'
ORDER  BY g.game_date;

-- SELECT #2: Regular-season standings
SELECT t.team_name, COUNT(*) AS games_played, COUNT(*) FILTER (
    WHERE (g.home_team_id = t.team_id AND g.home_winner) OR (g.away_team_id = t.team_id AND g.away_winner)
) AS wins, COUNT(*) - COUNT(*) FILTER (
    WHERE (g.home_team_id = t.team_id AND g.home_winner) OR (g.away_team_id = t.team_id AND g.away_winner)
) AS losses, ROUND(COUNT(*) FILTER (
    WHERE (g.home_team_id = t.team_id AND g.home_winner) OR (g.away_team_id = t.team_id AND g.away_winner))::numeric / COUNT(*), 3
) AS win_pct
FROM   team t
JOIN   game g ON t.team_id IN (g.home_team_id, g.away_team_id)
WHERE  g.season = 2023 AND  g.game_type = 'R' AND  g.status = 'Final'
GROUP  BY t.team_id, t.team_name
ORDER  BY win_pct DESC

-- ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- RUN THE BELOW QUERIES IN ORDER TO AVOID FAKE OR INCOMPLETE DATA FROM BEING LEFT IN THE DATABASE
-- ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

-- INSERT: Add a newly scheduled game
-- FYI: Scores and winner flags are NULL until the game finishes. (147 = New York Yankees, 111 = Boston Red Sox)
INSERT INTO game (game_pk, season, game_date, official_date, game_type, status, home_team_id, away_team_id, scheduled_innings, venue_name)
VALUES (999001, 2024, '2024-04-01 23:05:00+00', '2024-04-01', 'R', 'Scheduled', 147, 111, 9, 'Yankee Stadium');

-- Verifying the insert worked as expected
SELECT game_pk, official_date, status, home_team_id, away_team_id, home_score, away_score
FROM   game
WHERE  game_pk = 999001;

-- UPDATE: Record the final result of the game above
UPDATE game
SET    status         = 'Final',
       home_score     = 5,
       away_score     = 3,
       home_winner    = TRUE,
       away_winner    = FALSE,
       current_inning = 9
WHERE  game_pk = 999001;

-- Verifying the update worked as expected
SELECT game_pk, status, home_score, away_score, home_winner, away_winner
FROM   game
WHERE  game_pk = 999001;

-- DELETE: Remove the above game since it is not a real game
DELETE FROM game
WHERE  game_pk = 999001;

-- Verify the delete worked as expected (should return 0 rows)
SELECT game_pk
FROM   game
WHERE  game_pk = 999001;
