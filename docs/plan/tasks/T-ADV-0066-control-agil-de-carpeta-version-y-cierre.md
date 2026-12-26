---
id: T-ADV-0066
title: "Control ágil de carpeta, versión y cierre"
type: tools
weight: 100
dificultad: media
version: "v1.5.0"
status: planned
depende_de: []
origen: "Decisión de Iván del 25 de diciembre de 2026: reconstrucción simplificada desde 1.4.0"
created_at: 2026-12-25
updated_at: 2026-12-26
---

# T-ADV-0066 · Control ágil de carpeta, versión y cierre

## Objetivo
Garantizar un desarrollo autónomo, secuencial y ágil en una única carpeta principal del proyecto, una única rama de versión activa y una única copia local de trabajo. Los agentes se turnan sobre ella; GitHub conserva el repositorio y sus versiones, no coordina desarrolladores distribuidos.

## Alcance
No se admite desarrollo distribuido, ejecución paralela en otras copias ni ramas por tarea como flujo de esta versión. Si el usuario pide una excepción, se detiene la operación excepcional hasta que decida expresamente cómo proceder; no se diseña ni implementa ahora un mecanismo para coordinarla. No inventar un sistema de reconciliación de otros worktrees, ramas, índices o historiales de Git, ni de detección de combinaciones de cambios concurrentes. El trabajo histórico disperso se investiga puntualmente ante una incidencia o petición, fuera del flujo ordinario. La colaboración distribuida tendrá su propio diseño cuando se solicite.

## Criterios de aceptación
- [ ] **CA-M-1** Antes de iniciar o retomar un trabajo, comprobar que la carpeta es la principal, la rama corresponde a la versión activa declarada y la ficha pertenece a esa versión. Ante una discrepancia, no ejecutar esa operación y explicar brevemente el motivo. Los agentes comparten el mismo contexto local de trabajo.
- [ ] **CA-M-2** Utilizar el inventario de fichas de esa copia principal. Detectar una copia parcial o fichas conocidas del inventario ausentes u ocultas; no borrar, ocultar ni reasignar pendientes para continuar. Antes de abrir/cerrar una versión, comprobar que no quedan pendientes de la versión que se cierra ni de versiones anteriores sin decisión explícita. Las fichas futuras permanecen en espera. No reconstruir otros inventarios ni recorrer ramas e historiales para inferir trabajo hipotético.
- [ ] **CA-M-3** Reutilizar las comprobaciones comunes y los mecanismos existentes de 1.4.0 en el orquestador, las órdenes individuales y la comprobación de cambios locales realizados fuera de Adevv cuando proceda. No introducir una nueva arquitectura de auditoría o coordinación distribuida ni ampliar el flujo de publicación. Mantener el trabajo secuencial y los controles ligeros.
- [ ] **CA-M-4** Verificar casos representativos del flujo soportado: trabajo ordinario correcto, carpeta/rama/versión/ficha incorrecta, inventario local parcial y cierre con pendientes. Comparar el coste con 1.4.0 en condiciones equivalentes; preservar la agilidad de las operaciones y pruebas habituales. La revisión debe evaluar el cumplimiento de estos criterios y la proporcionalidad del diseño; no bloquear por escenarios de colaboración distribuida que quedan expresamente fuera de alcance.
