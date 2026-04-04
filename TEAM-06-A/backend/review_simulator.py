import json
import random
import os
from faker import Faker

fake = Faker('it_IT')

def load_review_blocks(filename="review_blocks.json"):
    """
    legge il file JSON esterno contenente i blocchi di testo per le recensioni simulate e restituisce un dizionario.
    """
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        # Qui unisce base_dir + 'data' + 'review_blocks.json' correttamente
        full_path = os.path.join(base_dir, 'data', filename)
        
        with open(full_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found al percorso {full_path}")
        return {}

REVIEW_BLOCKS = load_review_blocks()

def get_category_key(category_name):
    """
    mappa la categoria in ingresso a una chiave corrispondente nei blocchi di testo.
    """
    # CORREZIONE 2: Aggiunto un default ("nutrizione") invece di tornare None
    if not category_name:
        return "nutrizione"
        
    lower_cat = category_name.lower()
    if "corpo" in lower_cat:
        return "cura del corpo"
    elif "fitness" in lower_cat or "attrezz" in lower_cat or "esercizio" in lower_cat:
        return "fitness"
    elif "nutrizione" in lower_cat or "cibo" in lower_cat:
        return "nutrizione"
    
    # Fallback sicuro
    return "nutrizione"

def get_sentiment(rating):
    """
    determina il sentimento della recensione in base al rating.
    """
    if rating >= 4:
        return "positive"
    elif rating == 3:
        return "neutral"
    else:
        return "negative"
  
def build_review_text(category_key, rating, product_name):
    """
    costruisce un testo di recensione combinando casualmente i blocchi di testo associati alla categoria specificata.
    """
    sentiment = get_sentiment(rating)
    
    if category_key not in REVIEW_BLOCKS:
        return "Recensione generica: prodotto di qualità."
    
    blocks = REVIEW_BLOCKS[category_key][sentiment]
    incipit = random.choice(blocks["incipit"])
    corpo = random.choice(blocks["corpo"])
    conclusione = random.choice(blocks["conclusione"])
    
    text = f"{incipit} {corpo} {conclusione}"
    
    safe_name = product_name if product_name else "prodotto"
    return text.replace("{prodotto}", safe_name)

def generate_fake_reviews(product_name, category_name, count=4):
    """
    genera N recensioni fittizie per una categoria specifica.
    """
    reviews = []
    category_key = get_category_key(category_name)
    
    for _ in range(count):
        rating = random.randint(1, 5)
        review_text = build_review_text(category_key, rating, product_name)
        review = {
            "author": fake.name(),
            "rating": rating,
            "text": review_text
        }
        reviews.append(review)
    
    return reviews

# ==========================================
# SEZIONE DI TEST
# ==========================================
if __name__ == "__main__":
    if REVIEW_BLOCKS:
        print("✅ File JSON caricato con successo!")
        
        prodotto = "Tappetino Yoga"
        categoria = "fitness"
        
        print(f"\nGenerazione recensioni per: {prodotto} ({categoria})")
        # CORREZIONE 3: Inserito anche 'prodotto' nella chiamata
        risultato = generate_fake_reviews(prodotto, categoria, count=3)
        print(json.dumps(risultato, indent=4, ensure_ascii=False))
    else:
        print("❌ Impossibile avviare il test: file JSON non trovato.")