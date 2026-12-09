"""Prueba efímera de la API con dos endpoints privados de RDS; se ejecuta en EC2."""
import json
import os
import secrets
import subprocess
import sys
import time
from datetime import datetime, timezone
from http.client import HTTPConnection
from pathlib import Path

import psycopg
from psycopg import sql


def http(method, path, expected, data=None):
    conn = HTTPConnection("127.0.0.1", 8080, timeout=5)
    try:
        conn.request(method, path, json.dumps(data) if data else None, {
            "Authorization": "Bearer " + os.environ["ADMIN_TOKEN"], "Content-Type": "application/json"})
        response = conn.getresponse()
        content = response.read()
        if response.status != expected:
            raise RuntimeError(f"{method} {path}: HTTP {response.status}")
        return response.getheader("Location") if expected == 302 else json.loads(content)
    finally:
        conn.close()


def main():
    master = subprocess.check_output(["aws", "secretsmanager", "get-secret-value", "--region",
                                      os.environ["AWS_REGION"], "--secret-id", os.environ["SECRET_ID"],
                                      "--query", "SecretString", "--output", "text"], text=True).strip()
    credentials = {}
    with psycopg.connect(host=os.environ["PRIMARY"], dbname="enlacecorto", user="labadmin",
                         password=master, sslmode="require", connect_timeout=10, autocommit=True) as conn:
        conn.execute(Path("schema.sql").read_text())
        for user in ("app", "reader"):
            credentials[user] = secrets.token_urlsafe(32)
            conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(user), sql.Literal(credentials[user])))
        conn.execute("GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO app")
        conn.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app")
        conn.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO reader")
        lsn = conn.execute("SELECT pg_current_wal_lsn()").fetchone()[0]
        version = conn.execute("SHOW server_version").fetchone()[0]
    with psycopg.connect(host=os.environ["REPLICA"], dbname="enlacecorto", user="labadmin",
                         password=master, sslmode="require", connect_timeout=10, autocommit=True) as standby:
        for _ in range(120):
            if standby.execute("SELECT pg_is_in_recovery() AND pg_last_wal_replay_lsn() >= %s::pg_lsn", (lsn,)).fetchone()[0]:
                break
            time.sleep(1)
        else:
            raise RuntimeError("La réplica no llegó a la posición WAL del esquema")
    del master
    for var, host, user in (("DATABASE_URL", "PRIMARY", "app"), ("READ_DATABASE_URL", "REPLICA", "reader")):
        os.environ[var] = f"postgresql+psycopg://{user}:{credentials[user]}@{os.environ[host]}/enlacecorto?sslmode=require"
    os.environ["ADMIN_TOKEN"] = secrets.token_urlsafe(32)
    api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:create_app", "--factory",
                            "--port", "8080", "--no-access-log"])
    try:
        for _ in range(60):
            try:
                http("GET", "/healthz", 200)
                break
            except ConnectionError:
                time.sleep(1)
        target = "https://example.org/"
        codes = []
        for _ in range(12):
            link = http("POST", "/api/links", 201, {"url": target})
            codes.append(link["code"])
            for _ in range(3):
                if http("GET", link["path"], 302) != target:
                    raise RuntimeError("Destino incorrecto")
        for _ in range(120):
            panel = http("GET", "/api/fase3", 200)
            if panel["replica"]["visitas"] == 36:
                break
            time.sleep(1)
        stats = http("GET", "/api/links/" + codes[0] + "/stats", 200)
        with psycopg.connect(host=os.environ["PRIMARY"], dbname="enlacecorto", user="app",
                             password=credentials["app"], sslmode="require") as conn:
            plan = conn.execute("EXPLAIN (FORMAT JSON) SELECT * FROM visits WHERE code=%s", (codes[0],)).fetchone()[0][0]["Plan"]
        def relations(node):
            if "Relation Name" in node:
                yield node["Relation Name"]
            for child in node.get("Plans", []):
                yield from relations(child)
        scanned = list(relations(plan))
        if (len(panel["particiones"]) != 4 or sum(p["visitas"] for p in panel["particiones"]) != 36
                or panel["replica"] != {"es_replica": True, "visitas": 36}
                or stats["source"] != "read_replica" or stats["total"] != 3 or len(scanned) != 1):
            raise RuntimeError("Conteos, lectura de réplica o plan de consulta inesperados")
        result = dict(fecha_utc=datetime.now(timezone.utc).isoformat(), region=os.environ["AWS_REGION"],
                      motor=version, enlaces=12, redirecciones_http_302=36, panel=panel,
                      estadisticas=stats, particion_consultada=scanned)
        Path("resultado.json").write_text(json.dumps(result))
    finally:
        api.terminate()
        api.wait(timeout=15)


if __name__ == "__main__":
    main()
