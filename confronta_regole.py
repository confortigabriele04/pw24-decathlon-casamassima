"""Confronto tra selezione del metodo su MAE settimanale e su MAE cumulato."""

from math import ceil
from statistics import mean

from genera_domanda import ARTICLES, generate_rows
from previsioni import METHODS, TRAIN_WEEKS, metrics, write_csv
from scorte import LEAD_TIMES, SERVICE_LEVEL
from verifica_lead_time import cumulative_errors

SCENARIOS = (
    ("base", 0.0, 0.0, 1.0),
    ("variabilita_2x", 0.0, 0.0, 2.0),
    ("stagionalita_10", 0.0, 10.0, 1.0),
)


def scenario_series(trend, seasonality, variability):
    series = {article: [] for article in ARTICLES}
    for _, article, quantity in generate_rows(trend, seasonality, variability):
        series[article].append(quantity)
    return series


def evaluate_rule(cum_errors, chosen, horizon, split):
    calibration = [e for origin, e in cum_errors[chosen] if origin + horizon <= split]
    ordered = sorted(calibration)
    safety = max(0, ceil(ordered[ceil(SERVICE_LEVEL * len(ordered)) - 1]))
    test = [e for origin, e in cum_errors[chosen] if origin >= split]
    covered = sum(error <= safety for error in test)
    avg_deficit = mean(max(0.0, error - safety) for error in test)
    return len(ordered), len(test), safety, covered, covered / len(test), avg_deficit


def main():
    split = TRAIN_WEEKS + 26
    rows = []
    for scenario_name, trend, seasonality, variability in SCENARIOS:
        series = scenario_series(trend, seasonality, variability)
        for article, values in series.items():
            weekly_errors = {
                method: cumulative_errors(values, method, 1) for method in METHODS
            }
            weekly_cal = {
                method: [e for origin, e in pairs if origin + 1 <= split]
                for method, pairs in weekly_errors.items()
            }
            best_weekly = min(METHODS, key=lambda m: metrics(weekly_cal[m]))

            for horizon in LEAD_TIMES:
                cum_errors = {
                    method: cumulative_errors(values, method, horizon)
                    for method in METHODS
                }
                cum_cal = {
                    method: [e for origin, e in pairs if origin + horizon <= split]
                    for method, pairs in cum_errors.items()
                }
                best_cum = min(METHODS, key=lambda m: metrics(cum_cal[m]))

                for rule_name, chosen in (
                    ("mae_settimanale", best_weekly),
                    ("mae_cumulato", best_cum),
                ):
                    n_cal, n_test, safety, covered, rate, avg_deficit = evaluate_rule(
                        cum_errors, chosen, horizon, split
                    )
                    rows.append(
                        (
                            scenario_name,
                            article,
                            horizon,
                            rule_name,
                            chosen,
                            n_cal,
                            n_test,
                            safety,
                            covered,
                            round(rate, 4),
                            round(avg_deficit, 4),
                        )
                    )

    write_csv(
        "confronto_regole.csv",
        (
            "scenario",
            "articolo",
            "settimane",
            "regola",
            "metodo",
            "finestre_calibrazione",
            "finestre_verifica",
            "riserva",
            "finestre_coperte",
            "quota_coperta",
            "deficit_medio",
        ),
        rows,
    )


if __name__ == "__main__":
    main()
