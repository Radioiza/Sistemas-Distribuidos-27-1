# P6 · Entrega para continuar en OCI
El HTML es el reporte editable y el PDF documenta el corte. El diagrama muestra el diseño previo. El archivo lab/backend.py implementa el servicio privado. El acta de prueba local identifica la evidencia disponible.

| Bloque | Carlos | Julissa | Brian |
|---|---:|---:|---:|
| A1 VMs (20) | 7 | 13 | 0 |
| A2 Red y comunicación (25) | 17 | 8 | 0 |
| A3 Recuperación (20) | 10 | 10 | 0 |
| A4 Comparación (20) | 0 | 2 | 18 |
| A5 Ensayo (15) | 0 | 0 | 15 |
| Reparto interno de trabajo | 34 | 33 | 33 |

**Julissa · A1 y A2.** En la consola del equipo verifica las cuotas y el costo estimado. Levanta las dos VMs, conserva las IP efectivas y actualiza el diagrama. Captura ambas en Running, salida de lscpu/free -h por SSH, página nginx y regla HTTP. Desde la web prueba ping y conexión SSH a la IP privada del backend. Puedes entrar inicialmente desde tu PC con ProxyJump para no guardar tu clave privada en la VM web.
 
Copia backend.py al backend. En su sesión ejecuta `python3 backend.py --bind IP_PRIVADA_REAL`. Desde la web ejecuta `curl --fail http://IP_PRIVADA_REAL:8080/inventario`. Sustituye el marcador en ambos comandos. Captura las salidas y comprueba que las reglas de ingreso limitan el servicio a la VM web. Registra IP pública y privadas en el diagrama final según la consigna.

**Julissa · A3 y A4.** Captura backup completo disponible, política Silver asignada, Custom Image y vm-web-02 restaurada con nginx activo. Sube un archivo de prueba a un bucket privado, descárgalo y compara SHA-256. Registra tiempos reales de restauración y evalúa el objetivo propuesto. Para A4 aporta los datos OCI, fecha, región y supuesto de horas de la cotización.
 
**Brian · A4 y A5.** Completa ambas tablas de la guía (servicios y tendencias), separa cuota de mercado de infraestructura cloud de cuota de VMs y especifica el trimestre. Compara 2 vCPU/8 GB con misma moneda, horas y región comparable. Verifica condiciones de SLA, descuentos y créditos con fuentes oficiales. Responde las tres preguntas de multicloud, ARM y precios. Escribe el ensayo de 800–1200 palabras con cinco fuentes 2024–2026, contexto mexicano y competencias del IPN. Integra las capturas y exporta el reporte final.
 
El porcentaje cuenta diseño, implementación y análisis. La ejecución en OCI, mediciones y capturas siguen pendientes.
