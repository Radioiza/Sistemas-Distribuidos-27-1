"""Servicio de inventario para vm-backend-01. Ejecutar con Python 3."""
import argparse
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def preparar(ruta):
    with closing(sqlite3.connect(ruta)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS inventario (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, unidades INTEGER NOT NULL)")
        db.execute("INSERT OR IGNORE INTO inventario VALUES (1, 'Adaptador de red', 4)")


class Inventario(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/inventario":
            self.send_error(404)
            return
        with closing(sqlite3.connect(self.server.ruta)) as db:
            db.row_factory = sqlite3.Row
            filas = db.execute("SELECT id, nombre, unidades FROM inventario ORDER BY id")
            respuesta = json.dumps([dict(fila) for fila in filas]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(respuesta)))
        self.end_headers()
        self.wfile.write(respuesta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--db", type=Path, default=Path("inventario.db"))
    args = parser.parse_args()
    preparar(args.db)
    with ThreadingHTTPServer((args.bind, args.port), Inventario) as servidor:
        servidor.ruta = args.db
        servidor.serve_forever()
