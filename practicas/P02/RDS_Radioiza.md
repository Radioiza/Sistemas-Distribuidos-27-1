# Amazon RDS en la redirección de EnlaceCorto

**Juan Carlos Escalona Zúñiga (Radioiza) · Práctica 2 · 22 de noviembre de 2026.** Aportación preparada con asistencia de Codex. El análisis usa el contrato en inglés de AWS, actualizado el 22 de enero de 2024. La captura corresponde a la página oficial en español consultada el mismo día del análisis. [Contrato](https://aws.amazon.com/rds/sla/) · [Captura del encabezado](../../evidencias/P02/P02_B1_rds_Radioiza.png).

## B1. Qué cubre la base de datos

| Configuración de PostgreSQL | Compromiso por ciclo de facturación | Inactividad equivalente en 30 días |
|---|---:|---:|
| Una instancia Single-DB | 99.5 % | 43,200 × 0.005 = **216 min** |
| Instancia Multi-AZ | 99.95 % | 43,200 × 0.0005 = **21.6 min** |
| Clúster Multi-AZ | 99.95 % | 43,200 × 0.0005 = **21.6 min** |

AWS cuenta un minuto como indisponible cuando fallan todas las solicitudes de conexión a la base en ejecución durante ese intervalo. Si solo una falla y otra logra conectarse, el minuto queda fuera de esa definición. El porcentaje se calcula sobre los minutos del ciclo mensual y AWS considera disponible la porción en que la base estuvo apagada. El contrato publica los mismos umbrales para México (Querétaro). Los 30 días de la tabla permiten comparar escenarios.

**Exclusiones relevantes.** AWS excluye fallas atribuibles a acciones u omisiones voluntarias del cliente, problemas externos fuera de su control razonable, limitaciones de instancias Micro o clases semejantes, sobrecarga por incumplir las pautas de operación y recuperación prolongada por capacidad de E/S insuficiente. Si una migración de EnlaceCorto borra la tabla de enlaces, PostgreSQL puede aceptar conexiones mientras la API falla al resolver códigos activos. Ese incidente consume el presupuesto de disponibilidad de la aplicación.

| Disponibilidad del ciclo | Crédito Single-DB | Crédito Multi-AZ |
|---|---:|---:|
| 99.95 % o superior | 0 % | 0 % |
| Desde 99.5 % hasta menos de 99.95 % | 0 % | 10 % |
| Desde 99.0 % hasta menos de 99.5 % | 10 % | 10 % |
| Desde 95.0 % hasta menos de 99.0 % | 25 % | 25 % |
| Menos de 95.0 % | 100 % | 100 % |

Con **99.0 % exacto** y **USD 100** pagados por la base afectada, ambas modalidades dan **USD 10** si AWS valida el caso. El crédito debe superar USD 1 y, salvo que el acuerdo disponga otra cosa, es el único remedio contractual. Normalmente se aplica a pagos futuros de RDS.

**Reclamación.** Abrir un caso en AWS Support antes de que concluya el segundo ciclo de facturación posterior al incidente. Usar el asunto que AWS indica para Single-DB o Multi-AZ e incluir fechas y horas de los cortes, región, IDs de las instancias y registros de solicitudes con los errores, retirando datos confidenciales. Las modalidades se reclaman por separado y sus créditos no se acumulan. [Condiciones y asuntos exactos](https://aws.amazon.com/rds/sla/).

## B2. Qué cambia al reforzar únicamente RDS

Al recibir `GET /r/{codigo}`, la API consulta PostgreSQL para recuperar el destino y registrar la visita antes de devolver el 302. En la alternativa Multi-AZ cotizada, RDS mantiene una instancia de reserva sincronizada en otra zona para tomar el relevo si falla la principal. La reserva de esta modalidad no atiende lecturas de la API. [Guía de instancias Multi-AZ](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZSingleStandby.html).

| Escenario para la ruta de redirección | Producto DNS × ALB × EC2 × RDS | Disponibilidad de diseño | Min/30 días |
|---|---|---:|---:|
| Configuración base | 1 × 0.9999 × 0.995 × 0.995 | 98.99260 % | 435.20 |
| Cambiar solo RDS a Multi-AZ | 1 × 0.9999 × 0.995 × 0.9995 | 99.44030 % | 241.79 |

Con una sola EC2, reforzar RDS reduce la inactividad equivalente de la ruta en **193.41 minutos** por cada 30 días. EC2 queda como el componente con menor compromiso. Es un modelo con independencia supuesta. Para medir lo que experimenta el visitante se comprueba que un código activo devuelva el 302 con el destino correcto en menos de cinco segundos. S3 interviene después, al exportar estadísticas.

La estimación previa del equipo en México usa PostgreSQL `db.t3.small`, 20 GB gp2 y 730 horas al mes. Pasar de USD 30.16 a USD 60.32 añade **USD 30.16 mensuales** solo por RDS. Una caída hipotética de ocho horas que cumpla la definición contractual deja (43,200 − 480) / 43,200 = **98.89 %**. Sobre USD 30.16 de cargos elegibles pagados por la instancia individual, el crédito sería 0.25 × 30.16 = **USD 7.54**. La cotización y el incidente son escenarios de la práctica. [Desglose del equipo](../../evidencias/P02/P02_costos_redundancia.md) · [Hoja de cálculo](../../evidencias/P02/P02_calculos.xlsx).
