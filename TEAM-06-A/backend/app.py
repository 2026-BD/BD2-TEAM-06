import logging
from pathlib import Path
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from data_cleaner import normalize_feed_file
from review_simulator import generate_fake_reviews
from upload_service import extract_upload_payload, save_upload
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)
logger = logging.getLogger(__name__)

@app.route('/api/simulate-reviews', methods=['GET'])
def simulate_reviews():
    """
    Endpoint per il Requisito 5: Simulazione Recensioni.
    """
    category = request.args.get('category')
    product_name = request.args.get('product', '')
    
    if not category:
        return jsonify({"error": "Il parametro 'category' è obbligatorio. Seleziona una categoria dal frontend."}), 400
        
    try:
        count = int(request.args.get('count', 3))
    except ValueError:
        count = 3

    reviews = generate_fake_reviews(product_name, category, count)
    
    return jsonify(reviews)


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

    saved_path = Path(__file__).resolve().parent / "uploads" / "tmp" / file_name
    normalization_result = None
    try:
        normalization_result = normalize_feed_file(saved_path)
        try:
            saved_path.unlink(missing_ok=True)
            logger.info("Temporary upload removed after normalization file=%s", file_name)
        except OSError:
            logger.warning("Normalization succeeded but failed to remove tmp file=%s", file_name, exc_info=True)
    except Exception:
        logger.exception("Normalization step failed for file=%s", file_name)
        normalization_result = {
            "status": "failed",
            "message": "Normalization failed. Check backend logs for details.",
        }

    logger.info(
        "Upload completed: ext=%s size=%s path=%s",
        payload["extension"],
        len(payload["bytes"]),
        "backend/uploads/tmp",
    )
    return jsonify(
        {
            "message": "File uploaded successfully",
            "fileName": file_name,
            "savedTo": "backend/uploads/tmp",
            "normalization": normalization_result,
        }
    )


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

        if not reviews:
            return jsonify({"error": "Nessuna recensione da riassumere."}), 400

        reviews_text = "\n".join([f"- Voto {r['rating']}/5: {r['text']}" for r in reviews])

        prompt = f"Sei un copywriter esperto. Crea un riassunto discorsivo, commerciale e accattivante (massimo 2 frasi) basato ESCLUSIVAMENTE su queste recensioni degli utenti: {reviews_text}"

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return jsonify({"error": "Chiave API Gemini mancante nel file .env"}), 500

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)

        return jsonify({"summary": response.text}), 200

    except Exception as e:
        print(f"Errore Gemini: {str(e)}")
        return jsonify({"error": "Errore durante la generazione della sintesi."}), 500

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s - %(message)s')
    print("Backend API in esecuzione su http://127.0.0.1:3001")
    app.run(host='0.0.0.0', port=3001, debug=True)