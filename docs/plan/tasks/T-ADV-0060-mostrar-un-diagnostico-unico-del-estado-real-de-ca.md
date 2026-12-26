---
id: T-ADV-0060
title: "Mostrar un diagnóstico único del estado real de cada proyecto"
type: tools
weight: 40
dificultad: media
version: ""
status: superseded
depende_de: [T-ADV-0049, T-ADV-0050, T-ADV-0051, T-ADV-0052, T-ADV-0055]
origen: "Auditoría de Aprexx del 18 de diciembre de 2026 y petición de Iván sobre la integridad del proceso"
created_at: 2026-12-18
updated_at: 2026-12-18
---

# T-ADV-0060 · Mostrar un diagnóstico único del estado real de cada proyecto

## Objetivo

Dar al responsable una respuesta fiable a qué versión está activa, dónde está el trabajo y qué impide avanzar. Hacer visibles las discrepancias aunque estén desactivadas las notificaciones.

## Criterios de aceptación

- [ ] **CA-M-1** Ofrecer una consulta de solo lectura, por ejemplo `adevv diagnostico`, con salida humana y estructurada. Mostrar copia, rama, base, versión activa del motor, reglas instaladas, versión del producto y última entrega acreditada.
- [ ] **CA-M-2** Reutilizar los controles comunes para resumir worktrees, divergencias, tareas históricas, exclusiones, bloqueos, revisiones y configuración desactualizada. Detectar identificadores repetidos, hijos sin padre válido y dependencias incoherentes sin colapsar fichas con idéntico ID.
- [ ] **CA-M-3** Explicar por hallazgo su gravedad, evidencia, responsable sugerido y acción de recuperación. Mostrar el resumen en inicio, estado, traspaso y cierre. Distinguir datos desconocidos de una comprobación superada.
- [ ] **CA-M-4** Probar sin red y con avisos externos desactivados una rama 1.10, instrucciones ancladas en 1.8 y pendientes de 1.4. No modificar Git, perfiles globales, ficheros ni versiones al consultar.

## Revisión personal de Iván

Pendiente antes de planificar. Seleccionar el resumen mínimo que se mostrará siempre y los detalles que quedarán bajo demanda.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
