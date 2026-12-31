import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

START = date(2022, 1, 3)
WEEKS = 208
SEED = 2401
ARTICLES = ("BORRACCIA", "ELASTICO", "SLITTINO", "CAMERA_ARIA")


def generate_rows(trend=0.0, seasonality=0.0, variability=1.0):
    for index, article in enumerate(ARTICLES):
        rng = random.Random(SEED + index)
        for week in range(WEEKS):
            monday = START + timedelta(weeks=week)
            if article == "BORRACCIA":
                demand = rng.gauss(45, 4 * variability)
            elif article == "ELASTICO":
                demand = rng.gauss(15 + 0.18 * week, 4 * variability)
            elif article == "SLITTINO":
                winter = (1 + math.cos(2 * math.pi * week / 52)) / 2
                demand = rng.gauss(1 + 33 * winter**8, 2 * variability)
            else:
                demand = rng.gauss(10, 4 * variability)
                if rng.random() < 0.15:
                    demand += rng.randint(15, 40) * variability
            demand += trend * week + seasonality * math.cos(2 * math.pi * week / 52)
            yield monday.isoformat(), article, max(0, round(demand))


def main():
    rows = list(generate_rows())
    expected = {
        ((START + timedelta(weeks=week)).isoformat(), article)
        for article in ARTICLES
        for week in range(WEEKS)
    }
    assert len(rows) == len(expected)
    assert {(day, article) for day, article, _ in rows} == expected
    assert all(isinstance(quantity, int) and quantity >= 0 for _, _, quantity in rows)
    assert rows == list(generate_rows())
    with Path(__file__).with_name("domanda_simulata.csv").open(
        "w", encoding="utf-8", newline=""
    ) as output:
        writer = csv.writer(output)
        writer.writerow(("settimana", "articolo", "pezzi_richiesti"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
