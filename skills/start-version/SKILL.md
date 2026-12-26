---
name: start-version
description: Inicializa un nuevo bloque funcional creando la rama release y actualizando versiones en todos los manifiestos
---

# Skill: Iniciar Versión (/start-version-workflow)

Esta skill formaliza la apertura de un nuevo bloque funcional (release), creando la rama de trabajo y sincronizando la versión target en todos los manifiestos del monorepo.

> **Modo orquestado** (invocada desde `/orquestar`): actualiza exclusivamente los manifiestos del paso 4 con la versión indicada. El motor crea la rama y confirma los cambios. Los demás pasos de Git corresponden al uso interactivo.

## Pasos de la Skill

### 1. Validación Previa
- Trabaja desde la carpeta principal del repositorio. Si se pide desarrollo paralelo en otra copia, detén esa operación hasta que el usuario decida cómo proceder.
- Verificar que la rama activa es `main`.
- Verificar que no hay cambios pendientes (staged, unstaged o untracked relevantes).
- Verificar que la versión anterior está cerrada, integrada y etiquetada en `main`. Los commits de planificación posteriores al tag pueden formar parte de la nueva rama.
- Si la versión anterior sigue abierta, indicar al usuario qué queda por cerrar y detener la apertura. Continuar cuando el usuario confirme el cierre o pida expresamente completarlo.

### 2. Determinación de la Versión Target
- Leer la versión actual de `task_config.yaml` → `project.version`.
- Usar la versión solicitada o la próxima versión del plan si el usuario pide la siguiente. Si no hay versión planificada, usar el siguiente incremento minor.
- Validar que el formato es `vX.Y` (sin patch, el patch siempre arranca en `.0`).
- Validar que la versión target es superior a la actual.
- Ejecutar `adevv comprobar --abrir vX.Y` desde `main`. Si falla, detener la apertura y comunicar el motivo. Conservar los pendientes de versiones anteriores hasta que se resuelvan o se decida expresamente su destino.
- Antes de abrir, ejecuta `adevv orquestar --aprobacion vX.Y abrir`. Si el usuario pidió explícitamente esa apertura, añade `--decision sí`. En otro caso muestra la solicitud en el chat de origen y acepta una sola respuesta por ese chat o Telegram según /orquestar. Continúa únicamente cuando la consulta devuelva 0. En modo orquestado ya lo comprueba el motor.

### 3. Creación de la Rama
- Crear la rama: `git checkout -b release/vX.Y`.
- Confirmar al usuario que se ha creado la rama.

### 4. Bump de Versión en Manifiestos
Actualizar la versión a `X.Y.0` (o `vX.Y.0` según el formato de cada fichero) en:

| Fichero | Campo | Formato |
|---------|-------|---------|
| `task_config.yaml` | `project.version` | `"vX.Y.0"` |
| `pyproject.toml` | `[project].version` | `"X.Y.0"` (sin `v`) |
| `app/package.json` | `version` | `"X.Y.0"` (sin `v`) |
| `services/orchestrator/pyproject.toml` | `[project].version` | `"X.Y.0"` (sin `v`) |
| `services/context/pyproject.toml` | `[project].version` | `"X.Y.0"` (sin `v`) |
| `packages/licensing/pyproject.toml` | `[project].version` | `"X.Y.0"` (sin `v`) |

**Importante**: Antes de editar, verificar que cada fichero existe. Si se detectan manifiestos adicionales con campo `version`, incluirlos.

### 5. Commit Inicial
- Stage de todos los ficheros modificados.
- Commit: `chore(release): start version vX.Y.0`
- **No hacer push**. Informar al usuario de que puede hacerlo cuando quiera.

### 6. Resumen
- Mostrar al usuario:
  - Rama creada: `release/vX.Y`
  - Versión anterior: `vA.B.C`
  - Versión nueva: `vX.Y.0`
  - Ficheros actualizados (lista)
  - Recordatorio: las tareas asignadas a `vX.Y` ya pueden trabajarse en esta rama.
