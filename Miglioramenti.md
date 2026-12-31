# Verifiche aggiuntive e pianificazione del PW 24

Eseguire `python verifica_lead_time.py` dalla cartella estratta. Lo script utilizza il dataset e le funzioni del progetto. Produce due CSV supplementari.

- **metriche_lead_time.csv**. Confronto esplorativo dei quattro metodi sul fabbisogno cumulato a 1, 2 e 4 settimane. A ogni origine si sommano le previsioni dell’intera finestra, emesse prima di osservare la domanda della finestra stessa. Si confronta questa somma con il totale simulato. MAE e RMSE sono in pezzi per finestra. Le finestre sono comuni ai metodi per lo stesso orizzonte. I valori tra orizzonti hanno scale e numerosità diverse.
- **copertura_riserva.csv**. Esperimento cronologico separato. Le prime 26 settimane del periodo di valutazione sono usate per scegliere il metodo e stimare il quantile empirico del 95% dell’errore cumulato. Si escludono le finestre che attraversano il confine. Nelle ultime 26 settimane il metodo e la riserva sono fissi, mentre il modello usa lo storico già disponibile a ogni origine. La quota coperta misura quante finestre hanno domanda cumulata entro previsione più riserva. Le finestre possono sovrapporsi e il campione è simulato. La quota è descrittiva e non costituisce una garanzia di servizio.

- **confronto_regole.csv** (generato da `python confronta_regole.py`). Confronto su 36 combinazioni di articolo, orizzonte (1, 2 e 4 settimane) e scenario (`base`, `variabilita_2x`, `stagionalita_10`) tra la selezione del metodo basata sul MAE settimanale e quella basata sul MAE cumulato sul tempo di rifornimento.

Le nuove verifiche integrano gli indicatori della dashboard. I valori dello scenario base della relazione si riferiscono al protocollo originale, con scelta del modello a un passo.

## Fasi e tempi effettivi

| Fase | Ore stimate / effettive | Output e verifica |
|---|---|---|
| Analisi della traccia e delle fonti | 4 / 5 | Caso aziendale e articoli a catalogo |
| Generazione dei dati | 5 / 6 | 832 osservazioni e controlli sul calendario |
| Sviluppo dei modelli | 8 / 10 | Backtest cronologico, MAE e RMSE |
| Calcolo delle scorte | 6 / 8 | Scenari e prova separata di copertura |
| Dashboard | 8 / 10 | Verifica dei controlli sui quattro articoli |
| Redazione e revisione | 9 / 12 | Relazione nel template Pegaso |

Totale: 40 ore stimate, 51 ore effettive (+11 ore, +27,5%).
