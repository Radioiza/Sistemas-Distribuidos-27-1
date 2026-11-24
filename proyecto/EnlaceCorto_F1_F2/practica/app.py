"""EnlaceCorto: prototipo medible para F1 y F2. Ejecutar con uvicorn --factory."""
import os
import secrets
import threading
import time
from collections import deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, MetaData, String, Table, create_engine, event, func, select, text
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
        raise RuntimeError('ADMIN_TOKEN debe contener al menos 24 caracteres. Usa iniciar.ps1.')
    url = database_url or os.environ.get('DATABASE_URL', 'sqlite:///./enlacecorto.db')
    if os.environ.get('DEPLOYMENT_ENV') == 'cloud' and not url.startswith('postgresql+psycopg://'):
        raise RuntimeError('El perfil cloud requiere PostgreSQL mediante DATABASE_URL')
    engine = create_engine(url, pool_pre_ping=True, **({'connect_args': {'check_same_thread': False, 'timeout': 10}} if url.startswith('sqlite') else {}))
    if url.startswith('sqlite'):
        @event.listens_for(engine, 'connect')
        def sqlite_setup(connection, _):
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA journal_mode=WAL')
    metadata = MetaData()
    links = Table('links', metadata, Column('code', String(16), primary_key=True), Column('url', String(2048), nullable=False), Column('active', Boolean, nullable=False), Column('created_at', Float, nullable=False))
    visits = Table('visits', metadata, Column('id', Integer, primary_key=True, autoincrement=True), Column('code', String(16), ForeignKey('links.code'), nullable=False, index=True), Column('day', String(10), nullable=False), Column('occurred_at', Float, nullable=False))

    @asynccontextmanager
    async def lifespan(_):
        metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title='EnlaceCorto', version='1.0.0', lifespan=lifespan,
                  description='Prototipo F1/F2. Visitas = solicitudes GET de redirección, no personas únicas.')
    app.state.engine = engine
    lock = threading.Lock()
    recent_writes = deque()
    metrics = {'requests': 0, 'server_errors': 0, 'duration_ms_sum': 0.0}
    auth_scheme = HTTPBearer(auto_error=False)

    def admin(credentials: HTTPAuthorizationCredentials | None = Depends(auth_scheme)):
        if not credentials or not secrets.compare_digest(credentials.credentials, token):
            raise HTTPException(401, 'Clave de administración incorrecta', headers={'WWW-Authenticate': 'Bearer'})

    def write_limit(_=Depends(admin)):
        now = time.monotonic()
        with lock:
            while recent_writes and recent_writes[0] < now - 60:
                recent_writes.popleft()
            if len(recent_writes) >= 60:
                raise HTTPException(429, 'Máximo de 60 escrituras por minuto', headers={'Retry-After': '60'})
            recent_writes.append(now)

    @app.middleware('http')
    async def measure(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        with lock:
            metrics['requests'] += 1
            metrics['server_errors'] += int(response.status_code >= 500)
            metrics['duration_ms_sum'] += (time.perf_counter() - start) * 1000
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
        return {'status': 'ok', 'database': engine.dialect.name}

    @app.get('/api/metrics', dependencies=[Depends(admin)])
    def observations():
        with lock:
            return dict(metrics)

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
        with engine.connect() as conn:
            if not conn.execute(select(links.c.code).where(links.c.code == code)).first():
                raise HTTPException(404, 'Enlace no encontrado')
            counts = conn.execute(select(visits.c.day, func.count().label('count')).where(visits.c.code == code).group_by(visits.c.day).order_by(visits.c.day)).all()
        return {'code': code, 'total': sum(r.count for r in counts), 'by_day_utc': {r.day: r.count for r in counts}}

    return app
