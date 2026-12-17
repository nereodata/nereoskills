---
id: T-ADV-0047
title: "Abrir y cerrar versiones desde la carpeta principal"
type: tools
weight: 100
dificultad: media
version: "v1.4.0"
status: completed
depende_de: []
created_at: 2026-12-17
updated_at: 2026-12-17
---

# T-ADV-0047 · Abrir y cerrar versiones desde la carpeta principal

## Objetivo

Alinear el alta de tareas, la apertura, el desarrollo y el cierre con el trabajo en la carpeta principal del repositorio.

## Criterios de aceptación

- [x] **CA-M-1** Al pedir una tarea en una nueva versión, se identifica la versión solicitada y se verifica el cierre de la anterior antes de abrir otra rama. Si quedó trabajo pendiente o falta integrar o etiquetar la versión previa en `main`, se informa del bloqueo y se espera a que el usuario autorice o complete ese cierre.
- [x] **CA-M-2** Las skills trabajan desde la carpeta principal. Solo una petición explícita de desarrollo paralelo permite crear un worktree y su uso se limita a ese desarrollo.
- [x] **CA-M-3** El motor detiene la apertura cuando detecta una versión anterior abierta. El flujo normal de publicación se ejecuta en la carpeta principal e integra y verifica la versión conservando el trabajo local ante un fallo.

## Resolución y verificación

Las skills de alta, apertura, desarrollo y release aplican la regla de la carpeta principal. El selector comprueba la rama anterior y el árbol de su etiqueta cuando queden cambios fuera de `main`. El publicador verifica la integración en la carpeta principal y recupera la rama inicial si un preflight fallido dejó el árbol limpio.

Pasaron la suite de 211 pruebas y las cinco regresiones focalizadas, incluidas la apertura con una rama anterior aún pendiente y la publicación directa en un remoto local. La [revisión independiente](../../review/code_reviews/T-ADV-0047-code-review.md) quedó aprobada.
