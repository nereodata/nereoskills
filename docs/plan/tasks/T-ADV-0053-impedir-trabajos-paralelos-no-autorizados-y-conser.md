---
id: T-ADV-0053
title: "Impedir trabajos paralelos no autorizados y conservar su trazabilidad"
type: tools
weight: 15
dificultad: dificil
version: ""
status: superseded
depende_de: [T-ADV-0051]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0053 · Impedir trabajos paralelos no autorizados y conservar su trazabilidad

## Objetivo

Hacer exigible en el motor la regla de carpeta principal de T-ADV-0047. Un nuevo hilo, otro modelo o una ejecución dirigida no deben iniciar una segunda escritura incompatible.

## Criterios de aceptación

- [ ] **CA-M-1** Antes de escribir, identificar proyecto, ruta principal, ficha, rama y ejecución activa mediante una coordinación común a sus worktrees. Rechazar por defecto desarrollo en copias secundarias sin autorización de paralelismo.
- [ ] **CA-M-2** Vincular cada excepción a un alcance, responsable, base y destino de integración. El agente no puede concedérsela. Detectar dos intentos concurrentes sobre la misma ficha o rama incluso al reanudar.
- [ ] **CA-M-3** Registrar la ubicación y el estado de cada trabajo autorizado hasta comprobar su integración. Al interrumpir una sesión, distinguir bloqueo vigente, proceso muerto y trabajo recuperable. No descartar datos para liberar un bloqueo.
- [ ] **CA-M-4** Probar dos lanzadores simultáneos, ejecución manual frente al bucle, dos fichas compatibles autorizadas y caída durante el registro. Documentar los límites para clones independientes sin coordinación compartida.

## Revisión personal de Iván

Pendiente antes de planificar. Definir si el paralelismo se autoriza por ficha, por grupo de fichas o para una ejecución delimitada.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
