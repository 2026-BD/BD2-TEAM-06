import csv
import json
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

    def process_csv(self) -> List[Product]:
        products = []

        with open(self.file_path, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file, delimiter=';')

            for row in reader:
                price_float = DataNormalizer.clean_price(row.get('price', ''))

                product = Product(
                    product_id=row.get('productId', '').strip(),
                    ean=row.get('EAN', '').strip(),
                    product_name=row.get('productName', '').strip(),
                    brand=row.get('brand', '').strip(),
                    category_name=row.get('categoryName', '').strip(),
                    price=price_float,
                    product_image=row.get('productImage', '').strip(),
                    deep_link=row.get('deepLink', '').strip(),
                    product_description=row.get('productDescription', '').strip()
                )

                cat = product.category_name.lower()

                if cat == 'nutrizione':
                    product.custom_attributes = {
                        "formato": row.get('formato', '').strip(),
                        "gusto": row.get('gusto', '').strip(),
                        "peso_netto_grammi": row.get('peso_netto_grammi', '').strip(),
                        "allergeni": DataNormalizer.parse_array(row.get('allergeni', '')),
                        "vegano": DataNormalizer.parse_boolean(row.get('vegano', '')),
                        "senza_glutine": DataNormalizer.parse_boolean(row.get('senza_glutine', ''))
                    }
                elif cat == 'esercizio fisico e fitness':
                    product.custom_attributes = {
                        "tipo_attrezzo": row.get('tipo_attrezzo', '').strip(),
                        "materiale": row.get('materiale', '').strip(),
                        "peso_kg": row.get('peso_kg', '').strip(),
                        "dimensioni_cm": row.get('dimensioni_cm', '').strip(),
                        "tipologia_allenamento": DataNormalizer.parse_array(row.get('tipologia_allenamento', ''))
                    }
                elif cat == 'cura del corpo':
                    product.custom_attributes = {
                        "zona_applicazione": DataNormalizer.parse_array(row.get('zona_applicazione', '')),
                        "tipo_pelle_consigliata": row.get('tipo_pelle_consigliata', '').strip(),
                        "volume_ml": row.get('volume_ml', '').strip(),
                        "ingredienti_chiave": DataNormalizer.parse_array(row.get('ingredienti_chiave', '')),
                        "bio_certificato": DataNormalizer.parse_boolean(row.get('bio_certificato', ''))
                    }

                product.custom_attributes = {k: v for k, v in product.custom_attributes.items() if
                                             v not in ('', [], False)}

                products.append(product)

        return products

if __name__ == "__main__":
    parser = FeedParser('data/feed_test_mybody.csv')
    parsed_products = parser.process_csv()

    for p in parsed_products:
        print(json.dumps(p.to_json(), indent=2, ensure_ascii=False))