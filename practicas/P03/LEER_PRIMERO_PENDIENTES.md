# Práctica 3 · Informe del equipo

**26 de noviembre de 2026 · Grupo 7CV1.** [Informe en PDF](P3_Reporte_Equipo.pdf) y [versión editable en Word](P3_Reporte_Equipo.docx).

| Actividad | Aportación integrada |
|---|---|
| A1 | Juan Carlos elaboró el mapa y el comparativo de responsabilidades. |
| A2 | Juan Carlos documentó ocho modelos de despliegue. Brian respondió los cuatro casos de aplicación. |
| A3 | Julissa documentó seis familias de servicios en AWS con [diez capturas anotadas](../../evidencias/P03/A3). Brian recorrió el portal de Azure y documentó las mismas seis familias, el inicio y el filtro de región con [ocho capturas anotadas](../../evidencias/P03/A3/azure). |
| A4 | Brian desplegó una función Lambda y una HTTP API en Ohio. [Las siete capturas y las respuestas](../../evidencias/P03/A4) documentan la configuración, las invocaciones y la eliminación de la pila. La [plantilla y las instrucciones](lab/README.md) permiten repetir el laboratorio. |
| A5 | Se integró el ensayo de 560 palabras de Julissa y sus referencias. |

**A3 completada el 26 de noviembre.** El informe reúne 18 capturas de los dos proveedores. En Azure se observó Mexico Central en el filtro de Service Health. El Centro de Kubernetes devolvió `AccessDenied` al consultar el inventario. Las condiciones de los planes provienen de las fuentes citadas en el informe. También se conservan los [recortes de Azure sin anotaciones y con datos personales ocultos](../../evidencias/P03/A3/azure/originales).

## Reparto original del 22 de noviembre

Las instrucciones siguientes corresponden al corte del 34 % y explican cómo se dividió el trabajo.

**Punto de partida.** Abran `P3_Reporte_Avance34.docx` para continuar el informe. El PDF del mismo nombre sirve para revisar el corte que entregó Juan Carlos. El archivo `Mapa_modelos_servicio.png` es la figura original para reinsertarla si cambia la maquetación.

| Bloque de la rúbrica | Total | Juan Carlos · hecho | Julissa · por hacer | Brian · por hacer |
|---|---:|---:|---:|---:|
| A1. Mapa y comparativo | 20 | 20 | — | — |
| A2. Modelos de despliegue | 15 | 9 · ocho fichas | — | 6 · cuatro respuestas |
| A3. Exploración de consolas | 20 | — | 20 | — |
| A4. Recurso funcional | 25 | — | — | 25 |
| A5. Ensayo | 10 | — | 10 | — |
| Presentación | 10 | 5 · portada, formato y referencias iniciales | 3 · integración y bibliografía | 2 · revisión y exportación |
| **Total** | **100** | **34** | **33** | **33** |

La guía fija el peso de cada fila. La división dentro de A2 y presentación es una estimación interna para repartir el trabajo. El equipo de tres fue autorizado por el profesor.

## Julissa · exploración, ensayo e integración

1. **A3. Reúne evidencia en dos cuentas.** AWS y Azure permiten dar continuidad a las prácticas anteriores. Guarda las imágenes originales en `evidencias/A3/` y numéralas por proveedor. En cada consola captura el panel de inicio, las seis familias de la tabla y el selector con la región mexicana cuando esté disponible. Con una captura por elemento salen 16 entre ambas consolas si las dos muestran su región mexicana. La consigna exige al menos 10 capturas anotadas y cobertura de los servicios en ambos proveedores.
   
   | Familia | AWS | Azure |
   |---|---|---|
   | IaaS | EC2 | Virtual Machines |
   | PaaS | Elastic Beanstalk | App Service |
   | FaaS | Lambda | Functions |
   | CaaS | EKS | Kubernetes Service (AKS) |
   | DBaaS | RDS | Azure SQL Database |
   | AIaaS | Bedrock | Azure OpenAI en Microsoft Foundry |

   Bajo cada figura señala con una flecha o recuadro qué observaste. Registra nombre, modelo, región cuando aplique, disponibilidad de capa gratuita con fuente y fecha, y un uso concreto para un proyecto. Distingue créditos de bienvenida, cuotas mensuales y servicios con cargo. Para A3 basta con localizar los servicios. Si el selector regional es propio de un servicio, indica cuál abriste. Oculta identificadores de cuenta y datos personales al recortar las capturas.

2. **A5. Escribe un ensayo de 400 a 600 palabras.** Usa un mismo trimestre y una misma definición de mercado al comparar AWS, Azure y Google Cloud. Incluye el papel de Oracle y CoreWeave, la demanda de infraestructura por IA generativa y el periodo al que corresponde la inversión de USD 80 000 millones mencionada en la consigna. Relaciona las regiones en Querétaro con oportunidades para egresados de ISC y competencias que te propongas practicar. Anota el conteo de palabras y cita las fuentes de cifras y fechas.

3. **Integra el reporte en Word.** Después de las fichas inserta las respuestas de Brian, las capturas de A3, las de A4, el ensayo y las conclusiones personales. Conserva las referencias al final, agrega las de ambos bloques en APA 7 y verifica que cada cita tenga su entrada. Pide a cada integrante una conclusión propia, basada en su trabajo. Incorpora sus nombres en la portada final tras integrar las aportaciones.

## Brian · preguntas, recurso cloud y PDF

1. **A2. Añade cuatro párrafos argumentados**, uno por inciso, después de las ocho fichas. En cada respuesta explica la decisión y susténtala con un dato o un ejemplo.
   - **a. Salud en México.** ¿Por qué un prestador de servicios de salud podría elegir una arquitectura híbrida? Distingue las cargas, los datos y las necesidades de continuidad.
   - **b. Multi-cloud.** ¿Qué ventaja aporta frente a un solo proveedor y cuál es el principal desafío de operarla? Aterriza ambos en una decisión de arquitectura.
   - **c. Soberanía de datos.** ¿Qué cambia al disponer de regiones de AWS, Azure, GCP y Alibaba en México? Analiza si la ubicación por sí sola basta para cumplir la Ley Federal de Protección de Datos Personales en Posesión de los Particulares. Consulta el texto oficial vigente y distingue ubicación, acceso, transferencias y obligaciones del responsable.
   - **d. Edge.** ¿Cuándo conviene procesar cerca del origen? Elige dos industrias y explica qué dato se procesa localmente y qué pasa si aumenta la latencia o se pierde la conexión.

2. **A4. Realiza una sola opción de laboratorio.** Se propone la opción B de la guía con AWS Lambda y un disparador HTTP en API Gateway. Revisa las condiciones del plan de la cuenta antes de crear recursos. Implementa una función que lea el parámetro `nombre` y responda con JSON que incluya nombre recibido, fecha y hora actuales con zona horaria, proveedor y mensaje de bienvenida. Desde el navegador prueba la URL con `?nombre=Brian` y con un segundo nombre. Guarda las evidencias en `evidencias/A4/`.

   | Figura | Qué debe verse |
   |---|---|
   | A4-01 | Creación de la función, lenguaje y región |
   | A4-02 | Código que obtiene el parámetro y construye los cuatro campos |
   | A4-03 | Configuración y asociación del disparador HTTP |
   | A4-04 | Ruta y método desplegados en API Gateway |
   | A4-05 | URL con el parámetro y respuesta JSON real en el navegador |
   | A4-06 y siguientes | Eliminación de la API y de la función, y limpieza de recursos asociados creados para la práctica |

   Si el equipo elige la opción A, documenta la VM Ubuntu 22.04 o 24.04 dentro de la capa gratuita, reglas SSH/22 y HTTP/80, sesión SSH, instalación de Apache o Nginx y página servida desde la IP pública. Captura su eliminación y revisa discos e IP reservada. En cualquiera de las dos opciones incluye al menos cinco capturas del proceso y del resultado, además de la evidencia de eliminación.

3. **Revisa y exporta.** Comprueba que las figuras se lean al 100 %, que aparecen las cinco actividades, que las conclusiones son personales y que hay por lo menos cinco fuentes en APA 7. Sustituye la fecha de corte por la fecha de entrega y elimina la indicación de avance parcial de la portada. Exporta el PDF y vuelve a abrirlo. La guía de la práctica 3 imprime literalmente `P1_ApellidoNombre_Grupo.pdf`; utilicen la convención que confirme el profesor para este archivo. El plazo indicado es una semana después de la última sesión de laboratorio.

**Secuencia de entrega.** Ambos pueden trabajar al mismo tiempo. Brian entrega a Julissa sus cuatro respuestas y las figuras A4 con pie de foto. Julissa integra todo en una sola copia del DOCX y se la devuelve a Brian para exportar el PDF final. Git es opcional para este corte.

