# Prueba temporal de la fase 4 en AWS

**El 9 de diciembre de 2026, la pila `enlacecorto-f4-1209b` aprobó los seis criterios en Virginia del Norte.** Julissa autorizó el despliegue en su cuenta (plan gratuito, con cargo a créditos). RDS ejecutó PostgreSQL 18.3. [Salida de CloudFormation](resultado-aws.json) · [Captura de la salida](salida-cloudformation.png) · [Captura de `CREATE_COMPLETE`](pila-create-complete.png).

| Criterio | Meta | Resultado en AWS |
|---|---|---|
| Redirecciones correctas a 20 sol/s durante 12 min, a través del ALB | ≥ 99 % | **99.55 %** (14 335 de 14 400) |
| Latencia p95 medida en el cliente | < 500 ms | **20.8 ms** (p50 9.6 ms, p99 82.0 ms) |
| Escalado de salida | Ocurre con carga | 2 → 3 instancias en el minuto 5.5 y 3 → 4 en el 7.5 |
| Falla real: terminación de una EC2 del grupo en el minuto 7 | Reemplazo | El grupo la sustituyó; cuatro destinos sanos desde el minuto 9.5 |
| Escalado de entrada | Ocurre al bajar la carga | 4 → 3 en el minuto 17 y 3 → 2 en el 19 |
| Visitas en primario, réplica y API | Iguales | 15 451 en los cuatro conteos |

Las 65 solicitudes fallidas se concentraron en los 30 s posteriores a la terminación: ahí la tasa bajó a 89.17 % y el p99 a 5 s, porque el ALB siguió enviando tráfico a la instancia caída hasta marcarla como no sana. Fuera de esa ventana no hubo errores; el reposo de 9 min a 2 sol/s tuvo 100 %. A diferencia del balanceador local, el ALB no reintenta solicitudes en otra instancia.

**Primera corrida descartada (`enlacecorto-f4-1209`).** Con las EC2 en modo de CPU estándar, cada `t3.micro` nueva arrancó sin créditos y quedó limitada al 10 % de CPU (CloudWatch: saldo de créditos 0). El arranque tardó ~5.5 min, más que el periodo de gracia de 300 s, y el grupo reemplazó instancias en bucle. Se eliminó la pila antes de terminar la prueba. La plantilla actual usa modo ilimitado y 600 s de gracia; la segunda pila aplicó esos tres cambios sobre la misma plantilla.

**Cierre.** CloudFormation registró `DELETE_COMPLETE` de la segunda pila a las 17:27:51 del 9 de diciembre (hora de Ciudad de México); la primera se había eliminado a las 16:34. El inventario de `us-east-1` quedó con 0 bases RDS, 0 instancias EC2 en ejecución, 0 balanceadores y 0 grupos de Auto Scaling. [Eventos de eliminación](cierre-cloudformation.png) · [RDS sin bases](rds-sin-bases.png).

## Qué crea la [plantilla](plantilla.py)

| Recurso | Función |
|---|---|
| Application Load Balancer **interno**, puerto 80 | Entrada única. Turno rotativo y chequeo `GET /healthz` cada 5 s |
| Grupo de Auto Scaling, 2 a 4 EC2 `t3.micro` en modo de CPU ilimitado, gracia de 600 s | La misma API que en local, como servicio `systemd` en el puerto 8080. `INSTANCE_ID` = id de la EC2 |
| Política de seguimiento `ALBRequestCountPerTarget` = 480/min | Escalado de salida (8 sol/s por instancia, igual que en local) |
| Alarma < 240 solicitudes/min por destino durante 3 min + política por pasos | Escalado de entrada. La política de seguimiento tardaría 15 min en bajar |
| RDS PostgreSQL primario y réplica `db.t4g.micro`, Single-AZ, gp3 20 GB | Las mismas de la fase 3 |
| 4 secretos de Secrets Manager | Contraseña maestra, usuarios `app` y `reader`, clave del panel. Ninguna aparece en la salida |
| Grupo de seguridad propio | Solo sus miembros se comunican entre sí. Nada queda expuesto a Internet |
| Cliente EC2 `t3.micro` | Ejecuta la [prueba](prueba.py), devuelve la evidencia a CloudFormation y se apaga |

El rol de las instancias de la API solo lee sus tres secretos. El rol del cliente también puede consultar el grupo y el ALB, y solo puede terminar instancias con la etiqueta `aws:autoscaling:groupName` de este grupo.

## Qué mide la prueba

1. Prepara el esquema y los usuarios en RDS. Espera a que la réplica alcance el WAL del esquema y a que haya dos destinos sanos.
2. Hace 12 enlaces y 36 redirecciones a través del ALB.
3. Mantiene 20 sol/s durante 12 min. A los 7 min **termina una EC2 del grupo** (falla real de instancia). Cada 30 s registra la capacidad deseada, las instancias en servicio y los destinos sanos.
4. Mantiene 2 sol/s durante 9 min para observar el escalado de entrada.
5. Compara las visitas en el primario, la réplica y la API, y resume las actividades del grupo.

Los criterios son los mismos que en local: ≥ 99 % de redirecciones correctas, p95 < 500 ms, escalado de salida y de entrada, reemplazo tras la falla y consistencia de la réplica. La salida `Evidencia` de CloudFormation contiene el resultado. La prueba completa tarda unos 45 min, incluida la creación de RDS.

## Pasos con autorización

1. Revisa en Facturación el plan y los créditos de la cuenta.
2. Desde `proyecto/EnlaceCorto_F4`, ejecuta `python aws/plantilla.py enlacecorto-f4.json`.
3. En CloudFormation, región `us-east-1`, crea la pila (nombre corto en minúsculas). Elige la VPC predeterminada y al menos dos de sus subredes en zonas distintas. Acepta la creación de roles IAM.
4. Al llegar a `CREATE_COMPLETE`, copia la salida `Evidencia`.
5. **Limpieza:** elimina la pila y confirma `DELETE_COMPLETE`. Comprueba que RDS, EC2, Load Balancers y Auto Scaling en `us-east-1` queden en cero. Si subiste la plantilla por la consola, borra también su copia en S3. Los secretos quedan en eliminación programada sin costo adicional relevante.

## Costo de referencia, `us-east-1`, USD antes de créditos

| Concepto | Tarifa de lista | 1 h de prueba | 730 h con 2 instancias de API |
|---|---:|---:|---:|
| 2 RDS `db.t4g.micro` + 2 × 20 GB gp3 | 0.016 /h c/u; 0.115 /GB-mes | ≈ 0.04 | 27.96 |
| ALB | 0.0225 /h + 0.008 /LCU-h | ≈ 0.03 | ≈ 22.3 (1 LCU) |
| EC2 `t3.micro` (API 2 a 4 + cliente) | 0.0104 /h c/u | ≈ 0.05 | 15.18 (2 instancias) |
| 4 secretos | 0.40 /secreto-mes | < 0.01 | 1.60 |
| **Total aproximado** | | **≈ 0.12** | **≈ 67** |

Las tarifas de RDS son las de la [fase 3](../../EnlaceCorto_F3/aws/README.md). Las de ALB, EC2 y Secrets Manager son tarifas de lista públicas y deben confirmarse en la calculadora de AWS antes de desplegar. No incluyen discos EBS de las EC2, IPv4 públicas, transferencia de datos ni los créditos de CPU excedentes del modo ilimitado (0.05 USD por vCPU-hora, solo si una instancia supera su línea base). El consumo real lo reporta Facturación.
