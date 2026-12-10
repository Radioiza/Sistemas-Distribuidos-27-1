"""EnlaceCorto: aplicación sin estado para la fase 4 (varias instancias detrás del balanceador). Ejecutar con uvicorn --factory."""
import os
import secrets
import socket
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import Boolean, Column, BigInteger, Float, ForeignKey, MetaData, String, Table, create_engine, func, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError


class NewLink(BaseModel):
    url: str = Field(min_length=8, max_length=2048)

    @field_validator('url')
    @classmethod
    def destination(cls, value):
        try:
            p = urlsplit(value)
            if (p.scheme not in ('http', 'https') or not p.hostname or p.username or p.password
                    or any(c.isspace() or ord(c) < 32 for c in value)):
                raise ValueError('Destino HTTP/HTTPS sin credenciales ni espacios requerido')
            p.port  # Rechaza puertos mal formados.
        except (ValueError, UnicodeError) as exc:
            raise ValueError('URL HTTP/HTTPS inválida') from exc
        return value


def create_app(database_url=None, admin_token=None):
    token = admin_token or os.environ.get('ADMIN_TOKEN', '')
    if len(token) < 24:
        raise RuntimeError('ADMIN_TOKEN debe contener al menos 24 caracteres. Usa python lab.py iniciar.')
    url = database_url or os.environ['DATABASE_URL']
    if not url.startswith('postgresql+psycopg://'):
        raise RuntimeError('La fase 4 requiere PostgreSQL mediante DATABASE_URL')
    engine = create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5, connect_args={'connect_timeout': 3})
    replica_url = os.environ['READ_DATABASE_URL']
    replica_engine = create_engine(replica_url, pool_pre_ping=True, pool_size=5, max_overflow=5, connect_args={'connect_timeout': 3})
    metadata = MetaData()
    links = Table('links', metadata, Column('code', String(16), primary_key=True), Column('url', String(2048), nullable=False), Column('active', Boolean, nullable=False), Column('created_at', Float, nullable=False))
    visits = Table('visits', metadata, Column('id', BigInteger, primary_key=True, autoincrement=True), Column('code', String(16), ForeignKey('links.code'), primary_key=True), Column('day', String(10), nullable=False), Column('occurred_at', Float, nullable=False))

    @asynccontextmanager
    async def lifespan(_):
        with engine.connect() as conn:
            conn.execute(text('SELECT 1 FROM links LIMIT 1'))
        yield
        engine.dispose()
        replica_engine.dispose()

    app = FastAPI(title='EnlaceCorto', version='4.0.0', lifespan=lifespan,
                  description='Fase 4. Varias instancias idénticas detrás de un balanceador con autoescalado. PostgreSQL particionado con estadísticas desde una réplica de lectura. Visitas = solicitudes GET de redirección, no personas únicas.')
    app.state.engine = engine
    lock = threading.Lock()
    metrics = {'requests': 0, 'server_errors': 0, 'duration_ms_sum': 0.0}
    auth_scheme = HTTPBearer(auto_error=False)
    instance_id = os.environ.get('INSTANCE_ID', socket.gethostname())

    def admin(credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme)):
        if not credentials or not secrets.compare_digest(credentials.credentials, token):
            raise HTTPException(401, 'Clave de administración incorrecta', headers={'WWW-Authenticate': 'Bearer'})

    def write_limit(_=Depends(admin)):
        # Un contador transaccional compartido por TODAS las instancias.
        with engine.begin() as conn:
            allowed = conn.execute(text("""
                INSERT INTO write_limits(bucket, used)
                VALUES (floor(extract(epoch FROM clock_timestamp()) / 60)::bigint, 1)
                ON CONFLICT (bucket) DO UPDATE SET used = write_limits.used + 1
                WHERE write_limits.used < 60 RETURNING used
            """)).scalar()
            if allowed is None:
                raise HTTPException(429, 'Máximo global de 60 escrituras por minuto', headers={'Retry-After': '60'})

    @app.middleware('http')
    async def measure(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        with lock:
            metrics['requests'] += 1
            metrics['server_errors'] += int(response.status_code >= 500)
            metrics['duration_ms_sum'] += (time.perf_counter() - start) * 1000
        response.headers['X-Instance-ID'] = instance_id
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.exception_handler(SQLAlchemyError)
    async def db_error(_, __):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=503, content={'detail': 'Almacenamiento temporalmente no disponible'})

    @app.get('/', include_in_schema=False)
    def home():
        return FileResponse(Path(__file__).with_name('index.html'))

    @app.get('/healthz')
    def health():
        with engine.connect() as conn:
            conn.execute(text('SELECT 1'))
        return {'status': 'ok', 'database': engine.dialect.name, 'instance': instance_id}

    @app.get('/api/metrics', dependencies=[Depends(admin)])
    def observations():
        with lock:
            return dict(metrics)

    @app.get('/api/fase3', dependencies=[Depends(admin)])
    def storage():
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT p.relid::regclass::text AS nombre, coalesce(v.total, 0) AS visitas
                FROM pg_partition_tree('visits') AS p
                LEFT JOIN (SELECT tableoid, count(*) AS total FROM visits GROUP BY tableoid) v
                  ON v.tableoid = p.relid
                WHERE p.isleaf ORDER BY nombre
            """)).mappings().all()
        with replica_engine.connect() as conn:
            replica = conn.execute(text("""
                SELECT pg_is_in_recovery() AS es_replica, count(*) AS visitas FROM visits
            """)).mappings().one()
        return {'particiones': [dict(r) for r in rows], 'replica': dict(replica)}

    @app.post('/api/links', status_code=201, dependencies=[Depends(write_limit)])
    def create(body: NewLink):
        for _ in range(5):
            code = secrets.token_urlsafe(6)
            try:
                with engine.begin() as conn:
                    conn.execute(links.insert().values(code=code, url=body.url, active=True, created_at=time.time()))
                return {'code': code, 'url': body.url, 'path': '/r/' + code}
            except IntegrityError:
                continue
        raise HTTPException(503, 'No fue posible asignar un código único')

    @app.get('/api/links', dependencies=[Depends(admin)])
    def listing():
        with engine.connect() as conn:
            return [dict(row._mapping) for row in conn.execute(select(links).order_by(links.c.created_at.desc()).limit(100))]

    @app.delete('/api/links/{code}', status_code=204, dependencies=[Depends(write_limit)])
    def disable(code: str):
        with engine.begin() as conn:
            result = conn.execute(links.update().where(links.c.code == code).values(active=False))
            if not result.rowcount:
                raise HTTPException(404, 'Enlace no encontrado')

    @app.get('/r/{code}', status_code=302)
    def redirect(code: str):
        with engine.begin() as conn:
            row = conn.execute(select(links).where(links.c.code == code, links.c.active.is_(True))).first()
            if not row:
                raise HTTPException(404, 'Enlace inexistente o desactivado')
            now = time.time()
            conn.execute(visits.insert().values(code=code, day=datetime.fromtimestamp(now, timezone.utc).date().isoformat(), occurred_at=now))
        # La visita queda confirmada antes de enviar la redirección.
        return RedirectResponse(row.url, status_code=302)

    @app.get('/api/links/{code}/stats', dependencies=[Depends(admin)])
    def stats(code: str):
        with replica_engine.connect() as conn:
            if not conn.execute(select(links.c.code).where(links.c.code == code)).first():
                raise HTTPException(404, 'Enlace no encontrado')
            counts = conn.execute(select(visits.c.day, func.count().label('count')).where(visits.c.code == code).group_by(visits.c.day).order_by(visits.c.day)).all()
        return {'code': code, 'source': 'read_replica', 'consistency': 'eventual', 'total': sum(r.count for r in counts), 'by_day_utc': {r.day: r.count for r in counts}}

    return app
