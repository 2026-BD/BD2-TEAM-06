# TEAM-06-A

Applicazione full-stack (React + Python/Flask) progettata per l'acquisizione di feed di prodotti (CSV/XML) e l'arricchimento dei dati tramite la generazione dinamica di recensioni simulate e la produzione di contenuto testuale ottimizzato tramite AI.

## Stack

- Frontend: React + TypeScript + Vite + Tailwind CSS + Framer Motion
- Backend: Python, Flask, Flask-CORS, Faker, Pydantic, MongoDB (PyMongo)

## Requisiti

- Node.js 20+ (consigliato LTS)
- npm 10+
- Python 3.10+
- MongoDB in esecuzione (default: `mongodb://localhost:27017`)
- Google Gemini API Key (necessaria per le funzionalità di sintesi)

## Struttura progetto

```
TEAM-06-A/
	backend/
		.env
		.env.example
		app.py
		config.py
		data_cleaner.py
		db/
			mongo.py
			documents.py
		upload_service.py
		review_simulator.py
		schema/
			mongodb-schema.json
		uploads/
			raw/
			cleaned/
		data/
	frontend/
		src/
			components/
           		ContentGenerator.tsx
```

## Avvio locale

Apri due terminali separati.

In alternativa puoi avviare MongoDB, backend e frontend in tre terminali con uno script unico:

```bash
cd TEAM-06-A
chmod +x start_services.sh
./start_services.sh
```

> Nota: lo script richiede che l'ambiente virtuale backend sia già stato creato in `backend/venv`, che le dipendenze frontend (`npm install`) siano già presenti e potrebbe chiedere la password sudo per avviare MongoDB.

### 1) Avvia il backend (porta 3001) 

```bash
cd backend
# crea e attiva l'ambiente virtuale
python -m venv venv
source venv/bin/activate # su Mac/Linux
venv\Scripts\activate # su Windows

pip install -r requirements.txt

python app.py
```

Output atteso:

```text
Backend API in esecuzione su http://0.0.0.0:3001
```

### 2) Avvia il frontend (porta 5173)

```bash
cd frontend
npm install
npm run dev
```

Apri il browser su `http://localhost:5173`.

## Configurazione ambiente (.env)

Il backend legge automaticamente `backend/.env` tramite `backend/config.py`.

Variabili supportate:

- `MONGO_URI` (default in `.env.example`: `mongodb://localhost:27017`)
- `MONGO_DB_NAME`
- `MONGO_COLLECTION_NAME` (default: `feedProdotti`)
- `FLASK_HOST` (default: `0.0.0.0`)
- `FLASK_PORT` (default: `3001`)
- `FLASK_DEBUG` (default: `True`)
- `MAX_UPLOAD_SIZE_BYTES` (default: `104857600` = 100 MB)
- `LOG_LEVEL` (default: `INFO`)
- `GOOGLE_API_KEY`: La tua chiave API per Google Gemini.
- `WORDPRESS_SITE_URL`: URL base del sito WordPress (es: `https://tuosito.it`)
- `WORDPRESS_USERNAME`: utente WordPress con permessi di creazione post
- `WORDPRESS_APPLICATION_PASSWORD`: Application Password WordPress dell'utente
- `WORDPRESS_REQUEST_TIMEOUT_SECONDS` (default: `30`)

Puoi partire copiando i valori da `backend/.env.example`.

## Come funziona l'upload

### 1. Upload Feed (Infrastruttura Dati)
* L'utente seleziona o trascina un file nel componente upload.
* Il frontend accetta un solo file alla volta e valida l'estensione (`.csv` o `.xml`).
* Endpoint consigliati:
	* `POST http://localhost:3001/upload/csv`
	* `POST http://localhost:3001/upload/xml`
* Endpoint legacy mantenuto per compatibilita':
	* `POST http://localhost:3001/upload?ext=csv`
	* `POST http://localhost:3001/upload?ext=xml`
* Il backend valida estensione e content type, e applica un limite di dimensione configurabile tramite `MAX_UPLOAD_SIZE_BYTES`.
* Il file viene rinominato con timestamp in millisecondi (es. `1743412345678.csv`) e salvato in `backend/uploads/raw`.
* Il file raw non viene cancellato dopo l'elaborazione.
* In fase di ingestione, viene creato **un documento MongoDB per ogni prodotto** nella collection `feedProdotti`.
* Ogni documento include almeno:
	* `internal_id` (UUID)
	* `status` (`INGESTED`, poi `CLEANED` o `DROPPED`)
	* `raw_data` (record sorgente del singolo prodotto)
	* `pipeline_metadata` con `content_hash`, `source_feed`, `ingestion_date`, `steps_completed`, `steps_log`, `wp_sync`
* Dopo il salvataggio raw viene avviata la normalizzazione del feed (`backend/data_cleaner.py`):
	* validazione campi obbligatori (`productId`, `productName`) con scarto automatico dei record non validi;
	* pulizia `productDescription` (rimozione HTML, decodifica entita, trim);
	* conversione `price` in `float` (es. `€ 15,99` -> `15.99`);
	* fallback dei campi non critici (`brand`, `categoryName`) a `N/A` se mancanti/null;
	* validazione URL di `deepLink` e `productImage`.
* I record puliti vengono salvati in `backend/uploads/cleaned/*.json`.
* I record scartati vengono loggati in `backend/logs/normalization.log` con identificativo e motivo, senza interrompere l'elaborazione del feed.
* Dopo la normalizzazione, i documenti MongoDB vengono aggiornati per prodotto:
	* `processed_data` valorizzato per i record puliti
	* `ai_generated_content` inizializzato con struttura base (`title`, `short_description`, `full_text`, `reviews`, `reviews_summary`, `images`, `seo`)
	* step `CLEANING` aggiunto a `steps_completed` e `steps_log`
	* i record non normalizzati vengono marcati `DROPPED` e tracciati nel log step

### 2. Risposta API upload

In caso di successo (`HTTP 200`) la risposta include:

- `fileName`
- `savedTo`
- `ingestedDocCount` (record nel feed)
- `cleanedDocCount` (normalizzati con successo)
- `droppedDocCount` (scartati per anomalia ma comunque presenti come documenti)
- `normalization`

In caso di errore di elaborazione (`HTTP 500`) la risposta include comunque `normalization.status = failed` e il frontend mostra stato di fallimento.

### 3. UX frontend upload

Nel frontend (`frontend/src/App.tsx`) l'upload mostra un popup con:

- stato loading durante ingestione/normalizzazione
- transizione animata verso stato finale
- stato finale con icona e colore (success o error)
- riepilogo numerico (`N° Record`, `Normalizzati`, `Scartati`) in caso di successo

### 4. Pipeline AI: Simulazione, Sintesi e Persistenza 
- Vista dinamica con ricerca testuale in tempo reale e filtri per categoria basati sui dati reali presenti nel database.
- Il sistema recupera i prodotti con stato `CLEANED` dal DB e riconosce automaticamente se un prodotto è già stato elaborato tramite indicatori visivi (badge di stato).
- Generazione di recensioni fittizie tramite `Faker` (`it_IT`). Implementato un **Mapper nel Backend** per tradurre le categorie specifiche di MongoDB nelle macro-categorie del simulatore.
- I testi vengono assemblati dinamicamente pescando incipit, corpo e conclusione dal file `data/review_blocks.json` in base al "Sentiment" (rating 1-5) e iniettando il nome del prodotto tramite placeholder `{prodotto}`.
- Integrazione con il modello `gemini` per analizzare le recensioni simulate e produrre un riassunto commerciale accattivante di massimo 2 frasi.
- I risultati (recensioni + sintesi) vengono salvati permanentemente su MongoDB tramite aggiornamenti atomici, tracciando il completamento dello step `REVIEWS_SUMMARY` nei metadati del prodotto.
- Funzionalità "Rigenera" per sovrascrivere i dati esistenti e aggiornare sia il database che la UI in tempo reale.

### 5. Arricchimento Testuale AI

- Per ogni prodotto con stato `CLEANED`, è possibile avviare la generazione automatica di contenuto testuale tramite la vista 'Content' nel frontend.
- Il componente `ContentGenerator` mostra il catalogo dei prodotti con ricerca testuale e filtri per categoria. I prodotti con contenuto già generato mostrano un badge verde e caricano automaticamente il contenuto salvato al click, senza dover rigenerare.
- L'endpoint `POST /api/generate-content` riceve l'`internal_id` del prodotto, recupera i `processed_data` dal database e costruisce un prompt contestuale per Gemini.
- Il prompt include un'istruzione esplicita per evitare placeholder generici come [Nome Negozio] o [Brand], garantendo contenuto direttamente pubblicabile.
- Gemini genera titolo commerciale, descrizione breve, articolo completo e metadati SEO (meta description e keywords).
- Il contenuto generato viene salvato nel campo `ai_generated_content` del documento MongoDB e lo step `AI_ENRICHMENT` viene tracciato in `pipeline_metadata`.
- L'endpoint `GET /api/product-content/<internal_id>` permette di recuperare il contenuto AI già salvato senza rigenerarlo.
- Il pulsante 'Rigenera' consente di sovrascrivere il contenuto esistente aggiornando sia il database che la UI in tempo reale.

### 6. Orchestrazione Export CMS (WordPress)

- Il backend espone due endpoint per costruire l'output finale in formato JSON pronto per importazione automatica in WordPress:
  - `GET /api/export/wordpress/<internal_id>`: export di un singolo prodotto.
  - `GET /api/export/wordpress?limit=20`: export batch dei prodotti `CLEANED` con contenuto AI disponibile.
- Ogni payload contiene:
  - `wordpress_post` con campi utili al CMS (`title`, `content`, `excerpt`, `slug`, `status`, `categories`, `tags`, `meta`).
  - `transformation_trace` con tracciabilità minima dei mapping/fallback applicati.
  - `payload_hash` per identificare in modo univoco il payload preparato.
- Durante la preparazione export viene registrato lo step `CMS_EXPORT_PREPARATION` in `pipeline_metadata.steps_log` e vengono aggiornati i metadati `pipeline_metadata.wp_sync.last_prepared_at` e `pipeline_metadata.wp_sync.last_prepared_payload_hash`.
- Per automatizzare la pubblicazione senza passare da `Tools -> Import`, il backend espone:
  - `POST /api/sync/wordpress/<internal_id>`: genera l'export del prodotto e crea il post direttamente via WordPress REST API.
  - `POST /api/sync/wordpress?limit=20`: esegue la pubblicazione batch.
- Per generare il file XML WordPress pronto per import:
  - `POST /api/generate-wordpress-xml`: costruisce l'export WXR batch e salva/aggiorna il file su filesystem in `/wordpress/wordpress-export.xml` (la directory viene creata automaticamente se assente).
- Ogni sync traccia lo step `CMS_SYNC` in `pipeline_metadata.steps_log` e aggiorna `pipeline_metadata.wp_sync` con esito, `last_attempt`, `wp_post_id` ed eventuale errore.

## Vincoli implementati

- Formati supportati: solo CSV e XML
- Content-Type validato per tipo file
- Dimensione massima upload: configurabile (`MAX_UPLOAD_SIZE_BYTES`, default 100 MB)
- Quantita file: uno alla volta
- Salvataggio raw: `backend/uploads/raw`
- Output normalizzato: `backend/uploads/cleaned`
- Rinomina: timestamp al momento dell'upload
- Modello AI: `gemini-3.1-flash-lite-preview` tramite il pacchetto `google-genai` (limite piano gratuito: 500 richieste/giorno, 15 richieste/minuto)

## Test feed (successo/fallimento)

- CSV di test piccolo: `backend/datasets/datafeed_low_entry.csv`
- XML fallimentare (malformato): `backend/datasets/datafeed_fail.xml`
- CSV fallimentare (encoding corrotto): `backend/datasets/datafeed_fail.csv`

## Test rapido manuale

1. Avvia backend e frontend.
2. **Test Upload successo:** Vai nella vista "Upload", carica un file `.csv` valido e verifica:
	* file salvato in `backend/uploads/raw`
	* json normalizzato in `backend/uploads/cleaned`
	* popup con conteggi `N° Record`, `Normalizzati`, `Scartati`
3. **Test Upload fallimento:** carica `datafeed_fail.xml` o `datafeed_fail.csv` e verifica lo stato errore nel popup.
4. **Test Pipeline AI:** * Naviga nella vista **"Reviews"**.
    * Seleziona un prodotto dal carosello (usa la barra di ricerca o i filtri categoria per individuare un prodotto specifico, es: "Bullpadel").
    * Clicca su **"Genera Nuove Recensioni"** e verifica la visualizzazione delle recensioni.
    * Clicca su **"✨ Genera Sintesi e Salva in DB"** e attendi l'elaborazione di Gemini.
    * Verifica la comparsa della spunta **"✓ Salvato su MongoDB"** e del badge verde sul prodotto nel carosello.
    * (Opzionale) Verifica su **MongoDB Compass** l'aggiornamento dei campi `reviews` e `reviews_summary` per quel prodotto.
5. **Test Arricchimento Testuale AI:** Naviga nella vista **'Content'**.
    * Seleziona un prodotto dal carosello (usa ricerca o filtri categoria).
    * Clicca **'✨ Genera Contenuto AI'** e attendi la risposta di Gemini.
    * Verifica la comparsa di titolo, descrizione breve, testo completo e sezione SEO.
    * Verifica la comparsa del badge verde sul prodotto nel carosello e del segno **'Salvato su MongoDB'**.
    * Clicca su un altro prodotto con badge verde e verifica che il contenuto compaia automaticamente senza rigenarare.
    * (Opzionale) Verifica su **MongoDB Compass** l'aggiornamento dei campi `title`, `short_description`, `full_text` e `seo` e la presenza dello step `AI_ENRICHMENT` in `pipeline_metadata.steps_completed`.
	
## Esecuzione script normalizzazione

Da cartella `backend`:

```bash
python data_cleaner.py uploads/test-input.csv
```

Output atteso: JSON con `totalRecords`, `cleanedRecords`, `droppedRecords`, percorso output e file di log.

## Test automatici backend

Da cartella `backend`:

```bash
python -m unittest discover -s tests
```

## Comandi utili frontend

```bash
cd frontend
npm run dev      # sviluppo
npm run build    # build produzione
npm run preview  # preview build
npm run lint     # lint
```

## Note

- Il backend usa CORS aperto (`*`) per consentire le chiamate dal frontend in sviluppo locale.
- Le cartelle `backend/uploads/raw` e `backend/uploads/cleaned` mantengono `.gitkeep` nel repository, mentre i file runtime sono ignorati dal `.gitignore`.
