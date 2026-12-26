---
id: T-ADV-0058
title: "Preservar las revisiones obligatorias al invocar agentes por separado"
type: tools
weight: 10
dificultad: dificil
version: ""
status: superseded
depende_de: []
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0058 · Preservar las revisiones obligatorias al invocar agentes por separado

## Objetivo

Impedir que una invocación aislada de Artemisa convierta trabajo implementado en trabajo aprobado. En Aprexx se detectaron dos bugs con desarrollo registrado y sin informe de Hades en la copia principal.

## Criterios de aceptación

- [ ] **CA-M-1** Distinguir consulta, desarrollo directo y ejecución completa de una ficha. Para cambios de producto identificar la ficha y el estado de partida. Si falta contexto no atribuir un cierre a la llamada.
- [ ] **CA-M-2** Tras una ejecución dirigida, calcular las verificaciones y revisiones exigibles por la política vigente. Reanudar el ciclo o señalar de forma persistente el paso pendiente. El éxito del proceso o editar status a completed no acredita la revisión.
- [ ] **CA-M-3** Impedir cierre e integración de trabajo sujeto a revisión sin veredicto independiente válido. Reconocer exenciones legítimas, rechazos, cambios posteriores y trabajo parcial sin repetir pasos válidos.
- [ ] **CA-M-4** Probar llamada directa, reintento, reserva, cierre manual y reanudación del bucle. Comprobar que una consulta de diagnóstico no genera trabajo y que el autor no puede aprobarse a sí mismo.

## Revisión personal de Iván

Pendiente antes de planificar. Decidir si una llamada dirigida de desarrollo encadena por defecto la revisión o queda pendiente de reanudación explícita.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
