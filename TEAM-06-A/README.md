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
* Il backend valida estensione, content type e dimensione massima (5 MB), rinomina il file con un timestamp in millisecondi (es. `1743412345678.csv`) e lo salva in `backend/uploads/tmp`. In caso di collisione di millisecondi, viene aggiunto un suffisso progressivo.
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
