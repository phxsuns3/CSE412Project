import math
from typing import Literal

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from scipy.stats import poisson

from Database.InitializeDB import executeQuery


router = APIRouter()


class PredictionRequest(BaseModel):
    home_team_id: int = Field(gt=0)
    away_team_id: int = Field(gt=0)
    market: Literal['total_runs', 'team_runs', 'team_hits', 'team_errors',
                    'moneyline', 'extra_innings'] = 'total_runs'
    side: Literal['home', 'away'] = 'home'
    line: float | None = Field(default=None, ge=0, le=10000, allow_inf_nan=False)
    direction: Literal['over', 'under', 'yes', 'no'] | None = None
    sportsbook_odds: int | None = Field(default=None, ge=-10000, le=10000)
    seasons: int = Field(default=3, ge=1, le=3)
    recent_games: int | None = Field(default=None, ge=1, le=1000)

# combine innings into individual games
def load_games(home_team_id, away_team_id, seasons):
    return executeQuery("""
        WITH recent_seasons AS (
            SELECT DISTINCT season FROM game
            WHERE game_type = 'R' AND status IN ('Final', 'Completed Early')
            ORDER BY season DESC LIMIT %s
        )
        SELECT g.game_pk, g.home_team_id, g.away_team_id,
               g.home_score, g.away_score, g.scheduled_innings,
               COALESCE(g.current_inning, MAX(i.inning_num)) AS current_inning,
               SUM(i.home_hits) AS home_hits, SUM(i.away_hits) AS away_hits,
               SUM(i.home_errors) AS home_errors, SUM(i.away_errors) AS away_errors
        FROM game g
        LEFT JOIN inning i ON i.game_pk = g.game_pk
        WHERE g.season IN (SELECT season FROM recent_seasons)
          AND g.game_type = 'R' AND g.status IN ('Final', 'Completed Early')
          AND g.home_score IS NOT NULL AND g.away_score IS NOT NULL
          AND (g.home_team_id IN (%s, %s) OR g.away_team_id IN (%s, %s))
        GROUP BY g.game_pk
        ORDER BY g.game_date DESC, g.game_pk DESC
    """, (seasons, home_team_id, away_team_id, home_team_id, away_team_id))


def fair_odds(probability):
    if not 0 < probability < 1:
        return None
    odds = (-100 * probability / (1 - probability) if probability >= 0.5
            else 100 * (1 - probability) / probability)
    return round(odds) if math.isfinite(odds) else None

# exclude pushes when calculating odds
def outcome(probability, push=0.0):
    probability = float(np.clip(probability, 0, 1))
    non_push = 1 - push
    conditional = float(np.clip(probability / non_push, 0, 1)) if non_push > 0 else 0
    odds = fair_odds(conditional)
    return {'probability': probability, 'fair_odds': odds,
            'fair_odds_display': f'{odds:+d}' if odds is not None else None}


def compare_odds(result, sportsbook_odds):
    if sportsbook_odds is None:
        return result
    if abs(sportsbook_odds) < 100:
        raise ValueError('American odds must be at least +100 or at most -100')
    selection = result.get('selection')
    if selection not in result['outcomes']:
        raise ValueError('Choose an outcome before comparing sportsbook odds')

    selected = result['outcomes'][selection]
    win = selected['probability']
    push = result.get('push_probability', 0.0)
    loss = max(0.0, 1 - win - push)
    payout = sportsbook_odds if sportsbook_odds > 0 else 10000 / abs(sportsbook_odds)
    break_even = 100 / (100 + payout)
    model_probability = win / (1 - push) if push < 1 else None
    profit = win * payout - loss * 100

    if model_probability is None:
        recommendation = 'no_action'
    elif profit > 0.5:
        recommendation = 'favorable'
    elif profit < -0.5:
        recommendation = 'unfavorable'
    else:
        recommendation = 'approximately_fair'

    result['comparison'] = {
        'selection': selection,
        'sportsbook_odds': sportsbook_odds,
        'sportsbook_odds_display': f'{sportsbook_odds:+d}',
        'fair_odds': selected['fair_odds'],
        'fair_odds_display': selected['fair_odds_display'],
        'break_even_probability': break_even,
        'model_probability': model_probability,
        'edge_percentage_points': (round(100 * (model_probability - break_even), 2)
                                   if model_probability is not None else None),
        'expected_profit_per_100': round(profit, 2),
        'recommendation': recommendation,
    }
    return result


def team_games(games, team_id, limit):
    rows = [g for g in games if team_id in (g['home_team_id'], g['away_team_id'])]
    return rows[:limit] if limit else rows


def team_average(games, team_id, field, allowed=False):
    values = []
    for game in games:
        is_home = game['home_team_id'] == team_id
        side = 'home' if is_home != allowed else 'away'
        value = game[f'{side}_{field}']
        if value is not None:
            values.append(value)
    if not values:
        raise ValueError('Not enough historical data for the requested market')
    return float(np.mean(values))


def matchup_rates(home, away, home_id, away_id, field):
    home_rate = (team_average(home, home_id, field) +
                 team_average(away, away_id, field, allowed=True)) / 2
    away_rate = (team_average(away, away_id, field) +
                 team_average(home, home_id, field, allowed=True)) / 2
    return home_rate, away_rate


def count_outcomes(mean, line):
    over = float(poisson.sf(math.floor(line), mean))
    under = float(poisson.cdf(math.ceil(line) - 1, mean))
    push = float(poisson.pmf(int(line), mean)) if line.is_integer() else 0.0
    return {'over': outcome(over, push), 'under': outcome(under, push)}, push

# split the probability of a tie between both teams
def win_outcomes(home_rate, away_rate):
    upper = int(poisson.ppf(1 - 1e-12, home_rate))
    scores = np.arange(upper + 1)
    home_mass = poisson.pmf(scores, home_rate)
    home_win = float(np.sum(home_mass * poisson.cdf(scores - 1, away_rate)))
    tie = float(np.sum(home_mass * poisson.pmf(scores, away_rate)))
    home_win = float(np.clip(home_win + tie / 2, 0, 1))
    return {'home': outcome(home_win), 'away': outcome(1 - home_win)}


def predict_from_games(request, games):
    home_id, away_id = request.home_team_id, request.away_team_id
    if home_id == away_id:
        raise ValueError('Choose two different teams')
    home = team_games(games, home_id, request.recent_games)
    away = team_games(games, away_id, request.recent_games)
    if not home or not away:
        raise ValueError('No completed historical games for one or both teams')

    result = {'home_team_id': home_id, 'away_team_id': away_id,
              'market': request.market, 'side': request.side,
              'seasons': request.seasons,
              'home_games': len(home), 'away_games': len(away)}

    if request.market == 'extra_innings':
        unique = {g['game_pk']: g for g in home + away}
        extra = [g['current_inning'] > g['scheduled_innings'] for g in unique.values()
                 if g['current_inning'] is not None and g['scheduled_innings'] is not None]
        if not extra:
            raise ValueError('No historical inning counts available')
        probability = float(np.mean(extra))
        result.update(method='historical_frequency', sample_games=len(extra),
                      outcomes={'yes': outcome(probability), 'no': outcome(1 - probability)},
                      selection=request.direction)
        if request.direction not in (None, 'yes', 'no'):
            raise ValueError('Select yes or no for extra innings')
        return compare_odds(result, request.sportsbook_odds)

    if request.market == 'team_errors':
        # use errors committed rather than allowed
        home_rate = team_average(home, home_id, 'errors')
        away_rate = team_average(away, away_id, 'errors')
    else:
        field = 'hits' if request.market == 'team_hits' else 'score'
        home_rate, away_rate = matchup_rates(home, away, home_id, away_id, field)

    result.update(method='poisson', lambda_home=home_rate, lambda_away=away_rate)
    if request.market == 'moneyline':
        result['outcomes'] = win_outcomes(home_rate, away_rate)
        result['selection'] = request.side
        return compare_odds(result, request.sportsbook_odds)

    line = request.line
    if line is None:
        if request.market != 'total_runs':
            raise ValueError('A line is required for a team total')
        line = 8.5
    mean = (home_rate + away_rate if request.market == 'total_runs' else
            home_rate if request.side == 'home' else away_rate)
    outcomes, push = count_outcomes(mean, float(line))
    if request.direction not in (None, 'over', 'under'):
        raise ValueError('Select over or under for a total')
    result.update({'lambda': mean, 'line': line, 'outcomes': outcomes,
                   'push_probability': push, 'selection': request.direction})
    return compare_odds(result, request.sportsbook_odds)


@router.post('/predict')
def predict(request: PredictionRequest):
    if request.home_team_id == request.away_team_id:
        raise HTTPException(status_code=422, detail='Choose two different teams')
    games = load_games(request.home_team_id, request.away_team_id, request.seasons)
    try:
        return predict_from_games(request, games)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
