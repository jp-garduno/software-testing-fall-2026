"""MiniMarket, una API local de catálogo y cotización de carrito."""

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


CATEGORIES = (
    "Cuaderno", "Pluma", "Calculadora", "Mochila", "Acuarela",
    "Marcador", "Pincel", "Regla", "Carpeta", "Libreta",
)
VARIANTS = (
    "azul", "rojo", "verde", "negro", "gris", "blanco",
    "mediano", "escolar", "profesional", "compacto", "reciclado", "metalico",
)
PRODUCTS = {
    index: {"id": index, "nombre": f"{category} {variant}", "precio_centavos": 2000 + index * 125}
    for index, (category, variant) in enumerate(
        ((category, variant) for category in CATEGORIES for variant in VARIANTS), start=1
    )
}
CATALOG_PROVIDER = threading.Lock()
CATALOG_SLOTS = threading.BoundedSemaphore(7)


class StoreHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, _format, *_args):
        pass

    def reply(self, status, payload, *, retry_after=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if retry_after is not None:
            self.send_header("Retry-After", str(retry_after))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/salud":
            self.reply(200, {"estado": "ok"})
        elif url.path == "/api/productos":
            query = parse_qs(url.query).get("q", [""])[0].casefold()
            self.search(query)
        elif url.path.startswith("/api/productos/"):
            product_id = url.path.rsplit("/", 1)[1]
            product = PRODUCTS.get(int(product_id)) if product_id.isascii() and product_id.isdecimal() else None
            self.reply(200, product) if product else self.reply(404, {"error": "producto_no_encontrado"})
        else:
            self.reply(404, {"error": "ruta_no_encontrada"})

    def search(self, query):
        if not CATALOG_SLOTS.acquire(blocking=False):
            self.reply(503, {"error": "catalogo_ocupado"}, retry_after=1)
            return
        try:
            with CATALOG_PROVIDER:
                # Simula el tiempo de servicio de un proveedor de catálogo serial.
                time.sleep(0.045)
                matches = [product for product in PRODUCTS.values() if query in product["nombre"].casefold()]
        finally:
            CATALOG_SLOTS.release()
        self.reply(200, matches)

    def do_POST(self):
        if self.path != "/api/carrito":
            self.reply(404, {"error": "ruta_no_encontrada"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 4096:
                self.close_connection = True
                raise ValueError("longitud fuera de rango")
            data = json.loads(self.rfile.read(length))
            product_id = data["producto_id"]
            quantity = data["cantidad"]
        except (KeyError, TypeError, ValueError):
            self.reply(400, {"error": "carrito_invalido"})
            return
        if type(product_id) is not int or type(quantity) is not int or not 1 <= quantity <= 10:
            self.reply(400, {"error": "carrito_invalido"})
            return
        product = PRODUCTS.get(product_id)
        if product is None:
            self.reply(404, {"error": "producto_no_encontrado"})
            return
        self.reply(201, {
            "producto_id": product_id,
            "cantidad": quantity,
            "total_centavos": quantity * product["precio_centavos"],
        })


class LocalStore(ThreadingHTTPServer):
    request_queue_size = 128


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=8091, type=int)
    args = parser.parse_args()
    with LocalStore(("127.0.0.1", args.port), StoreHandler) as server:
        server.serve_forever()
