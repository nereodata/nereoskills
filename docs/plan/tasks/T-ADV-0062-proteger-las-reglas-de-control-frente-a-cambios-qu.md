---
id: T-ADV-0062
title: "Proteger las reglas de control frente a cambios que las debiliten"
type: tools
weight: 10
dificultad: dificil
version: ""
status: superseded
depende_de: [T-ADV-0048, T-ADV-0054]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0062 · Proteger las reglas de control frente a cambios que las debiliten

## Objetivo

Evitar que el mismo cambio modifique el código y reduzca los requisitos necesarios para aprobarlo. Aplicar los controles desde una referencia de confianza al evaluar propuestas del agente.

## Criterios de aceptación

- [ ] **CA-M-1** Identificar cambios en políticas, rutas de backlog, reglas de revisión, instrucciones gestionadas, exclusiones Git y validaciones de CI. Evaluar el cambio con la política vigente antes de la modificación.
- [ ] **CA-M-2** Impedir que una modificación se conceda excepciones, elimine su propia obligación de revisión o haga desaparecer pendientes. Mostrar el efecto antes y después y admitir la actualización legítima mediante aprobación independiente.
- [ ] **CA-M-3** Detectar modificaciones entre comprobación y escritura, incluidos cambios locales sin commit. Detener la acción afectada conservando los archivos y el diagnóstico. Mantener una vía documentada de reparación.
- [ ] **CA-M-4** Probar cambios de critical_paths, sustitución de execution.policy, eliminación de un control en CI y edición de la ruta del backlog. Incluir una ampliación legítima de protecciones y la actualización autorizada de Adevv sobre sí mismo.

## Revisión personal de Iván

Pendiente antes de planificar. Definir quién puede aprobar cambios de gobierno y dónde se guarda la referencia fiable.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
