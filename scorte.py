"""Stime di scorta per il caso simulato Decathlon Casamassima."""

import csv
from itertools import accumulate
from math import ceil

from previsioni import ROOT, backtest, forecast, load_series, write_csv

LEAD_TIMES = (1, 2, 4)
SERVICE_LEVEL = 0.95
LOTS = {"BORRACCIA": 80, "ELASTICO": 100, "SLITTINO": 40, "CAMERA_ARIA": 30}
WINTER_WEEKS = 8
SLED_WEEKLY_CAPACITY = 24


def safety_stock(values, method, lead_time, service_level):
    errors = sorted(
        sum(values[origin:origin + lead_time]) - sum(predicted)
        for origin, predicted in backtest(values, method, lead_time)
    )
    rank = ceil(service_level * len(errors))
    return max(0, ceil(errors[rank - 1])), len(errors)


def estimate_stocks(
    article,
    values,
    method,
    lead_time,
    service_level=SERVICE_LEVEL,
    sled_weekly_capacity=SLED_WEEKLY_CAPACITY,
):
    predicted = forecast(method, values, max(lead_time, WINTER_WEEKS))
    safety, samples = safety_stock(values, method, lead_time, service_level)
    anticipation = 0
    if article == "SLITTINO":
        gaps = accumulate(
            demand - sled_weekly_capacity for demand in predicted[:WINTER_WEEKS]
        )
        anticipation = max(0, ceil(max(gaps)))
    return (
        LOTS[article] / 2,
        safety,
        anticipation,
        round(sum(predicted[:lead_time]), 2),
        samples,
    )


def main():
    _, series = load_series()
    with (ROOT / "metriche.csv").open(encoding="utf-8", newline="") as source:
        selected = {
            row["articolo"]: row["metodo"]
            for row in csv.DictReader(source)
            if row["selezionato"] == "1"
        }
    rows = [
        (article, selected[article], lead_time,
         *estimate_stocks(article, values, selected[article], lead_time))
        for article, values in series.items()
        for lead_time in LEAD_TIMES
    ]
    write_csv(
        "scorte_scenari.csv",
        ("articolo", "metodo", "lead_time_settimane", "ciclica_media_teorica",
         "sicurezza_obiettivo", "anticipo_inizio_picco", "pipeline_stimata",
         "finestre_backtest"),
        rows,
    )


if __name__ == "__main__":
    main()
