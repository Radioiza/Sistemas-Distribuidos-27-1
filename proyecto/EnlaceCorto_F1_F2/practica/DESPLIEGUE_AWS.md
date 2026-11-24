# Despliegue previsto en AWS

Actualizado el 23 de noviembre de 2026. Guía preparada, todavía no ejecutada: Elastic Beanstalk y RDS requieren validación. Las pruebas comprobadas son locales. Escenario de USD 57.08/mes antes de créditos e impuestos; ver `../evidencias/COSTOS_AWS.html`.

## Configuración propuesta

| Elemento | Selección |
|---|---|
| Región | us-east-1, Norte de Virginia |
| Aplicación y entorno | enlacecorto / enlacecorto-f1f2 |
| Plataforma | Elastic Beanstalk Python 3.12 o posterior sobre Amazon Linux 2023, x86_64; confirmar rama disponible |
| Capacidad | Load balanced, ALB dedicado, EC2 t3.micro; mínimo 1, máximo 1 |
| Disco EC2 | gp3 10 GB; confirmar mínimo de imagen |
| Base separada | RDS PostgreSQL 17 compatible, db.t3.micro, Single-AZ, gp3 20 GB, cifrado habilitado |
| Copias | Retención 7 días; ensayar restauración |
| HTTPS | ALB 443, certificado ACM no exportable, subdominio controlado por el equipo |
| Red | VPC, ALB en dos subredes públicas, EC2 pública, RDS privado, sin NAT Gateway |

El ALB en dos zonas no hace redundante una sola aplicación EC2. Beanstalk administra la plataforma; el equipo configura capacidad, IAM, versiones, red y secretos.

## Preparación

1. Verificar permisos de la cuenta educativa, cuotas, saldo y servicios habilitados. Configurar AWS Budgets según el crédito disponible; una alerta no detiene cargos. Confirmar parámetros en https://calculator.aws/ y exportar la cotización antes de aprovisionar. No se presupone que el laboratorio permita crear roles.
2. Disponer de un subdominio como `enlaces.DOMINIO_DEL_EQUIPO` y permiso para modificar DNS. Solicitar certificado público ACM en us-east-1 y validarlo por DNS. Se presupone dominio/DNS ya disponible; añadir costo si se compra. El nombre de ejemplo no existe y el dominio predeterminado de Beanstalk no permite emitir un certificado propio para ese dominio de AWS.
3. Preparar VPC con dos subredes públicas en dos zonas, con ruta al Internet Gateway, y dos privadas para el grupo de subredes RDS. La base tendrá una sola instancia: un grupo con dos subredes no activa Multi-AZ. Colocar EC2 y RDS en la misma zona inicialmente para reducir transferencia entre zonas.
4. Crear `sg-alb` con 443 público y 80 solo para redirigir; `sg-app` con 80 solo desde `sg-alb`; `sg-db` con 5432 solo desde `sg-app`. No abrir 8000/5432 ni SSH a Internet. EC2 usa IPv4 pública para descargar dependencias sin NAT, pero la entrada web queda restringida al ALB. Permitir salidas necesarias hacia dependencias HTTPS y RDS. Presupuestar al menos dos IPv4 del ALB y una EC2.
5. Crear RDS separado del ciclo de vida Beanstalk, sin acceso público, con base inicial `enlacecorto`. Desde una sesión administrativa en la VPC crear usuario de aplicación en un esquema propio; no usar la cuenta maestra. La versión inicial necesita crear tablas e índices. Separar posteriormente migraciones y permisos mínimos operativos. No abrir la base a cualquier IP para administrarla.

## Paquete para publicar

El `Procfile` entregado arranca FastAPI con Uvicorn (ASGI) en 8000; no usar el arranque WSGI predeterminado. Confirmar que el proxy de la plataforma Python dirige al puerto 8000. Desde PowerShell en `practica`:

```powershell
Invoke-WebRequest -Uri 'https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem' -OutFile 'global-bundle.pem'
Compress-Archive -LiteralPath app.py,index.html,requirements.txt,Procfile,global-bundle.pem -DestinationPath app-aws.zip -Force
```

Los cinco archivos deben estar en la raíz del ZIP. El paquete de certificados es público. No incluir `.env`, `.venv`, bases locales ni credenciales. La instalación de dependencias en Linux y la conexión a PostgreSQL quedan sujetas a la prueba del despliegue.

## Publicación y HTTPS

1. Crear entorno Web server Python de Beanstalk con los parámetros anteriores. Seleccionar explícitamente Load balanced, Application Load Balancer, t3.micro bajo demanda, mínimo/máximo 1 y gp3 10 GB. Asignar rol de servicio y perfil de instancia autorizados para Beanstalk; no incrustar claves AWS. ALB usa las dos subredes públicas; EC2 usa la subred de la zona prevista. Deshabilitar Spot y extras no presupuestados.
2. Antes de subir el ZIP, configurar propiedades del entorno:

```text
ADMIN_TOKEN=CLAVE_ALEATORIA_NUEVA_DE_AL_MENOS_24_CARACTERES
DEPLOYMENT_ENV=cloud
DATABASE_URL=postgresql+psycopg://USUARIO:CLAVE@ENDPOINT_RDS:5432/enlacecorto?sslmode=verify-full&sslrootcert=/var/app/current/global-bundle.pem
```

Codificar caracteres reservados de usuario/clave en formato URL y usar el DNS real de RDS. Restringir acceso a estas propiedades y no registrar la contraseña. Secrets Manager/SSM son una mejora futura; incluir su costo si se habilitan.

3. Subir `app-aws.zip`. Configurar health check del proceso ALB en `/healthz`, puerto 80 del proxy. Crear listener 443 con certificado ACM y política compatible con TLS 1.2 o superior. Listener 80 redirige a HTTPS. El tramo ALB-proxy usa HTTP dentro de la VPC; aplicación-RDS usa TLS verificado. Cifrar también el tramo interno requiere trabajo adicional.
4. Crear CNAME del subdominio al nombre del entorno Beanstalk, o alias DNS compatible. Confirmar certificado y redirección HTTPS antes de introducir claves en el panel. El backend usa un solo proceso Uvicorn; el limitador en memoria debe rediseñarse antes de activar réplicas.
5. Revisar que no se crearan NAT Gateway, segunda EC2 ni logs de pago. Beanstalk usa S3 para versiones: limitar retención. No reservar LCUs: 1 LCU/h es solo un supuesto del presupuesto. Vigilar créditos CPU burstable y cargos por excedentes.

## Verificación pendiente en AWS

Abrir `https://enlaces.DOMINIO_DEL_EQUIPO/healthz` y confirmar `database: postgresql`. Crear enlace, comprobar 302, conteo, desactivación/404 y persistencia tras reiniciar. Desde un equipo externo y con la misma clave en `ADMIN_TOKEN`:

```powershell
python medir.py --base https://enlaces.DOMINIO_DEL_EQUIPO --seconds 60 --rps 20 --out ../evidencias/medicion_aws
```

Registrar fecha, región, versiones, tamaños, ubicación del generador y créditos CPU. Conservar la evidencia local original y guardar resultados nuevos separados. Si falla una meta, registrar y diagnosticar. EC2 individual y RDS Single-AZ tienen SLA 99.5%; ALB 99.99%, sujetos a condiciones. El SLO propio de 99% exige observación externa de 30 días y puede requerir redundancia.

Ensayar restauración RDS antes de afirmar RTO 30 min/RPO 24 h; puede generar cargos adicionales. Al concluir, conservar datos necesarios y retirar solo recursos del proyecto. Terminar Beanstalk no elimina RDS separado, snapshots ni todas las versiones S3. Detener RDS no es ahorro permanente: puede reiniciarse automáticamente tras siete días.

## Fuentes

- https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/python-configuration-procfile.html
- https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/configuring-https-elb.html
- https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/environments-cfg-alb.html
- https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/PostgreSQL.Concepts.General.SSL.html
- https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_StopInstance.html
- https://aws.amazon.com/elasticbeanstalk/pricing/
