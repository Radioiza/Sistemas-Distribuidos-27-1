# Dependencias de EnlaceCorto

Diseño propuesto el 2026-11-03; no representa recursos desplegados. Región AWS México.

```mermaid
flowchart LR
  U[Visitante] --> D[Route 53 DNS]
  D --> L[ALB en dos AZ]
  L --> A[API EC2 - AZ A]
  L -. alternativa redundante .-> B[API EC2 - AZ B]
  A --> DB[(RDS PostgreSQL)]
  B --> DB
  DB -. Multi-AZ con failover .-> SB[(Standby en AZ B)]
  DB --> O[Outbox de visitas]
  O --> W[Trabajador idempotente]
  W --> ST[(Agregados estadísticos)]
  W -. exportación fuera de redirección .-> S[S3 Standard]
  A --> R[302 al destino]
```

DNS, ALB, capa API y base de datos son dependencias en serie para redirección. Las dos API pueden operar en paralelo si el balanceador distribuye tráfico, no mantienen estado local imprescindible y cada VM soporta la carga durante un fallo. El standby RDS no se trata como una segunda base independiente: se emplea el compromiso publicado Multi-AZ.

La base individual y la VM individual son el escenario base. El ALB ya usa dos AZ en ambos escenarios; no inventar un ALB regional de una sola AZ para la comparación. Objetos y estadísticas no bloquean la entrega de 302; la creación duradera del evento en la base sí forma parte del flujo. S3 es una dependencia de exportación, por lo que se muestran tanto la cadena completa conservadora con objetos como la ruta crítica real sin objetos.

No hay pagos, correo, IA ni otra API externa en el camino crítico. La disponibilidad del sitio al que apunta la URL está fuera del servicio: EnlaceCorto promete resolver el destino, no que el sitio externo responda. DNS del cliente, Internet, certificados, configuración y software siguen siendo riesgos aunque la tabla no les asigne un porcentaje adicional.

Modelo paralelo didáctico: dos EC2 independientes de 99.5% darían 1−(1−0.995)²=99.9975%. No se usa esa cifra como SLA de AWS: fallos correlacionados, failover y configuración invalidan independencia perfecta. La tabla contractual usa 99.99% regional.
