import json
import os
import pymongo

def clean_value(value):
    """
    Pulisce le stringhe (trim) e gestisce i valori vuoti/nulli.
    Implementa le regole 1 e 5 dello Schema Logico.
    """
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned if cleaned else None
    return value

def build_custom_attributes(db_record):
    raw_attrs = db_record.get('custom_attributes', {})
    
    # Puliamo i valori (trim) come richiesto dallo schema
    cleaned_attrs = {}
    for k, v in raw_attrs.items():
        val = clean_value(v)
        if val is not None:
            cleaned_attrs[k] = val
            
    return cleaned_attrs

def fetch_data_from_db():
    """Connette a MongoDB ed estrae i record."""
    try:
        # Legge le impostazioni dal file config.json
        with open('config.json', 'r') as f:
            config = json.load(f)

        # Si connette al database
        client = pymongo.MongoClient(config['mongodb_uri'])
        db = client[config['database_name']]
        collection = db[config['collection_name']]

        # Prende tutti i documenti e li trasforma in una lista
        return list(collection.find({}))
    except Exception as e:
        print(f"Errore di connessione: {e}")
        return []
    
def generate_wp_json(db_record):
    """
    Genera l'oggetto JSON finale mappando i campi corretti di data_ingestion.py
    """
    # Mappatura corretta nomi colonne
    title = clean_value(db_record.get('product_name'))
    short_desc = clean_value(db_record.get('product_description'))
    
    # Gestione immagini: uniamo l'URL base e l'array di immagini processate
    all_images = []
    base_img = clean_value(db_record.get('product_image'))
    if base_img:
        all_images.append(base_img)
    
    # Aggiungiamo eventuali immagini extra dall'array 'images' generato da image_manager
    extra_images = db_record.get('images', [])
    for img in extra_images:
        if isinstance(img, dict) and img.get('file_path'):
            all_images.append(img.get('file_path'))
        elif isinstance(img, str):
            all_images.append(img)

    output = {
        "title": title,
        "short_description": short_desc,
        "full_text": clean_value(db_record.get('ai_full_text')) or short_desc,
        "images": all_images,
        "meta_description": clean_value(db_record.get('ai_meta_desc')),
        "meta_keywords": clean_value(db_record.get('ai_meta_keywords')),
        "custom_attributes": build_custom_attributes(db_record)
    }

    return {k: v for k, v in output.items() if v is not None}

def save_to_json_file(data, filename="wordpress_import.json"):
    """Salva il payload finale in un file JSON fisico."""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        print(f"\nSuccesso: File '{filename}' generato correttamente nella cartella corrente.")
    except Exception as e:
        print(f"Errore durante il salvataggio del file: {e}")

if __name__ == "__main__":
    print("--- Avvio Esportazione Dati ---")
    
    # 1. Recupera i dati dal DB
    prodotti_dal_db = fetch_data_from_db()
    
    if not prodotti_dal_db:
        print("Database vuoto o errore di connessione.")
    else:
        print(f"Trovati {len(prodotti_dal_db)} prodotti nel database.")
        
        # 2. Trasforma ogni prodotto nel formato WordPress
        payload_finale = []
        for record in prodotti_dal_db:
            json_prodotto = generate_wp_json(record)
            payload_finale.append(json_prodotto)
            
        # 3. Stampa TUTTI i prodotti a terminale
        print("\n--- ANTEPRIMA DI TUTTI I PRODOTTI ESPORTATI ---")
        for i, prodotto in enumerate(payload_finale, 1):
            print(f"\nPRODOTTO #{i}:")
            print(json.dumps(prodotto, indent=4, ensure_ascii=False))
            print("-" * 30)
        
        # 4. Salvataggio fisico del file JSON
        print("\nAvvio salvataggio file...")
        save_to_json_file(payload_finale)
        
        print(f"\nOperazione completata. {len(payload_finale)} prodotti esportati e pronti per WordPress.")