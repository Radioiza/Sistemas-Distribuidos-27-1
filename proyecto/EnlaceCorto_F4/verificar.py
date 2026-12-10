"""Prueba de la fase 4: balanceo, tolerancia a la caída de una instancia y autoescalado.

Todo el tráfico entra por el balanceador (lab.WEB_PORT). Fases de la prueba:
  1. Funcional: 12 enlaces, cada uno con 3 redirecciones, y comprobación de partición y réplica (igual que F3).
  2. Carga: 20 sol/s de lazo abierto durante 75 s sobre /r/{code}; a los 30 s se termina
     abruptamente una instancia (POST /lb/simular-falla).
  3. Reposo: 2 sol/s durante 45 s para observar el escalado de entrada.
Criterios (PROPUESTA y docs/slo.md): ≥ 99 % de redirecciones correctas y p95 < 500 ms a 20 sol/s,
estadísticas en la réplica en menos de 60 s, reemplazo de la instancia caída y escalado de salida y entrada.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import random
import time

import httpx

from lab import WEB_PORT, connect, settings

BASE = f"http://127.0.0.1:{WEB_PORT}"
DESTINO = "https://example.org/"


def percentil(valores, p):
    orden = sorted(valores)
    return round(orden[min(len(orden) - 1, math.ceil(p * len(orden)) - 1)], 1) if orden else None


async def generar(cliente, codigos, tasa, segundos, registros, accion=None):
    """Lazo abierto: lanza una solicitud cada 1/tasa s sin esperar a la anterior."""
    async def una(code):
        inicio = time.perf_counter()
        try:
            r = await cliente.get(f"/r/{code}", follow_redirects=False, timeout=5)
            ok = r.status_code == 302 and r.headers.get("location") == DESTINO
            registros.append({"t": time.time(), "ms": (time.perf_counter() - inicio) * 1000,
                              "estado": r.status_code, "ok": ok, "code": code,
                              "instancia": r.headers.get("x-instance-id", "-")})
        except httpx.HTTPError as exc:
            registros.append({"t": time.time(), "ms": (time.perf_counter() - inicio) * 1000,
                              "estado": type(exc).__name__, "ok": False, "code": code, "instancia": "-"})

    tareas, t0 = [], time.perf_counter()
    for i in range(int(tasa * segundos)):
        objetivo = t0 + i / tasa
        await asyncio.sleep(max(0, objetivo - time.perf_counter()))
        if accion and i == accion[0]:
            tareas.append(asyncio.create_task(accion[1]()))
        tareas.append(asyncio.create_task(una(random.choice(codigos))))
    await asyncio.gather(*tareas)


def resumen(registros):
    tiempos = [r["ms"] for r in registros]
    reparto = {}
    for r in registros:
        reparto[r["instancia"]] = reparto.get(r["instancia"], 0) + 1
    correctas = sum(r["ok"] for r in registros)
    return {"solicitudes": len(registros), "redirecciones_correctas": correctas,
            "porcentaje_correctas": round(100 * correctas / len(registros), 2),
            "fallidas": {str(e): sum(1 for r in registros if not r["ok"] and r["estado"] == e)
                         for e in {r["estado"] for r in registros if not r["ok"]}},
            "p50_ms": percentil(tiempos, .50), "p95_ms": percentil(tiempos, .95),
            "p99_ms": percentil(tiempos, .99), "max_ms": round(max(tiempos), 1),
            "por_instancia": dict(sorted(reparto.items()))}


async def prueba():
    cabeceras = {"Authorization": "Bearer " + settings()["panel"]}
    async with httpx.AsyncClient(base_url=BASE, headers=cabeceras,
                                 limits=httpx.Limits(max_connections=100)) as cliente:
        inicial = (await cliente.get("/lb/estado")).json()
        # 1. Funcional
        codigos, instancias_escritura = [], set()
        for _ in range(12):
            r = await cliente.post("/api/links", json={"url": DESTINO})
            r.raise_for_status()
            codigos.append(r.json()["code"])
            instancias_escritura.add(r.headers["x-instance-id"])
        funcional = []
        for code in codigos:
            for _ in range(3):
                r = await cliente.get(f"/r/{code}")
                funcional.append(r.status_code == 302 and r.headers["location"] == DESTINO)
        if not all(funcional) or len(instancias_escritura) < 2:
            raise RuntimeError("La prueba funcional falló o una sola instancia atendió todas las escrituras")

        # 2. Carga con caída simulada a los 30 s
        carga, caida = [], {}

        async def tirar():
            r = await cliente.post("/lb/simular-falla")
            caida.update(r.json(), t=time.time())
        inicio_carga = time.time()
        await generar(cliente, codigos, 20, 75, carga, accion=(600, tirar))
        en_carga = (await cliente.get("/lb/estado")).json()

        # 3. Reposo para observar el escalado de entrada
        reposo = []
        await generar(cliente, codigos, 2, 45, reposo)
        final = (await cliente.get("/lb/estado")).json()
        eventos = (await cliente.get("/lb/eventos")).json()

        # Consistencia con la réplica (≤ 60 s) y estadísticas vía API
        esperadas = 36 + sum(1 for r in carga + reposo if r["estado"] == 302)
        t_rep = time.monotonic()
        with connect() as primario, connect("replica", "reader") as replica:
            en_primario = primario.execute("SELECT count(*) FROM visits WHERE code = ANY(%s)", (codigos,)).fetchone()[0]
            while True:
                en_replica = replica.execute("SELECT count(*) FROM visits WHERE code = ANY(%s)", (codigos,)).fetchone()[0]
                if en_replica == en_primario or time.monotonic() - t_rep > 60:
                    break
                await asyncio.sleep(0.1)
            retraso_replica_s = round(time.monotonic() - t_rep, 2)
            streaming = primario.execute("SELECT state, sync_state FROM pg_stat_replication "
                                         "WHERE application_name='enlace_f4'").fetchone()
            version = primario.execute("SHOW server_version").fetchone()[0]
        stats = 0
        for code in codigos:
            stats += (await cliente.get(f"/api/links/{code}/stats")).json()["total"]

    tipos = [e["tipo"] for e in eventos if e["t"] >= inicio_carga]
    caida_t = caida.get("t", 0)
    reemplazo = next((e for e in eventos if e["tipo"] == "lanzamiento" and "reemplazo" in e["detalle"]
                      and e["t"] >= caida_t), None)
    en_servicio = next((e for e in eventos if e["tipo"] == "en_servicio" and reemplazo
                        and e["t"] >= reemplazo["t"]), None)
    durante_falla = [r for r in carga if caida_t <= r["t"] <= caida_t + 5]
    res_carga = resumen(carga)
    criterios = {
        "redirecciones_correctas_>=99%": res_carga["porcentaje_correctas"] >= 99,
        "p95_<500ms_a_20_sol_s": res_carga["p95_ms"] < 500,
        "escalado_de_salida": "escalado_salida" in tipos,
        "falla_detectada_y_reemplazada": bool(reemplazo and en_servicio),
        "escalado_de_entrada": "escalado_entrada" in tipos,
        "replica_consistente_<60s": en_replica == en_primario == esperadas and retraso_replica_s < 60,
        "estadisticas_api_coinciden": stats == esperadas,
        "streaming_async": tuple(streaming or ()) == ("streaming", "async"),
    }
    return {
        "fecha_utc": datetime.now(timezone.utc).isoformat(), "entorno": "PostgreSQL local + balanceador local",
        "version_pg": version, "instancias_al_inicio": [i["id"] for i in inicial["instancias"]],
        "funcional": {"enlaces": len(codigos), "redirecciones_302": len(funcional),
                      "instancias_que_atendieron_escrituras": sorted(instancias_escritura)},
        "carga_20_sol_s_75_s": res_carga,
        "ventana_5_s_tras_la_caida": resumen(durante_falla) if durante_falla else None,
        "reposo_2_sol_s_45_s": resumen(reposo),
        "instancia_terminada": caida.get("terminada"),
        "recuperacion_s": round(en_servicio["t"] - caida_t, 1) if en_servicio else None,
        "instancias_al_final_de_la_carga": [i["id"] for i in en_carga["instancias"]],
        "instancias_al_final": [i["id"] for i in final["instancias"]],
        "eventos": [{"s": round(e["t"] - inicio_carga, 1), "tipo": e["tipo"], "detalle": e["detalle"]}
                    for e in eventos if e["t"] >= inicio_carga],
        "visitas": {"esperadas": esperadas, "primario": en_primario, "replica": en_replica,
                    "segundos_hasta_igualar": retraso_replica_s, "api_stats": stats},
        "estado_streaming": list(streaming or ()),
        "criterios": criterios, "aprobada": all(criterios.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guardar", type=Path, help="Archivo JSON nuevo para la evidencia")
    args = parser.parse_args()
    resultado = asyncio.run(prueba())
    salida = json.dumps(resultado, ensure_ascii=False, indent=2)
    if args.guardar:
        with args.guardar.open("x", encoding="utf-8") as f:
            f.write(salida + "\n")
    print(salida)
    raise SystemExit(0 if resultado["aprobada"] else 1)
