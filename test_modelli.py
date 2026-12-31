"""Verifiche riproducibili del PW 24 con la sola libreria standard."""

import csv
import math
import unittest

from genera_domanda import ARTICLES, WEEKS, generate_rows
from previsioni import METHODS, ROOT, TRAIN_WEEKS, backtest, forecast, load_series
from scorte import LEAD_TIMES, SERVICE_LEVEL, estimate_stocks, safety_stock
from verifica_lead_time import cumulative_errors


class TestPrevisioni(unittest.TestCase):
    def test_media_mobile_ultime_quattro(self):
        self.assertEqual(forecast("media_mobile", [2, 4, 6, 8], 3), [5] * 3)
        self.assertEqual(forecast("media_mobile", [99, 2, 4, 6, 8], 1), [5])

    def test_regressione_lineare(self):
        self.assertEqual(forecast("regressione", [2, 5, 8, 11], 3), [14, 17, 20])

    def test_ciclo_stagionale(self):
        ciclo = list(range(52))
        self.assertEqual(forecast("stagionale", ciclo, 54), ciclo + [0, 1])

    def test_holt_winters_trend_e_stagionalita(self):
        serie = [
            20.0 + 0.5 * t + 6.0 * math.cos(2 * math.pi * t / 52)
            for t in range(156)
        ]
        previste = forecast("holt_winters", serie, 4)
        attese = [
            20.0 + 0.5 * t + 6.0 * math.cos(2 * math.pi * t / 52)
            for t in range(156, 160)
        ]
        for p, a in zip(previste, attese):
            self.assertAlmostEqual(p, a, places=6)

    def test_assenza_di_dati_futuri(self):
        valori = list(range(WEEKS))
        for metodo in METHODS:
            for origine, previsione in backtest(valori, metodo, 4):
                with self.subTest(metodo=metodo, origine=origine):
                    alterati = valori[:origine] + [9999] * (WEEKS - origine)
                    confronto = dict(backtest(alterati, metodo, 4))[origine]
                    self.assertEqual(previsione, confronto)
                    self.assertEqual(previsione, forecast(metodo, valori[:origine], 4))


class TestScorte(unittest.TestCase):
    def test_domanda_costante(self):
        valori = [12] * WEEKS
        for metodo in METHODS:
            for durata in LEAD_TIMES:
                with self.subTest(metodo=metodo, durata=durata):
                    n = WEEKS - TRAIN_WEEKS - durata + 1
                    errori = cumulative_errors(valori, metodo, durata)
                    self.assertEqual([e for _, e in errori], [0] * n)
                    self.assertEqual(safety_stock(valori, metodo, durata, SERVICE_LEVEL), (0, n))

    def test_scenario_neutro(self):
        date, serie = load_series()
        attesi = {(d.isoformat(), a): q for a in ARTICLES for d, q in zip(date, serie[a])}
        self.assertEqual({(d, a): q for d, a, q in generate_rows()}, attesi)

    def test_scenari_esportati(self):
        _, serie = load_series()
        with (ROOT / "scorte_scenari.csv").open(encoding="utf-8", newline="") as file:
            righe = list(csv.DictReader(file))
        self.assertEqual(len(righe), 12)
        dati = {(r["articolo"], int(r["lead_time_settimane"])): r for r in righe}
        for articolo in ARTICLES:
            transito = []
            for durata in LEAD_TIMES:
                r = dati[articolo, durata]
                valori = estimate_stocks(articolo, serie[articolo], r["metodo"], durata)
                campi = ("ciclica_media_teorica", "sicurezza_obiettivo",
                         "anticipo_inizio_picco", "pipeline_stimata", "finestre_backtest")
                self.assertEqual(valori, tuple(float(r[k]) for k in campi))
                self.assertEqual(valori[-1], 53 - durata)
                transito.append(valori[3])
            self.assertLess(transito[0], transito[1])
            self.assertLess(transito[1], transito[2])


if __name__ == "__main__":
    unittest.main()
