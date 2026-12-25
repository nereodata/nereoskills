---
id: T-ADV-0063
title: "Verificar en CI los cambios realizados fuera del flujo de Adevv"
type: tools
weight: 15
dificultad: dificil
version: ""
status: superseded
depende_de: [T-ADV-0050, T-ADV-0055, T-ADV-0058, T-ADV-0059, T-ADV-0062]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0063 · Verificar en CI los cambios realizados fuera del flujo de Adevv

## Objetivo

Evitar que un commit directo o una sesión ajena al orquestador pueda integrarse o publicarse sin controles equivalentes. Las instrucciones del agente y los hooks locales pueden omitirse.

## Criterios de aceptación

- [ ] **CA-M-1** Proporcionar una comprobación no interactiva y reproducible para repositorios consumidores. Evaluar desde una base y una versión de Adevv confiables el cambio que se integrará, las fichas afectadas, revisiones, excepciones y coherencia de versión.
- [ ] **CA-M-2** Detectar trabajo de producto sin trazabilidad, cambios directos de estado y controles retirados por el propio cambio. Reconocer altas de backlog y otros cambios legítimamente exentos sin exigir revisiones ficticias.
- [ ] **CA-M-3** Entregar una plantilla de CI, instrucciones de protección de ramas y etiquetas y comprobación previa a la publicación. Informar si la protección externa falta o se desconoce. No configurar remotos sin autorización ni presentar un hook local como garantía suficiente.
- [ ] **CA-M-4** Probar en copias y remotos simulados un commit directo sin revisión, un merge que cambia el resultado, una alteración del workflow y un cambio válido. Si la comprobación obligatoria no puede ejecutarse, evitar un resultado de éxito.

## Revisión personal de Iván

Pendiente antes de planificar. Elegir ramas, etiquetas y operaciones que exigirán la comprobación externa, incluido el tratamiento de emergencias.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
