---
id: T-ADV-0061
title: "Unificar las instrucciones de las skills ante un bloqueo del proceso"
type: tools
weight: 45
dificultad: media
version: ""
status: superseded
depende_de: [T-ADV-0048]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0061 · Unificar las instrucciones de las skills ante un bloqueo del proceso

## Objetivo

Evitar que un asistente interprete la petición de avanzar como autorización para eludir un control. Darle un camino concreto para diagnosticar el problema y continuar con trabajo permitido.

## Criterios de aceptación

- [ ] **CA-M-1** Actualizar orquestar, start-version, work-plan, task-add, bug-add, task-dev, bug-fix, commit y release para consultar las mismas reglas y el estado del motor antes de actuar. Evitar reglas duplicadas o contradictorias entre roles, skills y workflows.
- [ ] **CA-M-2** Explicar qué hacer si la rama está desfasada, falta trabajo, hay pendientes antiguos o se requiere revisión. Prohibir crear copias alternativas, cambiar el inventario o lanzar un rol suelto para sortear la restricción.
- [ ] **CA-M-3** Distinguir corrección técnica dentro del alcance, propuesta de replanificación y excepción reservada a una persona. Incluir ejemplos de ejecución desatendida y de traspaso entre sesiones con decisiones pendientes.
- [ ] **CA-M-4** Verificar con pruebas de empaquetado y sincronización aislada que las instrucciones distribuidas están al día, funcionan sin acceso al código fuente de Adevv y no prometen controles todavía inexistentes.

## Revisión personal de Iván

Pendiente antes de planificar. Confirmar qué acciones correctivas puede realizar el agente por sí mismo antes de elevar una decisión.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
