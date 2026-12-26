---
id: T-ADV-0057
title: "Ejecutar un lote de fichas sin alterar la versión ni ocultar el backlog"
type: tools
weight: 30
dificultad: dificil
version: ""
status: superseded
depende_de: [T-ADV-0050]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0057 · Ejecutar un lote de fichas sin alterar la versión ni ocultar el backlog

## Objetivo

Dar una vía soportada para avanzar trabajo independiente durante un periodo desatendido. Agrupar tareas no debe cambiar la versión del producto ni esconder compromisos anteriores.

## Criterios de aceptación

- [ ] **CA-M-1** Permitir seleccionar por identificadores o criterio explícito, previsualizar la lista exacta y fijar una condición de parada. Mostrar dependencias, trabajo excluido y versiones afectadas antes de ejecutar.
- [ ] **CA-M-2** Resolver las dependencias contra todo el inventario. Si una ficha depende de otra excluida y pendiente, mantener el bloqueo y continuar solo con las independientes permitidas. No ampliar el lote automáticamente.
- [ ] **CA-M-3** Aplicar las mismas revisiones y comprobaciones del ciclo normal. Mantener versión, ramas, archivos de configuración y visibilidad del backlog. No abrir, cerrar, etiquetar ni publicar una entrega por terminar el lote.
- [ ] **CA-M-4** Probar un lote que atraviesa varias propuestas, con trabajo histórico abierto, un bloqueo externo, interrupción y reanudación. Al acabar, mostrar resultados, exclusiones y siguiente decisión sin lanzar la versión siguiente.

## Revisión personal de Iván

Pendiente antes de planificar. Validar la selección de trabajo independiente permitida cuando existan salvedades anteriores.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
