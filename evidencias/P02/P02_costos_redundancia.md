# Cotización AWS de redundancia — observación del 03/11/2026

Consulta en AWS Pricing Calculator, región México. Es una transcripción de valores observados, no una exportación oficial ni una factura. Mes de costo: 730 h; mes académico de disponibilidad: 30 días.

| Componente | Base USD/mes | Mejora USD/mes |
|---|---:|---:|
| EC2 t3.medium Linux, EBS 30 GB por instancia | 43.42 (una) | 77.84 (dos) |
| RDS PostgreSQL db.t3.small, 20 GB gp2 | 30.16 Single-AZ | 60.32 Multi-AZ |
| S3 | 1.30 | 1.30 |
| ALB | 18.09 | 18.09 |
| Total calculado | 92.97 | 157.55 |

Incremento: 34.42 + 30.16 = **USD 64.58/mes**. EC2 conserva 100 GB de salida total, no la duplica. RDS Multi-AZ: 0.076 × 730 = 55.48 de cómputo; 20 × 0.242 = 4.84 de almacenamiento; total 60.32.

Se guardó la modificación RDS y se observó subtotal 123.13. Se observó EC2 con dos instancias y total 77.84, pero el control del navegador dejó de estar disponible antes de confirmar el guardado final. Por tanto, 157.55 es suma calculada de componentes observados, no total verificado de una estimación final guardada. Falta exportar y compartir esa variante.

[Captura original RDS Multi-AZ](P02_B2_rds_multiaz_original.jpg). La captura muestra despliegue y desglose de costo; no muestra todos los selectores en la misma vista.

La carga proviene de P01 y no representa todavía los 10,000 accesos/mes del prototipo. No incluye cierre de DNS, IPv4, transferencia inter-AZ, observabilidad ni posibles cargos adicionales. No se desplegaron recursos. Las alertas de presupuesto no limitan automáticamente el gasto.
