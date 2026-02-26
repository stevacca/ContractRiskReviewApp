# ⚖️ Legal Document Analyzer

Applicazione web per l'**analisi legale automatica di contratti** in formato `.xlsx` e `.docx`, basata sui modelli Claude di Anthropic.

---

## Indice

- [Come funziona](#come-funziona)
- [Prerequisiti](#prerequisiti)
- [Installazione](#installazione)
- [Configurazione API Key](#configurazione-api-key)
- [Avvio](#avvio)
- [Analisi disponibili](#analisi-disponibili)
- [Modelli supportati](#modelli-supportati)
- [Struttura del progetto](#struttura-del-progetto)
- [Roadmap](#roadmap)

---

## Come funziona

L'applicazione è composta da due parti:

- **Backend** – API REST in FastAPI (Python) che gestisce il parsing dei documenti, la comunicazione con Claude e la persistenza dei risultati su disco.
- **Frontend** – Interfaccia React (Vite) che permette di caricare contratti, selezionare il tipo di analisi e consultare i risultati in modo strutturato o in formato JSON grezzo.

### Flusso d'uso

```
1. Carica un contratto (.xlsx o .docx) dalla sidebar sinistra
       ↓
2. Il file viene salvato sul server (cartella uploads/)
       ↓
3. Seleziona il tipo di analisi desiderato (6 disponibili)
       ↓
4. Scegli il modello Claude (default: Haiku, più economico)
       ↓
5. Clicca "Avvia analisi" → Claude elabora il documento
       ↓
6. Il risultato viene salvato su disco e mostrato nell'interfaccia
       ↓
7. In sessioni successive, basta riselezionare il contratto:
   le analisi già effettuate si caricano istantaneamente (no API call)
```

### Persistenza delle analisi

Ogni analisi eseguita viene **salvata automaticamente** in `uploads/analyses/{file_id}/{skill_id}.json`. Questo significa che:

- Riselezionando un contratto già analizzato, i risultati vengono mostrati **senza richiamare l'API Claude** (nessun costo aggiuntivo).
- Le skill card mostrano un badge **✓** verde per le analisi già disponibili, con data e ora dell'ultima esecuzione.
- È possibile **rieseguire** qualsiasi analisi in qualsiasi momento (il risultato salvato viene sovrascritto).
- Eliminando un contratto dalla sidebar, vengono cancellate anche tutte le analisi associate.

### Visualizzazione risultati

Ogni analisi può essere visualizzata in due modalità:

| Modalità | Descrizione |
|---|---|
| **✦ Strutturato** | Layout visivo ottimizzato per ciascun tipo di analisi: tabelle, badge colorati (Alto/Medio/Basso), checklist, scorecard GDPR, ecc. |
| **{ } JSON** | Output grezzo in JSON, utile per integrazione con altri sistemi o debug. |

---

## Prerequisiti

| Componente | Versione minima |
|---|---|
| Python | 3.11+ |
| Node.js | 18+ |
| npm | 9+ |
| Account Anthropic | con API Key attiva |

---

## Installazione

### 1. Clona il repository

```bash
git clone <url-repository>
cd claude-skills-test
```

### 2. Crea e attiva l'ambiente virtuale Python

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

### 3. Installa le dipendenze Python

```bash
pip install -r requirements.txt
```

### 4. Installa le dipendenze del frontend

```bash
cd frontend
npm install
cd ..
```

---

## Configurazione API Key

L'applicazione richiede una **API Key di Anthropic** per comunicare con i modelli Claude.

### Come ottenerla

1. Registrati su [console.anthropic.com](https://console.anthropic.com)
2. Vai su **API Keys** → **Create Key**
3. Copia la chiave generata (inizia con `sk-ant-...`)

### Come configurarla

Crea un file `.env` nella root del progetto (copiando `.env.example`):

```bash
cp .env.example .env
```

Apri il file `.env` e inserisci la tua chiave:

```env
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

> ⚠️ **Non condividere mai la tua API Key.** Il file `.env` non viene tracciato da git (`.gitignore`).

> 💡 **Consiglio sui costi:** Il modello predefinito nell'interfaccia è **Claude Haiku**, il più economico. Per analisi di alta qualità usa Sonnet o Opus, ma tieni presente i costi maggiori.

---

## Avvio

Avvia **backend e frontend in due terminali separati**.

### Terminale 1 — Backend (FastAPI)

```bash
# dalla root del progetto, con .venv attivo
python main.py
```

Il backend sarà disponibile su: `http://localhost:8002`
Documentazione interattiva API: `http://localhost:8002/docs`

### Terminale 2 — Frontend (React + Vite)

```bash
cd frontend
npm run dev
```

L'interfaccia sarà disponibile su: **`http://localhost:5173`**

---

## Analisi disponibili

| ID | Nome | Descrizione |
|---|---|---|
| `contract_review` | 📋 Revisione contratto | Analisi generale: struttura, parti, oggetto e clausole principali. |
| `risk_analysis` | ⚠️ Analisi dei rischi legali | Identificazione e valutazione dei rischi legali presenti nel documento. |
| `executive_summary` | 📊 Sommario esecutivo | Riassunto conciso per il management, senza tecnicismi. |
| `obligations_extraction` | ✅ Estrazione obbligazioni | Elenco strutturato di tutti gli obblighi contrattuali per parte. |
| `termination_clauses` | 🔚 Analisi clausole di risoluzione | Clausole di risoluzione, recesso, penali ed exit strategy. |
| `gdpr_compliance` | 🔒 Verifica conformità GDPR | Conformità del documento al GDPR e alla normativa privacy italiana. |

---

## Modelli supportati

| Modello | Velocità | Costo | Note |
|---|---|---|---|
| **Claude Haiku 4.5** *(default)* | ⚡⚡⚡ Alta | 💰 Basso | Ideale per test e analisi di routine |
| **Claude Sonnet 4.6** | ⚡⚡ Media | 💰💰 Medio | Buon bilanciamento qualità/costo |
| **Claude Opus 4.6** | ⚡ Bassa | 💰💰💰 Alto | Massima qualità, ragionamento adattivo |

---

## Struttura del progetto

```
claude-skills-test/
├── main.py                  # FastAPI app — endpoints e logica principale
├── models.py                # Definizione modelli Claude disponibili
├── skills.py                # Definizione skill legali e system prompt
├── output_models.py         # Schemi Pydantic per gli output strutturati
├── document_parser.py       # Parser per .xlsx e .docx
├── requirements.txt         # Dipendenze Python
├── .env                     # 🔑 API Key (non tracciato da git)
├── .env.example             # Template per .env
│
├── uploads/                 # File caricati e analisi salvate (creato automaticamente)
│   ├── {uuid}.xlsx          # Contratti caricati
│   ├── {uuid}.meta.json     # Metadati del file
│   └── analyses/
│       └── {uuid}/
│           ├── contract_review.json
│           ├── risk_analysis.json
│           └── ...          # Una per skill analizzata
│
└── frontend/                # Applicazione React
    ├── package.json
    ├── vite.config.js       # Proxy API → localhost:8002
    └── src/
        ├── App.jsx          # State management principale
        ├── api.js           # Client HTTP verso il backend
        ├── index.css        # Stili globali
        ├── components/
        │   ├── FileManager.jsx     # Upload e lista documenti
        │   ├── AnalysisPanel.jsx   # Selezione skill + modello
        │   └── ResultsView.jsx     # Toggle JSON / Strutturato
        └── results/
            ├── ContractReviewResult.jsx
            ├── RiskAnalysisResult.jsx
            ├── ExecutiveSummaryResult.jsx
            ├── ObligationsResult.jsx
            ├── TerminationResult.jsx
            └── GdprComplianceResult.jsx
```

---

## Roadmap

- [ ] **Agnosticità del modello AI** — Supporto a modelli locali via **Ollama** (es. LLaMA 3, Mistral, Qwen), per utilizzo completamente offline e senza costi API.
- [ ] Esportazione risultati in PDF / Word
- [ ] Confronto tra versioni dello stesso contratto
- [ ] Supporto multilingua per i report
- [ ] Autenticazione utente e workspace multipli

---

*Sviluppato con [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/) e [Claude AI](https://www.anthropic.com/claude).*
