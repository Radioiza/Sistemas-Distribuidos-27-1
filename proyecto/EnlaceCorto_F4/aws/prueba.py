"""Prueba efímera de la fase 4 en AWS; se ejecuta en el cliente EC2 dentro de la VPC.

1. Prepara el esquema y los usuarios app/reader en RDS con las claves de Secrets Manager.
2. Espera dos destinos sanos detrás del ALB interno.
3. Prueba funcional: 12 enlaces y 36 redirecciones a través del ALB.
4. Carga de 20 sol/s durante 12 min; a los 7 min termina una instancia del grupo (falla simulada).
5. Reposo de 2 sol/s hasta 9 min para observar el escalado de entrada.
6. Compara visitas en primario, réplica y API, y resume las actividades del grupo de autoescalado.
"""
import asyncio
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import random
import subprocess
import time

import httpx
import psycopg
from psycopg import sql

REGION = os.environ["AWS_REGION"]
DESTINO = "https://example.org/"


def aws(*args):
    return json.loads(subprocess.check_output(["aws", "--region", REGION, "--output", "json", *args], text=True))


def secreto(arn):
    return subprocess.check_output(["aws", "--region", REGION, "secretsmanager", "get-secret-value",
                                    "--secret-id", arn, "--query", "SecretString", "--output", "text"],
                                   text=True).strip()


def sanos():
    estado = aws("elbv2", "describe-target-health", "--target-group-arn", os.environ["TG_ARN"])
    return sorted(d["Target"]["Id"] for d in estado["TargetHealthDescriptions"]
                  if d["TargetHealth"]["State"] == "healthy")


def capacidad():
    g = aws("autoscaling", "describe-auto-scaling-groups", "--auto-scaling-group-names", os.environ["GRUPO"])
    g = g["AutoScalingGroups"][0]
    return g["DesiredCapacity"], sorted(i["InstanceId"] for i in g["Instances"] if i["LifecycleState"] == "InService")


def preparar_base():
    master = secreto(os.environ["SECRET_ID"])
    claves = {"app": secreto(os.environ["SECRET_APP"]), "reader": secreto(os.environ["SECRET_READER"])}
    with psycopg.connect(host=os.environ["PRIMARY"], dbname="enlacecorto", user="labadmin", password=master,
                         sslmode="require", connect_timeout=10, autocommit=True) as conn:
        conn.execute(Path("schema.sql").read_text())
        for user, clave in claves.items():
            conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(user), sql.Literal(clave)))
        conn.execute("GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO app")
        conn.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app")
        conn.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO reader")
        lsn = conn.execute("SELECT pg_current_wal_lsn()").fetchone()[0]
        version = conn.execute("SHOW server_version").fetchone()[0]
    with psycopg.connect(host=os.environ["REPLICA"], dbname="enlacecorto", user="labadmin", password=master,
                         sslmode="require", connect_timeout=10, autocommit=True) as standby:
        for _ in range(180):
            if standby.execute("SELECT pg_is_in_recovery() AND pg_last_wal_replay_lsn() >= %s::pg_lsn",
                               (lsn,)).fetchone()[0]:
                break
            time.sleep(1)
        else:
            raise RuntimeError("La réplica no llegó a la posición WAL del esquema")
    return master, version


def percentil(valores, p):
    orden = sorted(valores)
    return round(orden[min(len(orden) - 1, math.ceil(p * len(orden)) - 1)], 1) if orden else None


def resumen(registros):
    tiempos = [r["ms"] for r in registros]
    correctas = sum(r["ok"] for r in registros)
    reparto = {}
    for r in registros:
        reparto[r["instancia"]] = reparto.get(r["instancia"], 0) + 1
    return {"solicitudes": len(registros), "correctas": correctas,
            "porcentaje": round(100 * correctas / len(registros), 2),
            "p50_ms": percentil(tiempos, .5), "p95_ms": percentil(tiempos, .95), "p99_ms": percentil(tiempos, .99),
            "instancias_distintas": len(reparto) - int("-" in reparto)}


async def generar(cliente, codigos, tasa, segundos, registros, en_segundo=None):
    async def una(code):
        inicio = time.perf_counter()
        try:
            r = await cliente.get(f"/r/{code}", follow_redirects=False, timeout=5)
            registros.append({"t": time.time(), "ms": (time.perf_counter() - inicio) * 1000, "estado": r.status_code,
                              "ok": r.status_code == 302 and r.headers.get("location") == DESTINO,
                              "instancia": r.headers.get("x-instance-id", "-")})
        except httpx.HTTPError as exc:
            registros.append({"t": time.time(), "ms": (time.perf_counter() - inicio) * 1000,
                              "estado": type(exc).__name__, "ok": False, "instancia": "-"})

    tareas, t0, hechas = [], time.perf_counter(), set()
    for i in range(int(tasa * segundos)):
        await asyncio.sleep(max(0, t0 + i / tasa - time.perf_counter()))
        for segundo, accion in (en_segundo or {}).items():
            if segundo not in hechas and i / tasa >= segundo:
                hechas.add(segundo)
                tareas.append(asyncio.create_task(asyncio.to_thread(accion)))
        tareas.append(asyncio.create_task(una(random.choice(codigos))))
    await asyncio.gather(*tareas)


async def principal():
    master, version = preparar_base()
    for _ in range(180):
        if len(sanos()) >= 2:
            break
        time.sleep(5)
    else:
        raise RuntimeError("El ALB no tiene dos destinos sanos")
    cabeceras = {"Authorization": "Bearer " + secreto(os.environ["SECRET_PANEL"])}
    linea, caida = [], {}

    def muestrear():
        deseada, en_servicio = capacidad()
        linea.append({"t": time.time(), "deseada": deseada, "en_servicio": len(en_servicio), "sanos": len(sanos())})

    def tirar():
        _, en_servicio = capacidad()
        victima = en_servicio[0]
        aws("ec2", "terminate-instances", "--instance-ids", victima)
        caida.update(instancia=victima, t=time.time())

    async with httpx.AsyncClient(base_url="http://" + os.environ["ALB"], headers=cabeceras,
                                 limits=httpx.Limits(max_connections=100)) as cliente:
        codigos, funcional = [], []
        for _ in range(12):
            r = await cliente.post("/api/links", json={"url": DESTINO})
            r.raise_for_status()
            codigos.append(r.json()["code"])
        for code in codigos:
            for _ in range(3):
                r = await cliente.get(f"/r/{code}")
                funcional.append(r.status_code == 302 and r.headers["location"] == DESTINO)
        if not all(funcional):
            raise RuntimeError("La prueba funcional a través del ALB falló")

        inicio = time.time()
        muestras = {s: muestrear for s in range(0, 720, 30)}
        muestras[420] = lambda: (tirar(), muestrear())
        carga = []
        await generar(cliente, codigos, 20, 720, carga, muestras)
        reposo = []
        await generar(cliente, codigos, 2, 540, reposo, {s: muestrear for s in range(0, 540, 30)})
        muestrear()
        stats = sum([(await cliente.get(f"/api/links/{c}/stats")).json()["total"] for c in codigos])

    esperadas = 36 + sum(1 for r in carga + reposo if r["estado"] == 302)
    with psycopg.connect(host=os.environ["PRIMARY"], dbname="enlacecorto", user="labadmin", password=master,
                         sslmode="require") as p, \
         psycopg.connect(host=os.environ["REPLICA"], dbname="enlacecorto", user="labadmin", password=master,
                         sslmode="require") as rep:
        en_primario = p.execute("SELECT count(*) FROM visits WHERE code = ANY(%s)", (codigos,)).fetchone()[0]
        t_rep = time.monotonic()
        while True:
            en_replica = rep.execute("SELECT count(*) FROM visits WHERE code = ANY(%s)", (codigos,)).fetchone()[0]
            rep.commit()
            if en_replica == en_primario or time.monotonic() - t_rep > 60:
                break
            time.sleep(0.5)
    actividades = aws("autoscaling", "describe-scaling-activities", "--auto-scaling-group-name",
                      os.environ["GRUPO"], "--max-items", "20")["Activities"]
    caida_t = caida.get("t", 0)
    ventana = [r for r in carga if caida_t <= r["t"] <= caida_t + 30]
    res_carga = resumen(carga)
    criterios = {
        "correctas_>=99%": res_carga["porcentaje"] >= 99,
        "p95_<500ms": res_carga["p95_ms"] < 500,
        "escalado_salida": max(m["deseada"] for m in linea) > 2,
        "reemplazo_tras_falla": any(m["t"] > caida_t + 60 and m["sanos"] >= 2 for m in linea),
        "escalado_entrada": linea[-1]["deseada"] < max(m["deseada"] for m in linea),
        "replica_y_api_consistentes": en_replica == en_primario == esperadas == stats,
    }
    resultado = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(), "region": REGION, "motor": version,
        "funcional_302": len(funcional), "carga_20_sol_s_12_min": res_carga,
        "30_s_tras_la_falla": resumen(ventana) if ventana else None,
        "reposo_2_sol_s_9_min": resumen(reposo),
        "linea_de_tiempo_min": [[round((m["t"] - inicio) / 60, 1), m["deseada"], m["en_servicio"], m["sanos"]]
                                for m in linea],
        "falla_min": round((caida_t - inicio) / 60, 1) if caida else None,
        "actividades": [a["Description"][:90] for a in reversed(actividades)][-8:],
        "visitas": [esperadas, en_primario, en_replica, stats],
        "criterios": criterios, "aprobada": all(criterios.values()),
    }
    texto = json.dumps(resultado, ensure_ascii=False, separators=(",", ":"))
    if len(texto) > 3900:  # límite práctico de los datos de la señal de CloudFormation
        resultado.pop("actividades")
        texto = json.dumps(resultado, ensure_ascii=False, separators=(",", ":"))
    Path("resultado.json").write_text(texto)
    if not resultado["aprobada"]:
        print(texto)


if __name__ == "__main__":
    asyncio.run(principal())
