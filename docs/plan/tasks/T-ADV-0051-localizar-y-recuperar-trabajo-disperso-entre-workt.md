---
id: T-ADV-0051
title: "Localizar y recuperar trabajo disperso entre worktrees y ramas"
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

# T-ADV-0051 · Localizar y recuperar trabajo disperso entre worktrees y ramas

## Objetivo

Permitir que al volver a un proyecto se sepa dónde quedó cada cambio y qué falta por integrar. Ampliar el alcance de `fichas-pendientes` a código, revisiones y estados sin commit.

## Criterios de aceptación

- [ ] **CA-M-1** Inventariar la carpeta principal, worktrees registrados, ramas locales y referencias de ejecuciones conocidas. Para cada uno mostrar ruta, rama o HEAD separado, base, versión, fichas, cambios locales y commits sin integrar. Identificar clones independientes solo si constan en el registro o se suministran expresamente.
- [ ] **CA-M-2** Distinguir rutas desaparecidas, inaccesibles, movidas, bloqueadas o pendientes de limpieza. Identificar el último commit recuperable y advertir si no se puede acreditar la existencia de ediciones sin commit.
- [ ] **CA-M-3** Ofrecer una recuperación guiada con previsualización, preservación de cambios y verificación de integración. Nunca limpiar, podar referencias, sobrescribir ni borrar automáticamente. Requerir autorización específica para cualquier retirada.
- [ ] **CA-M-4** Probar con worktrees temporales, archivos sin seguimiento, cambios preparados, commits exclusivos y una ruta desaparecida. El inventario debe ser de solo lectura y conservar los datos aun tras un fallo de recuperación.

## Revisión personal de Iván

Pendiente antes de planificar. Decidir si una ruta perdida debe impedir todo desarrollo o solo las operaciones que puedan perder o duplicar ese trabajo.


## Sustitución del 25 de diciembre de 2026

Por decisión expresa de Iván, el plan anterior de integridad de 1.5 se sustituye por T-ADV-0066, T-ADV-0067 y T-ADV-0068. No se da por implementada esta ficha. Se conserva la antigua candidata en `archive/v1.5-descartada-20261225` para consulta histórica, sin reabrir sus trabajos.
