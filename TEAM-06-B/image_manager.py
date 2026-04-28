import os
import time
import requests
import urllib3
from urllib.parse import quote
from pymongo import MongoClient
from dotenv import load_dotenv
from bson import ObjectId

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()
client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
db = client["mybody_db"]
collection = db["products"]

IMAGE_FOLDER = "product_images"
if not os.path.exists(IMAGE_FOLDER):
    os.makedirs(IMAGE_FOLDER)

def generate_with_retry(url, max_retries=3):
    """Tenta di scaricare l'immagine riprovando in caso di errore 429 o Timeout"""
    for attempt in range(max_retries):
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            # Aumentiamo il timeout a 60 secondi
            response = requests.get(url, headers=headers, timeout=60, verify=False)
            
            if response.status_code == 200:
                return response.content
            elif response.status_code == 429:
                wait_time = (attempt + 1) * 15 # Aspetta 15, 30, 45 secondi
                print(f"   ⚠️ Rate limit (429). Pausa di riflessione di {wait_time}s...")
                time.sleep(wait_time)
            else:
                print(f"   ❌ Errore HTTP {response.status_code}. Riprovo...")
                time.sleep(5)
                
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            print(f"   ⏰ Timeout o Connessione persa. Tentativo {attempt+1}/{max_retries}...")
            time.sleep(10)
            
    return None

def process_all_products_robust():
    products = list(collection.find({}))
    total = len(products)
    print(f"📦 Avvio elaborazione robusta su {total} prodotti.")

    for i, product in enumerate(products, 1):
        product_id = product["_id"]
        # Usiamo un titolo più breve per l'IA (le prime 5 parole)
        full_title = product.get("ai_enrichment", {}).get("title") or product.get("name", "Product")
        short_title = " ".join(full_title.split()[:5])
        
        # Nome file
        clean_name = "".join([c if c.isalnum() else "_" for c in short_title]).lower()[:25]
        filename = f"{clean_name}_{str(product_id)[-4:]}.jpg"
        filepath = os.path.join(IMAGE_FOLDER, filename)

        if os.path.exists(filepath):
            print(f"[{i}/{total}] ⏩ {short_title} già presente.")
            continue

        print(f"[{i}/{total}] 🎨 Generazione: {short_title}...")

        # Prompt semplificato per velocità
        prompt_str = f"Product shot of {short_title}, white background, high quality"
        url = f"https://image.pollinations.ai/prompt/{quote(prompt_str)}?width=800&height=800&model=turbo&nologo=true"

        img_data = generate_with_retry(url)

        if img_data:
            with open(filepath, "wb") as f:
                f.write(img_data)
            
            collection.update_one(
                {"_id": product_id},
                {"$set": {
                    "images": [{
                        "file_path": filepath,
                        "format": "jpg",
                        "source": "pollinations-robust",
                        "is_primary": True
                    }]
                }}
            )
            print(f"   ✅ OK!")
        else:
            print(f"   🛑 Impossibile generare immagine per {short_title} dopo vari tentativi.")

        # Pausa standard tra un prodotto e l'altro per non "irritare" il server
        time.sleep(5)

    print("\n✨ Fine! Se mancano dei prodotti, aspetta 5 minuti e rilancia lo script.")

if __name__ == "__main__":
    process_all_products_robust()
