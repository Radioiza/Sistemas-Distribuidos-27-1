# Bitácora de la entrega

## 2 de noviembre de 2026

Se confirmó EnlaceCorto con el usuario y se conservó el equipo de tres integrantes. La Práctica 1 se consideró culminada según su indicación. Se revisó la convocatoria para delimitar F1 y F2.

Se diseñó la arquitectura propuesta de App Service Linux B1 y PostgreSQL Flexible Server B1ms en East US, y se exportó una cotización oficial de USD 28.50/mes. Se revisaron fuentes de NIST, Microsoft y Google SRE, incluido el SLA Microsoft de noviembre de 2026.

Se implementó la demo local con FastAPI y SQLite. Se ejecutaron 11 pruebas funcionales, una carga de 1,200 solicitudes y 30 sondeos de frescura. Se comprobó la detección de caída y persistencia tras reiniciar. El registro XML de pytest conserva un aviso de deprecación de la integración TestClient/httpx de la biblioteca; no hubo pruebas fallidas.

Se prepararon reporte DOCX/PDF, presentación editable de 12 diapositivas con notas y guía para exponer. Se revisaron las páginas y diapositivas renderizadas. La implementación y estos entregables recibieron asistencia de Codex, declarada en el reporte.

## Alcance previsto en la versión original

El despliegue Azure, el cumplimiento continuo de SLOs, las alertas operativas y las contribuciones individuales en Git requieren su ejecución y evidencia propias. No se han publicado archivos ni creado commits en nombre de integrantes. Los diagramas separan arquitectura propuesta y medición local comprobada.


## 23 de noviembre de 2026

Por decisión del equipo se sustituyó la propuesta de Azure por AWS. La versión anterior y su cotización se conservaron fuera del paquete vigente. Se actualizaron arquitectura, SLA, costos, reporte, presentación, diagramas y guía de despliegue para Elastic Beanstalk, ALB y RDS. Las cifras de las pruebas locales del 2 de noviembre se conservan sin atribuirlas a AWS; su JSON original puede mencionar el proveedor anterior como contexto histórico. Se corrigieron los metadatos de futuras mediciones para describir el destino real. No se crearon recursos AWS.

Se repitieron las 11 pruebas funcionales: todas aprobadas, con el mismo aviso de deprecación TestClient/httpx. Se verificaron visualmente las 11 páginas del reporte y las 12 diapositivas. La nueva estimación se calculó con tarifas oficiales; no se obtuvo exportación de AWS Pricing Calculator. La guía identifica la confirmación de esa cotización y las pruebas en AWS como pasos previos al uso del servicio desplegado.
