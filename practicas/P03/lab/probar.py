"""Ejecuta localmente el código incluido en saludo.yaml. Requiere PyYAML."""

import json
from datetime import datetime, timezone
from pathlib import Path

import yaml


def main():
    plantilla = yaml.safe_load(Path(__file__).with_name("saludo.yaml").read_text("utf-8"))
    funcion = plantilla["Resources"]["Saludo"]["Properties"]
    modulo = {}
    exec(compile(funcion["InlineCode"], "index.py", "exec"), modulo)
    responder = modulo[funcion["Handler"].split(".")[1]]
    resultados = []
    for parametros in ({"nombre": "Brian"}, {"nombre": "María José"}, None, {"nombre": " "}):
        inicio = datetime.now(timezone.utc)
        respuesta = responder({"version": "2.0", "queryStringParameters": parametros}, None)
        fin = datetime.now(timezone.utc)
        cuerpo = json.loads(respuesta["body"])
        assert respuesta["headers"]["Content-Type"] == "application/json; charset=utf-8"
        nombre = ((parametros or {}).get("nombre") or "").strip()
        if nombre:
            assert respuesta["statusCode"] == 200 and cuerpo["nombre"] == nombre
            fecha = datetime.fromisoformat(cuerpo["fecha_hora"])
            assert inicio <= fecha <= fin and fecha.utcoffset() == timezone.utc.utcoffset(fecha)
            assert cuerpo["proveedor"] == "AWS" and nombre in cuerpo["mensaje"]
        else:
            assert respuesta["statusCode"] == 400 and cuerpo["error"]
        resultados.append({"consulta": parametros, "estado": respuesta["statusCode"], "cuerpo": cuerpo})
    print(json.dumps({"entorno": "Python local", "resultados": resultados}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
