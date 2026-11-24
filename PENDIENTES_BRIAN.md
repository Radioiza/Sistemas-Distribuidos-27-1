# Práctica 2 · Entrega de trabajo a Brian

**Corte del 22 de noviembre de 2026.** Julissa terminó EC2 y Juan Carlos integró RDS. Con un tercio por servicio, el equipo lleva **2/3 (67 % redondeado)** de las aportaciones técnicas. El **1/3 restante (33 %)** corresponde a Brian con S3. La rúbrica docente califica por separado las tablas, los SLOs, el reporte y el historial de Git.

| Integrante | Servicio | Material disponible |
|---|---|---|
| Julissa | EC2 | [Análisis y evidencia](practicas/P02/EC2_IxchelHenaro.md). Commit del equipo `75b857d`. |
| Juan Carlos | RDS PostgreSQL | [Análisis](practicas/P02/RDS_Radioiza.md), [captura](evidencias/P02/P02_B1_rds_Radioiza.png) y commit local exportado para integrar. |
| Brian | S3 Standard para exportaciones | La tabla 1 contiene un borrador previo. Falta contrastarlo con el contrato, documentar tu análisis y aportar tu captura y commit. |

## Tu parte de S3

1. Abre el [SLA oficial de Amazon S3](https://aws.amazon.com/s3/sla/). Guarda una captura con el título, proveedor y fecha de actualización visibles en `evidencias/P02/P02_B1_s3_<tu_usuario>.png`. Anota la fecha en que lo consultaste.
2. Crea `practicas/P02/S3_<tu_usuario>.md`. Explica cómo cuenta AWS los errores por tipo de solicitud y clase, la duración de los intervalos y qué ocurre en un intervalo sin solicitudes. En la [tabla 1](practicas/P02/README.md), contrasta los compromisos por clase, las diferencias regionales si las hubiera, al menos cuatro exclusiones, escalones de crédito, requisitos, plazo y remedio contractual. Enlaza tu análisis y captura.
3. Calcula los minutos equivalentes en 30 días y el crédito sobre USD 100 a **99.0 % exacto** para cada grupo de clases. Justifica qué escalón incluye ese límite y cómo se relaciona una tasa de errores por solicitudes con la equivalencia en minutos.
4. Explica qué ve el usuario si S3 falla durante una exportación y qué sucede si pide una redirección en ese mismo momento. Revisa los factores con y sin S3 en la [hoja editable](evidencias/P02/P02_calculos.xlsx) y el [diagrama](docs/arquitectura/P02_dependencias.md). Actualiza la fila de S3, el índice de evidencias, tu fila de contribución y la bitácora con la fecha real.
5. En tu clon del repositorio del equipo, registra **solo tu aportación** con el mensaje `P02: SLA de S3 (<tu_usuario>)`. Verifica que el historial muestre ese cambio con tu identidad.

## Cómo integrar el ZIP en el repositorio

Descomprime el ZIP **fuera del clon**. Antes de copiar archivos, comprueba si el historial ya incluye `P02: SLA de RDS (Radioiza)`. Si falta, desde un clon limpio aplica `git am "RUTA_AL_ZIP_EXTRAIDO/practicas/P02/RDS_Radioiza.patch"`, sustituyendo la ruta. El parche añade el análisis y las dos imágenes de Juan Carlos, conserva el autor y se probó en un repositorio de prueba. La publicación de RDS sigue pendiente. Si ya se integró, continúa con el reporte.

Integra los documentos compartidos comparándolos con tu rama, en especial el README de P02, los SLOs y las bitácoras. Conserva las ediciones más recientes del equipo. El PDF de la consigna está en la raíz. El reporte editable que continúa este avance está en [practicas/P02/README.md](practicas/P02/README.md).

## Cierre con el equipo

- [ ] Guardar la estimación final de la variante redundante y adjuntar su exportación o enlace. El [desglose existente](evidencias/P02/P02_costos_redundancia.md) distingue los valores observados del total calculado. Completar la pregunta 3 con arquitectura para residencia en México y cotización reproducible.
- [ ] Ratificar responsables y objetivos en [docs/slo.md](docs/slo.md). Revisar las tres tablas, las seis respuestas, las referencias y la declaración de uso de IA.
- [ ] Verificar en el repositorio del equipo los commits de EC2, RDS y S3, así como las rutas de las evidencias. Registrar la fecha efectiva de cierre y confirmar con el docente la recepción fuera del plazo original.

El monitor de 24 horas es un **bonus opcional** si el equipo cuenta con una URL pública propia.
