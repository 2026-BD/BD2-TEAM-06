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

## Struttura Progetto

```text
TEAM-06-B/
├── docs/
│   └── schema_logico.md         # Specifiche tecniche e regole di dominio
├── data/                        # Dataset di test (mock data)
│   ├── feed_test_mybody.csv     
│   └── feed_test_mybody.xml   
├── data_ingestion.py            # Script di caricamento grezzo dei dati su MongoDB
├── ai_enrichment.py             # Script AI per generazione testi SEO e recensioni
├── docker-compose.yml           # Configurazione container MongoDB
├── config.json                  # Parametri di connessione e settaggi pipeline
├── requirements.txt             # Dipendenze Python (pymongo, google-genai, tenacity, ecc.)
├── setup_env.sh                 # Script di installazione automatizzata bash
├── .env                         # Credenziali e chiavi segrete
└── .gitignore                   # Esclusione file non necessari (es. venv/, .env)
```
