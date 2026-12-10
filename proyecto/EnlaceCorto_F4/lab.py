"""Laboratorio de la fase 4: PostgreSQL primario + réplica y el balanceador con autoescalado.
Conserva datos fuera del repositorio."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile

import psycopg
from psycopg import sql
import uvicorn

ROOT = Path(__file__).resolve().parent
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "EnlaceCorto" / "F4"
DATA = LOCAL / "datos"
PORTS = {"primario": 55442, "replica": 55443}
WEB_PORT = 18084  # balanceador; las instancias usan 18111 en adelante


def binary(name):
    folder = os.environ.get("PG_BIN")
    if folder:
        return str(Path(folder) / name)
    portable = LOCAL / "pgsql" / "bin" / (name + ".exe")
    found = shutil.which(name)
    if portable.is_file():
        return str(portable)
    if found:
        return found
    raise SystemExit("Indica la carpeta bin de PostgreSQL con PG_BIN. Consulta el README.")


def settings():
    return json.loads((DATA / "claves.json").read_text())


def connect(role="primario", user="postgres", db="enlacecorto"):
    return psycopg.connect(host="127.0.0.1", port=PORTS[role], dbname=db,
                           user=user, password=settings()[user], autocommit=True, connect_timeout=3)


def running(role):
    if not (DATA / role / "PG_VERSION").is_file():
        return False
    status = subprocess.run([binary("pg_ctl"), "status", "-D", str(DATA / role)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return status.returncode == 0


def pg(role, start):
    args = ["start", "-l", str(DATA / (role + ".log"))] if start else ["stop", "-m", "fast"]
    subprocess.run([binary("pg_ctl"), "-D", str(DATA / role), "-w", *args], check=True)


def stop():
    for role in ("replica", "primario"):
        if running(role):
            pg(role, False)


def free_port(port):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", port))


def init():
    if (DATA / "lista").exists():
        return
    for port in PORTS.values():
        free_port(port)
    for name in ("initdb", "pg_ctl", "pg_basebackup"):
        binary(name)
    LOCAL.mkdir(parents=True, exist_ok=True)
    # Reclamar un directorio exclusivo. Nunca reinicializar una base preexistente.
    DATA.mkdir(mode=0o700)
    try:
        keys = {u: secrets.token_urlsafe(32) for u in ("postgres", "app", "reader", "replicator", "panel")}
        keys_file = DATA / "claves.json"
        keys_file.write_text(json.dumps(keys))
        keys_file.chmod(0o600)
        with tempfile.NamedTemporaryFile(mode="w", dir=DATA, delete=False) as temp:
            temp.write(keys["postgres"] + "\n")
        try:
            subprocess.run([binary("initdb"), "-D", str(DATA / "primario"), "-U", "postgres",
                            "--pwfile", temp.name, "--auth=scram-sha-256", "--encoding=UTF8",
                            "--locale=C"], check=True)
        finally:
            Path(temp.name).unlink(missing_ok=True)
        with (DATA / "primario/postgresql.conf").open("a") as f:
            f.write("\nlisten_addresses='127.0.0.1'\nport=55442\nunix_socket_directories=''\n"
                    "wal_level=replica\nmax_wal_senders=4\nshared_buffers='32MB'\n")
        pg("primario", True)
        with connect(db="postgres") as conn:
            conn.execute("CREATE DATABASE enlacecorto")
            for name in ("app", "reader", "replicator"):
                attr = sql.SQL("REPLICATION") if name == "replicator" else sql.SQL("")
                conn.execute(sql.SQL("CREATE ROLE {} LOGIN {} PASSWORD {}").format(
                    sql.Identifier(name), attr, sql.Literal(keys[name])))
        with connect() as conn:
            conn.execute((ROOT / "schema.sql").read_text(encoding="utf-8"))
            conn.execute("GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO app")
            conn.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app")
            conn.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO reader")
        subprocess.run([binary("pg_basebackup"), "-h", "127.0.0.1", "-p", "55442",
                        "-U", "replicator", "-D", str(DATA / "replica"), "-R",
                        "--checkpoint=fast", "-X", "stream"], check=True,
                       env={**os.environ, "PGPASSWORD": keys["replicator"]})
        with (DATA / "replica/postgresql.auto.conf").open("a") as f:
            f.write("\nport=55443\nprimary_conninfo='host=127.0.0.1 port=55442 user=replicator "
                    f"password={keys['replicator']} application_name=enlace_f4'\n")
        pg("replica", True)
        (DATA / "lista").touch()
    except BaseException:
        stop()
        # Conservar el diagnóstico sin bloquear el siguiente intento.
        import uuid
        DATA.rename(LOCAL / ("inicio-incompleto-" + uuid.uuid4().hex))
        raise


def start_databases():
    init()
    for role, port in PORTS.items():
        if not running(role):
            free_port(port)
            pg(role, True)


def serve():
    free_port(WEB_PORT)
    start_databases()
    keys = settings()
    for variable, user, role in [("DATABASE_URL", "app", "primario"), ("READ_DATABASE_URL", "reader", "replica")]:
        os.environ[variable] = f"postgresql+psycopg://{user}:{keys[user]}@127.0.0.1:{PORTS[role]}/enlacecorto"
    os.environ["ADMIN_TOKEN"] = keys["panel"]
    print(f"Balanceador y panel en http://127.0.0.1:{WEB_PORT} · Obtén la clave con lab.py clave.", flush=True)
    try:
        # El balanceador lanza y vigila las instancias de app.py (ver balanceador.py).
        uvicorn.run("balanceador:crear_balanceador", factory=True, host="127.0.0.1", port=WEB_PORT,
                    access_log=False, log_level="warning")
    finally:
        stop()


def present():
    """Abrir el panel en Windows, tanto en un ensayo activo como en un arranque nuevo."""
    from threading import Thread
    import time
    from urllib.request import urlopen, Request
    import webbrowser

    url = f"http://127.0.0.1:{WEB_PORT}"

    def open_when_ready():
        for _ in range(60):
            try:
                key = settings()["panel"]
                request = Request(url + "/api/fase3", headers={"Authorization": "Bearer " + key})
                with urlopen(request, timeout=2) as response:
                    if not json.load(response)["replica"]["es_replica"]:
                        raise RuntimeError("La conexión de lectura apunta a un primario")
            except (OSError, ValueError):
                time.sleep(0.5)
                continue
            subprocess.run(["clip.exe"], input=key.encode("ascii"), check=True)
            webbrowser.open(url)
            print("Pega la clave con Ctrl+V en el panel.", flush=True)
            return
        raise SystemExit("El panel todavía no responde. Revisa la terminal y consulta el README.")

    try:
        free_port(WEB_PORT)
    except OSError:
        open_when_ready()
        return
    start_databases()
    Thread(target=open_when_ready, daemon=True).start()
    serve()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=["iniciar", "presentar", "clave", "detener"])
    action = parser.parse_args().accion
    if action == "iniciar":
        serve()
    elif action == "presentar":
        present()
    elif action == "clave":
        print(settings()["panel"])
    else:
        stop()
