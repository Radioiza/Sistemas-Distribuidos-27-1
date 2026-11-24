# Práctica 2: SLA reales y SLOs de EnlaceCorto

**Avance al 22/11/2026: 67 % por reparto de servicios.** EC2 (Julissa) y RDS (Juan Carlos) están documentados. Brian completa S3 y coordina el cierre. [Pendientes y archivos para continuar](../../PENDIENTES_BRIAN.md).

**Decisión confirmada el 03/11:** migrar el diseño a AWS. [Revisión del PDF original y diferencias](../../docs/revision_fases_1_2.md). No hay URL pública ni despliegue comprobado. Reparto: EC2 Julissa, RDS Carlos y S3 Brian; asignar no acredita autoría ni revisión.
IPN · ESCOM · Sistemas Distribuidos · 7CV1 · semestre 27/1. Docente: MBA. Rodrigo Ojeda Santillán.

Equipo: Escalona Zuñiga Juan Carlos; Henáro Sánchez Julissa Ischel; Bernal Ramírez Brian Ricardo. Preparación inicial y consulta de fuentes: **3 de noviembre de 2026**, con asistencia de Codex en la sesión de `IxchelHenaro`.

**Estado:** análisis documental y diseño preparados para revisión. No se ha desplegado ni medido públicamente EnlaceCorto; el PDF reporta pruebas locales no reproducidas en esta revisión. Faltan el análisis individual de S3, la integración del commit local de RDS en el repositorio del equipo, la aprobación colectiva y la cotización final del refuerzo. La fecha ordinaria del enunciado fue 21/09/2026 a las 18:30 y la tardía 23/09; no se acredita entrega en plazo ni aceptación docente posterior. AWS es el proveedor elegido; esta práctica permite estudiar tres servicios del mismo proveedor y no requiere créditos Azure.

## 1. Anatomía de los contratos (B1)

Las citas breves entre comillas son fragmentos literales; el resto es síntesis. Se enlaza el texto completo para las condiciones exactas. Capturas del encabezado, proveedor y versión en [evidencias](../../evidencias/P02/README.md). La revisión de RDS corresponde al 22/11/2026. La fila de S3 sigue como borrador para Brian.

### Tabla 1. Tres servicios obligatorios

| Revisión individual | Servicio, URL y versión | Compromiso y min/30 d | Indisponibilidad y periodo | Exclusiones (mínimo cuatro) | Créditos / reclamación |
|---|---|---|---|---|---|
| Julissa / IxchelHenaro · [análisis de EC2](EC2_IxchelHenaro.md) | [EC2](https://aws.amazon.com/compute/sla/), 25/05/2022 | Individual 99.5%: 216 min; regional ≥2 AZ 99.99%: 4.32 min | “your Single EC2 Instance has no external connectivity”. Regional: todas las instancias de las AZ cubiertas sin conectividad simultáneamente. Cómputo por minutos, ciclo mensual | Causas externas; acciones/omisiones del cliente; tecnología del cliente; suspensión contractual | Individual: [99,99.5)%→10%; regional [99,99.99)%→10%; ambos [95,99)%→30%; <95%→100%. Caso Support antes de terminar segundo ciclo posterior; asunto específico, horas, región/AZ, IDs y logs. Remedios exclusivos del SLA |
| Juan Carlos / Radioiza · [análisis](RDS_Radioiza.md) y [captura](../../evidencias/P02/P02_B1_rds_Radioiza.png) | [RDS](https://aws.amazon.com/rds/sla/), versión 22/01/2024, consulta 22/11/2026 | Single DB 99.5%: 216 min; Multi-AZ instancia o clúster 99.95%: 21.6 min | El contrato exige que “all connection requests” al recurso “fail during a 1 minute interval”. Todas las solicitudes de conexión a la base en ejecución fallan. Ciclo mensual, intervalos de un minuto; tramo no ejecutado se cuenta disponible | Causas externas; acciones del cliente; clase Micro o limitaciones semejantes; sobrecarga/incumplir recomendaciones; fallos del motor; IO insuficiente | Single [99,99.5)%→10%; Multi [99,99.95)%→10%; [95,99)%→25%; <95%→100%. Support, segundo ciclo posterior, asunto Single/Multi, fechas, IDs, región y logs; crédito como remedio exclusivo |
| Brian; asignado, revisión individual pendiente | [S3](https://aws.amazon.com/s3/sla/), 28/11/2023 | Standard/Express One Zone/Glacier Flexible/Deep Archive: 99.9%, 43.2 min equivalentes. Intelligent-Tiering/Standard-IA/One Zone-IA/Glacier Instant: 99%, 432 min equivalentes | Errores literales “InternalError” o “ServiceUnavailable”; tasa por tipo de solicitud/clase en bloques de 5 min. Porcentaje mensual: 100 menos promedio de tasas; sin solicitudes=0% error | Causas externas; acciones/omisiones del cliente; tecnología del cliente; suspensión contractual | Primer grupo [99,99.9)%→10%, [95,99)%→25%, <95%→100%; segundo [98,99)%→10%, [95,98)%→25%, <95%→100%. Support hasta segundo ciclo posterior; asunto, ciclo/región, horas y logs; remedio exclusivo |

No se publica una reducción específica para México en estos tres contratos. Cada uno requiere elegibilidad y cumplimiento de sus condiciones. Los créditos se aplican al servicio afectado, no a toda la aplicación; se exige importe de crédito superior a USD 1 y no representan indemnización por pérdidas. En EC2 hay además ajuste automático por horas con más de seis minutos de indisponibilidad: no confundirlo con el crédito reclamado. En RDS, revisar especialmente la exclusión de Micro y clases de recursos semejantes antes de elegir la base de producción.

Con disponibilidad **exactamente 99.0%** y factura elegible hipotética USD 100: EC2 individual/regional USD 10; RDS Single/Multi USD 10; S3 Standard USD 10. El segundo grupo S3, cuyo umbral es estrictamente menor a 99%, daría USD 0 en ese límite. Esto es un ejemplo, no una reclamación real.

## 2. Dependencias, disponibilidad y costos (B2)

[Diagrama y supuestos](../../docs/arquitectura/P02_dependencias.md) · [hoja con fórmulas](../../evidencias/P02/P02_calculos.xlsx) · [vista de cálculos](../../evidencias/P02/P02_calculos.png).

### Tabla 2. Escenarios del diseño AWS México

| Componente | Base | Redundante | Relación / efecto | Incremento de costo |
|---|---:|---:|---|---|
| Route 53 autoritativo | 100% | 100% | Serie; el contrato no incluye todo Internet ni DNS del cliente | No duplicado; costo DNS no incluido en P01 |
| ALB en dos AZ | 99.99% | 99.99% | Serie, ya multizona en ambos escenarios | Sin incremento fijo supuesto; tráfico puede cambiar |
| EC2 | 99.5% individual | 99.99% regional | Dos VM en paralelo en alternativa | +USD 34.42/mes por VM y EBS a precios históricos P01; sin duplicar salida |
| RDS PostgreSQL | 99.5% Single | 99.95% Multi-AZ | Serie; redundancia administrada interna | Incremento observado +USD 30.16/mes; export final pendiente |
| S3 Standard | 99.9% | 99.9% | Exportaciones; no depende de una sola VM ni mejora por añadir otra | Sin incremento supuesto; operaciones podrían cambiar |
| Cadena completa con objetos | **98.89360715%** | **99.83008099%** | Producto de los cinco factores | Incremento calculado +USD 64.58; ver evidencia de cotización |
| Minutos equivalentes / 30 días | **477.9617** | **73.4050** | (1−A)×43,200 | Sin impuestos ni extras |
| Ruta de redirección sin objetos | **98.99259975%** | **99.93001100%** | DNS×ALB×EC2×RDS | Ruta que gobierna el SLO de redirección |
| Minutos equivalentes de la ruta | **435.1969** | **30.2352** | Mismo cálculo | No son mediciones |

Fuentes complementarias consultadas el 03/11/2026: [ELB SLA](https://aws.amazon.com/elasticloadbalancing/sla/) (25/07/2022) y [Route 53 SLA](https://aws.amazon.com/route53/sla/) (16/04/2025). Route 53 exige fallos de los cuatro servidores asignados durante todo un minuto; 100% es un compromiso sujeto a definición y exclusiones, no imposibilidad física de fallos. Créditos sobre consultas de la zona: <100% y ≥99.99%:10%; <99.99% y ≥99.95%:25%; <99.95%:100%, con elegibilidad. ALB multizona cubre ausencia de conectividad pese a disponer de destino sano; no cubre que nuestra API esté rota. [Configuración de zonas de ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-subnets.html).

**Fórmulas:** A_base=1×0.9999×0.995×0.995×0.999. A_redundante=1×0.9999×0.9999×0.9995×0.999. Para la ruta real se omite el último factor. Un paralelo ideal de dos VM independientes sería 1−(1−0.995)²=99.9975%; usarlo como si fuera el contrato regional sería incorrecto. Las fallas compartidas y la demora de recuperación deben medirse.

En la base los eslabones más débiles son EC2 y RDS. Tras reforzarlos, S3 limita la cadena que incluye exportaciones y RDS limita la ruta de redirección. El [análisis de Juan Carlos](RDS_Radioiza.md) aísla la mejora de la base manteniendo una sola EC2. Las cifras son referencias de diseño bajo independencia, no un SLA compuesto jurídicamente exigible ni un límite físico absoluto. Las definiciones por solicitudes y minutos no son idénticas entre contratos.

**Actualización de cotización:** [valores observados el 03/11 y limitaciones](../../evidencias/P02/P02_costos_redundancia.md): RDS Multi-AZ USD 60.32 y dos EC2 USD 77.84; total sumado USD 157.55, export final pendiente. El texto histórico siguiente identifica costos auxiliares aún abiertos.

**Alcance de costos:** la referencia P01 México de USD 92.97 usa una carga distinta de la demo. El incremento calculado con los parámetros observados es USD 64.58. Faltan export final, tráfico inter-AZ, observabilidad, DNS e IPv4 y adaptar la carga real. Los USD 28.50 declarados por el PDF corresponden a Azure y no cotizan este diseño AWS. No se desplegará infraestructura como si la alerta de USD 5 fuera un límite automático de gasto.

## 3. SLOs y cláusula propuesta (B3/B4)

El entregable central es [docs/slo.md](../../docs/slo.md), enlazado desde [Fase 2](../../docs/fase2.md). Ninguna meta está medida todavía.

### Tabla 3. Objetivos iniciales

| SLO | Buenos / válidos | Punto de medición | Ventana | Objetivo | Presupuesto equivalente | Aviso / crítica | Herramienta propuesta |
|---|---|---|---|---:|---:|---|---|
| Disponibilidad | 302 correcto antes de 5 s / solicitudes elegibles | Borde público + API, complemento externo | 30 d móviles | 98.5% | 648 min | 324 / 648 min equivalentes | Logs y agregador local; ALB/CloudWatch según costo |
| Latencia | 302 correcto <500 ms / mismos eventos válidos | Borde + API | 30 d móviles | 98.5% | 648 min | 324 / 648 min equivalentes | Histograma y agregador; p95 diagnóstico |
| Frescura | Visitas aplicadas sin duplicar ≤60 s / visitas elegibles vencidas | Outbox + agregados | 30 d móviles con 60 s de desfase | 98.5% | 648 min | 324 / 648 min equivalentes | Consulta de reconciliación local |

Los presupuestos operativos son **1.5% de eventos válidos**, no 648 minutos de caída literal. El equivalente temporal satisface la comparación del ejercicio; con tráfico variable se alerta con fracción de eventos. El documento define ausencia de datos, timeouts, 4xx del servicio, responsables propuestos y congelamiento al 80/100%.

### Cláusula académica de SLA de EnlaceCorto

Para una eventual modalidad de pago, proponemos disponibilidad mensual de **98.0%** del servicio de redirección. Se mide por mes calendario UTC como redirecciones correctas de códigos activos, terminadas en cinco segundos, divididas entre solicitudes válidas. Una redirección fallida, un destino incorrecto, un 5xx, un 429 por capacidad o un timeout constituye evento malo. La falta de telemetría no se presume éxito y se concilia con registros externos. La caída del sitio de destino después de recibir una redirección correcta no pertenece al servicio.

Se excluyen solicitudes inválidas demostrables, fallos exclusivamente del cliente o de su conexión, fuerza mayor acreditada y mantenimiento anunciado con 48 h de anticipación, limitado a domingos 03:00–03:15 UTC. El mantenimiento excedente o no anunciado cuenta. Para el SLO interno sí cuenta todo mantenimiento del servicio. Si no existe tráfico válido, se reporta sin datos y se revisan las sondas, sin declarar automáticamente cumplimiento.

Sobre la tarifa mensual del servicio afectado: disponibilidad ≥95% y <98% da crédito de 10%; ≥90% y <95%, 25%; <90%, 100%, sin acumular escalones y con tope de la tarifa pagada. Reclamar mediante el canal de soporte que se acuerde dentro de 30 días del cierre del mes, aportando horas UTC y request_id sin secretos; respuesta propuesta en 10 días hábiles. En el prototipo gratuito el importe monetario es cero. La cláusula no está contratada ni publicada como oferta comercial. El SLO interno de 98.5% es más exigente que el SLA de 98% para reservar margen de operación antes de incumplir con el cliente; además usan ventanas distintas y deben calcularse por separado.

## 4. Preguntas de análisis

**1. Falla excluida por el proveedor.** Una migración nuestra elimina el índice de códigos y la API devuelve 500 aunque EC2 siga conectada y RDS acepte conexiones. La causa pertenece a nuestra responsabilidad sobre esquema, software y despliegues. SLO 1 la detecta como redirecciones fallidas y SLO 2 si aparecen timeouts o lentitud. Un ping exitoso a EC2 o conexiones aceptadas por la base no prueban el flujo de negocio. Las exclusiones concretas constan en los contratos de la tabla 1.

**2. Ocho horas y compensación.** En un mes normalizado de 30 días, 480 minutos fallidos dan 98.88888889%. Suponiendo que el incidente cumple la definición de RDS, que la base Single del escenario P01 México tiene cargos elegibles USD 30.16 y que AWS valida la reclamación, el escalón es 25%: USD 7.54, no 25% de toda la factura USD 92.97. EC2 seguiría disponible y no generaría crédito por ese fallo de base. Para el negocio se plantea una hipótesis, no ventas reales: 10,000 visitas/mes uniformes ×8/720=111.11 intentos perdidos; a USD 0.10 de valor hipotético por visita, USD 11.11, más 2 horas de atención a USD 10/h: total USD 31.11. Los créditos promocionales y cargos realmente pagados pueden cambiar o anular elegibilidad. Un crédito de servicio no paga todos los daños ni se concede sin pruebas; por eso no es un seguro.

**3. México y 99.99%.** El enunciado usa el [contrato Google del 04/03/2025](https://cloud.google.com/archive/compute/sla-20250304): 99.95% multizona en México. La [versión actual](https://cloud.google.com/compute/sla), modificada el 14/10/2026, solo separa Estocolmo en Premium Tier; México entra en 99.99%. Para resolver la hipótesis histórica, dos conjuntos independientes de 99.95% darían 99.999975% de cómputo, pero dos conjuntos en la misma región comparten riesgos: no garantizan independencia ni 99.99% del sistema. Se necesitarían dominios de fallo independientes dentro de México, enrutamiento redundante y datos replicados con objetivos de pérdida/recuperación definidos. Como orden de magnitud únicamente, duplicar la referencia AWS México suma USD 185.94 antes de DNS, transferencias, réplicas y operación; no cotiza una solución GCP ni acredita dos regiones AWS mexicanas. El precio implementable de esa alternativa queda pendiente de selección y calculadora; no existe base para inventarlo.

**4. Techo y mejoras.** Bajo el modelo de la tabla 2, la ruta base llega a 98.9926%; prometer 99.99% desde esos datos sería injustificado. Una segunda EC2 en otra AZ añade aproximadamente USD 34.42 de VM/disco históricos. Pasar RDS a Multi-AZ añade USD 30.16 según los parámetros observados el 03/11; falta export final y cerrar cargos auxiliares. Juntos elevan la ruta de referencia a 99.930011%, aún por debajo de 99.99%. Aislar S3 del camino crítico evita que su falla bloquee redirecciones, sin eliminar su costo. Las cifras contractuales por sí solas tampoco demuestran latencia ni ausencia de fallos de software.

**5. Incidente público.** El [informe de Cloudflare del 18/11/2025](https://blog.cloudflare.com/18-november-2025-outage/) describe un archivo de configuración sobredimensionado tras cambios de permisos. El tráfico principal se afectó desde 11:20 UTC, se recuperó mayormente a las 14:30 y todos los sistemas a las 17:06. Hubo intermitencia: no son 346 minutos de caída total para todos. AWS no cubriría un fallo exclusivo de Cloudflare en nuestro borde; la existencia de crédito de Cloudflare depende del contrato y plan del cliente, y el informe no acredita compensaciones concretas. Una sonda externa de redirección detectaría el fallo antes que logs de origen cuando las solicitudes no llegan a AWS. Si hipotéticamente EnlaceCorto sufriera 190 minutos completos con tráfico uniforme, consumiría 190/648=29.32% del presupuesto; usando todo el intervalo hasta recuperación final, máximo ilustrativo 346/648=53.40%. No son mediciones propias ni consumo real: se necesitarían nuestros eventos y plan contratado.

**6. 80% en la primera semana.** Se pospone la función del viernes según la política: 80% de 648 son 518.4 minutos equivalentes consumidos y quedan 129.6. No se gasta el margen restante en funciones nuevas; se investiga y se despliegan solo correcciones revisadas. La autorización de reanudación exige al menos 25% disponible por cada SLO afectado, 24 h de cobertura completa sin incidente y revisión. Cambiar de mes no borra la ventana móvil ni autoriza reiniciar las métricas.

## 5. Verificación, conclusiones y contribuciones

- [x] Tres contratos oficiales con URL, versión, consulta, exclusiones y créditos.
- [x] Encabezados originales capturados en la sesión de Julissa.
- [x] Cálculos con fórmulas y dos escenarios, separando objetos de redirección.
- [x] Tres SLOs, política, medición propuesta, cláusula y seis respuestas.
- [x] Enlace desde docs/fase2.md y bitácora con fecha real.
- [ ] Cotización oficial final de redundancia y solución de residencia mexicana de la pregunta 3.
- [ ] Ratificar arquitectura, objetivos y responsables con el equipo.
- [ ] Historial del equipo con los tres commits individuales. EC2 consta publicado, RDS está preparado como parche y S3 queda a cargo de Brian.
- [ ] Aceptación docente de trabajo fuera del plazo; no se retrofechan evidencias.
- [ ] Bonus opcional: URL propia y monitor con 24 h auténticas. No activado.

Conclusión: una promesa contractual por componente no demuestra disponibilidad de la aplicación. La elección de una base individual reduce la referencia de la ruta y obliga a moderar el objetivo inicial o financiar redundancia. La propuesta protege la redirección frente a la exportación y define cuándo detener cambios; su validez operativa depende de revisión, implementación y medición.

| Integrante | Aportación acreditada en esta continuación | Pendiente |
|---|---|---|
| Julissa / IxchelHenaro | [Análisis de EC2 y evidencia](EC2_IxchelHenaro.md), commit 75b857d con asistencia de Codex | Aprobación colectiva del diseño |
| Juan Carlos / Radioiza | [RDS PostgreSQL](RDS_Radioiza.md), captura del 22/11 y cálculo del efecto de Multi-AZ | Integrar en el repositorio el commit local incluido en el ZIP |
| Brian | Ninguna nueva aportación verificada | Revisar el servicio asignado y hacer commit propio |

**Uso de IA:** El 22/11, a solicitud de Juan Carlos, Codex contrastó el contrato de RDS, capturó el encabezado, comprobó cálculos y preparó el análisis y su parche. En el borrador inicial, Codex leyó el enunciado, consultó fuentes oficiales, capturó páginas públicas, preparó fórmulas y redactó el borrador. No se atribuyen mediciones, aprobación ni autoría independiente a integrantes que no participaron. Cada integrante debe revisar y poder explicar fórmulas y cláusulas. Fuentes consultadas el 03/11/2026, enlazadas en cada sección; metodología adicional: [Google SRE, Implementing SLOs](https://sre.google/workbook/implementing-slos/).
