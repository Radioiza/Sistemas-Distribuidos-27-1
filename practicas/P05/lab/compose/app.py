import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg


class Consulta(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        try:
            with psycopg.connect(host="db", dbname="practica", user="equipo",
                                 password=os.environ["DB_PASSWORD"], connect_timeout=4) as conn:
                nombre, unidades = conn.execute(
                    "SELECT nombre, unidades FROM inventario WHERE id = 1"
                ).fetchone()
        except psycopg.Error:
            self.send_error(503, "Base de datos no disponible")
            return
        body = f"Inventario ESCOM: {nombre} | {unidades} unidades\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Consulta).serve_forever()
