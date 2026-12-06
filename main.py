"""Rank under-visited games by their chance of a near-term breakout.

Each snapshot in the input directory is scored independently.  A robust
Theil-Sen trend is fitted to each eligible game's recent daily visits so a
single spike cannot masquerade as sustained growth.  The fitted level is
then projected over the following 30 days, with longer sessions allowing
growth to persist for longer.  Snapshots whose established games are
collectively drifting downward are treated as weeks with no breakout.
"""

import json
import math
import os
import statistics
from pathlib import Path

ELIGIBLE_VISIT_LIMIT = 25_000
PREDICTED_FINAL_THRESHOLD = 90_000
MAX_PICKS = 10
PROJECTION_DAYS = 30
DAILY_LEVEL_CAP = 30_000
ESTABLISHED_DRIFT_THRESHOLD = 0.93


def as_number(value, default=0.0):
    """Return value as a float, using default for missing/invalid data."""
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def daily_visits(game):
    """Return a game's daily visits as a list of non-negative floats."""
    raw = game.get("daily_visits")
    if not isinstance(raw, list):
        return []
    return [max(0.0, as_number(value)) for value in raw]


def active_days(game):
    """Trim pre-release zeroes from the daily-visit history."""
    daily = daily_visits(game)
    if not daily:
        return []

    age = int(as_number(game.get("days_since_release"), 99))
    if age < len(daily):
        active = daily[max(0, len(daily) - age):]
        return active or daily
    return daily


def robust_trend(active):
    """Fit log visits with a Theil-Sen slope and median intercept."""
    points = [
        (index, math.log(value + 1.0))
        for index, value in enumerate(active)
        if value > 0
    ]
    if len(points) < 2:
        return 0.0, (active[-1] if active else 0.0)

    slopes = [
        (points[j][1] - points[i][1]) / (points[j][0] - points[i][0])
        for i in range(len(points))
        for j in range(i + 1, len(points))
    ]
    slope = statistics.median(slopes)
    intercept = statistics.median(y - slope * x for x, y in points)
    fitted_last = math.exp(intercept + slope * points[-1][0]) - 1.0
    return slope, max(0.0, fitted_last)


def predict_final(game):
    """Project total visits 30 days after the snapshot."""
    visits = as_number(game.get("visits"))
    favorites = as_number(game.get("favorites"))
    favorite_ratio = favorites / visits if visits else 0.0
    session = as_number(game.get("avg_session_min"))

    active = active_days(game)
    slope, base = robust_trend(active)
    growth = slope

    if len(active) <= 2:
        if session >= 12 and favorite_ratio >= 0.06:
            growth = 0.08
        else:
            growth = max(slope, 0.02)
        base = sum(active[-3:]) / len(active[-3:]) if active else 0.0

    growth = max(-0.05, min(0.2, growth))
    duration = max(3.0, min(30.0, 4.0 + 0.4 * session))

    projected = 0.0
    level = base
    for day in range(1, PROJECTION_DAYS + 1):
        if day <= duration:
            level = base * math.exp(growth * day)
        projected += min(level, DAILY_LEVEL_CAP)

    return visits + projected


def snapshot_games(snapshot):
    if not isinstance(snapshot, dict):
        return []
    games = snapshot.get("games")
    if not isinstance(games, list):
        return []
    return [game for game in games if isinstance(game, dict)]


def established_drift(snapshot):
    """Compare established games' recent daily visits with their earliest."""
    histories = [
        daily_visits(game)
        for game in snapshot_games(snapshot)
        if as_number(game.get("visits")) >= ELIGIBLE_VISIT_LIMIT
    ]
    histories = [history for history in histories if history]
    if not histories:
        return 1.0

    # Align histories by their most recent day when lengths differ.
    length = min(len(history) for history in histories)
    totals = [
        sum(history[-length + index] for history in histories)
        for index in range(length)
    ]
    window = min(3, length)
    first = sum(totals[:window]) / window
    if not first:
        return 1.0
    return (sum(totals[-window:]) / window) / first


def rank_games(snapshot):
    """Return up to ten eligible game ids, likeliest breakout first."""
    if established_drift(snapshot) < ESTABLISHED_DRIFT_THRESHOLD:
        return []

    scored = [
        (predict_final(game), game["id"])
        for game in snapshot_games(snapshot)
        if isinstance(game.get("id"), str)
        and game["id"]
        and as_number(game.get("visits")) < ELIGIBLE_VISIT_LIMIT
    ]
    scored.sort(key=lambda item: -item[0])

    picks = []
    seen = set()
    for prediction, game_id in scored:
        if prediction < PREDICTED_FINAL_THRESHOLD or game_id in seen:
            continue
        picks.append(game_id)
        seen.add(game_id)
        if len(picks) == MAX_PICKS:
            break
    return picks


def process_file(input_path, output_path):
    try:
        snapshot = json.loads(input_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        ranked = []
    else:
        ranked = rank_games(snapshot)

    answer = json.dumps({"ranked": ranked}, separators=(",", ":"))
    output_path.write_text(answer + "\n", encoding="utf-8")


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_dir.is_dir():
        return

    for input_path in sorted(input_dir.glob("*.in")):
        if input_path.is_file():
            output_path = output_dir / (input_path.name[:-3] + ".out")
            process_file(input_path, output_path)


if __name__ == "__main__":
    main()
