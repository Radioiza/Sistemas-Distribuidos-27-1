# Prueba temporal de EnlaceCorto en Amazon RDS

**El 9 de diciembre de 2026, EnlaceCorto creó 12 enlaces y completó 36 redirecciones HTTP 302 en AWS. La réplica devolvió las 36 visitas.** La prueba ejecutó PostgreSQL 18.3 en Virginia del Norte. El primario estuvo en `us-east-1f` y la réplica en `us-east-1c`. Cada instancia fue Single-AZ y la replicación de lectura fue asíncrona.

| Partición | visits_p0 | visits_p1 | visits_p2 | visits_p3 | Total |
|---|---:|---:|---:|---:|---:|
| Visitas en el primario | 15 | 6 | 3 | 12 | **36** |

El código `qIP9kCSg` registró tres visitas. La API devolvió las tres desde la réplica y el plan SQL del primario consultó únicamente `visits_p3`. CloudFormation marcó la pila `enlacecorto-f3-1208` como `CREATE_COMPLETE` a las 00:09:08 del 9 de diciembre, hora de Ciudad de México. [Salida JSON de CloudFormation](resultado-rds.json) · [Captura de las bases disponibles en RDS](rds-disponible.png).

**Cierre del laboratorio.** El 9 de diciembre, CloudFormation registró la eliminación de la réplica a las 00:14:46, del primario a las 00:17:50 y de la pila completa a las 00:17:57, hora de Ciudad de México. El inventario de RDS en Virginia del Norte volvió a mostrar cero bases. S3 confirmó la eliminación de la copia de la plantilla. [Comprobante de eliminación](cierre-cloudformation.png).

La [plantilla](plantilla.py) empaqueta la misma API y el mismo esquema SQL que se usan en Windows. Crea un primario PostgreSQL y una réplica de lectura en la misma región, ambos privados, Single-AZ y de clase `db.t4g.micro`. El cliente de prueba es una EC2 `t3.micro` en la VPC predeterminada. La API escucha únicamente en la interfaz local de ese cliente y se conecta a ambas bases mediante TLS.

La [prueba](prueba.py) crea 12 enlaces, comprueba 36 respuestas HTTP 302 y consulta los conteos en el primario y la réplica. También comprueba el plan SQL de un código. El resultado se devuelve en la salida `Evidencia` de CloudFormation. El cliente usa un rol con permiso de lectura sobre la única contraseña temporal del laboratorio. La contraseña, los usuarios de la API y su clave de administración quedan fuera de la salida.

## Reproducir con una cuenta autorizada

1. Consulta el plan activo y los créditos de la cuenta en Facturación. Para una prueba con presupuesto personal de cero, conserva el plan gratuito y detente si la consola exige pasar al plan de pago. Las dos bases, la máquina, el almacenamiento y el secreto pueden consumir créditos.
2. Desde la carpeta de la fase, ejecuta `python aws/plantilla.py enlacecorto-f3-rds.json`. El archivo generado contiene el código y la configuración para CloudFormation.
3. En CloudFormation selecciona Virginia del Norte (`us-east-1`), crea una pila con el JSON generado y usa un nombre corto en minúsculas. El laboratorio necesita una VPC predeterminada con sus subredes, conectividad saliente para el cliente y comunicación entre los miembros de su grupo de seguridad predeterminado.
4. Revisa el permiso del rol temporal y conserva la restauración de todos los recursos si hay un error. Al finalizar, copia la salida `Evidencia`. Si el despliegue falla antes de producirla, consulta el primer evento fallido de la operación para conocer el motivo.
5. Tras guardar la evidencia, elimina la pila de prueba y comprueba el evento `DELETE_COMPLETE` y el inventario regional de RDS. El cliente se apaga al terminar el ensayo. Las bases siguen activas hasta la eliminación. Si subiste la plantilla por la consola, esta también deja una copia del JSON en S3.

## Referencia de costo de las bases

| Virginia del Norte, USD antes de créditos | Tarifa pública | Escenario de 730 horas |
|---|---:|---:|
| 2 instancias PostgreSQL Single-AZ, db.t4g.micro | 0.016 por instancia-hora | 23.36 |
| 2 volúmenes gp3 de 20 GB | 0.115 por GB-mes | 4.60 |
| **Subtotal RDS** | | **27.96** |

Las tarifas del catálogo de AWS tienen vigencia desde el 1 de diciembre de 2026. Los SKU son `9HPEGXQTDDGH53C9` y `KYVYY29G957PKY3B`. La tabla proyecta el costo mensual de las bases si se dejaran encendidas. El cliente EC2, su disco, su dirección IPv4, el secreto y otros consumos se contabilizan por separado. El consumo efectivo de créditos lo informa Facturación. [Catálogo regional de RDS](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-1/index.csv) · [Plan gratuito de RDS](https://aws.amazon.com/rds/free/).
