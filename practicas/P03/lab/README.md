# A4 · Una función de saludo en AWS

[La plantilla](saludo.yaml) contiene la función de Python 3.13, la ruta pública `GET /saludo` de API Gateway y un grupo de registros con retención de un día. CloudFormation crea el rol de ejecución de Lambda al transformar la plantilla SAM. El código no necesita paquetes externos ni almacena los nombres recibidos.

## Ejecución del 26 de noviembre de 2026

La pila temporal se desplegó en **Ohio (`us-east-2`)**. API Gateway entregó dos respuestas HTTP 200 para Brian y María José. CloudFormation registró `DELETE_COMPLETE` para la pila y sus seis recursos. [Respuestas HTTPS](../../../evidencias/P03/A4/prueba-aws.json) · [Configuración de Lambda](../../../evidencias/P03/A4/P3_A4_01.png) · [Eventos de eliminación](../../../evidencias/P03/A4/P3_A4_07.png).

## Prueba local

Desde esta carpeta, con Python 3 y PyYAML instalados, ejecuta `python probar.py`. La prueba carga el código de la plantilla y comprueba dos nombres, la hora UTC y las respuestas a una consulta sin nombre o con espacios. Se conservó la [salida de la ejecución](../../../evidencias/P03/A4/prueba-local.json).

## Repetir el laboratorio en AWS

En CloudShell o en una terminal Bash con AWS CLI autenticada, coloca `saludo.yaml` en el directorio actual. Comprueba primero el plan y los créditos de la cuenta. Selecciona una región habilitada para Lambda y API Gateway. Los comandos usan Virginia del Norte y crean una pila nueva con nombre único.

```bash
REGION=us-east-1
PILA=p03-saludo-$(date -u +%Y%m%d-%H%M%S)
aws cloudformation create-stack --region "$REGION" --stack-name "$PILA" \
  --template-body file://saludo.yaml --capabilities CAPABILITY_IAM CAPABILITY_AUTO_EXPAND
aws cloudformation wait stack-create-complete --region "$REGION" --stack-name "$PILA"
URL=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$PILA" \
  --query 'Stacks[0].Outputs[?OutputKey==`Url`].OutputValue' --output text)
echo "$URL?nombre=Brian"
echo "$URL?nombre=Mar%C3%ADa%20Jos%C3%A9"
```

Abre ambas direcciones en el navegador. El resultado esperado es JSON con `nombre`, `fecha_hora`, `proveedor` y `mensaje`. Conserva las capturas de la función, el código, el disparador, la ruta y ambas respuestas. Oculta los identificadores de cuenta antes de publicarlas.

Para retirar únicamente los recursos de este despliegue, conserva el valor de `PILA` en la misma terminal. El identificador completo permite consultar el estado incluso después de la eliminación.

```bash
ID_PILA=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$PILA" \
  --query 'Stacks[0].StackId' --output text)
aws cloudformation delete-stack --region "$REGION" --stack-name "$ID_PILA"
aws cloudformation wait stack-delete-complete --region "$REGION" --stack-name "$ID_PILA"
aws cloudformation describe-stack-events --region "$REGION" --stack-name "$ID_PILA" \
  --query 'StackEvents[?ResourceStatus==`DELETE_COMPLETE`].[LogicalResourceId,ResourceType,ResourceStatus]' --output table
```

Guarda la tabla final como evidencia de limpieza. Para interpretar la petición y la respuesta, consulta la [integración de Lambda con una HTTP API](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html).
