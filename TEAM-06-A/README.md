# TEAM-06-A

Applicazione full-stack (React + Python/Flask) progettata per l'acquisizione di feed di prodotti (CSV/XML) e l'arricchimento dei dati tramite la generazione dinamica di recensioni simulate.

## Stack

- Frontend: React + TypeScript + Vite + Tailwind CSS + Framer Motion
- Backend: Python, Flask, Flask-CORS, Faker

## Requisiti

- Node.js 20+ (consigliato LTS)
- npm 10+
- Python 3.10+

## Struttura progetto

```
TEAM-06-A/
	backend/
		app.py
		upload_service.py
		review_simulator.py
		uploads/
			tmp/
		data/
	frontend/
		src/
```

## Avvio locale

Apri due terminali separati.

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
Backend API in esecuzione su http://127.0.0.1:3001
```

### 2) Avvia il frontend (porta 5173)

```bash
cd frontend
npm install
npm run dev
```

Apri il browser su `http://localhost:5173`.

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
* Il backend valida estensione e content type, e applica un limite di dimensione configurabile tramite `MAX_UPLOAD_SIZE_BYTES` (default 100 MB). Il file viene rinominato con un timestamp in millisecondi (es. `1743412345678.csv`) e salvato in `backend/uploads/tmp`. In caso di collisione di millisecondi, viene aggiunto un suffisso progressivo.
* Dopo il salvataggio viene avviata la normalizzazione del feed (`backend/data_cleaner.py`):
	* validazione campi obbligatori (`productId`, `productName`) con scarto automatico dei record non validi;
	* pulizia `productDescription` (rimozione HTML, decodifica entita, trim);
	* conversione `price` in `float` (es. `€ 15,99` -> `15.99`);
	* fallback dei campi non critici (`brand`, `categoryName`) a `N/A` se mancanti/null;
	* validazione URL di `deepLink` e `productImage`.
* I record puliti vengono salvati in `backend/uploads/clean/*.json`.
* I record scartati vengono loggati in `backend/logs/normalization.log` con identificativo e motivo, senza interrompere l'elaborazione del feed.
* Feedback visivo nel frontend tramite Toast Notification.

### 2. Simulazione Recensioni (Requisito 5)
* Vista dedicata nel frontend (`ReviewSimulator.tsx`) per testare il motore.
* L'utente inserisce il nome del prodotto e seleziona una categoria.
* Il frontend fa una chiamata `GET` all'endpoint Flask `/api/simulate-reviews`.
* Il backend utilizza uno script basato su `Faker` (`it_IT`) per generare *N* recensioni fittizie.
* **Architettura a blocchi:** I testi non sono hardcodati, ma assemblati dinamicamente pescando incipit, corpo e conclusione dal file `data/review_blocks.json` in base al "Sentiment" (1-5 stelle).
* Il nome del prodotto viene iniettato dinamicamente nel testo tramite il placeholder `{prodotto}`.

## Vincoli implementati

- Formati supportati: solo CSV e XML
- Content-Type validato per tipo file
- Dimensione massima upload: 5 MB
- Quantita file: uno alla volta
- Salvataggio: `backend/uploads/tmp`
- Rinomina: timestamp al momento dell'upload

## Test rapido manuale

1. Avvia backend e frontend.
2. **Test Upload:** Vai nella vista "Upload", carica un file `.csv` e verifica che compaia nella cartella `uploads/tmp` del backend rinominato con il timestamp.
3. **Test Recensioni:** Naviga nella vista "Reviews", inserisci "Tappetino Yoga", seleziona "Fitness" e clicca "Genera". Verifica l'output JSON renderizzato a schermo.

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
- La cartella `backend/uploads/tmp` mantiene `.gitkeep` nel repository, mentre i file caricati sono ignorati dal `.gitignore`.
