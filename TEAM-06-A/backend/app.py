import os
import logging
from xmlrpc import client
from google import genai

from pathlib import Path
from config import load_backend_env
from config import get_env_bool, get_env_int, get_env_value
from flask import Flask, jsonify, request
from flask_cors import CORS
from data_cleaner import normalize_feed_file, parse_file_raw
from db.documents import DocumentModel
from db.mongo import initialize_database
from review_simulator import generate_fake_reviews
from upload_service import extract_upload_payload, save_upload
from dotenv import load_dotenv

load_backend_env()
load_dotenv()

app = Flask(__name__)
CORS(app)
logger = logging.getLogger(__name__)
FLASK_HOST = get_env_value("FLASK_HOST", "0.0.0.0")
FLASK_PORT = get_env_int("FLASK_PORT", 3001)
FLASK_DEBUG = get_env_bool("FLASK_DEBUG", True)
LOG_LEVEL = get_env_value("LOG_LEVEL", "INFO").upper()

def map_to_macro_category(raw_category):
    if not raw_category:
        return "Cura del corpo" 

    raw = raw_category.lower()
    
    if any(k in raw for k in ["sport", "racket", "fitness", "gym", "allenamento", "tennis", "padel"]):
        return "Esercizio fisico e fitness"
        
    elif any(k in raw for k in ["nutri", "food", "diet", "integratori", "protein", "supplement"]):
        return "Nutrizione"
        
    else:
        return "Cura del corpo"

@app.route('/api/simulate-reviews', methods=['GET'])
def simulate_reviews():
    """
    Endpoint per il Requisito 5: Simulazione Recensioni.
    """
    raw_category = request.args.get('category')
    product_name = request.args.get('product', '')
    
    if not raw_category:
        return jsonify({"error": "Il parametro 'category' è obbligatorio."}), 400
        
    try:
        count = int(request.args.get('count', 3))
    except ValueError:
        count = 3

    mapped_category = map_to_macro_category(raw_category)
    
    reviews = generate_fake_reviews(product_name, mapped_category, count)
    
    return jsonify(reviews)

@app.route('/api/products', methods=['GET'])
def get_products():
    """
    Endpoint per recuperare i prodotti 'CLEANED' dal database tramite il DocumentModel.
    """
    try:
        products = DocumentModel.get_cleaned_products(limit=20)
        return jsonify(products), 200
    except Exception as e:
        logger.exception("Errore recupero prodotti dal DB")
        return jsonify({"error": "Impossibile recuperare i prodotti dal database"}), 500

def _upload_response(forced_extension: str | None):
    if request.method == 'OPTIONS':
        return ('', 204)

    payload, status_code, error = extract_upload_payload(request, forced_extension)
    if error:
        return jsonify({"error": error}), status_code

    try:
        file_name = save_upload(payload["bytes"], payload["extension"])
    except OSError:
        logger.exception("Failed to store uploaded file")
        return jsonify({"error": "Unable to store uploaded file"}), 500

    saved_path = Path(__file__).resolve().parent / "uploads" / "raw" / file_name
    normalization_result = None
    inserted_doc_ids_by_product: dict[str, list[str]] = {}
    total_ingested = 0
    cleaned_doc_count = 0
    dropped_doc_count = 0
    response_status_code = 200
    response_message = "File uploaded successfully"
    
    try:
        # Parse raw data and create one MongoDB document per product.
        raw_records = parse_file_raw(saved_path, payload["extension"])
        inserted_doc_ids_by_product = DocumentModel.insert_many(raw_records, file_name)
        total_ingested = sum(len(values) for values in inserted_doc_ids_by_product.values())
        logger.info("Ingestion documents created: count=%s file=%s", total_ingested, file_name)
        
        # Proceed with normalization
        normalization_result = normalize_feed_file(saved_path)
        
        # After normalization, update each MongoDB document with its processed_data.
        if normalization_result and normalization_result.get("status") == "success":
            cleaned_records = normalization_result.get("cleanedRecords", [])
            for cleaned_record in cleaned_records:
                product_id = str(cleaned_record.get("productId", "")).strip()
                internal_ids = inserted_doc_ids_by_product.get(product_id, [])
                if not internal_ids:
                    logger.warning("No ingested document found for cleaned productId=%s", product_id)
                    continue

                internal_id = internal_ids.pop(0)
                if DocumentModel.update_after_cleaning(internal_id=internal_id, processed_record=cleaned_record):
                    cleaned_doc_count += 1

            for remaining_ids in inserted_doc_ids_by_product.values():
                for internal_id in remaining_ids:
                    if DocumentModel.mark_cleaning_dropped(internal_id):
                        dropped_doc_count += 1

            logger.info(
                "Documents updated after normalization: cleaned=%s dropped=%s",
                cleaned_doc_count,
                dropped_doc_count,
            )
    except Exception:
        logger.exception("Normalization step failed for file=%s", file_name)
        response_status_code = 500
        response_message = "File uploaded but processing failed"
        normalization_result = {
            "status": "failed",
            "message": "Normalization failed. Check backend logs for details.",
        }

    logger.info(
        "Upload completed: ext=%s size=%s path=%s",
        payload["extension"],
        len(payload["bytes"]),
        "backend/uploads/raw",
    )
    return jsonify(
        {
            "message": response_message,
            "fileName": file_name,
            "savedTo": "backend/uploads/raw",
            "ingestedDocCount": total_ingested,
            "cleanedDocCount": cleaned_doc_count,
            "droppedDocCount": dropped_doc_count,
            "normalization": normalization_result,
        }
    ), response_status_code

@app.route('/upload/csv', methods=['POST', 'OPTIONS'])
def upload_csv():
    """Preferred CSV upload endpoint."""
    return _upload_response('csv')

@app.route('/upload/xml', methods=['POST', 'OPTIONS'])
def upload_xml():
    """Preferred XML upload endpoint."""
    return _upload_response('xml')

@app.route('/upload', methods=['POST', 'OPTIONS'])
def upload_legacy():
    """Legacy endpoint kept for backward compatibility with ext query param."""
    forced_ext = request.args.get('ext', '').lower().strip() or None
    return _upload_response(forced_ext)

@app.route('/api/summarize-reviews', methods=['POST'])
def summarize_reviews():
    try:
        data = request.json
        reviews = data.get('reviews', [])
        internal_id = data.get('internal_id') # Riceviamo l'ID dal frontend

        if not reviews:
            return jsonify({"error": "Nessuna recensione da riassumere."}), 400
        if not internal_id:
            return jsonify({"error": "internal_id mancante, impossibile salvare nel DB."}), 400

        reviews_text = "\n".join([f"- Voto {r['rating']}/5: {r['text']}" for r in reviews])
        prompt = f"Sei un copywriter esperto. Crea un riassunto discorsivo, commerciale e accattivante (massimo 2 frasi) basato ESCLUSIVAMENTE su queste recensioni degli utenti: {reviews_text}"

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return jsonify({"error": "Chiave API Gemini mancante nel file .env"}), 500

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model='gemini-3.1-flash-lite-preview', contents=prompt)
        
        summary_text = response.text.strip()
        success = DocumentModel.update_ai_reviews_and_summary(
            internal_id=internal_id, 
            reviews=reviews, 
            summary=summary_text
        )

        if not success:
            logger.warning("Impossibile salvare la sintesi per l'internal_id: %s", internal_id)

        return jsonify({"summary": summary_text}), 200

    except Exception as e:
        logger.exception(f"Errore Gemini o Salvataggio DB: {str(e)}")
        return jsonify({"error": "Errore durante la generazione della sintesi o il salvataggio."}), 500

@app.route('/api/generate-content', methods=['POST'])
def generate_content():
    try:
        data = request.json
        internal_id = data.get('internal_id')

        if not internal_id:
            return jsonify({"error": "internal_id mancante."}), 400

        product = DocumentModel.get_product_for_enrichment(internal_id)
        if not product:
            return jsonify({"error": "Prodotto non trovato nel database."}), 404

        processed = product.get("processed_data", {})
        product_name = processed.get("productName", "")
        description = processed.get("productDescription", "")
        brand = processed.get("brand", "N/A")
        category = processed.get("categoryName", "N/A")
        price = processed.get("price", "N/A")

        prompt = (
            f"Sei un copywriter esperto di e-commerce. "
            f"Scrivi i contenuti per il seguente prodotto:\n"
            f"Nome: {product_name}\n"
            f"Brand: {brand}\n"
            f"Categoria: {category}\n"
            f"Prezzo: {price} EUR\n"
            f"Descrizione originale: {description}\n\n"
            f"Rispondi ESCLUSIVAMENTE con un oggetto JSON valido con questi campi:\n"
            f"- title: titolo commerciale accattivante (max 10 parole)\n"
            f"- short_description: descrizione breve persuasiva (2-3 frasi)\n"
            f"- full_text: articolo completo stile blog (min 100 parole)\n"
            f"- meta_description: meta description SEO (max 155 caratteri)\n"
            f"- meta_keywords: keywords SEO separate da virgola (max 6 keywords)\n"
            f"\nImportante: non usare mai placeholder come [Nome Negozio], [Brand], [URL] o testo tra parentesi quadre. Scrivi contenuto direttamente pubblicabile.\n"
        )

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return jsonify({"error": "Chiave API Gemini mancante nel file .env"}), 500

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model='gemini-3.1-flash-lite-preview', contents=prompt)

        import json as json_lib
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        generated = json_lib.loads(raw)

        seo = {
            "meta_description": generated.get("meta_description", ""),
            "meta_keywords": generated.get("meta_keywords", ""),
        }

        success = DocumentModel.update_ai_content(
            internal_id=internal_id,
            title=generated.get("title", ""),
            short_description=generated.get("short_description", ""),
            full_text=generated.get("full_text", ""),
            seo=seo,
        )

        if not success:
            logger.warning("Impossibile aggiornare il documento per internal_id: %s", internal_id)

        return jsonify({
            "title": generated.get("title", ""),
            "short_description": generated.get("short_description", ""),
            "full_text": generated.get("full_text", ""),
            "seo": seo,
        }), 200

    except Exception as e:
        logger.exception(f"Errore generazione contenuto AI: {str(e)}")
        return jsonify({"error": "Errore durante la generazione del contenuto."}), 500

@app.route('/api/product-content/<internal_id>', methods=['GET'])
def get_product_content(internal_id):
    product = DocumentModel.get_ai_content(internal_id)
    if not product:
        return jsonify({"error": "Prodotto non trovato"}), 404
    ai = product.get("ai_generated_content", {})
    return jsonify({
        "title": ai.get("title", ""),
        "short_description": ai.get("short_description", ""),
        "full_text": ai.get("full_text", ""),
        "seo": ai.get("seo", {}),
    }), 200

@app.route('/api/generate-product-image', methods=['POST'])
def generate_product_image():
    """
    Endpoint per il recupero/generazione di immagini tramite AI.
    """
    try:
        data = request.json
        internal_id = data.get('internal_id')
        
        if not internal_id:
            return jsonify({"error": "internal_id mancante."}), 400

        # Recuperiamo i dati del prodotto dal DB
        product = DocumentModel.get_product_for_enrichment(internal_id)
        if not product:
            return jsonify({"error": "Prodotto non trovato."}), 404

        processed = product.get("processed_data", {})
        product_name = processed.get("productName", "")
        category = processed.get("categoryName", "N/A")
        
        # 1. Prompt Engineering: Chiediamo a Gemini di descrivere l'immagine ideale
        prompt_image = (
            f"Descrivi in una sola riga in inglese un'immagine pubblicitaria professionale "
            f"per il prodotto '{product_name}' nella categoria '{category}'. "
            f"Stile: studio photography, clean background, 4k."
        )

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return jsonify({"error": "Chiave API Gemini mancante nel file .env"}), 500

        # Per ora simuliamo il link dell'immagine generata (o usiamo un placeholder)
        # Nota: Se hai accesso a Imagen 3 via SDK GenAI, qui andrebbe il metodo di generazione.
        # In alternativa, usiamo un servizio di placeholder dinamico basato sui dati reali.
        
        generated_url = f"https://placehold.co/600x400/000000/FFFFFF/png?text={product_name.replace(' ', '+')}"
        
        # Costruiamo l'oggetto immagine
        image_obj = {
            "url": generated_url,
            "source": "AI_GENERATED",
            "alt_text": f"Rappresentazione AI di {product_name}",
            "created_at": "2026-04-13" # Puoi usare datetime.now()
        }

        # 2. Persistenza su MongoDB via DocumentModel
        success = DocumentModel.update_ai_images(
            internal_id=internal_id,
            image_data=image_obj
        )

        if not success:
            logger.warning("Impossibile salvare l'immagine per internal_id: %s", internal_id)
            return jsonify({"error": "Errore nel salvataggio su database."}), 500

        return jsonify(image_obj), 200

    except Exception as e:
        logger.exception(f"Errore generazione immagine: {str(e)}")
        return jsonify({"error": "Errore interno durante l'elaborazione dell'immagine."}), 500

if __name__ == '__main__':
    logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format='%(asctime)s %(levelname)s %(name)s - %(message)s')
    initialize_database()
    print(f"Backend API in esecuzione su http://{FLASK_HOST}:{FLASK_PORT}")
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)