---
id: T-ADV-0052
title: "Comprobar la vigencia de la rama y su base antes de trabajar"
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

# T-ADV-0052 · Comprobar la vigencia de la rama y su base antes de trabajar

## Objetivo

Evitar continuar desde una rama obsoleta o un clon que llama main a una base de planificación. Complementa los controles de apertura de T-ADV-0047 y de entrega de T-ADV-0045.

## Criterios de aceptación

- [ ] **CA-M-1** Identificar la raíz real, rama de integración configurada, upstream, base prevista, etiqueta aplicable y diferencias de commits. Distinguir al día, adelantada, atrasada, divergente y estado remoto desconocido. Una referencia local antigua no acredita el remoto.
- [ ] **CA-M-2** Comprobar al iniciar, retomar, confirmar e integrar. Si la base cambió durante un paso, detener la operación afectada, preservar las ediciones e indicar cómo reconciliar y volver a verificar.
- [ ] **CA-M-3** Separar trabajos locales autorizados sin conexión de operaciones que necesitan acreditar la vigencia remota. No ejecutar pull, rebase, cambio de rama, reset ni publicación para resolver la discrepancia por cuenta propia.
- [ ] **CA-M-4** Probar con un remoto Git local, ramas divergentes, upstream ausente, un main renombrado, un hotfix y un cambio concurrente de HEAD. El diagnóstico debe identificar exactamente qué referencia falta o ha cambiado.

## Revisión personal de Iván

Pendiente antes de planificar. Acordar qué acciones pueden continuar sin acceso al remoto y cómo distinguir una base local aceptada.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
