"""Genera la plantilla temporal de CloudFormation, incluyendo la misma API que la demo."""
import base64
import gzip
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent


def ref(name):
    return {"Ref": name}


def sub(value):
    return {"Fn::Sub": value}


def template():
    files = {name: (HERE.parent / name).read_text(encoding="utf-8-sig")
             for name in ("app.py", "schema.sql", "requirements.txt")}
    files["prueba.py"] = (HERE / "prueba.py").read_text(encoding="utf-8")
    payload = base64.b64encode(gzip.compress(json.dumps(files).encode(), mtime=0)).decode()
    boot = """#!/bin/bash
set -eu
umask 077
mkdir -p /opt/enlacecorto
cd /opt/enlacecorto
export AWS_REGION='${AWS::Region}' SECRET_ID='${Clave}' PRIMARY='${Primario.Endpoint.Address}' REPLICA='${Replica.Endpoint.Address}'
signal_result() {
    status=$?
    trap - EXIT
    python3 - "$status" <<'PY'
import json, pathlib, sys, urllib.request
ok = sys.argv[1] == '0'
data = pathlib.Path('resultado.json').read_text() if ok else 'La prueba no terminó. Revisar los eventos de la pila.'
body = json.dumps(dict(Status='SUCCESS' if ok else 'FAILURE', Reason='Prueba F3', UniqueId='fase3', Data=data)).encode()
req = urllib.request.Request('${EsperaURL}', data=body, headers={'Content-Type':''}, method='PUT')
with urllib.request.urlopen(req, timeout=15) as r:
    print('Resultado enviado', r.status)
PY
    shutdown -h now
}
trap signal_result EXIT
python3 - <<'PY'
import base64, gzip, json, pathlib
for name, content in json.loads(gzip.decompress(base64.b64decode('BUNDLE_AQUI'))).items():
    pathlib.Path(name).write_text(content)
PY
dnf -qy install python3.11 python3.11-pip
python3.11 -m venv venv
venv/bin/pip -q --disable-pip-version-check install -r requirements.txt
venv/bin/python prueba.py
""".replace("BUNDLE_AQUI", payload)
    def resource(kind, **props):
        return {"Type": "AWS::" + kind, "Properties": props}
    db = {"DBInstanceClass": "db.t4g.micro", "MultiAZ": False, "PubliclyAccessible": False,
          "DeletionProtection": False, "AutoMinorVersionUpgrade": True}
    primary = resource("RDS::DBInstance", **db, DBInstanceIdentifier=sub("${AWS::StackName}-p"),
                       DBName="enlacecorto", Engine="postgres", MasterUsername="labadmin",
                       MasterUserPassword=sub("{{resolve:secretsmanager:${Clave}:SecretString}}"),
                       AllocatedStorage="20", StorageType="gp3", StorageEncrypted=True, BackupRetentionPeriod=1,
                       DeleteAutomatedBackups=True, EngineLifecycleSupport="open-source-rds-extended-support-disabled")
    replica = resource("RDS::DBInstance", **db, DBInstanceIdentifier=sub("${AWS::StackName}-r"),
                       SourceDBInstanceIdentifier=ref("Primario"))
    for instance in (primary, replica):
        instance.update(DeletionPolicy="Delete", UpdateReplacePolicy="Delete")
    role = resource("IAM::Role", AssumeRolePolicyDocument={"Version":"2012-10-17", "Statement":[{
        "Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]},
        Policies=[{"PolicyName":"LeerSoloClaveDelLaboratorio", "PolicyDocument":{"Version":"2012-10-17",
                   "Statement":[{"Effect":"Allow", "Action":"secretsmanager:GetSecretValue", "Resource":ref("Clave")}]}}])
    resources = {
        "Clave":resource("SecretsManager::Secret", GenerateSecretString={"ExcludePunctuation":True,"PasswordLength":32}),
        "Primario":primary, "Replica":replica, "RolCliente":role,
        "PerfilCliente":resource("IAM::InstanceProfile", Roles=[ref("RolCliente")]),
        "EsperaURL":{"Type":"AWS::CloudFormation::WaitConditionHandle"},
        "Cliente":resource("EC2::Instance", ImageId=ref("ImagenLinux"), InstanceType="t3.micro",
                           IamInstanceProfile=ref("PerfilCliente"), InstanceInitiatedShutdownBehavior="stop",
                           MetadataOptions={"HttpTokens":"required"}, CreditSpecification={"CPUCredits":"standard"},
                           Tags=[{"Key":"Name","Value":sub("${AWS::StackName}-prueba")}],
                           UserData={"Fn::Base64":sub(boot)}),
        "Prueba":dict(resource("CloudFormation::WaitCondition", Handle=ref("EsperaURL"), Timeout="900", Count=1),
                      DependsOn="Cliente")}
    return {"AWSTemplateFormatVersion":"2010-09-09",
            "Description":"EnlaceCorto F3: dos RDS PostgreSQL privados y prueba temporal dentro de la VPC predeterminada.",
            "Parameters":{"ImagenLinux":{"Type":"AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>",
                          "Default":"/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"}},
            "Resources":resources,"Outputs":{"Evidencia":{"Value":{"Fn::GetAtt":["Prueba","Data"]}}}}


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(template(), ensure_ascii=True, indent=2), encoding="ascii")
