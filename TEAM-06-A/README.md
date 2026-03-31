# TEAM-06-A

Frontend React + backend Python per upload di file CSV/XML con rinomina automatica a timestamp e salvataggio in `backend/uploads/tmp`.

## Stack

- Frontend: React + TypeScript + Vite + Tailwind CSS + Framer Motion
- Backend: Python (standard library, `http.server`)

## Requisiti

- Node.js 20+ (consigliato LTS)
- npm 10+
- Python 3.10+

## Struttura progetto

```
TEAM-06-A/
	backend/
		server.py
		uploads/
			tmp/
	frontend/
		src/
```

## Avvio locale

Apri due terminali separati.

### 1) Avvia il backend (porta 3001)

```bash
cd backend
python server.py
```

Output atteso:

```text
Upload server listening on http://localhost:3001
```

### 2) Avvia il frontend (porta 5173)

```bash
cd frontend
npm install
npm run dev
```

Apri il browser su `http://localhost:5173`.

## Come funziona l'upload

1. L'utente seleziona o trascina un file nel componente upload.
2. Il frontend accetta un solo file alla volta e valida l'estensione (`.csv` o `.xml`).
3. Il frontend invia il file con `POST` a `http://localhost:3001/upload?ext=<csv|xml>`.
4. Il backend:
	 - valida l'estensione
	 - genera un nome con timestamp in millisecondi
	 - salva il file in `backend/uploads/tmp`
5. Il frontend mostra una notifica popup in alto con esito dell'upload.

Esempio nome file salvato:

```text
1743412345678.csv
```

Se due upload arrivano nello stesso millisecondo, il backend aggiunge un suffisso progressivo (esempio: `1743412345678_1.csv`).

## Vincoli implementati

- Formati supportati: solo CSV e XML
- Quantita file: uno alla volta
- Salvataggio: `backend/uploads/tmp`
- Rinomina: timestamp al momento dell'upload

## Test rapido manuale

1. Avvia backend e frontend.
2. Carica un file `.csv` o `.xml`.
3. Verifica la notifica di successo in alto nella UI.
4. Controlla che in `backend/uploads/tmp` sia comparso un file con nome timestamp.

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
