# ⚖️ Legal Document Analyzer

Applicazione web per l'**analisi legale automatica di contratti** in formato `.xlsx` e `.docx`, con supporto a modelli **Anthropic Claude** e modelli locali via **Ollama**.

---

## Indice

- [Come funziona](#come-funziona)
- [Prerequisiti](#prerequisiti)
- [Installazione](#installazione)
- [Configurazione API Key](#configurazione-api-key)
- [Ollama — modelli locali gratuiti](#ollama--modelli-locali-gratuiti)
- [Avvio](#avvio)
- [Analisi disponibili](#analisi-disponibili)
- [Modelli supportati](#modelli-supportati)
- [Struttura del progetto](#struttura-del-progetto)
- [Roadmap](#roadmap)

---

## Come funziona

L'applicazione è composta da due parti:

- **Backend** – API REST in FastAPI (Python) che gestisce il parsing dei documenti, la comunicazione con il provider AI scelto e la persistenza dei risultati su disco.
- **Frontend** – Interfaccia React (Vite) che permette di caricare contratti, selezionare il tipo di analisi e consultare i risultati in modo strutturato o in formato JSON grezzo.

### Flusso d'uso

```
1. Carica un contratto (.xlsx o .docx) dalla sidebar sinistra
       ↓
2. Il file viene salvato sul server (cartella uploads/)
       ↓
3. Seleziona il tipo di analisi desiderato (6 disponibili)
       ↓
4. Scegli il modello AI (Anthropic o Ollama locale)
       ↓
5. Clicca "Avvia analisi" → il modello elabora il documento
       ↓
6. Il risultato viene salvato su disco e mostrato nell'interfaccia
       ↓
7. In sessioni successive, basta riselezionare il contratto:
   le analisi già effettuate si caricano istantaneamente (no API call)
```

### Persistenza delle analisi

Ogni analisi eseguita viene **salvata automaticamente** in `uploads/analyses/{file_id}/{skill_id}.json`. Questo significa che:

- Riselezionando un contratto già analizzato, i risultati vengono mostrati **senza richiamare il modello AI** (nessun costo aggiuntivo).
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

| Componente | Versione minima | Note |
|---|---|---|
| Python | 3.11+ | |
| Node.js | 18+ | |
| npm | 9+ | |
| Account Anthropic | con API Key attiva | Solo per i modelli Claude |
| Ollama | qualsiasi | Solo per i modelli locali gratuiti |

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

> ⚠️ La API Key di Anthropic è necessaria **solo per i modelli Claude**. Se usi esclusivamente Ollama in locale, puoi saltare questo passaggio.

### Come ottenere la chiave Anthropic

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

## Ollama — modelli locali gratuiti

Ollama permette di eseguire modelli AI direttamente sul tuo computer, **completamente offline e senza costi API**.

### Installazione

1. Scarica e installa Ollama da [ollama.com](https://ollama.com)
2. Scarica i modelli che vuoi usare:

```bash
# Scarica uno o più modelli (una tantum)
ollama pull llama3.2
ollama pull qwen2.5:7b
ollama pull mistral
```

### Avvio

```bash
# Avvia il server Ollama (deve essere in esecuzione mentre usi l'app)
ollama serve
```

Il server sarà disponibile su `http://localhost:11434` (configurazione di default).

> 💡 I modelli Ollama vengono mostrati nell'interfaccia nel gruppo **🦙 Ollama — locale** solo se il server è in esecuzione. Se il server non risponde, l'analisi darà un errore descrittivo.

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

### 🟠 Anthropic Claude (cloud, a pagamento)

| Modello | Velocità | Costo | Note |
|---|---|---|---|
| **Claude Haiku 4.5** *(default)* | ⚡⚡⚡ Alta | 💰 Basso | Ideale per test e analisi di routine |
| **Claude Sonnet 4.6** | ⚡⚡ Media | 💰💰 Medio | Buon bilanciamento qualità/costo |
| **Claude Opus 4.6** | ⚡ Bassa | 💰💰💰 Alto | Massima qualità, ragionamento adattivo |

### 🦙 Ollama (locale, gratuito)

| Modello | Requisiti RAM | Note |
|---|---|---|
| **LLaMA 3.2** | ~4 GB | Modello Meta, ottimo bilanciamento qualità/peso |
| **Qwen 2.5 7B** | ~6 GB | Modello Alibaba, buone performance multilingua |
| **Mistral** | ~5 GB | Modello europeo, ottimo per testi legali |

> 💡 Per usare i modelli Ollama è necessario aver scaricato il modello (`ollama pull <nome>`) e aver avviato il server (`ollama serve`).

---

## Struttura del progetto

```
claude-skills-test/
├── main.py                  # FastAPI app — endpoints e logica principale
├── models.py                # Definizione modelli AI disponibili (Anthropic + Ollama)
├── skills.py                # Definizione skill legali e system prompt
├── output_models.py         # Schemi Pydantic per gli output strutturati
├── document_parser.py       # Parser per .xlsx e .docx
├── requirements.txt         # Dipendenze Python
├── .env                     # 🔑 API Key e config (non tracciato da git)
├── .env.example             # Template per .env
│
├── providers/               # Astrazione multi-provider
│   ├── __init__.py          # Factory: get_provider(model) → LLMProvider
│   ├── base.py              # ABC LLMProvider + dataclass AnalysisResult
│   ├── anthropic_provider.py # Implementazione Anthropic SDK (Claude)
│   └── openai_compat.py     # Implementazione OpenAI-compatibile (Ollama, Groq, ecc.)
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
        │   ├── AnalysisPanel.jsx   # Selezione skill + modello (raggruppato per provider)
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

## Aggiungere un nuovo provider

Il pattern `providers/` è progettato per essere estensibile. Per aggiungere un nuovo provider (es. Groq):

1. Aggiungere il modello in `models.py` con `provider="groq"` e `api_key_env="GROQ_API_KEY"`.
2. Aggiungere la chiave in `.env` e in `.env.example`.
3. Il provider Groq usa già l'SDK OpenAI-compatibile: nessun nuovo file Python necessario — `providers/__init__.py` lo instrada automaticamente a `OpenAICompatProvider`.

---

## Roadmap

- [x] **Supporto Ollama** — modelli locali gratuiti (LLaMA, Qwen, Mistral)
- [x] **Architettura multi-provider** — aggiunta di nuovi provider senza riscrivere il codice
- [ ] Supporto **Groq** (inferenza veloce, API OpenAI-compatibile)
- [ ] Supporto **OpenAI** (GPT-4o, ecc.)
- [ ] Esportazione risultati in PDF / Word
- [ ] Confronto tra versioni dello stesso contratto
- [ ] Supporto multilingua per i report
- [ ] Autenticazione utente e workspace multipli

---

*Sviluppato con [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/), [Claude AI](https://www.anthropic.com/claude) e [Ollama](https://ollama.com).*
