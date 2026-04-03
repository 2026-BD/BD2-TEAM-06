from flask import Flask, request, jsonify
from flask_cors import CORS
from review_simulator import generate_fake_reviews

app = Flask(__name__)
CORS(app)

@app.route('/api/simulate-reviews', methods=['GET'])
def simulate_reviews():
    """
    Endpoint per il Requisito 5: Simulazione Recensioni.
    """
    category = request.args.get('category')
    
    if not category:
        return jsonify({"error": "Il parametro 'category' è obbligatorio. Seleziona una categoria dal frontend."}), 400
        
    try:
        count = int(request.args.get('count', 3))
    except ValueError:
        count = 3

    reviews = generate_fake_reviews(category, count)
    
    return jsonify(reviews)

if __name__ == '__main__':
    print("🚀 Backend API in esecuzione su http://127.0.0.1:5000")
    app.run(debug=True, port=5000)