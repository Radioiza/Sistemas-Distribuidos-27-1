# Demo local de EnlaceCorto

Requiere Python 3.12 o posterior. Probado con Python 3.14.3 en Windows 11. Ejecuta los comandos desde esta carpeta.

## Instalación manual

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:ADMIN_TOKEN = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(24))"
Write-Host $env:ADMIN_TOKEN
.\.venv\Scripts\python.exe -m uvicorn app:create_app --factory --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000 e introduce esa clave. La clave solo queda en memoria de la sesión y del formulario. No se guarda en localStorage. La base `enlacecorto.db` sí persiste. Usa Ctrl+C para detener el servidor. Al iniciar otra sesión puedes generar una clave nueva sin perder los enlaces.

## Probar y medir

Para repetir automáticamente las pruebas, arrancar un servidor temporal, medir la carga y verificar caída y reinicio, ejecuta:

```powershell
.\.venv\Scripts\python.exe reproducir_todo.py
```

Tarda aproximadamente un minuto y guarda una carpeta nueva con la fecha de ejecución. Usa una base temporal y no modifica tus enlaces de demostración. También puedes ejecutar por separado las siguientes comprobaciones.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Para medir, conserva el servidor abierto. En otra ventana de PowerShell, dentro de esta carpeta, coloca la misma clave en ADMIN_TOKEN y ejecuta:

```powershell
$env:ADMIN_TOKEN = Read-Host 'Clave de la sesión local'
.\.venv\Scripts\python.exe medir.py --seconds 60 --rps 20 --out ../evidencias/medicion_nueva
```

El medidor crea un enlace propio, genera 1,200 solicitudes sin seguir la redirección externa, guarda CSV/JSON y después realiza 30 sondeos de frescura. El código de salida es 0 cuando se cumplen los criterios y 1 si alguno falla. Se calcula p95 con rango más próximo, incluyendo el retraso del generador respecto del horario programado. Los timeouts y errores de conexión cuentan como fallos, aunque no aparezcan en el servidor.

Las estadísticas cuentan GET de redirección registrados, no visitantes únicos ni páginas de destino cargadas. Una desconexión después del commit puede registrar una visita aunque el cliente no reciba el 302. Un reintento HTTP es otra solicitud y otra visita. No se envían peticiones desde el servidor al destino registrado.

## Rutas

| Método y ruta | Autenticación | Resultado |
|---|---|---|
| GET / | No | Panel de demostración |
| POST /api/links | Bearer | 201 y código aleatorio |
| GET /api/links | Bearer | Hasta 100 enlaces recientes |
| GET /r/{code} | No | 302 o 404 |
| GET /api/links/{code}/stats | Bearer | Total y conteo por día UTC |
| DELETE /api/links/{code} | Bearer | Desactivación lógica 204 |
| GET /healthz | No | Comprueba conexión a la base |
| GET /api/metrics | Bearer | Solicitudes, errores 5xx y suma de duración |
| GET /docs y /openapi.json | No | Contrato OpenAPI |

## Implementación y límites

FastAPI, SQLAlchemy y Uvicorn. SQLite usa WAL y una base separada por prueba. PostgreSQL se selecciona mediante DATABASE_URL; su ejecución no se ha validado en esta entrega. La tabla links tiene una clave única aleatoria y visits almacena una fila por solicitud. El registro de visita y la consulta del destino ocurren en la misma transacción. Si la base falla, se devuelve 503 y no se promete redirigir sin ella.

El límite de 60 escrituras/minuto es compartido por la única clave y vive en la memoria del proceso. No es un límite distribuido ni impide ataques a las redirecciones públicas. No hay usuarios individuales, cola, réplicas, autoescalado, failover ni Kubernetes en esta fase. Estos cambios pertenecen a la evolución del proyecto.

La demo escucha exclusivamente en 127.0.0.1. No abras esta configuración HTTP a Internet. Consulta `DESPLIEGUE_AWS.md` para el perfil HTTPS de nube.
