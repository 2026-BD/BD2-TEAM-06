import pymongo
from datetime import datetime
import json
import csv
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Dict, Any, List

@dataclass
class Product:
    product_id: str
    ean: str
    product_name: str
    brand: str
    category_name: str
    price: float
    product_image: str
    deep_link: str
    product_description: str
    # Il dizionario che conterrà i campi dinamici in base alla categoria
    custom_attributes: Dict[str, Any] = field(default_factory=dict)

    audit_traceability: Dict[str, Any] = field(default_factory=dict)

    def to_json(self):
        return self.__dict__


class DataNormalizer:
    @staticmethod
    def clean_price(price_str: str) -> float:
        if not price_str:
            return 0.0
        clean_str = price_str.replace('€', '').replace(',', '.').strip()
        try:
            return float(clean_str)
        except ValueError:
            return 0.0

    @staticmethod
    def parse_array(array_str: str) -> List[str]:
        if not array_str:
            return []
        return [item.strip() for item in array_str.split('|') if item.strip()]

    @staticmethod
    def parse_boolean(bool_str: str) -> bool:
        return bool_str.strip().upper() == 'TRUE'

class FeedParser:
    def __init__(self, file_path: str):
        self.file_path = file_path

    def _map_to_product(self, row_dict: Dict[str, str]) -> Product:
        price_float = DataNormalizer.clean_price(row_dict.get('price', ''))

        product = Product(
            product_id=row_dict.get('productId', '').strip(),
            ean=row_dict.get('EAN', '').strip(),
            product_name=row_dict.get('productName', '').strip(),
            brand=row_dict.get('brand', '').strip(),
            category_name=row_dict.get('categoryName', '').strip(),
            price=price_float,
            product_image=row_dict.get('productImage', '').strip(),
            deep_link=row_dict.get('deepLink', '').strip(),
            product_description=row_dict.get('productDescription', '').strip()
        )

        cat = product.category_name.lower()

        if cat == 'nutrizione':
            product.custom_attributes = {
                "formato": row_dict.get('formato', '').strip(),
                "gusto": row_dict.get('gusto', '').strip(),
                "peso_netto_grammi": row_dict.get('peso_netto_grammi', '').strip(),
                "allergeni": DataNormalizer.parse_array(row_dict.get('allergeni', '')),
                "vegano": DataNormalizer.parse_boolean(row_dict.get('vegano', '')),
                "senza_glutine": DataNormalizer.parse_boolean(row_dict.get('senza_glutine', ''))
            }
        elif cat == 'esercizio fisico e fitness':
            product.custom_attributes = {
                "tipo_attrezzo": row_dict.get('tipo_attrezzo', '').strip(),
                "materiale": row_dict.get('materiale', '').strip(),
                "peso_kg": row_dict.get('peso_kg', '').strip(),
                "dimensioni_cm": row_dict.get('dimensioni_cm', '').strip(),
                "tipologia_allenamento": DataNormalizer.parse_array(row_dict.get('tipologia_allenamento', ''))
            }
        elif cat == 'cura del corpo':
            product.custom_attributes = {
                "zona_applicazione": DataNormalizer.parse_array(row_dict.get('zona_applicazione', '')),
                "tipo_pelle_consigliata": row_dict.get('tipo_pelle_consigliata', '').strip(),
                "volume_ml": row_dict.get('volume_ml', '').strip(),
                "ingredienti_chiave": DataNormalizer.parse_array(row_dict.get('ingredienti_chiave', '')),
                "bio_certificato": DataNormalizer.parse_boolean(row_dict.get('bio_certificato', ''))
            }

        # Rimuove le chiavi vuote
        product.custom_attributes = {k: v for k, v in product.custom_attributes.items() if v not in ('', [], False)}

        product.audit_traceability = {
            "source_file": self.file_path,       # Nome del file (es. feed_test_mybody.csv)
            "processed_at": datetime.now(),      # Data e ora esatta della trasformazione
            "raw_data": row_dict                 # Tutti i dati ORIGINALI prima di essere puliti
        }

        return product

    def process_csv(self) -> List[Product]:
        products = []
        with open(self.file_path, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file, delimiter=';')
            for row in reader:
                products.append(self._map_to_product(row))
        return products

    def process_xml(self) -> List[Product]:
        products = []
        tree = ET.parse(self.file_path)
        root = tree.getroot()

        for item in root.findall('.//product'):
            row_dict = {child.tag: (child.text or "") for child in item}
            products.append(self._map_to_product(row_dict))

        return products

if __name__ == "__main__":
    print("--- FASE 1: ESTRAZIONE DATI ---")
    
    # 1. Estrai prodotti dal CSV (rimuoviamo il [:1] così li prende tutti)
    print("Lettura file CSV...")
    csv_parser = FeedParser('data/feed_test_mybody.csv')
    products_csv = csv_parser.process_csv()
    
    # 2. Estrai prodotti dall'XML
    print("Lettura file XML...")
    xml_parser = FeedParser('data/feed_test_mybody.xml')
    products_xml = xml_parser.process_xml()
    
    # 3. Uniamo le due liste
    tutti_i_prodotti = products_csv + products_xml
    print(f"Letti in totale {len(tutti_i_prodotti)} prodotti dai file.")

    # Trasformiamo in dizionari (formato compatibile con MongoDB)
    documenti_da_inserire = [p.to_json() for p in tutti_i_prodotti]

    print("\n--- FASE 2: SALVATAGGIO SU MONGODB ---")
    if documenti_da_inserire:
        # Carica la configurazione
        with open('config.json', 'r') as config_file:
            config = json.load(config_file)

        # Connessione al DB
        print("Connessione a MongoDB in corso...")
        client = pymongo.MongoClient(config['mongodb_uri'])
        db = client[config['database_name']]
        collection = db[config['collection_name']]

        # Pulizia test precedenti 
        collection.delete_many({}) 
        
        # Inserimento massivo 
        risultato = collection.insert_many(documenti_da_inserire)
        print(f" SUCCESSO: Inseriti {len(risultato.inserted_ids)} prodotti nel database '{config['database_name']}'!")
        
        print("Salvataggio log di tracciabilità in corso...")
        log_collection = db['ingestion_logs']
        
        log_entry = {
            "timestamp": datetime.now(),
            "operazione": "data_ingestion_iniziale",
            "esito": "successo",
            "file_sorgenti": ["feed_test_mybody.csv", "feed_test_mybody.xml"],
            "record_letti_csv": len(products_csv),
            "record_letti_xml": len(products_xml),
            "record_inseriti_totali": len(risultato.inserted_ids)
        }
        
        log_collection.insert_one(log_entry)
        print(" SUCCESSO: Log salvato correttamente nella collezione 'ingestion_logs'.")

    else:
        print(" Nessun prodotto trovato da inserire.")









