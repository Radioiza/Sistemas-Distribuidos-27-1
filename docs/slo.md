# EnlaceCorto: objetivos de nivel de servicio

Diseño del 3 de noviembre de 2026. **Propuesta pendiente de aprobación del equipo y medición**, no resultados ni contrato comercial. Región candidata: AWS México (`mx-central-1`). [Análisis y cálculos](../practicas/P02/README.md), [arquitectura](arquitectura/P02_dependencias.md).

La migración del diseño a AWS fue confirmada por Julissa. [Trazabilidad con el PDF original](revision_fases_1_2.md): sus metas y flujo síncrono son antecedentes; outbox y los nuevos objetivos siguen siendo propuestas por ratificar.

## Alcance y justificación

Flujo principal: resolver un código activo y devolver su destino HTTP/HTTPS mediante 302. PostgreSQL contiene enlaces y eventos pendientes de estadísticas en una tabla outbox; la confirmación del evento se realiza antes de terminar la petición. El procesamiento estadístico es asíncrono. S3 almacena exportaciones, fuera de la ruta de redirección. El PDF de fases 1 y 2 usa registro síncrono de visitas. Como evolución opcional se propone outbox transaccional para permitir trabajadores en varias VM sin perder eventos en el disco de una sola VM. Todavía no está implementado.

Con una EC2 y RDS individual, la referencia matemática de la ruta es 98.99259975%; con objetos en serie, 98.89360715025%. Por ello se propone 98.5%, menor que ambas referencias, con margen para errores de aplicación. No se conserva la meta preliminar de 99% sin justificarla. Duplicar VM y usar RDS Multi-AZ mejora el modelo, pero requiere cotización y pruebas antes de elevar la promesa.

Multiplicar SLA es una aproximación académica bajo independencia y métricas comparables, no una garantía contractual de extremo a extremo ni una predicción de disponibilidad. Los contratos usan poblaciones y exclusiones diferentes. El SLO se validará con resultados reales.

## Convenciones de medición

- Ventana móvil: exactamente 30 × 24 horas, timestamps UTC; presentación local America/Mexico_City. No promediar porcentajes diarios: sumar numeradores y denominadores.
- Sin eventos válidos: estado **sin datos**, nunca 100%. Sin telemetría: estado **desconocido**, incidente de instrumentación y no habilita despliegues. Publicar cobertura de medición junto al SLI.
- Excluir health checks internos, sondas identificadas y solicitudes inválidas demostradas (código inexistente/desactivado, método no soportado). Un 404 incorrecto sobre código activo, 429 por saturación, 5xx, timeout o desconexión del servicio **sí** es fallo. No excluir 4xx indiscriminadamente. Si no se puede demostrar que una solicitud era inválida, se cuenta como válida para no ocultar fallos.
- No registrar URL original, IP, cookies, contraseña ni token. Guardar request_id aleatorio, timestamps, ruta parametrizada, código HTTP, duración, estado de elegibilidad y event_id sin información personal. Retención inicial 35 días, acceso restringido.
- Cada SLO tiene su presupuesto independiente. Los mismos fallos pueden afectar varios SLOs; no sumar sus presupuestos como capacidad adicional.

## SLO 1: disponibilidad de redirecciones

- **Servicio:** API de redirección pública.
- **SLI, definición:** redirecciones correctas / solicitudes válidas. Buena: código activo responde 302 con Location coincidente con el destino registrado, antes del timeout de 5 s. Se valida la correspondencia en la aplicación; los logs del balanceador por sí solos no prueban corrección.
- **SLI, implementación:** registrar cada solicitud elegible en el borde; reconciliar por request_id con el evento de finalización de la API. En los logs del ALB incluir errores generados por el propio balanceador y ausencia de respuesta del destino; no usar solamente Target_5XX. Una petición registrada sin finalización en 5 s es mala. Procesamiento local de logs a intervalos de 5 min, con deduplicación por request_id.
- **Punto de medición:** ingreso público ALB y finalización API; monitor externo complementario para fallos de DNS/TLS anteriores al ALB.
- **Objetivo / ventana:** ≥98.5% / 30 días móviles.
- **Presupuesto:** 1.5% de solicitudes válidas; 150 fallos si hay 10,000 solicitudes. Equivalente temporal normalizado: 648 min/30 días, **no tiempo real de caída con tráfico variable**.
- **Alertas:** aviso al consumir ≥50% del presupuesto: fallos/válidas ≥0.0075, equivalente 324 min. Crítica al ≥100%: ≥0.015, equivalente 648 min. Evaluación cada 5 min; sin denominador emitir sin datos.
- **Política:** política común siguiente; fallo de cualquier SLO activa la restricción del servicio.
- **Responsable propuesto:** Julissa, pendiente de aceptación y revisión del equipo antes de operación.

## SLO 2: latencia de redirecciones

- **Servicio:** misma API y misma población de solicitudes válidas que SLO 1.
- **SLI, definición:** solicitudes válidas con redirección correcta y duración total <500 ms / solicitudes válidas. Una solicitud fallida nunca es buena aunque termine rápido.
- **Implementación:** sumar buenos y válidos desde los mismos registros; duración desde ingreso al borde hasta fin de respuesta, incluyendo cola y procesamiento. Guardar histograma para calcular p95 como diagnóstico; no promediar p95 por minuto. Excluir únicamente tráfico inválido identificado antes de conocer el resultado.
- **Punto de medición:** borde público y aplicación. Un cronómetro externo incluye DNS, TLS y red del monitor y se publica por separado.
- **Objetivo / ventana:** ≥98.5% bajo 500 ms / 30 días móviles. Es más estricto que exigir solo p95<500 ms. El SLA de disponibilidad no garantiza latencia; este objetivo requiere prueba de carga (referencia inicial 20 solicitudes/s).
- **Presupuesto:** 1.5% de eventos; equivalente 648 min. Aviso 50%: 324 min equivalentes; crítica 100%: 648 min. Evaluación cada 5 min.
- **Política / responsable:** política común; Julissa propuesta, equipo por confirmar.

## SLO 3: frescura de estadísticas

- **Servicio:** trabajador de estadísticas.
- **SLI, definición:** eventos de visita reflejados correctamente una sola vez en el agregado en ≤60 s / eventos de visita elegibles. Cada redirección aceptada genera un event_id duradero; se incluyen eventos pendientes o perdidos después de vencer su plazo, no solo los que el trabajador procesó.
- **Implementación:** outbox PostgreSQL con accepted_at; tabla de eventos aplicados con applied_at y clave única event_id. Procesar por lotes idempotentes. En instante T evaluar eventos accepted_at dentro de [T−30d−60s,T−60s), para dar 60 s a toda la cohorte. Bueno si applied_at−accepted_at≤60 s y agregado conciliado sin duplicación; pendiente vencido es malo.
- **Punto de medición:** unión por event_id entre outbox y aplicación del agregado. Auditar pérdidas comparando las redirecciones aceptadas del borde con la outbox; eventos ausentes detectados entran como fallos.
- **Objetivo / ventana:** ≥98.5% / cohorte móvil de 30 días con retraso de evaluación de 60 s.
- **Presupuesto:** 1.5% de eventos, equivalente normalizado 648 min; aviso 50% (324 min), crítica 100% (648 min). Las cantidades reales dependen de eventos válidos.
- **Política / responsable:** política común; Julissa propuesta, equipo por confirmar.

## Política común del presupuesto de error

Al 50%, investigar tendencia y revisar riesgo de cada cambio. Al 80%, suspender despliegues de funciones nuevas, aun antes del agotamiento; solo correcciones de confiabilidad o seguridad con revisión y plan de reversión. Al 100%, declarar incidente y congelar nuevas funciones, migraciones no urgentes y experimentos. Julissa como coordinadora propuesta y otro integrante revisor documentarán la decisión; su asignación requiere aprobación del equipo.

Reanudar cuando queden ≥25% del presupuesto de **cada** SLO afectado en su ventana móvil, haya 24 h de medición completa sin incidente activo, causa corregida y revisión de otro integrante. No reiniciar contadores ni cambiar el objetivo para ocultar un incumplimiento. La recuperación ocurre al mejorar la proporción y salir eventos antiguos de la ventana. Emergencias de seguridad pueden autorizarse con evaluación y registro explícitos.

## Plan de medición sin suscripción adicional

Primera etapa: registros JSON locales, agregación con Python, histograma y tablero local. CloudWatch y logs del ALB se usarían solo tras verificar cuotas y costo; no se presupone que toda métrica o almacenamiento sea gratuito. La infraestructura misma sí tiene costo y no se ha desplegado.

Monitor externo propuesto: proceso en equipo distinto del servidor, cada 5 min contra un código canario activo, redirects deshabilitados, validando 302 y destino esperado. Timeout 5 s. Persistir el resultado sin credenciales. En 24 h completas se esperan 288 muestras y en 30 días 8,640; reportar faltantes como desconocidos, no éxitos. Fallos entre muestras pueden no detectarse y el intervalo no prueba duración exacta. Dos fallos consecutivos disparan investigación, sin esperar al consumo mensual. Un /health superficial no acredita el flujo completo. UptimeRobot/Better Stack son alternativas opcionales sujetas a condiciones del plan y acceso del titular; no se creó una cuenta.

No hay URL pública verificada ni 24 h de datos. El bonus permanece pendiente; las Prácticas 7 y 11 deberán aportar carga y observabilidad reales. Revisar estos objetivos al cerrar cada parcial.

Referencia metodológica: [Google SRE, Implementing SLOs](https://sre.google/workbook/implementing-slos/), consulta 2026-11-03. Apoyo de IA declarado en el reporte.
