---
id: T-ADV-0066
title: "Control ágil de carpeta, versión y cierre"
type: tools
weight: 100
dificultad: media
version: "v1.5.1"
depende_de: []
origen: "Decisión de Iván del 25 de diciembre de 2026: reconstrucción simplificada desde 1.4.0"
created_at: 2026-12-25
updated_at: 2026-12-26
status: completed
---

# T-ADV-0066 · Control ágil de carpeta, versión y cierre

## Objetivo
Garantizar un desarrollo autónomo, secuencial y ágil en una única carpeta principal del proyecto, una única rama de versión activa y una única copia local de trabajo. Los agentes se turnan sobre ella; GitHub conserva el repositorio y sus versiones, no coordina desarrolladores distribuidos.

## Alcance
No se admite desarrollo distribuido, ejecución paralela en otras copias ni ramas por tarea como flujo de esta versión. Si el usuario pide una excepción, se detiene la operación excepcional hasta que decida expresamente cómo proceder; no se diseña ni implementa ahora un mecanismo para coordinarla. No inventar un sistema de reconciliación de otros worktrees, ramas, índices o historiales de Git, ni de detección de combinaciones de cambios concurrentes. El trabajo histórico disperso se investiga puntualmente ante una incidencia o petición, fuera del flujo ordinario. La colaboración distribuida tendrá su propio diseño cuando se solicite.

## Criterios de aceptación
- [x] **CA-M-1** Antes de iniciar o retomar un trabajo, comprobar que la carpeta es la principal, la rama corresponde a la versión activa declarada y la ficha pertenece a esa versión. Ante una discrepancia, no ejecutar esa operación y explicar brevemente el motivo. Los agentes comparten el mismo contexto local de trabajo.
- [x] **CA-M-2** Utilizar el inventario de fichas de esa copia principal. Detectar una copia parcial o fichas conocidas del inventario ausentes u ocultas; no borrar, ocultar ni reasignar pendientes para continuar. Antes de abrir/cerrar una versión, comprobar que no quedan pendientes de la versión que se cierra ni de versiones anteriores sin decisión explícita. Las fichas futuras permanecen en espera. No reconstruir otros inventarios ni recorrer ramas e historiales para inferir trabajo hipotético.
- [x] **CA-M-3** Reutilizar las comprobaciones comunes y los mecanismos existentes de 1.4.0 en el orquestador, las órdenes individuales y la comprobación de cambios locales realizados fuera de Adevv cuando proceda. No introducir una nueva arquitectura de auditoría o coordinación distribuida ni ampliar el flujo de publicación. Mantener el trabajo secuencial y los controles ligeros.
- [x] **CA-M-4** Verificar casos representativos del flujo soportado: trabajo ordinario correcto, carpeta/rama/versión/ficha incorrecta, inventario local parcial y cierre con pendientes. Comparar el coste con 1.4.0 en condiciones equivalentes; preservar la agilidad de las operaciones y pruebas habituales. La revisión debe evaluar el cumplimiento de estos criterios y la proporcionalidad del diseño; no bloquear por escenarios de colaboración distribuida que quedan expresamente fuera de alcance.

## Resolución y verificación · 2026-12-26

Artemisa unificó la comprobación de la carpeta principal, la rama, la versión y las fichas para el bucle, las órdenes individuales y el cierre. Las altas se numeran en la copia local. El control de inventario detecta fichas ausentes u ocultas mediante el índice y el árbol de HEAD. Los pendientes anteriores impiden avanzar de versión y las fichas futuras esperan. Se documentó `adevv comprobar` para revisar también cambios realizados fuera del bucle.

Verificación con `adevv orquestar --verificar` en Windows y Python 3.12. La suite pasó con 226 pruebas descubiertas en 13,45 s frente a 214 en 14,34 s en la etiqueta `v1.4.0`. Ambas ejecuciones omitieron las dos pruebas exclusivas de POSIX. Sobre el mismo inventario y rama, ambos selectores eligieron esta ficha. La mediana de 11 consultas a `estado()` tras calentamiento fue de 121,37 ms frente a 125,55 ms en 1.4.0. Son mediciones locales. Pasaron también Ruff (formato y lint de los 13 archivos Python modificados) y la limpieza de instrucciones distribuibles.

## Correcciones tras la revisión de Hades · 2026-12-26

Artemisa reprodujo y corrigió los tres hallazgos del [dictamen](../../review/code_reviews/T-ADV-0066-code-review.md). El inventario contrasta las carpetas con la configuración de HEAD incluso al volver a las rutas predeterminadas. Una respuesta por ID de pregunta o de ficha valida la pertenencia antes de consumirla y solo confirma la ficha reactivada. Los reintentos comprueban también la versión solicitada y conservan las ediciones si deja de coincidir. La apertura desde `main` mantiene su propio control.

Las tres regresiones fallaron antes de la corrección y pasaron después. Con `adevv orquestar --verificar` pasaron Ruff, la limpieza de instrucciones y la suite completa en 14,08 s (229 pruebas descubiertas, 2 omitidas por requerir POSIX). En la nueva medición sobre la misma copia, la mediana de 11 consultas a `estado()` fue de 183,88 ms frente a 130,64 ms en 1.4.0. El control de rutas añade una lectura de `HEAD:task_config.yaml` por inventario.
