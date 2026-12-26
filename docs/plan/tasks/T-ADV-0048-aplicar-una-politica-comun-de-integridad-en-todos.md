---
id: T-ADV-0048
title: "Aplicar una política común de integridad en todos los modos de Adevv"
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

# T-ADV-0048 · Aplicar una política común de integridad en todos los modos de Adevv

## Objetivo

Dar al agente autonomía técnica dentro del proceso. En la instalación examinada, la política local sustituye la base y el mandato de un rol directo se construye por separado. Un bloqueo de planificación debe conservarse y explicarse aunque se cambie de agente.

## Criterios de aceptación

- [ ] **CA-M-1** Definir una política común en una única fuente distribuida con el motor. Prohíbe ocultar fichas, fingir cierres, manipular estados, debilitar controles o elegir otra vía para sortear un bloqueo.
- [ ] **CA-M-2** Componer las reglas comunes con PROJECT.md o execution.policy. Una política local puede concretar o reforzar los mínimos. Ante incompatibilidad identificable se muestra la regla y su origen antes de actuar.
- [ ] **CA-M-3** Incluir la misma revisión de la política en el bucle, los roles directos, las revisiones, las reservas y las reanudaciones. Registrar qué reglas y versión recibió cada ejecución.
- [ ] **CA-M-4** Distinguir en la documentación la instrucción enviada al modelo de las comprobaciones que realiza el motor. Mantener disponibles el diagnóstico y la corrección autorizada del problema.
- [ ] **CA-M-5** Probar con arneses simulados los casos sin política local, con sustitución local, con conflicto, cambio de modelo y llamada directa. Ningún camino omite los mínimos comunes.

## Revisión personal de Iván

Pendiente antes de planificar. Validar qué garantías son invariables y cuáles admiten una excepción humana acotada.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
