---
id: T-ADV-0055
title: "Conciliar versiones y trabajo pendiente antes de abrir o cerrar una entrega"
type: tools
weight: 15
dificultad: dificil
version: ""
status: superseded
depende_de: [T-ADV-0050, T-ADV-0052]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0055 · Conciliar versiones y trabajo pendiente antes de abrir o cerrar una entrega

## Objetivo

Ampliar T-ADV-0047 para detectar deuda de versiones anteriores incluso si desapareció la rama original. Evitar que una entrega interna se confunda con una publicada o que el motor intente retroceder.

## Criterios de aceptación

- [ ] **CA-M-1** Cruzar rama, versión declarada, manifiestos, plan, historial de entregas, etiquetas, fichas maestras e hijas y trabajo pendiente de integrar. Diferenciar versión propuesta, activa, cerrada internamente, validada y publicada según evidencia.
- [ ] **CA-M-2** Detectar una versión antigua abierta, un retroceso, un salto sin explicación o varias entregas activas incompatibles. Indicar qué se debe conciliar antes de modificar manifiestos o integrar. Permitir planificar futuras versiones sin abrirlas.
- [ ] **CA-M-3** Reconocer un salto justificado por absorción de alcance, un cierre interno y un hotfix según su política. No inventar etiquetas, publicaciones ni cierres históricos. Compartir la misma validación entre CLI, bucle y cierre.
- [ ] **CA-M-4** Reproducir con Git local el salto de 1.3.5 a 1.8 con 14 maestras y 4 hijas pendientes de 1.4. Desde 1.10 mostrar el conflicto sin proponer abrir 1.4. Verificar orden numérico 1.9, 1.10 y 1.11.

## Revisión personal de Iván

Pendiente antes de planificar. Determinar qué salvedades permiten seguir con un cierre interno y cuáles impiden iniciar la siguiente entrega.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
