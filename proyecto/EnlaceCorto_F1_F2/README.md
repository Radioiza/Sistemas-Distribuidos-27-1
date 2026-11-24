# EnlaceCorto Fases 1 y 2

Entrega de Sistemas Distribuidos, 7CV1, semestre 27/1. Actualizada para AWS el 23 de noviembre de 2026. Pruebas locales originales del 2 de noviembre.

## Entregables

- `documentos/EnlaceCorto_Fases_1_y_2.docx`: reporte editable con arquitectura, modelos, costos, SLA, SLI, SLO y resultados.
- `documentos/EnlaceCorto_Fases_1_y_2.pdf`: copia de lectura del mismo reporte.
- `presentacion/EnlaceCorto_Fases_1_y_2.pptx`: presentación visual editable con notas del expositor.
- `practica/`: prototipo ejecutable, pruebas y medidor de SLO.
- `evidencias/`: estimación propia de costos AWS, solicitudes individuales, resultados y pruebas.
- `GUIA_EXPOSICION.md`: secuencia para explicar y demostrar el sistema.

## Iniciar la demostración

Abre PowerShell en `practica` y ejecuta `./iniciar.ps1`. Se necesita Python 3.12 o posterior y acceso a Internet solo para instalar las dependencias por primera vez. Si tu equipo bloquea scripts, usa los comandos manuales de `practica/README.md`; no hace falta cambiar la política del equipo.

Abre http://127.0.0.1:8000. Copia la clave que muestra la consola en el campo de administración. Crea un enlace, ábrelo y pulsa Consultar enlaces. El contador aumenta. Detén la aplicación con Ctrl+C. Los datos permanecen en `practica/enlacecorto.db`.

## Alcance comprobado

11 pruebas automatizadas aprobadas. Medición local de 1,200 redirecciones a 20 solicitudes/s durante una ventana programada de 60 s: 100% correctas, p95 de 12.184 ms y 1,200 visitas registradas. En 30 sondeos separados, la visibilidad del contador tardó como máximo 5.289 ms. Tras detener el proceso, cinco sondeos detectaron la caída y el dato persistió después de reiniciarlo.

La ejecución comprobada usa SQLite local. El diseño de nube usa Elastic Beanstalk con EC2 t3.micro, ALB y RDS PostgreSQL db.t3.micro. Se entrega una guía de despliegue, sin recursos AWS creados ni costos incurridos por esta entrega. La prueba local no acredita disponibilidad mensual ni rendimiento de PostgreSQL o AWS. El escenario presupuestado es de USD 57.08/mes a 730 horas, sin créditos ni impuestos. Consulta COSTOS_AWS.html para supuestos y exclusiones; no es una exportación de calculadora.

La Práctica 1 se toma como culminada según la indicación del usuario. Este paquete no altera sus archivos ni sustituye las contribuciones individuales, el registro docente o la entrega al profesor.

## Equipo

- Escalona Zuñiga Juan Carlos
- Henáro Sánchez Julissa Ischel
- Bernal Ramírez Brian Ricardo

## Uso de IA

Codex asistió en la redacción, diseño, implementación y ejecución de pruebas de este paquete. El equipo debe revisar el contenido, comprender el código y registrar sus contribuciones reales. No se crearon commits a nombre de los integrantes ni se publicaron archivos automáticamente.
