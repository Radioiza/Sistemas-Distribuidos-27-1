# EC2 y la disponibilidad de EnlaceCorto

**Práctica 2 · Julissa Ischel Henáro Sánchez (`IxchelHenaro`) · 5 de noviembre de 2026.** Análisis documental preparado con asistencia de Codex por indicación de Julissa. [Captura del contrato](../../evidencias/P02/P02_B1_ec2_IxchelHenaro.png).

| Alcance | Compromiso mensual | Minutos equivalentes en 30 días | Qué mide AWS |
|---|---:|---:|---|
| Instancia individual | 99.5% | 216 | Pérdida de conectividad externa de esa instancia. El contrato dice “your Single EC2 Instance has no external connectivity”. |
| Región, con instancias en ejecución simultánea en al menos dos zonas de disponibilidad | 99.99% | 4.32 | Pérdida simultánea de conectividad externa de todas las instancias cubiertas. |

El cálculo usa 43,200 minutos multiplicados por la fracción de indisponibilidad. AWS evalúa el ciclo mensual de facturación. [Amazon Compute SLA, versión del 25 de mayo de 2022, consultada el 5 de noviembre de 2026](https://aws.amazon.com/compute/sla/).

**Aplicación a EnlaceCorto.** Si falla la única instancia que atiende `/r/{codigo}`, el usuario pierde la redirección incluso cuando PostgreSQL sigue disponible. Una segunda EC2 en otra zona permite al balanceador enviar solicitudes a la instancia sana, siempre que tenga capacidad y acceso a los mismos datos. Si RDS deja de aceptar conexiones, ambas instancias pierden el acceso al destino guardado. La comprobación de extremo a extremo debe pedir un código activo y verificar tanto el estado HTTP 302 como el destino devuelto.

**Créditos.** Cuando se incumple el compromiso aplicable, una disponibilidad de al menos 99% da un crédito de 10%, de 95% a menos de 99% da 30%, y por debajo de 95% da 100%. Con 99.0% y USD 100 de cargos elegibles afectados, corresponden USD 10 si AWS valida la solicitud. El crédito debe superar USD 1. Se elige una sola modalidad por instancia. Salvo disposición distinta del acuerdo, estos son los remedios exclusivos previstos por el SLA.

**Exclusiones y reclamación.** Se excluyen causas fuera del control razonable de AWS, acciones u omisiones del cliente, tecnología del cliente y suspensión contractual. Un error de la aplicación que devuelve un destino incorrecto cuenta para el objetivo del proyecto aunque EC2 conserve conectividad. Para solicitar el crédito hay que abrir un caso en AWS Support antes de terminar el segundo ciclo de facturación posterior al incidente, con el asunto de la modalidad elegida, fechas, horas, región, identificadores y registros depurados. Para una instancia individual se indica también la zona. [Condiciones y procedimiento de AWS](https://aws.amazon.com/compute/sla/).
