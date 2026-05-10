import os
import logging
import time
import uuid

from pathlib import Path
from config import load_backend_env
from config import get_env_bool, get_env_int, get_env_value
from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from cms_export import (
    build_wordpress_export_envelope,
    build_wordpress_export_item,
    validate_wordpress_export,
)
from wordpress_wxr import build_wxr_from_wordpress_export
from wordpress_sync import (
    WordPressSyncConfigError,
    WordPressSyncError,
    sync_wordpress_envelope,
    sync_wordpress_item,
)
from wordpress_export_service import (
    WordPressXmlGenerationError,
    WordPressXmlNoDataError,
    generate_wordpress_xml_file,
)
from data_cleaner import normalize_feed_file, parse_file_raw
from db.documents import DocumentModel
from db.mongo import initialize_database
from review_simulator import generate_fake_reviews
from upload_service import extract_upload_payload, save_upload
from dotenv import load_dotenv
from google import genai
from datetime import datetime
from ddgs import DDGS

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
    try:
        data = request.json
        internal_id = data.get('internal_id')
        
        collection = DocumentModel.get_collection()
        product = collection.find_one({"internal_id": internal_id})
        
        if not product: 
            return jsonify({"error": "Prodotto non trovato"}), 404

        processed = product.get("processed_data", {})
        ai_content = product.get("ai_generated_content", {}) or {}
        gallery = ai_content.get("images", [])

        original_obj = None
        if not gallery:
            original_url = processed.get("productImage")
            if original_url:
                original_obj = {
                    "id": str(uuid.uuid4()),  
                    "url": original_url,
                    "source": "ORIGINAL_FEED",
                    "created_at": datetime.now().isoformat()
                }
                DocumentModel.update_ai_images(internal_id, original_obj)
                logger.info(f"Backup immagine originale eseguito per {internal_id}")

        product_name = processed.get("productName", "")
        category = processed.get("categoryName", "")
        search_query = f"{product_name} {category} product photography"
        
        final_image_url = None
        
        for i in range(5):
            try:
                with DDGS() as ddgs:
                    results = list(ddgs.images(search_query, max_results=1))
                    if results:
                        final_image_url = results[0]['image']
                        break 
            except Exception as e:
                print(f"Tentativo {i+1} fallito (Ratelimit?). Attendo...")
                time.sleep(1.5) 

        if not final_image_url:
            print("Fallback: Uso immagine generica di alta qualità")
            final_image_url = f"https://images.unsplash.com/photo-1521412644187-c49fa0b4e6a5?q=80&w=1000&auto=format&fit=crop" 

        image_obj = {
            "id": str(uuid.uuid4()), 
            "url": final_image_url,
            "source": "WEB_FETCH_STABLE",
            "created_at": datetime.now().isoformat()
        }

        DocumentModel.update_ai_images(internal_id, image_obj)
        
        return jsonify({
            "generated_image": image_obj,
            "backup_image": original_obj
        }), 200

    except Exception as e:
        logger.exception(f"ERRORE GENERAZIONE IMMAGINE: {str(e)}")
        return jsonify({"error": str(e)}), 500
    
@app.route('/api/set-main-image', methods=['POST'])
def set_main_image():
    try:
        data = request.json
        internal_id = data.get('internal_id')
        new_url = data.get('url')
        
        collection = DocumentModel.get_collection()
        product = collection.find_one({"internal_id": internal_id})
        
        if not product:
            return jsonify({"error": "Prodotto non trovato"}), 404

        current_main_img = product.get("processed_data", {}).get("productImage")
        gallery = product.get("ai_generated_content", {}).get("images", [])

        is_already_in_gallery = any(img.get('url') == current_main_img for img in gallery)
        
        backup_obj = None
        if current_main_img and not is_already_in_gallery:
            backup_obj = {
                "id": str(uuid.uuid4()),  
                "url": current_main_img,
                "source": "PREVIOUS_MAIN_BACKUP",
                "created_at": datetime.now().isoformat()
            }
            collection.update_one(
                {"internal_id": internal_id},
                {"$addToSet": {"ai_generated_content.images": backup_obj}}
            )

        success = DocumentModel.update_product_main_image(internal_id, new_url)
        
        if success:
            return jsonify({"status": "success", "backup_image": backup_obj}), 200
        return jsonify({"error": "Update failed"}), 500
        
    except Exception as e:
        logger.exception(f"Errore critico in set_main_image: {str(e)}")
        return jsonify({"error": str(e)}), 500
    
@app.route('/api/delete-image', methods=['POST'])
def delete_image():
    data = request.json
    success = DocumentModel.remove_gallery_image(
        data.get('internal_id'), 
        data.get('id'),  
        data.get('url')
    )
    if success:
        return jsonify({"status": "success"}), 200
    return jsonify({"error": "Not found"}), 404


@app.route('/api/export/wordpress/<internal_id>', methods=['GET'])
def export_wordpress_single(internal_id):
    try:
        product = DocumentModel.get_document_for_wordpress_export(internal_id)
        if not product:
            return jsonify({"error": "Prodotto non trovato o non pronto per export WordPress"}), 404

        payload = build_wordpress_export_item(product)
        validate_wordpress_export(payload, is_envelope=False)

        DocumentModel.mark_wordpress_export_preparation(
            internal_id=internal_id,
            payload_hash=payload.get("payload_hash", ""),
            trace_count=len(payload.get("transformation_trace", [])),
        )
        return jsonify(payload), 200
    except Exception:
        logger.exception("Errore durante export WordPress singolo")
        return jsonify({"error": "Errore durante la costruzione dell'export WordPress"}), 500


@app.route('/api/export/wordpress', methods=['GET'])
def export_wordpress_batch():
    try:
        limit = int(request.args.get("limit", 20))
    except ValueError:
        return jsonify({"error": "Parametro 'limit' deve essere un numero intero valido"}), 400

    if limit <= 0:
        return jsonify({"error": "Parametro 'limit' deve essere > 0"}), 400
    if limit > DocumentModel.MAX_EXPORT_BATCH_LIMIT:
        return jsonify({"error": f"Parametro 'limit' deve essere <= {DocumentModel.MAX_EXPORT_BATCH_LIMIT}"}), 400

    try:
        products = DocumentModel.get_documents_for_wordpress_export(limit=limit)
        payload = build_wordpress_export_envelope(products)
        validate_wordpress_export(payload, is_envelope=True)

        for item in payload.get("items", []):
            DocumentModel.mark_wordpress_export_preparation(
                internal_id=item.get("internal_id", ""),
                payload_hash=item.get("payload_hash", ""),
                trace_count=len(item.get("transformation_trace", [])),
            )
        return jsonify(payload), 200
    except Exception:
        logger.exception("Errore durante export WordPress batch")
        return jsonify({"error": "Errore durante la costruzione dell'export WordPress batch"}), 500


@app.route('/api/export/wordpress/wxr/<internal_id>', methods=['GET'])
def export_wordpress_wxr_single(internal_id):
    try:
        product = DocumentModel.get_document_for_wordpress_export(internal_id)
        if not product:
            return jsonify({"error": "Prodotto non trovato o non pronto per export WordPress"}), 404

        payload = build_wordpress_export_item(product)
        validate_wordpress_export(payload, is_envelope=False)

        DocumentModel.mark_wordpress_export_preparation(
            internal_id=internal_id,
            payload_hash=payload.get("payload_hash", ""),
            trace_count=len(payload.get("transformation_trace", [])),
        )

        wxr = build_wxr_from_wordpress_export(payload, is_envelope=False)
        filename = f"wordpress-export-{internal_id}.xml"
        return Response(
            wxr,
            mimetype="application/xml",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception:
        logger.exception("Errore durante export WordPress WXR singolo")
        return jsonify({"error": "Errore durante la costruzione del WXR WordPress"}), 500


@app.route('/api/export/wordpress/wxr', methods=['GET'])
def export_wordpress_wxr_batch():
    try:
        limit = int(request.args.get("limit", 20))
    except ValueError:
        return jsonify({"error": "Parametro 'limit' deve essere un numero intero valido"}), 400

    if limit <= 0:
        return jsonify({"error": "Parametro 'limit' deve essere > 0"}), 400
    if limit > DocumentModel.MAX_EXPORT_BATCH_LIMIT:
        return jsonify({"error": f"Parametro 'limit' deve essere <= {DocumentModel.MAX_EXPORT_BATCH_LIMIT}"}), 400

    try:
        products = DocumentModel.get_documents_for_wordpress_export(limit=limit)
        payload = build_wordpress_export_envelope(products)
        validate_wordpress_export(payload, is_envelope=True)

        for item in payload.get("items", []):
            DocumentModel.mark_wordpress_export_preparation(
                internal_id=item.get("internal_id", ""),
                payload_hash=item.get("payload_hash", ""),
                trace_count=len(item.get("transformation_trace", [])),
            )

        wxr = build_wxr_from_wordpress_export(payload, is_envelope=True)
        filename = "wordpress-export-batch.xml"
        return Response(
            wxr,
            mimetype="application/xml",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception:
        logger.exception("Errore durante export WordPress WXR batch")
        return jsonify({"error": "Errore durante la costruzione del WXR WordPress batch"}), 500


@app.route('/api/generate-wordpress-xml', methods=['POST'])
def generate_wordpress_xml():
    payload = request.get_json(silent=True) or {}
    limit_raw = payload.get("limit", 20)

    try:
        limit = int(limit_raw)
    except (TypeError, ValueError):
        return jsonify({"error": "Parametro 'limit' deve essere un numero intero valido"}), 400

    try:
        result = generate_wordpress_xml_file(limit=limit)
        return jsonify(
            {
                "message": "File XML WordPress generato con successo.",
                "filePath": result["file_path"],
                "fileName": result["file_name"],
                "totalItems": result["total_items"],
                "sizeBytes": result["size_bytes"],
            }
        ), 200
    except WordPressXmlNoDataError as exc:
        logger.warning("Nessun dato disponibile per export XML WordPress: %s", exc)
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except WordPressXmlGenerationError as exc:
        logger.exception("Errore filesystem durante generazione XML WordPress")
        return jsonify({"error": str(exc)}), 500
    except Exception:
        logger.exception("Errore interno durante generazione XML WordPress")
        return jsonify({"error": "Errore interno durante la generazione del file XML WordPress"}), 500


@app.route('/api/sync/wordpress/<internal_id>', methods=['POST'])
def sync_wordpress_single(internal_id):
    payload_hash = ""
    try:
        product = DocumentModel.get_document_for_wordpress_export(internal_id)
        if not product:
            return jsonify({"error": "Prodotto non trovato o non pronto per sync WordPress"}), 404

        payload = build_wordpress_export_item(product)
        validate_wordpress_export(payload, is_envelope=False)
        payload_hash = payload.get("payload_hash", "")

        DocumentModel.mark_wordpress_export_preparation(
            internal_id=internal_id,
            payload_hash=payload_hash,
            trace_count=len(payload.get("transformation_trace", [])),
        )

        sync_result = sync_wordpress_item(payload)
        DocumentModel.mark_wordpress_sync_result(
            internal_id=internal_id,
            synced=True,
            payload_hash=payload_hash,
            wp_post_id=sync_result.get("wp_post_id"),
        )
        return jsonify(sync_result), 200
    except WordPressSyncConfigError as exc:
        logger.exception("Configurazione WordPress non valida")
        return jsonify({"error": str(exc)}), 500
    except WordPressSyncError as exc:
        logger.exception("Errore sync WordPress singolo")
        DocumentModel.mark_wordpress_sync_result(
            internal_id=internal_id,
            synced=False,
            payload_hash=payload_hash,
            error_message=str(exc),
        )
        return jsonify({"error": f"Sync WordPress fallita: {exc}"}), 502
    except Exception:
        logger.exception("Errore durante sync WordPress singolo")
        if payload_hash:
            DocumentModel.mark_wordpress_sync_result(
                internal_id=internal_id,
                synced=False,
                payload_hash=payload_hash,
                error_message="Errore interno backend durante sync WordPress",
            )
        return jsonify({"error": "Errore durante il sync WordPress"}), 500


@app.route('/api/sync/wordpress', methods=['POST'])
def sync_wordpress_batch():
    try:
        limit = int(request.args.get("limit", 20))
    except ValueError:
        return jsonify({"error": "Parametro 'limit' deve essere un numero intero valido"}), 400

    if limit <= 0:
        return jsonify({"error": "Parametro 'limit' deve essere > 0"}), 400
    if limit > DocumentModel.MAX_EXPORT_BATCH_LIMIT:
        return jsonify({"error": f"Parametro 'limit' deve essere <= {DocumentModel.MAX_EXPORT_BATCH_LIMIT}"}), 400

    try:
        products = DocumentModel.get_documents_for_wordpress_export(limit=limit)
        payload = build_wordpress_export_envelope(products)
        validate_wordpress_export(payload, is_envelope=True)

        for item in payload.get("items", []):
            DocumentModel.mark_wordpress_export_preparation(
                internal_id=item.get("internal_id", ""),
                payload_hash=item.get("payload_hash", ""),
                trace_count=len(item.get("transformation_trace", [])),
            )

        sync_result = sync_wordpress_envelope(payload)
        for item_result in sync_result.get("items", []):
            DocumentModel.mark_wordpress_sync_result(
                internal_id=item_result.get("internal_id", ""),
                synced=item_result.get("status") == "success",
                payload_hash=item_result.get("payload_hash", ""),
                wp_post_id=item_result.get("wp_post_id"),
                error_message=item_result.get("error"),
            )
        return jsonify(sync_result), 200
    except WordPressSyncConfigError as exc:
        logger.exception("Configurazione WordPress non valida")
        return jsonify({"error": str(exc)}), 500
    except Exception:
        logger.exception("Errore durante sync WordPress batch")
        return jsonify({"error": "Errore durante il sync batch WordPress"}), 500

if __name__ == '__main__':
    logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format='%(asctime)s %(levelname)s %(name)s - %(message)s')
    initialize_database()
    print(f"Backend API in esecuzione su http://{FLASK_HOST}:{FLASK_PORT}")
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
