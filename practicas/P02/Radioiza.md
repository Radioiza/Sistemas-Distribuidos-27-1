# P02 · Disponibilidad de PostgreSQL en EnlaceCorto

Juan Carlos Escalona Zuñiga (@Radioiza)

Una redirección necesita resolver el código corto en PostgreSQL. Si la base deja de aceptar conexiones, el servidor pierde acceso al destino. En una ventana de 30 días, pasar de 99.5 % a 99.95 % reduce la inactividad equivalente de 216 a 21.6 minutos.

El [análisis de RDS](RDS_Radioiza.md) detalla cómo se contabilizan los errores de conexión. El [reporte integrado](README.md) permite evaluar la dependencia con EC2 y distinguir la exportación a S3 de la ruta de redirección.

[Evidencias y cálculos](../../evidencias/P02/Radioiza.md)
