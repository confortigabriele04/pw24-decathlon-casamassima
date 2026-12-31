"""Interfaccia per il confronto degli scenari di domanda e scorte."""

from datetime import timedelta

import pandas as pd
import streamlit as st

from genera_domanda import generate_rows
from previsioni import METHODS, backtest, forecast, load_series, metrics
from scorte import estimate_stocks
from verifica_lead_time import cumulative_errors

ARTICLES = {
    "BORRACCIA": "Borraccia 100 · 500 ml",
    "ELASTICO": "Elastico DOMYOS · 15 kg",
    "SLITTINO": "Slittino WEDZE · 900 PUMPSLIDE",
    "CAMERA_ARIA": "Camera d’aria · 700×23/32",
}
METHOD_LABELS = {
    "media_mobile": "Media mobile",
    "regressione": "Regressione lineare",
    "stagionale": "Previsione stagionale",
}
STOCK_LABELS = ("Ciclica media", "Sicurezza", "Anticipata", "In transito")
BASE = "Base"
SCENARIO = "Modificato"


def evaluate(values):
    return {
        method: metrics([
            values[origin] - predicted[0]
            for origin, predicted in backtest(values, method)
        ])
        for method in METHODS
    }


def main():
    st.set_page_config(page_title="PW 24 · Domanda e scorte", layout="wide")
    st.title("Domanda e scorte")
    st.caption("PW 24 · Decathlon Casamassima · Caso didattico con dati simulati")
    with st.sidebar:
        st.header("Scenario modificato")
        article = st.selectbox("Articolo", ARTICLES, format_func=ARTICLES.get)
        trend = st.slider("Trend aggiuntivo (pezzi per settimana)", -0.20, 0.30, 0.0, 0.01)
        seasonality = st.slider("Ampiezza stagionale aggiuntiva (pezzi)", 0, 30, 0)
        variability = st.slider("Moltiplicatore della variabilità", 0.0, 3.0, 1.0, 0.1)
        lead = st.slider("Tempo di rifornimento (settimane)", 1, 8, 2)
        st.caption("Il tempo di rifornimento modifica la copertura, mentre gli altri controlli modificano la domanda simulata.")

    weeks, series = load_series()
    modified = [
        quantity for _, code, quantity in generate_rows(trend, seasonality, variability)
        if code == article
    ]
    scenarios = {BASE: (series[article], 2), SCENARIO: (modified, lead)}
    historical = pd.DataFrame({label: values for label, (values, _) in scenarios.items()}, index=pd.to_datetime(weeks))
    historical.index.name = "Settimana"
    future_dates = [weeks[-1] + timedelta(weeks=offset) for offset in range(1, 13)]
    future = pd.DataFrame(index=pd.to_datetime(future_dates))
    future.index.name = "Settimana"
    scores, cumulative_scores, stocks = [], [], {}
    for label, (values, duration) in scenarios.items():
        accuracy = evaluate(values)
        selected = min(METHODS, key=accuracy.get)
        future[label] = forecast(selected, values, len(future_dates))
        stocks[label] = estimate_stocks(article, values, selected, duration)[:4]
        for method, (mae, rmse) in accuracy.items():
            scores.append({
                "Scenario": label, "Metodo": METHOD_LABELS[method],
                "MAE": round(mae, 2), "RMSE": round(rmse, 2),
                "Scelto": "Sì" if method == selected else "",
            })

        cumulative = {}
        for method in METHODS:
            errors = cumulative_errors(values, method, lead)
            cumulative[method] = metrics([error for _, error in errors])
        best_cumulative = min(METHODS, key=cumulative.get)
        for method, (mae, rmse) in cumulative.items():
            cumulative_scores.append({
                "Scenario": label, "Metodo": METHOD_LABELS[method],
                "MAE": round(mae, 2), "RMSE": round(rmse, 2),
                "MAE più basso": "Sì" if method == best_cumulative else "",
            })

    st.subheader(ARTICLES[article])
    history_tab, accuracy_tab, stock_tab = st.tabs(
        ["Domanda e previsioni", "Accuratezza", "Scorte"]
    )
    with history_tab:
        st.markdown("**Storico simulato · pezzi richiesti a settimana**")
        st.line_chart(historical)
        st.markdown("**Previsioni · 12 settimane dopo lo storico**")
        st.line_chart(future)
    with accuracy_tab:
        st.caption("Verifica cronologica a un passo sulle ultime 52 settimane. Selezione per MAE, con RMSE come criterio di spareggio.")
        st.dataframe(pd.DataFrame(scores), hide_index=True)
        st.markdown(f"**Domanda cumulata su {lead} settimane**")
        st.caption(
            "MAE e RMSE in pezzi per finestra. I due scenari sono valutati "
            "sullo stesso orizzonte, impostato dal controllo del rifornimento. "
            "Le stime di scorta continuano a usare il metodo selezionato a un passo."
        )
        st.dataframe(pd.DataFrame(cumulative_scores), hide_index=True)
    with stock_tab:
        st.caption(f"Tempo di rifornimento · Base 2 settimane · Modificato {lead} sett.")
        comparison = pd.DataFrame(stocks, index=STOCK_LABELS)
        comparison.index.name = "Componente"
        st.bar_chart(comparison, stack=False)
        st.dataframe(comparison)
        st.caption("Valori in pezzi. La pipeline rappresenta merce in transito. Le quattro componenti si leggono separatamente.")


if __name__ == "__main__":
    main()
