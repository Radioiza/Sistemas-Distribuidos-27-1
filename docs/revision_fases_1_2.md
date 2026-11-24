# Revisión de fases 1 y 2 y migración a AWS

Revisión: 3 de noviembre de 2026. Fuente: [PDF entregado por el equipo](../proyecto/EnlaceCorto_Fases_1_y_2.pdf), elaborado el 2 de noviembre. Se conserva sin modificaciones.

## ¿Existe una URL pública?

No aparece una URL pública propia de EnlaceCorto. El documento presenta una demo en `127.0.0.1:8000` (captura en página 10) y deja el despliegue en nube pendiente. Esa dirección solo funciona en el equipo que ejecuta la aplicación. `https://www.ipn.mx/` es un destino de ejemplo, no el servidor de EnlaceCorto. No procede iniciar el bonus de 24 horas ni afirmar que el servicio ya está publicado.

## Qué evidencia aporta el PDF

Describe FastAPI, SQLite WAL para demo y compatibilidad SQLAlchemy con PostgreSQL, todavía sin ejecutar PostgreSQL. Reporta 11 pruebas, 1,200 solicitudes a 20 solicitudes/s durante 60 s y p95 de 12.184 ms, además de pruebas de frescura y recuperación locales. Son resultados declarados por el PDF; no se reprodujeron aquí y no equivalen a 30 días de servicio público. No se suministraron con el PDF el código ejecutable ni los registros originales citados.

## Decisión confirmada por Julissa

Migrar el diseño del proyecto a AWS. Esto sustituye la propuesta operativa Azure del PDF; no autoriza a afirmar que se desplegó infraestructura. Se conservan el PDF y sus resultados como antecedente.

| Aspecto | PDF de fases 1 y 2 | Diseño AWS de P02 |
|---|---|---|
| Cómputo | App Service B1, East US | EC2 Linux, México; segunda AZ como mejora |
| Base | PostgreSQL Flexible Server B1ms | RDS PostgreSQL; Multi-AZ como mejora |
| Datos locales | SQLite WAL de demostración | SQLite solo para desarrollo; probar PostgreSQL antes de despliegue |
| Visitas | Registro síncrono antes del 302 | Conservar registro duradero antes del 302; outbox y agregación asíncrona son una mejora propuesta, no implementada |
| Objetos | Fuera de versión inicial | S3 para exportaciones opcionales, fuera de redirección |
| SLOs | Disponibilidad 99%, latencia 95% bajo 500 ms, frescura 99% en 60 s | Borrador 98.5% para cada indicador: menor disponibilidad por referencia AWS individual; latencia más exigente y frescura menos exigente, ambas requieren ratificación y medición |
| Costo | USD 28.50/mes declarado; export fuente no suministrado | Referencia AWS de carga distinta: 92.97 base, 157.55 redundante calculado; no comparación equivalente del prototipo |

Los objetivos 98.5% y el procesamiento asíncrono no son una consecuencia obligatoria de migrar de proveedor. Son propuestas explícitas de P02 que el equipo debe revisar. No trasladar el resultado local de latencia al diseño distribuido sin nuevas pruebas.

## Antes de implementar

1. Incorporar el código y registros originales del proyecto para reproducir pruebas.
2. Ratificar SLOs y decidir si se conserva el procesamiento síncrono inicial o se implementa outbox.
3. Adaptar conexión PostgreSQL, migraciones, secretos fuera del repositorio, transacciones e idempotencia; probar fallos y recuperación.
4. Cotizar la carga real del prototipo, DNS, IPv4, tráfico y observabilidad antes de desplegar.
5. Desplegar únicamente con decisión expresa sobre el costo; obtener URL pública y después medir 24 h reales.
