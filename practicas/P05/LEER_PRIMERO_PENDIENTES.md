# P5 · Continuación del laboratorio
Editen P5_Reporte_Avance34.html. El código está en lab/. La evidencia de ejecución debe levantarse en un equipo con Docker y clúster activos. Reparto interno estimado sobre la rúbrica:

| Actividad | Carlos | Julissa | Brian |
|---|---:|---:|---:|
| A1 VM, 20 | 5 | 15 | 0 |
| A2A Docker, 15 | 9 | 6 | 0 |
| A2B Compose, 10 | 7 | 3 | 0 |
| A3 Kubernetes, 25 | 13 | 9 | 3 |
| A4 Comparativo, 15 | 0 | 0 | 15 |
| A5 Ensayo, 15 | 0 | 0 | 15 |
| Total | 34 | 33 | 33 |

**Julissa · VM y contenedores.** Crea Ubuntu Server 24.04 (2 vCPU, 2 GB, disco dinámico de 20 GB y NAT). Captura instalación, snapshot inicial, instalación de nginx, segundo snapshot, restauración, pruebas de RAM encendida/apagada y exportación OVA. Describe la observación de cada paso.

Desde lab/, ejecuta los siguientes comandos por bloques en PowerShell y guarda las salidas con fecha. Usa el contexto de Docker de tu propio laboratorio.
```powershell
docker version
docker run -d --name p5-base -p 127.0.0.1:8080:80 nginx:alpine
docker stop p5-base
docker build -t mi-web:v1 web
docker run -d --name p5-web -p 127.0.0.1:8080:80 mi-web:v1
docker inspect p5-web
docker logs p5-web
docker stats --no-stream p5-web
docker build --target compilador -t p5:compilador build
docker build -t p5:final build
docker run --rm p5:final
docker image ls p5
```
Abre la página antes y después de cambiar la imagen. Anota ambos tamaños y calcula la reducción. Para Compose, desde lab/compose define DB_PASSWORD en la sesión con una clave local, ejecuta `docker compose up -d --build` y abre http://localhost:8081. Ejecuta `docker compose exec db psql -U equipo -d practica -c "UPDATE inventario SET unidades=5 WHERE id=1;"`. Recarga y captura el cambio de 4 a 5, reinicia y comprueba persistencia. Cierra con `docker compose down` y retira solo los contenedores e imágenes del ejercicio.

**Julissa y Brian · Kubernetes.** En el contexto de laboratorio, aplica los dos archivos de lab/k8s con `kubectl apply -f lab/k8s` desde la carpeta P5. Captura nodos, dos Pods Ready y acceso al Service (en Minikube, `minikube service mi-app --url`). Julissa documenta el cambio 2 → 5 → 1 con `kubectl scale deployment mi-app --replicas=5` y luego 1. Elimina un Pod de mi-app en el laboratorio y mide su reposición con `kubectl get pods -w`. Brian cambia a otra etiqueta de nginx compatible, registra rollout status, historial y rollout undo, y compara los planes de AKS, EKS y OKE distinguiendo control plane y nodos.

**Brian · Investigación y cierre.** Completa las dos tablas de A4, las preguntas de Kubernetes/Swarm, Wasm y computación confidencial. Verifica las cifras de VMware con fecha, población y fuente. Redacta el ensayo de 800–1200 palabras con cinco referencias 2024–2026 y contexto México/IPN. Integra capturas y exporta el reporte final.
