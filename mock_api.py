"""One immutable snapshot per run. Only loopback clients can connect."""
import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit


def timestamp(row):
    return row.get("updated_at") if isinstance(row, dict) else None


@contextmanager
def serve(rows: list):
    if not isinstance(rows, list):
        raise ValueError("Expected an array of orders")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            from src.transformer import valid_time
            path = urlsplit(self.path)
            if path.path != "/orders":
                return self.send_error(404)
            params = parse_qs(path.query)
            since = params.get("since", [""])[0]
            try:
                offset = int(params.get("offset", ["0"])[0])
                if offset < 0:
                    raise ValueError
            except ValueError:
                return self.send_error(400)
            # Always expose malformed timestamps for validation.
            selected = [r for r in rows if not valid_time(timestamp(r)) or timestamp(r) >= since]
            body = json.dumps(dict(items=selected[offset:offset+100], total=len(selected))).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/orders"
        finally:
            server.shutdown()
            thread.join()
