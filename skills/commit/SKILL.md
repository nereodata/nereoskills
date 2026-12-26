---
name: commit
description: Genera y ejecuta un commit semántico a partir de los cambios detectados
inputs:
  - msg: (Opcional) Mensaje personalizado
outputs:
  - commit_sha: SHA del commit generado
---

# Skill: Commit Inteligente (/commit)

Agrupa y registra cambios de forma funcional y estructurada.

## 📋 Pasos

### 1. Validar
- Para cambios de desarrollo en la copia principal, ejecuta `adevv comprobar` y, si hay una ficha concreta, `adevv comprobar <ID>`. Si falla, detén el commit, conserva las ediciones e indica el motivo. Las altas y aperturas siguen su propia validación.

### 2. Agrupar y redactar
- Cambios por funcionalidad/componente.
- **Mensaje**: `<type>(<scope>): [ID] - <subject>`
  - Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `style`, `perf`.
  - Scope: `plan`, `config`, `api`, `ui`, `backend`, paquete.
  - ID: Tarea/bug (ej. T-APX-0001).
  - Body: Descripción técnica + refs (ej. Ref: T-APX-0001, RF-204).

### 3. Ejecutar
- En uso interactivo, tras validar, crea el commit local sin pedir aprobación. Incluye solo los archivos de la entrega, respeta los cambios ajenos incluso si están preparados y verifica el commit. Comunica la rama y el hash.
- En modo orquestado deja las ediciones sin preparar para que el motor haga el commit local.
- Ejecuta `git push` solo con autorización expresa para ese envío al remoto. Si el usuario ya la dio, no vuelvas a pedirla. Abrir o cerrar una versión, etiquetar y publicar conservan sus propios controles.
