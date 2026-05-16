from __future__ import annotations
from datetime import datetime
import logging
from pathlib import Path
from typing import Any

from cms_export import build_wordpress_export_envelope, validate_wordpress_export
from db.documents import DocumentModel
from wordpress_wxr import build_wxr_from_wordpress_export

LOGGER = logging.getLogger(__name__)



now = datetime.now().strftime("%H-%M-%S")

WORDPRESS_EXPORT_DIR = Path(__file__).parent / "wordpress"
WORDPRESS_EXPORT_FILENAME = f"wordpress-export<{now}>.xml"


class WordPressXmlGenerationError(RuntimeError):
    pass


class WordPressXmlNoDataError(ValueError):
    pass


def generate_wordpress_xml_file(
    *,
    limit: int = 20,
    output_dir: Path = WORDPRESS_EXPORT_DIR,
    output_filename: str = WORDPRESS_EXPORT_FILENAME,
) -> dict[str, Any]:
    if limit <= 0 or limit > DocumentModel.MAX_EXPORT_BATCH_LIMIT:
        raise ValueError(
            f"Parametro 'limit' deve essere compreso tra 1 e {DocumentModel.MAX_EXPORT_BATCH_LIMIT}"
        )

    products = DocumentModel.get_documents_for_wordpress_export(limit=limit)
    if not products:
        raise WordPressXmlNoDataError("Nessun prodotto pronto per export WordPress.")

    payload = build_wordpress_export_envelope(products)
    validate_wordpress_export(payload, is_envelope=True)

    for item in payload.get("items", []):
        DocumentModel.mark_wordpress_export_preparation(
            internal_id=item.get("internal_id", ""),
            payload_hash=item.get("payload_hash", ""),
            trace_count=len(item.get("transformation_trace", [])),
        )

    wxr_xml = build_wxr_from_wordpress_export(payload, is_envelope=True)

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / output_filename
        output_path.write_text(wxr_xml, encoding="utf-8")
    except OSError as exc:
        raise WordPressXmlGenerationError(
            f"Impossibile salvare il file XML in {output_dir}: {exc}"
        ) from exc

    xml_size_bytes = len(wxr_xml.encode("utf-8"))
    LOGGER.info(
        "WordPress XML generated: file=%s items=%s size_bytes=%s",
        output_path,
        payload.get("total_items", 0),
        xml_size_bytes,
    )

    return {
        "file_path": str(output_path),
        "file_name": output_filename,
        "total_items": payload.get("total_items", 0),
        "size_bytes": xml_size_bytes,
    }
