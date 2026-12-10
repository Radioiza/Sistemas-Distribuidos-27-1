"""Balanceador y autoescalador de EnlaceCorto F4.

Recibe todo el tráfico en un solo puerto y lo reparte entre varias instancias idénticas de la API
(app.py). Cada instancia es un proceso uvicorn independiente; ninguna guarda estado propio, porque
enlaces, visitas y límite de escrituras viven en PostgreSQL.

- Reparto: la instancia sana con menos solicitudes en curso (least outstanding requests).
- Salud: GET /healthz cada segundo; dos fallos seguidos retiran la instancia y se reemplaza.
- Autoescalado: cada 2 s se calcula la tasa de los últimos 10 s y la capacidad deseada
  ceil(tasa / OBJETIVO_RPS), acotada entre MIN y MAX. Sube de una en una con espera de 10 s
  y baja de una en una tras 30 s sin cambios, drenando las solicitudes en curso.
"""
import asyncio
import math
import os
import secrets
import subprocess
import sys
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

ROOT = Path(__file__).resolve().parent
MIN_INSTANCIAS = int(os.environ.get('F4_MIN', '2'))
MAX_INSTANCIAS = int(os.environ.get('F4_MAX', '4'))
OBJETIVO_RPS = float(os.environ.get('F4_OBJETIVO_RPS', '8'))
PUERTO_BASE = int(os.environ.get('F4_PUERTO_BASE', '18111'))
ESPERA_SUBIDA, ESPERA_BAJADA, VENTANA = 10.0, 30.0, 10.0
HOP = {'connection', 'keep-alive', 'transfer-encoding', 'te', 'trailer', 'upgrade',
       'proxy-authorization', 'proxy-authenticate', 'host', 'content-length'}


class Instancia:
    def __init__(self, ident, puerto, proceso):
        self.puerto, self.proceso = puerto, proceso
        self.id = ident
        self.estado = 'iniciando'          # iniciando · sana · drenando · caida
        self.en_curso = 0
        self.atendidas = 0
        self.fallos_salud = 0
        self.inicio = time.time()

    def resumen(self):
        return {'id': self.id, 'puerto': self.puerto, 'pid': self.proceso.pid, 'estado': self.estado,
                'en_curso': self.en_curso, 'atendidas': self.atendidas,
                'activa_s': round(time.time() - self.inicio, 1)}


class Grupo:
    """Equivalente local de un grupo de autoescalado detrás de un balanceador."""

    def __init__(self):
        self.instancias: dict[int, Instancia] = {}
        self.eventos = deque(maxlen=200)
        self.llegadas = deque()              # instantes de solicitudes para la tasa
        self.registros = deque(maxlen=20000)  # (instante, estado HTTP, ms, instancia)
        self.ultimo_cambio = 0.0
        self.deseadas = MIN_INSTANCIAS
        self.secuencia = 0                   # cada lanzamiento recibe un identificador nuevo
        self.cliente = None

    def evento(self, tipo, detalle):
        self.eventos.append({'t': time.time(), 'tipo': tipo, 'detalle': detalle})
        print(f'[balanceador] {tipo}: {detalle}', flush=True)

    def puerto_libre(self):
        usados = set(self.instancias)
        return next(p for p in range(PUERTO_BASE, PUERTO_BASE + 50) if p not in usados)

    def lanzar(self, motivo):
        puerto = self.puerto_libre()
        self.secuencia += 1
        ident = f'api-{self.secuencia}'
        entorno = {**os.environ, 'INSTANCE_ID': ident}
        proceso = subprocess.Popen(
            [sys.executable, '-m', 'uvicorn', 'app:create_app', '--factory', '--host', '127.0.0.1',
             '--port', str(puerto), '--no-access-log', '--log-level', 'warning'],
            cwd=ROOT, env=entorno)
        self.instancias[puerto] = Instancia(ident, puerto, proceso)
        self.evento('lanzamiento', f'{ident} en el puerto {puerto} ({motivo})')

    def detener(self, inst, motivo):
        if inst.proceso.poll() is None:
            inst.proceso.terminate()
            try:
                inst.proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                inst.proceso.kill()
        self.instancias.pop(inst.puerto, None)
        self.evento('terminacion', f'{inst.id} ({motivo})')

    def activas(self):
        """Instancias que cuentan como capacidad: sanas o iniciando."""
        return [i for i in self.instancias.values() if i.estado in ('sana', 'iniciando')]

    def elegir(self, excluir=()):
        sanas = [i for i in self.instancias.values() if i.estado == 'sana' and i.puerto not in excluir]
        return min(sanas, key=lambda i: (i.en_curso, i.atendidas)) if sanas else None

    def tasa(self):
        ahora = time.time()
        while self.llegadas and self.llegadas[0] < ahora - VENTANA:
            self.llegadas.popleft()
        return len(self.llegadas) / VENTANA

    async def vigilar_salud(self):
        while True:
            for inst in list(self.instancias.values()):
                if inst.estado == 'drenando':
                    continue
                vivo = inst.proceso.poll() is None
                ok = False
                if vivo:
                    try:
                        r = await self.cliente.get(f'http://127.0.0.1:{inst.puerto}/healthz', timeout=1.0)
                        ok = r.status_code == 200
                    except httpx.HTTPError:
                        ok = False
                if ok:
                    if inst.estado == 'iniciando':
                        self.evento('en_servicio', f'{inst.id} pasó el chequeo de salud')
                    inst.estado, inst.fallos_salud = 'sana', 0
                    continue
                if inst.estado == 'iniciando' and vivo and time.time() - inst.inicio < 30:
                    continue  # todavía arrancando
                inst.fallos_salud += 1
                if inst.fallos_salud >= 2 or not vivo:
                    inst.estado = 'caida'
                    self.evento('falla_detectada', f'{inst.id} no respondió al chequeo de salud')
                    self.detener(inst, 'reemplazo por falla')
                    if len(self.activas()) < self.deseadas:
                        self.lanzar('reemplazo de instancia caída')
            await asyncio.sleep(1.0)

    async def autoescalar(self):
        while True:
            await asyncio.sleep(2.0)
            tasa = self.tasa()
            deseadas = max(MIN_INSTANCIAS, min(MAX_INSTANCIAS, math.ceil(tasa / OBJETIVO_RPS) or 1))
            self.deseadas = deseadas
            actuales = len(self.activas())
            ahora = time.time()
            if actuales < deseadas and ahora - self.ultimo_cambio >= ESPERA_SUBIDA:
                self.ultimo_cambio = ahora
                self.evento('escalado_salida', f'{tasa:.1f} sol/s > {OBJETIVO_RPS:g} por instancia; {actuales} → {actuales + 1}')
                self.lanzar('autoescalado')
            elif actuales > deseadas and ahora - self.ultimo_cambio >= ESPERA_BAJADA:
                sanas = [i for i in self.instancias.values() if i.estado == 'sana']
                if len(sanas) > MIN_INSTANCIAS:
                    self.ultimo_cambio = ahora
                    victima = max(sanas, key=lambda i: i.puerto)
                    self.evento('escalado_entrada', f'{tasa:.1f} sol/s; {actuales} → {actuales - 1}')
                    asyncio.create_task(self.drenar(victima))

    async def drenar(self, inst):
        inst.estado = 'drenando'
        limite = time.time() + 15
        while inst.en_curso and time.time() < limite:
            await asyncio.sleep(0.1)
        self.detener(inst, 'escalado de entrada tras drenar')

    def metricas(self, segundos=60):
        desde = time.time() - segundos
        datos = [r for r in self.registros if r[0] >= desde]
        tiempos = sorted(r[2] for r in datos)

        def pct(p):
            return round(tiempos[min(len(tiempos) - 1, math.ceil(p * len(tiempos)) - 1)], 1) if tiempos else None
        reparto = {}
        for r in datos:
            reparto[r[3]] = reparto.get(r[3], 0) + 1
        return {'ventana_s': segundos, 'solicitudes': len(datos),
                'errores_5xx': sum(1 for r in datos if r[1] >= 500),
                'p50_ms': pct(0.50), 'p95_ms': pct(0.95), 'p99_ms': pct(0.99),
                'por_instancia': dict(sorted(reparto.items()))}


def crear_balanceador():
    token = os.environ['ADMIN_TOKEN']
    grupo = Grupo()
    auth = HTTPBearer(auto_error=False)

    def admin(cred: HTTPAuthorizationCredentials | None = Depends(auth)):
        if not cred or not secrets.compare_digest(cred.credentials, token):
            raise HTTPException(401, 'Clave de administración incorrecta')

    @asynccontextmanager
    async def ciclo(_):
        grupo.cliente = httpx.AsyncClient(limits=httpx.Limits(max_connections=200, max_keepalive_connections=50))
        for _ in range(MIN_INSTANCIAS):
            grupo.lanzar('capacidad mínima')
        tareas = [asyncio.create_task(grupo.vigilar_salud()), asyncio.create_task(grupo.autoescalar())]
        yield
        for t in tareas:
            t.cancel()
        for inst in list(grupo.instancias.values()):
            grupo.detener(inst, 'cierre del balanceador')
        await grupo.cliente.aclose()

    app = FastAPI(title='EnlaceCorto F4 · balanceador', lifespan=ciclo, docs_url=None, redoc_url=None)
    app.state.grupo = grupo

    @app.get('/lb/salud')
    def salud():
        sanas = sum(1 for i in grupo.instancias.values() if i.estado == 'sana')
        if not sanas:
            raise HTTPException(503, 'Sin instancias sanas')
        return {'status': 'ok', 'instancias_sanas': sanas}

    @app.get('/lb/estado', dependencies=[Depends(admin)])
    def estado():
        return {'instancias': [i.resumen() for i in sorted(grupo.instancias.values(), key=lambda i: i.puerto)],
                'deseadas': grupo.deseadas, 'minimo': MIN_INSTANCIAS, 'maximo': MAX_INSTANCIAS,
                'objetivo_rps_por_instancia': OBJETIVO_RPS, 'tasa_10s': round(grupo.tasa(), 2),
                'metricas_60s': grupo.metricas(60), 'eventos': list(grupo.eventos)[-30:]}

    @app.get('/lb/eventos', dependencies=[Depends(admin)])
    def eventos():
        return list(grupo.eventos)

    @app.post('/lb/simular-falla', dependencies=[Depends(admin)])
    def simular_falla():
        sanas = [i for i in grupo.instancias.values() if i.estado == 'sana']
        if not sanas:
            raise HTTPException(409, 'No hay instancias sanas')
        victima = max(sanas, key=lambda i: i.atendidas)
        victima.proceso.kill()   # caída abrupta: el balanceador debe detectarla y reemplazarla
        grupo.evento('falla_simulada', f'se terminó abruptamente {victima.id} (pid {victima.proceso.pid})')
        return {'terminada': victima.id}

    @app.api_route('/{ruta:path}', methods=['GET', 'POST', 'DELETE', 'PUT', 'PATCH'], include_in_schema=False)
    async def reenviar(ruta: str, request: Request):
        inicio = time.perf_counter()
        grupo.llegadas.append(time.time())
        cuerpo = await request.body()
        cabeceras = {k: v for k, v in request.headers.items() if k.lower() not in HOP}
        cabeceras['X-Forwarded-For'] = request.client.host if request.client else ''
        probadas = set()
        for _ in range(2):  # un reintento si la instancia elegida no acepta la conexión
            inst = grupo.elegir(probadas)
            if inst is None:
                break
            probadas.add(inst.puerto)
            inst.en_curso += 1
            try:
                r = await grupo.cliente.request(
                    request.method, f'http://127.0.0.1:{inst.puerto}/{ruta}', params=request.query_params,
                    content=cuerpo, headers=cabeceras, timeout=5.0)
            except httpx.ConnectError:
                inst.fallos_salud += 1
                continue
            except httpx.TimeoutException:
                ms = (time.perf_counter() - inicio) * 1000
                grupo.registros.append((time.time(), 504, ms, inst.id))
                return Response('Tiempo de espera agotado en la instancia', status_code=504)
            except httpx.HTTPError:
                # La instancia cerró la conexión a mitad de la respuesta (p. ej. una caída).
                # No se reintenta: la visita pudo haberse confirmado y se contaría dos veces.
                ms = (time.perf_counter() - inicio) * 1000
                grupo.registros.append((time.time(), 502, ms, inst.id))
                return Response('La instancia se interrumpió', status_code=502)
            finally:
                inst.en_curso -= 1
            inst.atendidas += 1
            ms = (time.perf_counter() - inicio) * 1000
            grupo.registros.append((time.time(), r.status_code, ms, inst.id))
            salida = {k: v for k, v in r.headers.items() if k.lower() not in HOP | {'content-encoding'}}
            return Response(r.content, status_code=r.status_code, headers=salida)
        grupo.registros.append((time.time(), 503, (time.perf_counter() - inicio) * 1000, '-'))
        return Response('Sin instancias disponibles', status_code=503)

    return app
