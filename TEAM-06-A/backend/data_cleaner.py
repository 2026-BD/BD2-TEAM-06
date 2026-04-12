from __future__ import annotations

import argparse
import csv
import html
import json
import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator

LOGGER_NAME = "data_cleaner"
DEFAULT_LOG_PATH = Path(__file__).resolve().parent / "logs" / "normalization.log"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "uploads" / "cleaned"

CANONICAL_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "productId": ("productId", "aw_product_id", "id", "pId", "merchant_product_id", "mpn", "ean"),
    "productName": ("productName", "product_name", "name"),
    "productDescription": ("productDescription", "description", "desc", "product_short_description"),
    "price": ("price", "search_price", "display_price", "store_price", "buynow"),
    "deepLink": ("deepLink", "aw_deep_link", "merchant_deep_link", "awTrack", "mLink"),
    "productImage": ("productImage", "aw_image_url", "merchant_image_url", "awImage", "mImage", "merchant_thumb_url", "awThumb"),
    "brand": ("brand", "brand_name", "brandName", "merchant_name"),
    "categoryName": ("categoryName", "category_name", "awCat", "mCat", "merchant_category", "proType"),
}


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return value.strip()


def clean_product_description(value: Any) -> str:
    text = _clean_text(value)
    if not text:
        return ""

    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_price(value: Any) -> float | None:
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = _clean_text(value)
    if not text:
        return None

    normalized = re.sub(r"[^0-9,.-]", "", text)
    if not normalized:
        raise ValueError(f"Invalid price value: {value!r}")

    if "," in normalized and "." in normalized:
        if normalized.rfind(",") > normalized.rfind("."):
            normalized = normalized.replace(".", "")
            normalized = normalized.replace(",", ".")
        else:
            normalized = normalized.replace(",", "")
    elif "," in normalized:
        normalized = normalized.replace(",", ".")

    try:
        return float(normalized)
    except ValueError as exc:
        raise ValueError(f"Invalid price value: {value!r}") from exc


def parse_csv_raw(file_path: Path) -> list[dict[str, Any]]:
    """Parse CSV file into a per-product list of dictionaries."""
    logger = logging.getLogger(LOGGER_NAME)
    try:
        return _read_csv_records(file_path)
    except Exception as exc:
        logger.warning("Failed to parse CSV for raw_data: %s", exc)
        return []


def parse_xml_raw(file_path: Path) -> list[dict[str, Any]]:
    """Parse XML file into a per-product list of dictionaries."""
    logger = logging.getLogger(LOGGER_NAME)
    try:
        return _read_xml_records(file_path)
    except Exception as exc:
        logger.warning("Failed to parse XML for raw_data: %s", exc)
        return []


def parse_file_raw(
    file_path: Path, extension: str
) -> list[dict[str, Any]]:
    """Parse uploaded file into raw_data structure based on extension."""
    if extension.lower() == "csv":
        return parse_csv_raw(file_path)
    if extension.lower() == "xml":
        return parse_xml_raw(file_path)
    return []


def _first_non_empty(record: dict[str, Any], candidates: tuple[str, ...]) -> Any:
    for key in candidates:
        if key in record:
            value = record[key]
            text = _clean_text(value)
            if text:
                return value
    return None


def map_to_raw_product_schema(record: dict[str, Any]) -> dict[str, Any]:
    mapped: dict[str, Any] = {}
    for canonical_field, aliases in CANONICAL_FIELD_ALIASES.items():
        mapped[canonical_field] = _first_non_empty(record, aliases)
    return mapped


class RawProduct(BaseModel):
    productId: str
    productName: str
    productDescription: str = ""
    price: float | None = None
    deepLink: HttpUrl | None = None
    productImage: HttpUrl | None = None
    brand: str = Field(default="N/A")
    categoryName: str = Field(default="N/A")

    @field_validator("productId", "productName", mode="before")
    @classmethod
    def validate_required_fields(cls, value: Any) -> str:
        text = _clean_text(value)
        if not text:
            raise ValueError("Field is required and cannot be empty")
        return text

    @field_validator("productDescription", mode="before")
    @classmethod
    def normalize_description(cls, value: Any) -> str:
        return clean_product_description(value)

    @field_validator("price", mode="before")
    @classmethod
    def normalize_price(cls, value: Any) -> float | None:
        return parse_price(value)

    @field_validator("brand", "categoryName", mode="before")
    @classmethod
    def normalize_optional_label(cls, value: Any) -> str:
        text = _clean_text(value)
        return text if text else "N/A"

    @field_validator("deepLink", "productImage", mode="before")
    @classmethod
    def normalize_urls(cls, value: Any) -> str | None:
        text = _clean_text(value)
        return text or None


def _build_logger(log_path: Path = DEFAULT_LOG_PATH) -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    if logger.handlers:
        return logger

    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s - %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger


def _read_csv_records(file_path: Path) -> list[dict[str, Any]]:
    with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        header_line = csv_file.readline()
        csv_file.seek(0)

        if header_line.count(";") >= header_line.count(","):
            delimiter = ";"
        else:
            delimiter = ","

        reader = csv.DictReader(csv_file, delimiter=delimiter)
        return [dict(row) for row in reader]


def _flatten_xml_product(product_node: ET.Element) -> dict[str, Any]:
    flattened: dict[str, Any] = {}

    flattened["id"] = product_node.attrib.get("id", "")

    for key, value in product_node.attrib.items():
        if key not in flattened:
            flattened[key] = value

    for node in product_node.iter():
        if node is product_node:
            continue

        text = (node.text or "").strip()
        if text and node.tag not in flattened:
            flattened[node.tag] = text

    return flattened


def _read_xml_records(file_path: Path) -> list[dict[str, Any]]:
    tree = ET.parse(file_path)
    root = tree.getroot()

    return [_flatten_xml_product(product) for product in root.findall(".//prod")]


def load_feed_records(file_path: Path) -> list[dict[str, Any]]:
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return _read_csv_records(file_path)
    if suffix == ".xml":
        return _read_xml_records(file_path)
    raise ValueError("Unsupported file type. Use .csv or .xml")


def normalize_records(records: list[dict[str, Any]], logger: logging.Logger | None = None) -> tuple[list[dict[str, Any]], int]:
    active_logger = logger or _build_logger()
    cleaned: list[dict[str, Any]] = []
    dropped = 0

    for index, record in enumerate(records, start=1):
        try:
            mapped_record = map_to_raw_product_schema(record)
            normalized = RawProduct.model_validate(mapped_record)
            cleaned.append(normalized.model_dump(mode="json"))
        except ValidationError as exc:
            dropped += 1
            fallback_id = (
                record.get("productId")
                or record.get("aw_product_id")
                or record.get("id")
                or record.get("pId")
                or f"row-{index}"
            )
            reasons = "; ".join(error["msg"] for error in exc.errors())
            active_logger.warning("Dropped record productId=%s reason=%s", fallback_id, reasons)

    return cleaned, dropped


def write_cleaned_records(cleaned_records: list[dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as target:
        json.dump(cleaned_records, target, ensure_ascii=False, indent=2)


def normalize_feed_file(file_path: str | Path, output_path: str | Path | None = None) -> dict[str, Any]:
    source = Path(file_path)
    if not source.exists():
        raise FileNotFoundError(f"Input file not found: {source}")

    logger = _build_logger()
    records = load_feed_records(source)
    cleaned, dropped = normalize_records(records, logger)

    destination = Path(output_path) if output_path else DEFAULT_OUTPUT_DIR / f"{source.stem}_clean.json"
    write_cleaned_records(cleaned, destination)

    logger.info(
        "Normalization completed file=%s total=%s cleaned=%s dropped=%s output=%s",
        source.name,
        len(records),
        len(cleaned),
        dropped,
        destination,
    )

    return {
        "status": "success",
        "sourceFile": source.name,
        "totalRecords": len(records),
        "cleanedRecords": cleaned,
        "cleanedRecordsCount": len(cleaned),
        "droppedRecords": dropped,
        "outputFile": str(destination),
        "logFile": str(DEFAULT_LOG_PATH),
    }


def _build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Normalize and clean product feed files (.csv or .xml)")
    parser.add_argument("input_file", help="Path to the input CSV/XML file")
    parser.add_argument("--output", help="Optional path for cleaned JSON output", default=None)
    return parser


def main() -> None:
    parser = _build_cli_parser()
    args = parser.parse_args()

    result = normalize_feed_file(args.input_file, args.output)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
