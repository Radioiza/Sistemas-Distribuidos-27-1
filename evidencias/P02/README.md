# Evidencias de la Práctica 2

Las capturas identificadas como IxchelHenaro fueron obtenidas el **03/11/2026** en la sesión de `IxchelHenaro`. La fecha del contrato visible en cada imagen es distinta de la fecha de consulta. Los PNG son conversiones de formato sin cambiar contenido; se conservan los JPG originales. Estas capturas acreditan consulta del contrato, no recursos desplegados ni aportaciones de otros integrantes.

| Servicio | Encabezado y versión | Fuente |
|---|---|---|
| EC2 | [PNG](P02_B1_ec2_IxchelHenaro.png) · [original](P02_B1_ec2_IxchelHenaro_original.jpg) | [Amazon Compute SLA](https://aws.amazon.com/compute/sla/), 25/05/2022 |
| RDS | [PNG](P02_B1_rds_IxchelHenaro.png) · [original](P02_B1_rds_IxchelHenaro_original.jpg) | [Amazon RDS SLA](https://aws.amazon.com/rds/sla/), 22/01/2024 |
| S3 | [PNG](P02_B1_s3_IxchelHenaro.png) · [original](P02_B1_s3_IxchelHenaro_original.jpg) | [Amazon S3 SLA](https://aws.amazon.com/s3/sla/), 28/11/2023 |

- [Hoja de cálculo editable](P02_calculos.xlsx): porcentajes, producto en serie, modelo paralelo, minutos equivalentes, SLO y costos históricos ilustrativos. Cambiar las celdas amarillas modifica los resultados.
- [Vista de la hoja de cálculo](P02_calculos.png): representación de cálculos, no captura de una consola ni medición.
- [Diagrama Mermaid y explicación](../../docs/arquitectura/P02_dependencias.md).
- [Reporte completo](../../practicas/P02/README.md) y [SLOs](../../docs/slo.md).

Verificación: fórmulas recalculadas con Artifact Tool; cambio temporal de 30 a 31 días confirmó actualización proporcional de minutos, restaurado a 30 antes de exportar. Sin errores de fórmula en el rango revisado. Vista de todas las celdas usadas y tres capturas inspeccionadas visualmente. No se probó en Microsoft Excel abierto.

Al corte del 22/11 faltan la revisión individual de S3 y la exportación oficial del costo del refuerzo. El monitor de 24 h es opcional. No existen datos de monitoreo ni se reconstruyeron fechas de septiembre.

## Actualización

[Detalle de cotización y estado de guardado](P02_costos_redundancia.md). Reparto confirmado: EC2 Julissa, RDS Carlos, S3 Brian. Las capturas del 03/11 corresponden a Julissa. El 22/11 se obtuvo una nueva captura para la aportación de Juan Carlos. La hoja representa el escenario AWS propuesto, no las pruebas del PDF.

**RDS · Juan Carlos / Radioiza · 22/11/2026.** [Captura PNG](P02_B1_rds_Radioiza.png) · [JPG original](P02_B1_rds_Radioiza_original.jpg) · [análisis y cálculos](../../practicas/P02/RDS_Radioiza.md) · [página capturada](https://aws.amazon.com/es/rds/sla/).
