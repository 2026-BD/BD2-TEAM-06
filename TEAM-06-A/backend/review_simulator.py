import json
import random
import os
from faker import Faker

fake = Faker('it_IT')

def load_review_blocks(file_path="data/review_blocks.json"):
    """
    legge il file JSON esterno contenente i blocchi di testo per le recensioni simulate e restituisce un dizionario.
    """
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        full_path = os.path.join(base_dir, file_path)
        
        with open(full_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        return {}

REVIEW_BLOCKS = load_review_blocks()

def get_category_key(category_name):
    """
    mappa la categoria in ingresso a una chiave corrispondente nei blocchi di testo.
    """
    if not category_name:
        return None
        
    lower_cat = category_name.lower()
    if "corpo" in lower_cat:
        return "cura del corpo"
    elif "fitness" in lower_cat or "attrezz" in lower_cat or "esercizio" in lower_cat:
        return "fitness"
    elif "nutrizione" in lower_cat or "cibo" in lower_cat:
        return "nutrizione"
    
def build_review_text(category_key):
    """
    costruisce un testo di recensione combinando casualmente i blocchi di testo associati alla categoria specificata.
    """
    if category_key not in REVIEW_BLOCKS:
        return "Recensione generica: prodotto di qualità."
    
    blocks = REVIEW_BLOCKS[category_key]
    incipit = random.choice(blocks["incipit"])
    corpo = random.choice(blocks["corpo"])
    conclusione = random.choice(blocks["conclusione"])
    
    return f"{incipit} {corpo} {conclusione}"

def generate_fake_reviews(category_name, count = 4):
    """
    genera N recensioni fittizie per una categoria specifica.
    """
    reviews = []
    category_key = get_category_key(category_name)
    
    for _ in range(count):
        review_text = build_review_text(category_key)
        review = {
            "author": fake.name(),
            "rating": random.randint(1, 5),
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
        risultato = generate_fake_reviews(categoria, count=3)
        print(json.dumps(risultato, indent=4, ensure_ascii=False))