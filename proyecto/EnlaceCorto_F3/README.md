# EnlaceCorto · Fase 3

**¿Dónde queda una visita después de abrir un enlace corto?** El primario de PostgreSQL la registra en una de cuatro particiones. Un segundo proceso PostgreSQL recibe los cambios y atiende las consultas de estadísticas. La demostración corre en Windows y usa una sola máquina.

[Láminas para proyectar](Fase_3_para_exponer.pdf) · [Prueba en AWS](aws/README.md) · [Resultado emitido por AWS](aws/resultado-rds.json) · [Evidencia local](evidencia_local.json) · [Esquema SQL](schema.sql)

## Demostración ante el grupo

1. En la computadora de Brian, abre [Abrir_demo.cmd](Abrir_demo.cmd) con doble clic. Se abre el panel y la clave de esta instalación se copia al portapapeles. Pégala en **Clave de administración** y pulsa **Consultar enlaces**. Si ya está abierto, el mismo archivo vuelve a abrir el panel.
2. Pulsa **Consultar particiones y réplica**. Anota el total inicial. Crea un enlace, por ejemplo a `https://example.org/`, y abre el enlace corto una vez. Regresa al panel.
3. Pulsa **Consultar enlaces** para ver la visita de ese enlace. Pulsa **Consultar particiones y réplica** para mostrar qué partición aumentó y cómo cambia el total de la réplica. La copia es asíncrona. Si aún muestra el valor anterior, vuelve a consultar.
4. Proyecta las dos láminas. La primera explica la corrida local. La segunda muestra la misma API en AWS, donde el primario y la réplica estuvieron en zonas de disponibilidad diferentes. En ambas corridas, PostgreSQL eligió una sola partición al consultar un código específico.

Al terminar una sesión iniciada desde la terminal, pulsa **Ctrl+C** en esa terminal. Los enlaces permanecen para el siguiente ensayo. La clave local da acceso al panel y debe quedar fuera de las capturas.

## Arquitectura

```mermaid
flowchart LR
    N[Navegador] --> A[API de EnlaceCorto]
    A -->|Crear, desactivar o registrar visita| P[(PostgreSQL primario)]
    P -->|HASH del código| T[visits_p0 · p1 · p2 · p3]
    P -->|Cambios WAL por streaming asíncrono| R[(PostgreSQL réplica)]
    A -->|Consultar estadísticas| R
```

Las particiones son tablas dentro del primario. La réplica contiene las cuatro. La API confirma la escritura antes de responder con la redirección HTTP 302. Si el primario se pierde, se interrumpe el registro de visitas. Este laboratorio carece de promoción automática y ambos procesos dependen de la misma computadora. El balanceo y el autoescalado de la API corresponden a la fase 4.

## Resultados del 8 de diciembre de 2026

La prueba creó 12 enlaces e hizo tres visitas a cada uno. Verificó las 36 respuestas HTTP 302 y sus destinos. Encontró **3, 15, 6 y 12 visitas** en las cuatro particiones y **36** en la réplica. El plan de consulta del código `dd-TOzl5` accedió únicamente a `visits_p3`. La API de estadísticas leyó sus tres visitas desde la réplica. Los identificadores y conteos corresponden a esta corrida. El archivo de evidencia usa UTC.

## Reproducir en Windows

En la computadora preparada basta el acceso de demostración. Para otro equipo se necesitan Windows de 64 bits, Python 3.13 y las herramientas de PostgreSQL 17, incluidas `initdb`, `pg_ctl` y `pg_basebackup`. En la prueba se usaron los binarios 17.6 de EDB. Si PostgreSQL ya está instalado, define `$env:PG_BIN` como la ruta a su carpeta `bin`. También puedes extraer la carpeta `pgsql` del [ZIP de EDB usado en la prueba](https://get.enterprisedb.com/postgresql/postgresql-17.6-1-windows-x64-binaries.zip) bajo `%LOCALAPPDATA%\EnlaceCorto\F3`.

Desde PowerShell, dentro de esta carpeta, prepara el entorno una sola vez:

```powershell
$entorno = Join-Path $env:LOCALAPPDATA 'EnlaceCorto/F3/venv'
python -m venv $entorno
& "$entorno/Scripts/python.exe" -m pip install -r requirements.txt
.\Abrir_demo.cmd
```

Para repetir la prueba, con el panel funcionando, abre otra terminal en esta carpeta:

```powershell
$pythonF3 = Join-Path $env:LOCALAPPDATA 'EnlaceCorto/F3/venv/Scripts/python.exe'
& $pythonF3 verificar.py
```

Cada corrida añade 12 enlaces y 36 visitas. El verificador cuenta solo sus propios enlaces. Para guardar sus resultados, agrega `--guardar` y el nombre de un JSON nuevo. Los puertos locales son 18083 para el panel, 55432 para el primario y 55433 para la réplica. Los registros, datos y claves se guardan en `%LOCALAPPDATA%\EnlaceCorto\F3\datos`, fuera del repositorio.

## Costos y alcance de la prueba

| Concepto | Importe | Base del cálculo |
|---|---:|---|
| Uso de AWS en esta prueba local | 0 USD | Toda la ejecución se hizo en la computadora de Brian. |
| Una base RDS en la referencia del equipo | 28.58 USD/mes | PostgreSQL db.t3.small Single-AZ, 20 GB en Virginia del Norte, cotización histórica de P01. |
| Primario y réplica de igual tamaño | 57.16 USD/mes | Proyección ilustrativa de dos unidades a la tarifa anterior. Cubre únicamente bases y su almacenamiento bajo esos supuestos. |

La [exportación de AWS Pricing Calculator](../../evidencias/P01/costos/P01_A3_aws_eeuu_oficial.json) cotiza una base `db.t3.small`. La [prueba de diciembre](aws/README.md) usó dos bases `db.t4g.micro` y verificó la replicación. El subtotal público equivalente de esas bases para 730 horas es de 27.96 USD antes de créditos. La tabla regional de esa prueba incluye sus supuestos y alcance.

## Procedencia y contribución

El esquema SQL, la API y el panel parten del ZIP de EnlaceCorto F3/F4 del equipo. Para esta fase se adaptó el arranque a Windows, se incorporó la consulta de particiones y réplica al panel, y se ejecutó una prueba independiente en la computadora de Brian. Codex asistió en la integración, verificación y preparación del material de exposición a solicitud de Brian. [Bitácora de la fase](../../bitacora/2026-12-08-fase3.md).
