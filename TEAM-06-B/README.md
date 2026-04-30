# TEAM-06-B

Architettura per la modellazione logica, normalizzazione e persistenza di dati semi-strutturati. Questo modulo definisce le fondamenta logiche per l'intero ciclo di vita del dato.

## Stack Tecnologico

- **Database NoSQL**: MongoDB (tramite Docker)
- **Data Source**: CSV/XML
- **Ingestion Script**: Python 3.12+
- **Modellazione**: Markdown

## 🛠️ Setup dell'Ambiente

### 1. Installazione Docker
Il progetto richiede Docker per la gestione del database.
- **Linux (Ubuntu):** `sudo apt update && sudo apt install docker.io docker-compose -y`
- **Windows/macOS:** Scaricare e installare [Docker Desktop](https://www.docker.com/products/docker-desktop/).
per l'installazione di docker e le dipendenze di python bisogna far partire lo script setup_env.sh

Assicurati che il servizio sia attivo:
```bash
docker --version
docker-compose --version
```

**Scelte Architetturali:**
* **Generazione AI:** Abbiamo utilizzato le API di Pollinations.ai (modello generativo *Turbo*) per creare dinamicamente immagini fotorealistiche basate sul nome e sulle caratteristiche del prodotto.
* **Storage dei Dati:** Invece di appesantire il database salvando i file binari (GridFS o BinData) direttamente nei documenti, abbiamo optato per la **memorizzazione tramite percorsi (file paths)**. Questa è la *best practice* per database scalabili.
* **Struttura MongoDB:** Ogni documento nella collezione `products` contiene ora un array `images` aggiornato, con il campo `file_path` che punta al file locale (es. `product_images/nome_prodotto.jpg`).

**Note per l'esecuzione:**
A causa delle dimensioni e per mantenere pulito il repository, la cartella `product_images/` contenente i file fisici `.jpg` è stata inserita nel `.gitignore`. 
Per visualizzare le immagini in locale è necessario:
1. Assicurarsi di avere il database attivo.
2. Eseguire lo script di generazione: `python image_manager.py`
3. Le immagini verranno scaricate e il database si aggiornerà automaticamente con i percorsi corretti.

## Struttura Progetto

```text
TEAM-06-B/
├── docs/
│   └── schema_logico.md         # Specifiche tecniche e regole di dominio
├── data/                        # Dataset di test (mock data)
│   ├── feed_test_mybody.csv     
│   └── feed_test_mybody.xml   
├── data_ingestion.py            # Script di caricamento grezzo dei dati su MongoDB
├── ai_enrichment.py             # Script per generazione AI testi SEO e recensioni
├── image_manager.py             # Script per la generazione e memorizzazione di immagini su mongodb
├── docker-compose.yml           # Configurazione container MongoDB
├── config.json                  # Parametri di connessione e settaggi pipeline
├── requirements.txt             # Dipendenze Python (pymongo, google-genai, tenacity, ecc.)
├── setup_env.sh                 # Script di installazione automatizzata bash
├── .env                         # Credenziali e chiavi segrete
└── .gitignore                   # Esclusione file non necessari (es. venv/, .env)
```
