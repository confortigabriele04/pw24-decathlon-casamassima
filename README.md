# PW 24 · Decathlon Casamassima

![Test automatici](https://github.com/confortigabriele04/pw24-decathlon-casamassima/actions/workflows/test.yml/badge.svg)

Il caso riguarda il punto vendita Decathlon di Via Noicattaro 2, 70010 Casamassima (BA). La rete distributiva aziendale costituisce il contesto logistico. Per il modello si ipotizza un flusso di reintegro da un deposito al negozio, con lead time e capacità da parametrizzare. I quattro articoli sono a catalogo nazionale. La disponibilità storica a Casamassima e i flussi interni locali non sono verificati.

- [Scheda ufficiale del punto vendita](https://www.decathlon.it/store-view/negozio-sport-casamassima-bari-0070196000196)
- [Distribuzione Decathlon](https://impegni.decathlon.it/cose-la-distribuzione-in-decathlon)

## Dati e ipotesi

Il CSV contiene 832 righe, una per ciascuna coppia settimana–articolo. La data identifica il lunedì. La quantità rappresenta pezzi richiesti simulati, inclusa l'eventuale domanda che un negozio senza scorte non riuscirebbe a servire. Uno zero indica domanda simulata nulla. Le quantità sono arrotondate e limitate inferiormente a zero.

| Codice interno | Articolo e fonte | Profilo base |
|---|---|---|
| BORRACCIA | [Borraccia 100 500 ml](https://www.decathlon.it/p/borraccia-100-500ml-trasparente/171350/c382c33m8491846) | Media 45 pezzi e deviazione standard 4 prima dell'arrotondamento |
| ELASTICO | [DOMYOS 15 kg blu](https://www.decathlon.it/p/elastico-fitness-resistenza-15-kg-blu/360522/c108m8928212) | Base di 15 pezzi e crescita media di 0,18 pezzi per settimana |
| SLITTINO | [WEDZE 900 PUMPSLIDE](https://www.decathlon.it/p/slittino-gonfiabile-adulto-e-bambino-900-pumpslide-blu/311169/c231c177m8852093) | Ciclo di 52 settimane centrato all'inizio di gennaio con rumore |
| CAMERA_ARIA | [Camera d'aria 700×23/32 Presta 48 mm](https://www.decathlon.it/tutti-gli-sport/ciclismo/pezzi-di-ricambio-ciclismo) | Base di 10 pezzi con rumore e picchi casuali, senza periodicità impostata |

I parametri sono scelte didattiche. Per rigenerare il CSV eseguire `python genera_domanda.py`. Lo script usa la libreria standard di Python e un seed di base pari a 2401. Le 208 settimane iniziano il 3 gennaio 2022 e terminano con la settimana iniziata il 22 dicembre 2025.

## Confronto previsionale

Eseguire `python previsioni.py` con Python 3.10 o successivo. Sono sufficienti le librerie standard.

I quattro metodi sono fissati prima della valutazione. La media mobile usa le ultime quattro settimane e mantiene costante il livello previsto lungo l'orizzonte. La regressione lineare stima il trend su tutto lo storico disponibile a ogni origine e limita a zero le previsioni negative. Il metodo stagionale ripete le ultime 52 settimane. Il modello Holt-Winters a stagionalità additiva aggiorna livello, trend e componenti stagionali su periodo 52, selezionando i parametri di smorzamento `(alpha, beta, gamma)` su una griglia predefinita mediante errore quadratico in-sample sui soli dati disponibili a ciascuna origine.

Le prime 156 settimane formano lo storico iniziale. Per ciascuna delle ultime 52 settimane si formula una previsione a un passo usando soltanto le osservazioni precedenti, aggiornando lo storico dopo ciascuna previsione. Il MAE in pezzi per settimana guida la scelta. A parità di MAE prevale il RMSE più basso. I punteggi descrivono la selezione su questa simulazione. Servirebbe una finestra indipendente per valutare il metodo selezionato su ulteriori dati.

- `metriche.csv` contiene 16 confronti articolo–metodo e identifica il vincitore per articolo.
- `backtest.csv` contiene 832 previsioni individuali e i relativi errori (domanda simulata meno previsione).
- `previsioni_future.csv` contiene 12 settimane per articolo dal 29 dicembre 2025, generate dalla fine della serie simulata usando tutto lo storico disponibile. Le quantità attese possono essere frazionarie.
- Per la scorta di sicurezza, il backtest supporta anche orizzonti comuni di più settimane. Il modulo scorte stima gli errori cumulati per ciascun lead time e confronta gli scenari per lo stesso articolo.

## Scorte e scenari di rifornimento

Dopo `python previsioni.py`, eseguire `python scorte.py`. Il risultato è `scorte_scenari.csv`, con quattro articoli e tre tempi di rifornimento (1, 2 e 4 settimane). Lo scenario base è di 2 settimane. I lotti, il livello di servizio e il limite di consegna sono ipotesi didattiche per il flusso deposito–negozio.

| Componente | Criterio e interpretazione |
|---|---|
| Ciclica | Lotto fisso diviso due, con lotti ipotetici di 80, 100, 40 e 30 pezzi rispettivamente per borraccia, elastico, slittino e camera d'aria. È una media teorica con consumo regolare, approssimativa durante i picchi. |
| Sicurezza | Quantile empirico al 95% degli errori cumulati sul lead time, con rango arrotondato per eccesso. Si usa domanda effettiva simulata meno domanda prevista per la stessa finestra. Il risultato è un obiettivo in pezzi, arrotondato per eccesso e con minimo zero. |
| Anticipata | Per lo slittino si simula una capacità di 24 pezzi consegnati a inizio settimana per le prime otto settimane della previsione. La giacenza anticipata è il massimo deficit cumulato previsto a partire dall'inizio di quel periodo. Si assume che l'anticipo sia già disponibile prima della prima settimana. Per gli altri articoli il modello non impone questo vincolo. |
| Pipeline | Somma delle previsioni durante il lead time, come stima dei pezzi in transito sotto l'ipotesi di reintegro in linea con la domanda. È un indicatore di pianificazione, distinto dalla giacenza fisica. |

Le componenti usano riferimenti diversi (media, obiettivo o fabbisogno iniziale) e si leggono separatamente. Il 95% è un parametro empirico, senza garanzia di copertura futura. Le finestre sono parzialmente sovrapposte e provengono dallo stesso periodo simulato usato per scegliere i modelli. Variando solo il lead time, il vincolo invernale sulle consegne e la scorta già predisposta restano fissi per isolare gli effetti sul transito e sull'incertezza.

## Dashboard interattiva

La dashboard è consultabile online su Streamlit Community Cloud:
- [Apri la dashboard live](https://pw24-decathlon-casamassima-fakjcecteul5hb77ryeaas.streamlit.app/)

In alternativa, dalla cartella del progetto con Python 3.12 o successivo:

```bash
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

Lo scenario base usa il CSV, un lead time di due settimane, livello di servizio al 95% e (per lo slittino) capacità settimanale di 24 pezzi. Il modificato usa lo stesso articolo e lo stesso seed. Il trend aggiunge una pendenza in pezzi per settimana, la stagionalità aggiunge una sinusoide di 52 settimane e la variabilità scala il rumore e l'entità dei picchi casuali; i controlli logistici permettono di variare tempo di rifornimento (1–8 settimane), livello di servizio (85%–99%) e capacità settimanale di consegna dello slittino (10–40 pezzi). Con i valori iniziali i due scenari coincidono. Modificare soltanto i controlli di copertura lascia intatti storico, previsioni e metriche a un passo.

Nella scheda **Domanda e previsioni** si vedono le serie simulate, le successive dodici settimane e il pulsante di esportazione CSV delle previsioni. **Accuratezza** confronta i quattro metodi per scenario. **Scorte** mostra valori separati per scorta ciclica, di sicurezza, anticipata e in transito, con esportazione CSV del confronto.

Verifiche eseguite con Streamlit 1.66.1. Il server risponde e i test dell'interfaccia coprono i quattro articoli, la coincidenza iniziale, il passaggio da due a quattro settimane, i controlli di servizio e capacità e la modifica dei tre parametri di domanda.

### Confronto sull’orizzonte di rifornimento

La scheda Accuratezza mostra sia le metriche a una settimana sia quelle sul fabbisogno cumulato. Per il confronto cumulato, il controllo del tempo di rifornimento imposta un orizzonte comune a entrambi gli scenari. MAE e RMSE sono espressi in pezzi per finestra. Nella scheda Scorte ciascuno scenario conserva il suo tempo di rifornimento e usa il metodo selezionato a un passo. Eseguire `python verifica_lead_time.py` per rigenerare le tabelle di verifica a 1, 2 e 4 settimane (`metriche_lead_time.csv` e `copertura_riserva.csv`) e `python confronta_regole.py` per riprodurre il confronto tra selezione su MAE settimanale e MAE cumulato (`confronto_regole.csv`).

## Test automatici

Dalla cartella del progetto, con i CSV forniti o rigenerati, eseguire `python -m unittest -v test_modelli`. Gli otto test usano la libreria standard di Python e sono eseguiti automaticamente ad ogni push tramite GitHub Actions. Verificano la media mobile, la regressione, il ciclo stagionale, Holt-Winters additivo su trend e stagionalità, l’assenza di dati futuri nel backtest, la riserva nulla su domanda costante, la riproducibilità dello scenario neutro e la coerenza dei dodici scenari di scorta esportati.
