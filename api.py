#!/usr/bin/env python3
"""
Flask API for 12 Nigeria Airlines Scrapers
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from airline_scrapers import AIRLINE_CONFIGS, scrape_airline

app = Flask(__name__)
CORS(app)

@app.route('/')
def index():
    return jsonify({
        "service": "Nigeria Airlines Flight Scraper API",
        "airlines": [config["name"] for config in AIRLINE_CONFIGS.values()],
        "endpoints": [f"/scrape/{key}" for key in AIRLINE_CONFIGS.keys()],
        "version": "3.0 - Production Ready"
    })

@app.route('/scrape/<airline>', methods=['POST'])
def scrape_single(airline):
    """Scrape a specific airline"""
    if airline not in AIRLINE_CONFIGS:
        return jsonify({"error": "Airline not found"}), 404
    
    data = request.json
    try:
        result = scrape_airline(
            airline_key=airline,
            departure=data.get('departure', 'Lagos (LOS)'),
            arrival=data.get('arrival', 'Abuja (ABV)'),
            date=data.get('date', '30 Dec 2025'),
            adults=int(data.get('adults', 1)),
            children=int(data.get('children', 0)),
            infants=int(data.get('infants', 0))
        )
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy"})

if __name__ == '__main__':
    print(" Starting Flight Scraper API")
    print(f" {len(AIRLINE_CONFIGS)} airlines available")
    app.run(host='127.0.0.1', port=5000, debug=False)