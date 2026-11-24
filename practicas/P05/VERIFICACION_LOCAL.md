# Validaciones del corte

Docker Compose aceptó el archivo con config --quiet. Se comprobó que las etiquetas del Service y del Deployment coinciden y que targetPort corresponde al puerto del contenedor. El código Python pasó el análisis sintáctico. El SQL inicial se ejecutó en SQLite como comprobación de la fila de ejemplo (4 unidades). Queda ejecutar la integración en PostgreSQL, construir imágenes y probar el clúster. El motor Docker Desktop no estaba activo durante el corte.
