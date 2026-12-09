# P06 · Red de dos capas y persistencia del inventario

Juan Carlos Escalona Zuñiga (@Radioiza)

La [VCN propuesta](Arquitectura_OCI.svg) separa nginx del [servicio de inventario](lab/backend.py). La VM web consulta la dirección privada del backend por TCP 8080. El proceso Python abre SQLite y responde a GET /inventario.

El [reporte](P6_Reporte_Avance34.pdf) describe las rutas, las reglas de ingreso y la estrategia de recuperación. Las direcciones del diagrama corresponden al diseño previo al aprovisionamiento.

[Evidencias y cálculos](../../evidencias/P06/Radioiza.md)
