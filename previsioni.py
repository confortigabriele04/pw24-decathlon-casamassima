"""Confronto cronologico dei modelli sulle serie simulate del PW 24."""

import csv
from datetime import date, timedelta
from pathlib import Path
from statistics import linear_regression, mean
from math import sqrt

from genera_domanda import ARTICLES, START, WEEKS

ROOT = Path(__file__).resolve().parent
TRAIN_WEEKS = 156
MOVING_WINDOW = 4
SEASON = 52
FUTURE_WEEKS = 12
METHODS = ("media_mobile", "regressione", "stagionale", "holt_winters")
HW_GRID = (
    (alpha, beta, gamma)
    for alpha in (0.1, 0.2, 0.35)
    for beta in (0.01, 0.05, 0.15)
    for gamma in (0.1, 0.25, 0.4)
)
HW_PARAMS = tuple(HW_GRID)


def load_series():
    series = {article: {} for article in ARTICLES}
    with (ROOT / "domanda_simulata.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            day = date.fromisoformat(row["settimana"])
            article = row["articolo"]
            quantity = int(row["pezzi_richiesti"])
            if article not in series or day in series[article] or quantity < 0:
                raise ValueError(f"Riga non valida: {row}")
            series[article][day] = quantity
    weeks = [START + timedelta(weeks=index) for index in range(WEEKS)]
    for article, observations in series.items():
        if set(observations) != set(weeks):
            raise ValueError(f"Settimane mancanti o inattese: {article}")
    return weeks, {
        article: [observations[day] for day in weeks]
        for article, observations in series.items()
    }


def _holt_winters_run(history, horizon, alpha, beta, gamma):
    m = SEASON
    first_mean = mean(history[:m])
    trend = (
        sum(history[i + m] - history[i] for i in range(m)) / (m * m)
        if len(history) >= 2 * m
        else 0.0
    )
    half = (m - 1) / 2
    seasonals = [history[i] - (first_mean + trend * (i - half)) for i in range(m)]
    level = first_mean - trend * (half + 1)
    sse = 0.0
    for t, y in enumerate(history):
        s_prev = seasonals[t % m]
        pred = level + trend + s_prev
        if t >= m:
            err = y - pred
            sse += err * err
        new_level = alpha * (y - s_prev) + (1.0 - alpha) * (level + trend)
        new_trend = beta * (new_level - level) + (1.0 - beta) * trend
        seasonals[t % m] = gamma * (y - new_level) + (1.0 - gamma) * s_prev
        level, trend = new_level, new_trend
    n = len(history)
    preds = [
        max(0.0, level + (h + 1) * trend + seasonals[(n + h) % m])
        for h in range(horizon)
    ]
    return preds, sse


def forecast(method, history, horizon):
    if method == "media_mobile":
        level = mean(history[-MOVING_WINDOW:])
        return [level] * horizon
    if method == "regressione":
        slope, intercept = linear_regression(range(len(history)), history)
        return [
            max(0.0, intercept + slope * index)
            for index in range(len(history), len(history) + horizon)
        ]
    if method == "stagionale":
        last_season = history[-SEASON:]
        return [last_season[offset % SEASON] for offset in range(horizon)]
    if method == "holt_winters":
        if len(history) < SEASON:
            raise ValueError("Storico insufficiente per Holt-Winters")
        best_sse = float("inf")
        best_preds = None
        for alpha, beta, gamma in HW_PARAMS:
            preds, sse = _holt_winters_run(history, horizon, alpha, beta, gamma)
            if sse < best_sse:
                best_sse = sse
                best_preds = preds
        return best_preds
    raise ValueError(f"Metodo sconosciuto: {method}")


def backtest(values, method, horizon=1):
    for origin in range(TRAIN_WEEKS, len(values) - horizon + 1):
        predicted = forecast(method, values[:origin], horizon)
        yield origin, predicted


def metrics(errors):
    return mean(abs(error) for error in errors), sqrt(mean(error**2 for error in errors))


def write_csv(filename, header, rows):
    with (ROOT / filename).open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    weeks, series = load_series()
    summary, details, future = [], [], []
    for article, values in series.items():
        scores = {}
        for method in METHODS:
            errors = []
            for origin, (predicted,) in backtest(values, method):
                actual = values[origin]
                error = actual - predicted
                errors.append(error)
                details.append((weeks[origin], article, method, actual, predicted, error))
            scores[method] = metrics(errors)
        best = min(METHODS, key=lambda method: scores[method])
        summary.extend(
            (article, method, *scores[method], int(method == best)) for method in METHODS
        )
        for offset, predicted in enumerate(forecast(best, values, FUTURE_WEEKS), start=1):
            future.append((weeks[-1] + timedelta(weeks=offset), article, best, predicted))
    write_csv("metriche.csv", ("articolo", "metodo", "mae", "rmse", "selezionato"), summary)
    write_csv(
        "backtest.csv",
        ("settimana", "articolo", "metodo", "effettivo_simulato", "previsto", "errore"),
        details,
    )
    write_csv("previsioni_future.csv", ("settimana", "articolo", "metodo", "previsto"), future)


if __name__ == "__main__":
    main()
