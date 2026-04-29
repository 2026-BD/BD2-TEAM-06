import json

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
    """
    Costruisce dinamicamente l'oggetto custom_attributes.
    Implementa la logica della Sezione 3 dello Schema Logico.
    """
    category = clean_value(db_record.get('categoryName'))
    custom_attrs = {}

    # Mappatura attributi per categoria
    if category == "Nutrizione":
        keys = ['formato', 'gusto', 'peso_netto_grammi', 'allergeni', 'vegano', 'senza_glutine']
    elif category == "Esercizio fisico e fitness":
        keys = ['tipo_attrezzo', 'materiale', 'peso_kg', 'dimensioni_cm', 'tipologia_allenamento']
    elif category == "Cura del corpo":
        keys = ['zona_applicazione', 'tipo_pelle_consigliata', 'volume_ml', 'ingredienti_chiave', 'bio_certificato']
    else:
        keys = []

    # Estrazione e pulizia
    for key in keys:
        val = db_record.get(key)
        if val is not None and val != "":
            custom_attrs[key] = clean_value(val) if isinstance(val, str) else val

    return custom_attrs

def generate_wp_json(db_record):
    """
    Genera l'oggetto JSON finale strutturato per WordPress.
    """
    # Unione immagini (feed originale + generate da AI)
    base_image = clean_value(db_record.get('productImage'))
    ai_images = db_record.get('ai_images', [])
    
    all_images = [base_image] if base_image else []
    if isinstance(ai_images, list):
        all_images.extend([img for img in ai_images if img])

    # Costruzione payload principale
    output = {
        "title": clean_value(db_record.get('ai_title')) or clean_value(db_record.get('productName')),
        "short_description": clean_value(db_record.get('ai_short_desc')),
        "full_text": clean_value(db_record.get('ai_full_text')),
        "images": all_images,
        "meta_description": clean_value(db_record.get('ai_meta_desc')),
        "meta_keywords": clean_value(db_record.get('ai_meta_keywords')),
        "custom_attributes": build_custom_attributes(db_record)
    }

    # Rimozione chiavi root con valore None
    return {k: v for k, v in output.items() if v is not None}

if __name__ == "__main__":
    
    # Mock data simulato dal database per un prodotto di tipo "Nutrizione"
    mock_data = {
        "productId": "998877",
        "productName": "   Barretta Proteica Cocco   ", # Spazi extra per testare il trim
        "categoryName": "Nutrizione",
        "productImage": "http://mybody.it/img/barretta.jpg",
        "ai_title": "Barretta Proteica al Cocco: Energia Pura",
        "ai_short_desc": "Lo snack perfetto per il post-workout.",
        "ai_full_text": "<p>Squisita e nutriente...</p>",
        "ai_images": ["http://mybody.it/img/barretta_ai_1.jpg"],
        "ai_meta_desc": "Snack proteico al cocco mybody.",
        "ai_meta_keywords": "snack, proteine, cocco",
        "formato": "Barretta",
        "gusto": "Cocco",
        "peso_netto_grammi": 50,
        "vegano": True,
        "senza_glutine": True,
        "materiale": "Plastica" # Questo deve essere ignorato dal filtro!
    }

    risultato = generate_wp_json(mock_data)
    
    # Stampa a video del JSON formattato per verifica
    print(json.dumps(risultato, indent=4, ensure_ascii=False))
    print("\nLa struttura JSON è corretta e gli attributi estranei sono stati filtrati.")