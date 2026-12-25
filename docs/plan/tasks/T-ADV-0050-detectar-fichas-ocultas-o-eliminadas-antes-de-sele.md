---
id: T-ADV-0050
title: "Detectar fichas ocultas o eliminadas antes de seleccionar trabajo"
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

# T-ADV-0050 · Detectar fichas ocultas o eliminadas antes de seleccionar trabajo

## Objetivo

Impedir que una copia parcial cambie el orden de las versiones. En Aprexx se ocultaron 96 rutas y la misma base pasó de proponer 1.4 a proponer 1.8.

## Criterios de aceptación

- [ ] **CA-M-1** Contrastar las rutas configuradas de tareas y bugs, incluidas las de componentes, con el árbol confirmado, el índice y el disco. Distinguir exclusiones parciales, skip-worktree, borrados, altas sin commit y cambios de rutas de configuración.
- [ ] **CA-M-2** Detectar también reducciones respecto al último inventario aceptado o a la base de integración disponible. Dar cuenta de traslados legítimos, cambios de nombre y bajas justificadas. Indicar si no existe referencia fiable.
- [ ] **CA-M-3** Detener selección, apertura, desarrollo dirigido y cierre si faltan fichas necesarias o no puede acreditarse la vista completa. Mostrar rutas, versiones, número y origen del problema. Permitir diagnóstico y reparación explícita sin restaurar archivos automáticamente.
- [ ] **CA-M-4** Probar un repositorio sintético con pendientes de 1.4, lote de 1.8 y una dependencia de 2.0. Al ocultar simultáneamente origen y destino, el motor debe detectar la pérdida antes de invocar agentes. Una exclusión ajena al proceso no impide trabajar.

## Revisión personal de Iván

Pendiente antes de planificar. Determinar qué referencia acepta el equipo para declarar completo un clon nuevo o sin remoto.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
