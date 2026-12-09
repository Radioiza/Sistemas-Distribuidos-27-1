# P05 · Contenedores y orquestación

Juan Carlos Escalona Zuñiga (@Radioiza)

La [aplicación Python](lab/compose/app.py) obtiene las existencias desde PostgreSQL. [Compose](lab/compose/docker-compose.yml) inicia la aplicación cuando la base acepta conexiones. El [Dockerfile de Go](lab/build/Dockerfile) compila en una etapa y copia el ejecutable a Alpine.

El [Deployment](lab/k8s/deployment.yaml) mantiene dos réplicas de nginx. El [Service](lab/k8s/service.yaml) selecciona sus Pods y publica el puerto 30080. El [reporte](P5_Reporte_Avance34.pdf) explica aislamiento, redes y compilación por etapas.

[Evidencias y cálculos](../../evidencias/P05/Radioiza.md)
