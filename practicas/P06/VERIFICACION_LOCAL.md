# Resultado de la prueba local

Se probaron peticiones HTTP en memoria contra el manejador real con una base SQLite temporal. GET /inventario devolvió 200 con [{'id': 1, 'nombre': 'Adaptador de red', 'unidades': 4}]. Una ruta inexistente devolvió 404. Tras actualizar las unidades a 5, la siguiente inicialización conservó el cambio.

El entorno bloqueó la conexión TCP en loopback (Windows 10013). Pendientes: prueba por socket en las VMs y evidencia de OCI.
