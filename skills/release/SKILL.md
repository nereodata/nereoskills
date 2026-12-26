---
name: release
description: Gestión de lanzamientos y etiquetado de versiones (Release Management)
---

# Skill: Gestión de Lanzamientos (/release)

Formaliza el cierre de una versión del proyecto y su etiquetado.

Ejecuta el cierre en la carpeta principal del repositorio.

Antes de cerrar y publicar ejecuta `adevv orquestar --aprobacion vX.Y.Z "cerrar y publicar"`. Añade `--decision sí` solo si el usuario ya autorizó expresamente ambas acciones para esa versión. Si falta la decisión, comunica la solicitud en el chat de origen y sigue /orquestar. Una respuesta en ese chat o Telegram es suficiente. Espera al código 0 de la consulta y comprueba si el cierre ya se ejecutó por Telegram. Si el mandato solo cubre un cierre local, limita la acción y su solicitud a ese alcance y omite la publicación.

## 📋 Pasos de la Skill

### 1. Pre-Release (Validación)
- **Revisión documental primero.** Ejecuta `adevv orquestar` en la rama de la versión para revisar los manuales, tutoriales y guías que pueda afectar el cambio, incluidos los que no aparecen en el diff. Si se detectan correcciones, el motor crea las tareas de la misma versión y las resuelve antes de continuar el cierre.
- **Rama**: `release/vX.Y` o `hotfix/vX.Y.Z` → coincide con `task_config.yaml::project.version`.
- **Backlog**: Tareas cerradas (ver `adevv release completitud` si necesario).
- Ejecutar `adevv comprobar` y `adevv fichas-pendientes vX.Y.Z` desde la rama que se va a cerrar. Si fallan, detener el cierre e indicar el motivo. Conservar los pendientes de esta versión y de las anteriores hasta que se resuelvan o se decida expresamente su destino.
- **Manifiestos**: Versiones alineadas (`adevv release manifiestos`).
- **Changelog**: Sección de versión presente; generar si falta (`adevv release changelog`).
- **CI Preflight**: Ejecutar comandos en `task_config.yaml::release.preflight`.

### 2. Ejecución del Bump
- Comprobar que la versión coincide con la aprobada.
- Crear commit `chore(release): vX.Y.Z` con los archivos actualizados.
- Cerrar la tarea de release en el backlog.

### 3. Merge y etiquetado de la publicación aprobada
- Desde la rama `release/vX.Y` o `hotfix/vX.Y.Z`, usar la misma implementación que `/cerrar`:
  ```bash
  python -c "from pathlib import Path; from adevv.release_tools import publicar_version; publicar_version(Path.cwd(), 'vX.Y.Z')"
  ```
- Antes de integrar y de nuevo sobre el árbol integrado, la función exige una revisión documental vigente y un dictamen de arquitectura válido que cubra la última reparación de la suite. Si falta alguna revisión o hay un rechazo, reanuda `adevv orquestar` en la rama de la versión.
- La función valida manifiestos, changelog y etiquetas, y prepara el merge en la carpeta principal. Evalúa `release.preflight` sobre el árbol integrado y reutiliza evidencias del mismo producto. Publica `main` y la etiqueta anotada mediante un único push atómico. Ante un fallo previo al push, vuelve a la rama original si el árbol sigue limpio. Si el preflight deja ediciones, las conserva e indica cómo revisar el estado.
- Tras éxito queda en `main`. Eliminar la rama release cerrada con `git branch -d release/vX.Y`.

### 4. Verificación Post-Tag
- Vigilar compilación/CI: `gh run watch` u observar panel.
- Comprobar publicación: `gh release view vX.Y.Z` y comprobar assets.
- Ejecutar smoke tests manuales del producto.

### 5. Rescate (En caso de error menor antes de distribuir)
**Condición crítica:** Solo mover un tag si nadie ha descargado el artefacto. Verificar con:
```bash
gh release view vX.Y.Z --json downloadCount -q '.downloadCount'
```
Si `downloadCount > 0`, **NO mover el tag**: lanzar una versión canónica `vX.Y.(Z+1)` en su lugar.

Si `downloadCount == 0` y falla el CI al instante:
1. `git checkout -b hotfix/vX.Y.Z-ci-fix main`
2. Aplicar fix, commitear y mergear a `main`.
3. Mover tag: `git tag -fa vX.Y.Z -m "Release vX.Y.Z"`
4. Push: `git push origin main && git push origin vX.Y.Z --force`
