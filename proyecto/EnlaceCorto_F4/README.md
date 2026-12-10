# EnlaceCorto · Fase 4

**¿Qué ocurre cuando una instancia de la API se cae o el tráfico se duplica?** En esta fase la API deja de ser un solo proceso. Un balanceador recibe todo el tráfico, lo reparte entre varias instancias idénticas y vigila su salud. Si una instancia falla, la retira y lanza otra. Si la tasa de solicitudes supera la capacidad objetivo, agrega una instancia. Cuando la carga baja, retira una. La base de datos es la misma de la fase 3: primario PostgreSQL con `visits` particionada en cuatro y réplica asíncrona para estadísticas.

[Evidencia local](evidencia_local.json) · [Evidencia en AWS](aws/resultado-aws.json) · [Balanceador y autoescalador](balanceador.py) · [Prueba de carga y falla](verificar.py) · [Prueba en AWS](aws/README.md) · [Esquema SQL](schema.sql) · [Bitácora](../../bitacora/2026-12-09-fase4.md)

## Arquitectura

```mermaid
flowchart LR
    N[Navegador o generador de carga] --> B[Balanceador :18084]
    B -->|menos solicitudes en curso| A1[API api-1]
    B --> A2[API api-2]
    B -.->|autoescalado 2 a 4| A3[API api-n]
    B -->|/healthz cada 1 s| A1 & A2 & A3
    A1 & A2 & A3 -->|enlaces, visitas, límite global| P[(PostgreSQL primario · visits_p0…p3)]
    P -->|WAL streaming asíncrono| R[(PostgreSQL réplica)]
    A1 & A2 & A3 -->|estadísticas| R
```

| Elemento | Local (`balanceador.py`) | AWS (`aws/plantilla.py`) |
|---|---|---|
| Punto de entrada | Proceso FastAPI en `127.0.0.1:18084` | Application Load Balancer interno, puerto 80 |
| Reparto | Menos solicitudes en curso | Turno rotativo |
| Chequeo de salud | `GET /healthz` cada 1 s; 2 fallos retiran la instancia | `GET /healthz` cada 5 s; 2 fallos |
| Reemplazo | El balanceador lanza otra instancia con un identificador nuevo | El grupo de Auto Scaling sustituye la EC2 |
| Escalado de salida | `ceil(tasa de 10 s / 8 sol/s)`, una instancia cada 10 s | Seguimiento de 480 solicitudes por minuto por destino |
| Escalado de entrada | Tras 30 s sin cambios, drenando las solicitudes en curso | Alarma: menos de 240 solicitudes por minuto por destino durante 3 min |
| Límites | 2 a 4 instancias | 2 a 4 EC2 `t3.micro` (CPU en modo ilimitado) |

La API es la de la fase 3 sin cambios de lógica. Solo añade su identificador a `/healthz`. Ninguna instancia guarda estado propio: enlaces, visitas y el límite global de 60 escrituras por minuto están en PostgreSQL. Por eso cualquier instancia puede atender cualquier solicitud. Cada respuesta incluye `X-Instance-ID`. Una redirección se confirma en el primario antes de responder 302. Si una instancia cae a mitad de una respuesta, el balanceador devuelve 502 y no reintenta la solicitud, porque la visita pudo haberse registrado y se contaría dos veces. Un rechazo de conexión sí se reintenta en otra instancia, porque en ese caso la solicitud no llegó a la API.

## Resultados del 9 de diciembre de 2026

La prueba se ejecutó en la computadora de Julissa (`Ixch`), dentro del espacio Linux de la aplicación de escritorio de Claude: Ubuntu 22.04, 4 vCPU, Python 3.13 y PostgreSQL 16.2. Todo el tráfico entró por el balanceador.

| Criterio (PROPUESTA y docs/slo.md) | Meta | Resultado |
|---|---|---|
| Redirecciones correctas a 20 sol/s (1 500 solicitudes en 75 s) | ≥ 99 % | **99.93 %** (1 499; un 502 por la caída simulada) |
| Latencia p95 a 20 sol/s, medida en el cliente | < 500 ms | **36.3 ms** (p50 23.9 ms, p99 178.2 ms) |
| Escalado de salida | Ocurre con carga | 2 → 3 instancias a los 5.7 s |
| Caída abrupta de una instancia a los 30 s | Se detecta y se reemplaza | Detectada en 0.3 s; la instancia de reemplazo entró en servicio a los 2.5 s |
| Escalado de entrada | Ocurre al bajar la carga | 3 → 2 instancias a los 77.8 s, después de drenar |
| Estadísticas en la réplica | < 60 s | 1 625 visitas en primario, réplica y API; igualadas en 0.04 s |

En los 5 s posteriores a la caída se atendieron 100 de 101 solicitudes. El reparto de la carga fue `api-1` 192 (terminada a los 30 s), `api-2` 420, `api-3` 444 y `api-4` 443. La latencia máxima fue de 941.5 ms en una sola solicitud mientras arrancaba una instancia. La replicación se mantuvo en `streaming`/`async`. Los identificadores de enlaces e instancias corresponden a esta corrida.

## Demostración ante el grupo

1. Abre [Abrir_demo.cmd](Abrir_demo.cmd) con doble clic. Se abre el panel y la clave de esta instalación se copia al portapapeles. Pégala en **Clave de administración**.
2. Pulsa **Consultar instancias**. Aparecen dos instancias sanas, la tasa actual y los eventos del balanceador.
3. Crea un enlace y ábrelo varias veces. Vuelve a consultar: la columna **Atendidas** muestra que el tráfico se reparte.
4. Pulsa **Simular caída de una instancia**. Tres segundos después, el panel muestra el evento de falla y una instancia nueva en servicio. Los enlaces siguen funcionando.
5. Para mostrar el autoescalado, en otra terminal ejecuta `verificar.py` (abajo) y consulta las instancias durante la prueba.

La clave local da acceso al panel y debe quedar fuera de las capturas.

## Reproducir

Se necesitan Python 3.13 y las herramientas de PostgreSQL `initdb`, `pg_ctl` y `pg_basebackup`, como en la [fase 3](../EnlaceCorto_F3/README.md). En Windows, define `$env:PG_BIN` o extrae `pgsql` bajo `%LOCALAPPDATA%\EnlaceCorto\F4`. En Linux sin permisos de administrador, el paquete `pgserver` de PyPI (Python 3.12) incluye esos binarios. Así se hizo en la corrida de arriba.

```powershell
$entorno = Join-Path $env:LOCALAPPDATA 'EnlaceCorto/F4/venv'
python -m venv $entorno
& "$entorno/Scripts/python.exe" -m pip install -r requirements.txt
.\Abrir_demo.cmd
```

Con el panel funcionando, en otra terminal:

```powershell
& (Join-Path $env:LOCALAPPDATA 'EnlaceCorto/F4/venv/Scripts/python.exe') verificar.py
```

La prueba dura unos dos minutos. Crea 12 enlaces y 36 redirecciones, mantiene 20 sol/s durante 75 s, termina una instancia a los 30 s y baja a 2 sol/s durante 45 s. Termina con código 0 solo si se cumplen los ocho criterios. Para guardar sus resultados, agrega `--guardar` y el nombre de un JSON nuevo. Los puertos son 18084 para el balanceador, 18111 en adelante para las instancias, 55442 para el primario y 55443 para la réplica. No chocan con la fase 3. Los datos y claves se guardan en `%LOCALAPPDATA%\EnlaceCorto\F4\datos`, fuera del repositorio. Los parámetros `F4_MIN`, `F4_MAX` y `F4_OBJETIVO_RPS` cambian los límites del autoescalado.

## Alcance y límites

- El balanceador local es un solo proceso, sin redundancia. Las instancias, el balanceador y PostgreSQL comparten una computadora. La prueba demuestra el comportamiento, no la capacidad de producción.
- La caída se simula con `SIGKILL` sobre el proceso de una instancia. No se probó la pérdida del primario, que sigue sin promoción automática, como en la fase 3.
- En AWS, a diferencia del balanceador local, el ALB no reintenta: las fallas se concentraron en los 30 s posteriores a la terminación de una instancia.

## Prueba en AWS

El 9 de diciembre, la misma API corrió detrás de un ALB interno con un grupo de Auto Scaling de 2 a 4 EC2 y las bases RDS primario y réplica. Con 20 sol/s durante 12 min, el 99.55 % de las redirecciones fue correcto y el p95 fue de 20.8 ms. El grupo escaló de 2 a 4 instancias, reemplazó una EC2 terminada a propósito y volvió a 2 con la carga baja. Las 15 451 visitas coincidieron en primario, réplica y API. Ambas pilas se eliminaron al terminar. [Resultados y procedimiento](aws/README.md).

## Procedencia y contribución

El esquema SQL, la API, el panel y el laboratorio de PostgreSQL parten de la [fase 3](../EnlaceCorto_F3/README.md). Para esta fase, Julissa solicitó el balanceo, el autoescalado y la prueba de carga. Claude escribió el balanceador, la prueba y la plantilla de AWS, ejecutó la prueba local en la computadora de Julissa y, con su autorización, la prueba en su cuenta de AWS, y redactó esta documentación.
