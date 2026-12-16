---
id: B-ADV-0059
title: "Codex aplica solo lectura en Windows al ignorar la configuración de usuario"
type: bug
weight: 5
dificultad: media
version: "v1.3.12"
status: completed
created_at: 2026-12-16
updated_at: 2026-12-16
depende_de: []
---

# B-ADV-0059 · Codex aplica solo lectura en Windows al ignorar la configuración de usuario

## Fallo

Aprexx informó de que Artemisa arrancó con Adevv 1.3.11 y terminó sin poder ejecutar comandos ni editar la ficha. En Windows, al ignorar la configuración de usuario, el lanzador pierde la selección del sandbox nativo. Codex CLI 0.167.0 registra `read-only` aunque reciba `--sandbox workspace-write`.

## Reproducción

1. En Windows, usar un repositorio temporal y un `CODEX_HOME` aislado con `windows.sandbox = "elevated"`.
2. Lanzar el comando de desarrollo de Adevv con `--ignore-user-config` y un proveedor simulado. Inspeccionar `turn_context.sandbox_policy` en la sesión.
3. Repetir indicando `-c windows.sandbox="elevated"` en el comando.

## Evidencia y criterio de aceptación

La primera ejecución registra `read-only` y la segunda `workspace-write`. La corrección debe conservar la escritura del proyecto al iniciar y reanudar, con red desactivada, sin aprobaciones y sin cargar la configuración personal. El lector de Telegram debe seguir en solo lectura y los demás sistemas deben conservar sus opciones.

## Resolución y verificación

El lanzador de Codex en Windows selecciona explícitamente el sandbox nativo `elevated` al iniciar y reanudar. Conserva `--ignore-user-config` y las restricciones del proyecto. El lector de Telegram mantiene su propia plantilla de solo lectura.

La regresión con Codex CLI 0.167.0, un repositorio temporal y un proveedor simulado falló antes del arreglo. Tras el cambio, ambos turnos registraron `workspace-write`, red desactivada y aprobaciones en `never`. Pasaron las 195 pruebas de la suite, Ruff y `git diff --check`. La [revisión independiente](../../review/code_reviews/B-ADV-0059-code-review.md) aprobó la corrección.
