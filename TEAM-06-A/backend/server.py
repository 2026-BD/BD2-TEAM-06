from __future__ import annotations

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PORT = 3001
ALLOWED_EXTENSIONS = {"csv", "xml"}
UPLOAD_DIR = Path(__file__).resolve().parent / "uploads" / "tmp"


class UploadHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict[str, str]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Original-Name")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Original-Name")
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)

        if parsed.path != "/upload":
            self._send_json(404, {"error": "Route not found"})
            return

        ext = parse_qs(parsed.query).get("ext", [""])[0].lower().strip()
        if ext not in ALLOWED_EXTENSIONS:
            self._send_json(400, {"error": "Only .csv and .xml files are allowed"})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            self._send_json(400, {"error": "Request body is empty"})
            return

        file_bytes = self.rfile.read(content_length)

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = int(time.time() * 1000)
        file_name = f"{timestamp}.{ext}"
        destination = UPLOAD_DIR / file_name

        # Avoid collisions if two uploads happen in the same millisecond.
        suffix = 1
        while destination.exists():
            file_name = f"{timestamp}_{suffix}.{ext}"
            destination = UPLOAD_DIR / file_name
            suffix += 1

        destination.write_bytes(file_bytes)

        self._send_json(
            200,
            {
                "message": "File uploaded successfully",
                "fileName": file_name,
                "savedTo": "backend/uploads/tmp",
            },
        )


def run_server() -> None:
    server = ThreadingHTTPServer(("", PORT), UploadHandler)
    print(f"Upload server listening on http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down upload server")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
