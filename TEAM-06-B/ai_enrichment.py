import os
import json
from datetime import datetime, timezone
from dotenv import load_dotenv
from pymongo import MongoClient
from google import genai
from google.genai import types
from tenacity import retry, wait_exponential, stop_after_attempt

# --- CONFIGURAZIONE ---
load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Inizializza il nuovo client di Gemini
client = genai.Client(api_key=GEMINI_API_KEY)

# --- CONNESSIONE DB ---
mongo_client = MongoClient(MONGO_URI)
# Sostituisci 'nome_del_tuo_database' con il nome reale che usi (es. da config.json)
db = mongo_client['mybody_db'] 
products_col = db['products']
logs_col = db['ingestion_logs']

# --- FUNZIONE DI CHIAMATA AI CON RETRY ---
@retry(wait=wait_exponential(multiplier=2, min=4, max=30), stop=stop_after_attempt(5))
def get_ai_enrichment(raw_product_data):
    prompt = f"""
    Sei un esperto copywriter SEO e curatore di e-commerce. Analizza i seguenti dati grezzi di un prodotto:
    {raw_product_data}
    
    Genera un oggetto JSON strutturato esattamente con le seguenti chiavi:
    - "title": Titolo SEO ottimizzato.
    - "short_description": Descrizione breve e accattivante.
    - "full_text": Articolo o descrizione dettagliata in formato HTML o Markdown.
    - "seo_metadata": Oggetto contenente "meta_description" e una lista "keywords".
    - "reviews": Una lista di 2-3 recensioni simulate realistiche (ogni oggetto con "author", "rating" da 1 a 5, "text").
    - "review_summary": Un paragrafo di sintesi basato sulle recensioni generate.
    """
    
    # Nuova sintassi della libreria google-genai per forzare il JSON
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        )
    )
    
    return json.loads(response.text)

# --- PROCESSO PRINCIPALE ---
def run_enrichment_pipeline():
    print("Avvio pipeline di arricchimento AI...")
    
    cursor = products_col.find({"ai_enrichment": {"$exists": False}}).batch_size(50)
    
    processed_count = 0
    error_count = 0

    for product in cursor:
        product_id = product['_id']
        print(f"Elaborazione prodotto: {product_id}")
        
        try:
            data_for_ai = {k: v for k, v in product.items() if k not in ['_id', 'audit_traceability']}
            
            # Chiamata all'AI
            enriched_data = get_ai_enrichment(data_for_ai)
            
            # Aggiornamento su MongoDB
            products_col.update_one(
                {"_id": product_id},
                {"$set": {"ai_enrichment": enriched_data}}
            )
            processed_count += 1
            print(f"  -> Arricchimento completato con successo.")
            
        except Exception as e:
            print(f"Errore durante l'elaborazione del prodotto {product_id}: {e}")
            error_count += 1

    # --- TRACCIABILITÀ (LOG) ---
    print("Salvataggio log di tracciabilità...")
    logs_col.insert_one({
        "process": "ai_enrichment",
        "timestamp": datetime.now(timezone.utc),
        "status": "completed" if error_count == 0 else "completed_with_errors",
        "metrics": {
            "processed": processed_count,
            "errors": error_count
        }
    })
    
    print(f"Pipeline terminata! Processati: {processed_count}, Errori: {error_count}")

if __name__ == "__main__":
    run_enrichment_pipeline()
