"""Confronto sul fabbisogno cumulato e verifica separata della copertura."""
from math import ceil
from previsioni import METHODS, TRAIN_WEEKS, backtest, load_series, metrics, write_csv
from scorte import LEAD_TIMES, SERVICE_LEVEL


def cumulative_errors(values, method, horizon):
    return [
        (origin, sum(values[origin:origin + horizon]) - sum(prediction))
        for origin, prediction in backtest(values, method, horizon)
    ]


def main():
    _, series = load_series()
    results, coverage = [], []
    split = TRAIN_WEEKS + 26
    for article, values in series.items():
        for horizon in LEAD_TIMES:
            errors = {method: cumulative_errors(values, method, horizon) for method in METHODS}
            scores = {method: metrics([e for _, e in pairs]) for method, pairs in errors.items()}
            best = min(METHODS, key=scores.get)
            for method, pairs in errors.items():
                results.append((article, horizon, method, len(pairs), *scores[method], int(method == best)))

            calibration = {
                method: [e for origin, e in pairs if origin + horizon <= split]
                for method, pairs in errors.items()
            }
            chosen = min(METHODS, key=lambda method: metrics(calibration[method]))
            ordered = sorted(calibration[chosen])
            safety = max(0, ceil(ordered[ceil(SERVICE_LEVEL * len(ordered)) - 1]))
            test = [e for origin, e in errors[chosen] if origin >= split]
            covered = sum(error <= safety for error in test)
            coverage.append((article, horizon, chosen, len(ordered), len(test), safety, covered, covered / len(test)))

    write_csv("metriche_lead_time.csv",
              ("articolo", "settimane", "metodo", "finestre", "mae", "rmse", "selezionato"), results)
    write_csv("copertura_riserva.csv",
              ("articolo", "settimane", "metodo", "finestre_calibrazione", "finestre_verifica",
               "scorta_sicurezza", "finestre_coperte", "quota_coperta"), coverage)


if __name__ == "__main__":
    main()
