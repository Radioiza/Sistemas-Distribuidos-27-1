# Exposición de EnlaceCorto

Duración sugerida: 10 a 12 minutos incluida una demo de 2 minutos. La convocatoria solo fija 12 minutos para la exposición final de diciembre; este tiempo es una propuesta para el corte F1/F2.

1. **Problema y alcance**: los enlaces a materiales escolares suelen ser largos. EnlaceCorto genera una dirección breve y cuenta solicitudes. Los administradores crean y desactivan; los visitantes solo redirigen.
2. **Fase 1**: elegimos nube pública AWS. Elastic Beanstalk ofrece PaaS para reducir mantenimiento de servidores. PostgreSQL administrado conserva el estado. La propuesta usa us-east-1 (Norte de Virginia), sujeta a cuota y crédito educativo.
3. **Arquitectura**: navegador, ALB con HTTPS, aplicación y base privada. En la demo, aplicación y SQLite están en la misma computadora. En AWS serán servicios separados por red. ALB termina TLS y usa HTTP hacia el proxy interno; RDS usa TLS. Una EC2 y RDS Single-AZ siguen sin redundancia. No afirmar que la demo ya es un conjunto de microservicios.
4. **Costo**: USD 57.08 mensuales antes de créditos e impuestos. Estimación propia: EC2 y EBS, RDS con 20 GB, ALB y capacidad supuesta, tres IPv4 y artefactos S3. Se presupone dominio/DNS existente. No es exportación de calculadora. No confundir la alerta de USD 5 con un tope automático.
5. **Fase 2**: SLI es lo medido; SLO es la meta propia; SLA es el acuerdo del proveedor. Una redirección buena es 302 con destino correcto. Errores de conexión y timeouts cuentan como fallos.
6. **Metas**: 99% de redirecciones correctas, al menos 95% correctas en menos de 500 ms y 99% de visitas visibles en menos de 60 s. Ventana operativa futura: 30 días. La prueba de un minuto evalúa solo una ventana experimental.
7. **Resultados**: 1,200 solicitudes, cero fallos, p95 12.184 ms y conteo exacto. En sondeos separados, 30/30 actualizaciones visibles en menos de 60 s. Estos resultados corresponden a localhost.
8. **Evolución**: separar estadísticas, incorporar eventos idempotentes, réplicas, balanceo y autoescalado en F3/F4, seguridad en F5, API en F6 y Kubernetes en F7.

## Demo de dos minutos

Antes de exponer, instala dependencias y prueba el inicio. Abre el panel y el archivo `evidencias/medicion_local/resultado.json`. No muestres la clave en pantalla compartida.

- 0:00-0:25: crea `https://www.ipn.mx/` y explica el código único.
- 0:25-0:50: abre el enlace corto, regresa al panel y pulsa Consultar enlaces. El conteo sube.
- 0:50-1:10: desactívalo. Al abrirlo otra vez devuelve 404 y ya no suma visitas.
- 1:10-1:35: muestra las metas y los resultados del JSON. El CSV contiene una fila por petición.
- 1:35-2:00: explica la prueba de caída: cinco conexiones fallaron al detener el proceso y los datos sobrevivieron al reinicio. Recuperación no significa failover.

## Preguntas probables

**¿Por qué no Kubernetes desde F1?** F1 exige justificar el modelo inicial. La aplicación modular permite validar el flujo con menor operación. Kubernetes forma parte del hito F7.

**¿El 100% local garantiza 99% mensual?** No. La ventana y el ambiente son distintos. Necesitamos observación continua y pruebas desde fuera de AWS.

**¿Qué ocurre si falla PostgreSQL?** En la versión inicial no se puede consultar ni registrar la visita y la API devuelve 503. La base es una dependencia crítica.

**¿Las visitas son personas?** No. Son solicitudes GET registradas, incluidos reintentos. No recopilamos perfiles, IP ni agentes de usuario en la tabla de visitas.

**¿Por qué el conteo es síncrono?** Simplifica la primera versión y evita pérdida por una cola en memoria. Aumenta la dependencia de la redirección respecto de la base. La separación asíncrona posterior deberá usar persistencia e idempotencia.

**¿Qué prueba el SLA de AWS?** Las condiciones del proveedor cubren su servicio y su mecanismo de compensación. No garantizan que nuestro código ni el destino externo funcionen.

**¿Quién hizo cada parte?** Expliquen las contribuciones realmente realizadas y respaldadas por sus commits. El paquete contiene una declaración de asistencia de IA, no un reparto ficticio de trabajo.
