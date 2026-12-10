"""Genera la plantilla temporal de CloudFormation de la fase 4.

Recursos: un balanceador de aplicaciones (ALB) interno, un grupo de autoescalado (2 a 4 EC2 t3.micro)
con la misma API que la demo local, el primario y la réplica RDS de la fase 3 y un cliente EC2 que
inicializa la base, genera carga, termina una instancia y devuelve la evidencia. Todo se borra al
eliminar la pila.
"""
import base64
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TIPO_EC2 = "t3.micro"
# Modo ilimitado: en modo estándar una t3 nueva arranca sin créditos y queda limitada al 10 % de CPU,
# lo que en la primera prueba alargó el arranque a ~5.5 min y tumbó los chequeos de salud.


def ref(name):
    return {"Ref": name}


def sub(value):
    return {"Fn::Sub": value}


def att(name, attribute):
    return {"Fn::GetAtt": [name, attribute]}


def resource(kind, depends=None, **props):
    data = {"Type": "AWS::" + kind, "Properties": props}
    if depends:
        data["DependsOn"] = depends
    return data


def bundle(files):
    return base64.b64encode(gzip.compress(json.dumps(files).encode(), mtime=0)).decode()


EXTRAER = """python3 - <<'PY'
import base64, gzip, json, pathlib
for name, content in json.loads(gzip.decompress(base64.b64decode('BUNDLE_AQUI'))).items():
    pathlib.Path(name).write_text(content)
PY
dnf -qy install python3.11 python3.11-pip
python3.11 -m venv venv
venv/bin/pip -q --disable-pip-version-check install -r requirements.txt
"""


def secreto(nombre):
    return f"$(aws secretsmanager get-secret-value --region ${{AWS::Region}} --secret-id ${{{nombre}}} --query SecretString --output text)"


def template():
    leer = lambda name: (HERE.parent / name).read_text(encoding="utf-8-sig")
    api_files = {n: leer(n) for n in ("app.py", "index.html", "requirements.txt")}
    cliente_files = {n: leer(n) for n in ("schema.sql", "requirements.txt")}
    cliente_files["prueba.py"] = (HERE / "prueba.py").read_text(encoding="utf-8")

    # Arranque de cada instancia del grupo: la misma API que en Windows, como servicio con reinicio.
    arranque_api = """#!/bin/bash
set -eu
umask 077
mkdir -p /opt/enlacecorto && cd /opt/enlacecorto
""" + EXTRAER.replace("BUNDLE_AQUI", bundle(api_files)) + """
TOKEN=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60')
ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)
cat > entorno <<EOF
INSTANCE_ID=$ID
DATABASE_URL=postgresql+psycopg://app:""" + secreto("ClaveApp") + """@${Primario.Endpoint.Address}/enlacecorto?sslmode=require
READ_DATABASE_URL=postgresql+psycopg://reader:""" + secreto("ClaveLector") + """@${Replica.Endpoint.Address}/enlacecorto?sslmode=require
ADMIN_TOKEN=""" + secreto("ClavePanel") + """
EOF
cat > /etc/systemd/system/enlacecorto.service <<'EOF'
[Unit]
Description=EnlaceCorto F4
After=network-online.target
[Service]
WorkingDirectory=/opt/enlacecorto
EnvironmentFile=/opt/enlacecorto/entorno
ExecStart=/opt/enlacecorto/venv/bin/python -m uvicorn app:create_app --factory --host 0.0.0.0 --port 8080 --no-access-log
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now enlacecorto
"""

    arranque_cliente = """#!/bin/bash
set -eu
umask 077
mkdir -p /opt/enlacecorto && cd /opt/enlacecorto
export AWS_REGION='${AWS::Region}' PRIMARY='${Primario.Endpoint.Address}' REPLICA='${Replica.Endpoint.Address}'
export SECRET_ID='${Clave}' SECRET_APP='${ClaveApp}' SECRET_READER='${ClaveLector}' SECRET_PANEL='${ClavePanel}'
export ALB='${Balanceador.DNSName}' GRUPO='${Grupo}' TG_ARN='${Destinos}'
signal_result() {
    status=$?
    trap - EXIT
    python3 - "$status" <<'PY'
import json, pathlib, sys, urllib.request
ok = sys.argv[1] == '0'
data = pathlib.Path('resultado.json').read_text() if ok else 'La prueba no terminó. Revisar los eventos de la pila.'
body = json.dumps(dict(Status='SUCCESS' if ok else 'FAILURE', Reason='Prueba F4', UniqueId='fase4', Data=data)).encode()
req = urllib.request.Request('${EsperaURL}', data=body, headers={'Content-Type':''}, method='PUT')
with urllib.request.urlopen(req, timeout=15) as r:
    print('Resultado enviado', r.status)
PY
    shutdown -h now
}
trap signal_result EXIT
""" + EXTRAER.replace("BUNDLE_AQUI", bundle(cliente_files)) + """venv/bin/python prueba.py
"""

    db = {"DBInstanceClass": "db.t4g.micro", "MultiAZ": False, "PubliclyAccessible": False,
          "DeletionProtection": False, "AutoMinorVersionUpgrade": True,
          "VPCSecurityGroups": [att("GrupoSeguridad", "GroupId")]}
    primary = resource("RDS::DBInstance", **db, DBInstanceIdentifier=sub("${AWS::StackName}-p"),
                       DBName="enlacecorto", Engine="postgres", MasterUsername="labadmin",
                       MasterUserPassword=sub("{{resolve:secretsmanager:${Clave}:SecretString}}"),
                       AllocatedStorage="20", StorageType="gp3", StorageEncrypted=True, BackupRetentionPeriod=1,
                       DeleteAutomatedBackups=True, EngineLifecycleSupport="open-source-rds-extended-support-disabled")
    replica = resource("RDS::DBInstance", **db, DBInstanceIdentifier=sub("${AWS::StackName}-r"),
                       SourceDBInstanceIdentifier=ref("Primario"))
    for instance in (primary, replica):
        instance.update(DeletionPolicy="Delete", UpdateReplacePolicy="Delete")

    def rol(nombre, sentencias):
        return resource("IAM::Role", AssumeRolePolicyDocument={"Version": "2012-10-17", "Statement": [{
            "Effect": "Allow", "Principal": {"Service": "ec2.amazonaws.com"}, "Action": "sts:AssumeRole"}]},
            Policies=[{"PolicyName": nombre, "PolicyDocument": {"Version": "2012-10-17", "Statement": sentencias}}])

    leer_claves = lambda *n: {"Effect": "Allow", "Action": "secretsmanager:GetSecretValue",
                              "Resource": [ref(x) for x in n]}
    secreto_generado = {"GenerateSecretString": {"ExcludePunctuation": True, "PasswordLength": 32}}

    resources = {
        "Clave": resource("SecretsManager::Secret", **secreto_generado),
        "ClaveApp": resource("SecretsManager::Secret", **secreto_generado),
        "ClaveLector": resource("SecretsManager::Secret", **secreto_generado),
        "ClavePanel": resource("SecretsManager::Secret", **secreto_generado),
        # Un solo grupo de seguridad: sus miembros (ALB, API, cliente y RDS) se comunican entre sí.
        "GrupoSeguridad": resource("EC2::SecurityGroup", GroupDescription=sub("EnlaceCorto F4 ${AWS::StackName}"),
                                   VpcId=ref("Vpc")),
        "TraficoInterno": resource("EC2::SecurityGroupIngress", GroupId=att("GrupoSeguridad", "GroupId"),
                                   IpProtocol="-1", SourceSecurityGroupId=att("GrupoSeguridad", "GroupId")),
        "Primario": primary, "Replica": replica,
        "RolApi": rol("LeerClavesDeLaApi", [leer_claves("ClaveApp", "ClaveLector", "ClavePanel")]),
        "PerfilApi": resource("IAM::InstanceProfile", Roles=[ref("RolApi")]),
        "Plantilla": resource("EC2::LaunchTemplate", LaunchTemplateData={
            "ImageId": ref("ImagenLinux"), "InstanceType": TIPO_EC2,
            "IamInstanceProfile": {"Arn": att("PerfilApi", "Arn")},
            "SecurityGroupIds": [att("GrupoSeguridad", "GroupId")],
            "MetadataOptions": {"HttpTokens": "required"}, "CreditSpecification": {"CpuCredits": "unlimited"},
            "TagSpecifications": [{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": sub("${AWS::StackName}-api")}]}],
            "UserData": {"Fn::Base64": sub(arranque_api)}}),
        "Balanceador": resource("ElasticLoadBalancingV2::LoadBalancer", Scheme="internal", Type="application",
                                Subnets=ref("Subredes"), SecurityGroups=[att("GrupoSeguridad", "GroupId")]),
        "Destinos": resource("ElasticLoadBalancingV2::TargetGroup", VpcId=ref("Vpc"), Port=8080, Protocol="HTTP",
                             TargetType="instance", HealthCheckPath="/healthz", HealthCheckIntervalSeconds=5, HealthCheckTimeoutSeconds=2,
                             HealthyThresholdCount=2, UnhealthyThresholdCount=2,
                             # Turno rotativo: una instancia que falla rápido no atrae más tráfico.
                             TargetGroupAttributes=[{"Key": "deregistration_delay.timeout_seconds", "Value": "15"},
                                                    {"Key": "load_balancing.algorithm.type", "Value": "round_robin"}]),
        "Escucha": resource("ElasticLoadBalancingV2::Listener", LoadBalancerArn=ref("Balanceador"), Port=80,
                            Protocol="HTTP", DefaultActions=[{"Type": "forward", "TargetGroupArn": ref("Destinos")}]),
        "Grupo": resource("AutoScaling::AutoScalingGroup", depends=["Escucha", "Replica"],
                          MinSize="2", MaxSize="4", DesiredCapacity="2", VPCZoneIdentifier=ref("Subredes"),
                          LaunchTemplate={"LaunchTemplateId": ref("Plantilla"),
                                          "Version": att("Plantilla", "LatestVersionNumber")},
                          TargetGroupARNs=[ref("Destinos")], HealthCheckType="ELB", HealthCheckGracePeriod=600,
                          DefaultInstanceWarmup=60),
        # Escalado de salida: seguimiento de 480 solicitudes por minuto por instancia (8 sol/s, igual que en local).
        "EscaladoSalida": resource("AutoScaling::ScalingPolicy", AutoScalingGroupName=ref("Grupo"),
                                   PolicyType="TargetTrackingScaling", TargetTrackingConfiguration={
                                       "TargetValue": 480, "DisableScaleIn": True,
                                       "PredefinedMetricSpecification": {
                                           "PredefinedMetricType": "ALBRequestCountPerTarget",
                                           "ResourceLabel": {"Fn::Join": ["/", [att("Balanceador", "LoadBalancerFullName"),
                                                                                att("Destinos", "TargetGroupFullName")]]}}}),
        # Escalado de entrada: la política de seguimiento tarda 15 min en bajar; aquí basta con 3 min por debajo de 240.
        "EscaladoEntrada": resource("AutoScaling::ScalingPolicy", AutoScalingGroupName=ref("Grupo"),
                                    PolicyType="StepScaling", AdjustmentType="ChangeInCapacity",
                                    StepAdjustments=[{"MetricIntervalUpperBound": 0, "ScalingAdjustment": -1}]),
        "AlarmaBaja": resource("CloudWatch::Alarm", Namespace="AWS/ApplicationELB",
                               MetricName="RequestCountPerTarget", Statistic="Sum", Period=60, EvaluationPeriods=3,
                               Threshold=240, ComparisonOperator="LessThanThreshold", TreatMissingData="notBreaching",
                               Dimensions=[{"Name": "TargetGroup", "Value": att("Destinos", "TargetGroupFullName")}],
                               AlarmActions=[ref("EscaladoEntrada")]),
        "RolCliente": rol("ClienteDePrueba", [
            leer_claves("Clave", "ClaveApp", "ClaveLector", "ClavePanel"),
            {"Effect": "Allow", "Action": ["autoscaling:DescribeAutoScalingGroups",
                                           "autoscaling:DescribeScalingActivities",
                                           "elasticloadbalancing:DescribeTargetHealth"], "Resource": "*"},
            # Solo puede terminar instancias de este grupo (simulación de falla).
            {"Effect": "Allow", "Action": "ec2:TerminateInstances", "Resource": "*",
             "Condition": {"StringEquals": {"aws:ResourceTag/aws:autoscaling:groupName": ref("Grupo")}}}]),
        "PerfilCliente": resource("IAM::InstanceProfile", Roles=[ref("RolCliente")]),
        "EsperaURL": {"Type": "AWS::CloudFormation::WaitConditionHandle"},
        "Cliente": resource("EC2::Instance", ImageId=ref("ImagenLinux"), InstanceType=TIPO_EC2,
                            SubnetId={"Fn::Select": [0, ref("Subredes")]},
                            SecurityGroupIds=[att("GrupoSeguridad", "GroupId")],
                            IamInstanceProfile=ref("PerfilCliente"), InstanceInitiatedShutdownBehavior="stop",
                            MetadataOptions={"HttpTokens": "required"}, CreditSpecification={"CPUCredits": "unlimited"},
                            Tags=[{"Key": "Name", "Value": sub("${AWS::StackName}-prueba")}],
                            UserData={"Fn::Base64": sub(arranque_cliente)}),
        "Prueba": dict(resource("CloudFormation::WaitCondition", Handle=ref("EsperaURL"), Timeout="3600", Count=1),
                       DependsOn="Cliente"),
    }
    return {"AWSTemplateFormatVersion": "2010-09-09",
            "Description": "EnlaceCorto F4: ALB interno, grupo de autoescalado de la API, RDS primario y réplica, y prueba temporal.",
            "Parameters": {
                "ImagenLinux": {"Type": "AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>",
                                "Default": "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"},
                "Vpc": {"Type": "AWS::EC2::VPC::Id", "Description": "VPC predeterminada"},
                "Subredes": {"Type": "List<AWS::EC2::Subnet::Id>",
                             "Description": "Al menos dos subredes públicas de la VPC predeterminada en zonas distintas"}},
            "Resources": resources, "Outputs": {"Evidencia": {"Value": att("Prueba", "Data")},
                                                "Balanceador": {"Value": att("Balanceador", "DNSName")}}}


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(template(), ensure_ascii=True, indent=2), encoding="ascii")
