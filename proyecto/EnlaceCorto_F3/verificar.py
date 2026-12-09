"""Prueba funcional de la API, las particiones y la replicación en el laboratorio local."""
import argparse
from datetime import datetime, timezone
from http.client import HTTPConnection
import json
from pathlib import Path
import time

from lab import WEB_PORT, connect, settings


def request(method, path, expected, body=None):
    headers = {"Authorization": "Bearer " + settings()["panel"], "Content-Type": "application/json"}
    http = HTTPConnection("127.0.0.1", WEB_PORT, timeout=5)
    try:
        http.request(method, path, json.dumps(body) if body else None, headers)
        response = http.getresponse()
        content = response.read()
        if response.status != expected:
            raise RuntimeError(f"{method} {path} devolvió {response.status}, se esperaba {expected}")
        if response.status == 302:
            return response.getheader("Location")
        return json.loads(content) if content else None
    finally:
        http.close()


def scanned(node):
    if "Relation Name" in node:
        yield node["Relation Name"]
    for child in node.get("Plans", []):
        yield from scanned(child)


def check():
    destination = "https://example.org/"
    codes = []
    for _ in range(12):
        link = request("POST", "/api/links", 201, {"url": destination})
        codes.append(link["code"])
        for _ in range(3):
            if request("GET", link["path"], 302) != destination:
                raise RuntimeError("La redirección cambió el destino")
    with connect() as primary, connect("replica", "reader") as replica:
        by_partition = dict(primary.execute("""
            SELECT tableoid::regclass::text, count(*) FROM visits
            WHERE code = ANY(%s) GROUP BY tableoid ORDER BY 1
        """, (codes,)).fetchall())
        deadline = time.monotonic() + 15
        while True:
            replicated = replica.execute("SELECT count(*) FROM visits WHERE code = ANY(%s)", (codes,)).fetchone()[0]
            if replicated == 36 or time.monotonic() >= deadline:
                break
            time.sleep(0.1)
        plan = primary.execute("EXPLAIN (FORMAT JSON) SELECT count(*) FROM visits WHERE code=%s",
                               (codes[0],)).fetchone()[0][0]["Plan"]
        relations = list(scanned(plan))
        state = primary.execute("SELECT state, sync_state FROM pg_stat_replication WHERE application_name='enlace_f3'").fetchone()
        version = primary.execute("SHOW server_version").fetchone()[0]
    panel = request("GET", "/api/fase3", 200)
    stats = request("GET", "/api/links/" + codes[0] + "/stats", 200)
    if (sum(by_partition.values()) != replicated or replicated != 36 or len(relations) != 1
            or relations[0] not in by_partition or state != ("streaming", "async")
            or len(panel["particiones"]) != 4 or not panel["replica"]["es_replica"]
            or stats["source"] != "read_replica" or stats["total"] != 3):
        raise RuntimeError("La evidencia no concuerda entre el primario, la réplica y la API")
    return {"fecha_utc": datetime.now(timezone.utc).isoformat(), "entorno": "PostgreSQL local",
            "version_pg": version, "enlaces_de_la_prueba": codes, "redirecciones_302": 36,
            "visitas_de_la_prueba_por_particion": by_partition, "visitas_de_la_prueba_en_replica": replicated,
            "estado_streaming": list(state), "relaciones_consultadas_para_primer_codigo": relations,
            "estadisticas_del_primer_codigo": stats, "panel_al_final": panel}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guardar", type=Path, help="Archivo JSON nuevo para la evidencia")
    args = parser.parse_args()
    output = json.dumps(check(), ensure_ascii=False, indent=2)
    if args.guardar:
        with args.guardar.open("x", encoding="utf-8") as f:
            f.write(output + "\n")
    print(output)
