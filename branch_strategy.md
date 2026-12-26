# Estrategia de Ramas y Ciclo de Desarrollo

Esta documentación establece el marco de trabajo para el flujo de código, asegurando un ciclo de despliegue estable mediante entregas incrementales semánticas (x.y.z) adaptadas a un desarrollador/fase Post-MVP.

## 1. Nomenclatura y Gestión de Releases (SemVer Adaptado)

El ciclo de desarrollo está regido por el versionado semántico estricto de lanzamientos (formato `vX.Y.Z`), mediante el cual se determina el ritmo de los Bloques Funcionales y se clasifica la naturaleza de los cambios implementados:

*   **`X` (Major / Paradigma):** Cambios fundamentales en la arquitectura, grandes rediseños completos del sistema UI o restructuraciones del core que marcan un salto evolutivo en el producto.
*   **`Y` (Minor / Bloque Funcional):** Representa la entrega de un Bloque Funcional completo. Agrupa orgánicamente una o varias tareas terminadas (nuevas funcionalidades, mejoras y correcciones no urgentes) que se empujan a producción empacadas en una misma iteración.
*   **`Z` (Patch / Hotfix):** Soluciones a anomalías (bugs) urgentes que ocurren sobre código ya productivo. Conservan exactamente la misma funcionalidad, pero proporcionan estabilización urgente o correcciones técnicas.

## 2. El Modelo de Ramas (Version-Based Branching)

Se emplea un modelo de Trunk-Based Development adaptado donde las ramas se alinean directamente con las versiones planificadas, manteniendo una correspondencia 1:1 entre la rama de trabajo y la agrupación de tareas en el gestor de tareas.

*   **`main`**: Rama principal y permanente. Siempre debe ser estable, compilable y desplegable. Refleja la versión actual en producción. Los cambios de desarrollo entran mediante la integración de su rama.
*   **`release/vX.Y` (Bloque Funcional — avanza la `Y` Minor o `X` Major):**
    *   *Ejemplo:* `release/v1.2`, `release/v2.0`
    *   Representa el bloque funcional de la próxima versión. Se abre partiendo de `main` mediante la skill `/start-version`.
    *   Aquí se integran **todas** las tareas planificadas para esa versión: funcionalidades nuevas, mejoras y bugs no urgentes que pueden esperar al lanzamiento del bloque completo.
    *   La versión asignada a una ficha indica en qué rama `release/` se desarrolla. El alta se comitea en la rama activa, incluido `main` si es la rama desde la que se crea. Al integrar una rama, sus fichas llegan a `main` aunque estén asignadas a versiones futuras.
    *   Una vez verificado y probado el bloque completo, se hace merge hacia `main` y se etiqueta la Release (ej. `v1.2.0`) mediante la skill `/release`.
*   **`hotfix/vX.Y.Z` (Corrección urgente — avanza la `Z` Patch):**
    *   *Ejemplo:* `hotfix/v1.1.1`
    *   Se emplean para corregir bugs críticos detectados en una versión ya distribuida en producción que no pueden esperar al siguiente bloque funcional.
    *   Tras cerrar la versión anterior en `main`, abre la rama del parche en la carpeta principal. Comprueba que `project.version` corresponde al parche.
    *   Al terminar, integra el parche en `main` mediante `/release`.

## 3. Estrategia de Merge

La skill `/release` usa el publicador de Adevv desde la carpeta principal, en la rama de la versión. El motor prepara la integración a partir de `main` y usa `git merge --no-ff` tanto para versiones como para parches. Así conserva los commits de cada ficha y sus revisiones. Para consultar las entregas en orden usa `git log --first-parent main`.

Tras verificar el árbol integrado, el publicador envía `main` y la etiqueta anotada en un único push atómico. La publicación requiere autorización. Si falla la verificación previa, el motor vuelve a la rama original cuando el árbol está limpio. Si quedan ediciones, las conserva para que se puedan revisar.

## 4. Protección de `main`

La regla de integrar los cambios de desarrollo en `main` se refuerza a dos niveles:

1.  **Nivel Git (GitHub/GitLab):** Configurar branch protection en el repositorio remoto:
    *   Require pull request / merge request antes de merge.
    *   No permitir push directo (ni siquiera para admins en entorno productivo).
2.  **Nivel Skill:** La skill `/commit` comprueba la rama activa antes de confirmar cambios de desarrollo. Si detecta `main`, detiene la operación.

> En fase de desarrollo individual, el nivel Skill puede ser suficiente. La protección a nivel Git se recomienda activar cuando haya más de un contribuidor o cuando el proyecto tenga usuarios en producción.

## 5. Etiquetado y Mecanismo de Release

Las etiquetas (tags) se crean **exclusivamente** a través de la skill `/release`, que es el mecanismo oficial para:

*   Validar que la rama y la versión son coherentes.
*   Ejecutar revisiones de código y tests pre-release.
*   Actualizar el CHANGELOG.
*   Crear el tag anotado (`git tag -a vX.Y.Z`).
*   Guiar el merge hacia `main` y la limpieza de la rama.

**No se crean tags manualmente.** Esto garantiza que toda release pasa por el mismo proceso de validación.

## 6. Tareas Incompletas entre Versiones

Antes de abrir o cerrar una versión, resuelve los pendientes de las versiones anteriores. El cierre también requiere resolver los de la versión activa. Si se propone aplazar o descartar una ficha, conserva su asignación hasta que el usuario decida. Las fichas futuras permanecen en espera.

Los agentes trabajan por turnos sobre la misma copia principal. Si se solicita desarrollo en otra copia o rama por tarea, detén la operación excepcional hasta que el usuario indique cómo proceder.

## 7. Staging y Validación Pre-Producción

Este modelo **no incluye rama de staging** de forma intencional. La validación se realiza directamente en la rama `release/vX.Y` antes del merge a `main`:

*   El motor comprueba las revisiones requeridas, el informe documental y las pruebas de la versión antes de publicar.
*   La rama `release/` actúa como entorno de integración y validación.

**Cuándo reevaluar esta decisión:**
*   Cuando haya usuarios finales en producción con SLA de disponibilidad.
*   Cuando haya más de un contribuidor concurrente.
*   Cuando se requiera validación por parte de terceros (QA externo, cliente) antes del pase a producción.

En ese momento, considerar añadir una rama `staging` o un entorno de preview desplegado automáticamente desde `release/`.

## 8. Gestión de Submódulos (Carpeta `.agents`)

El uso del submódulo `.agents/` ha quedado obsoleto y reemplazado por la instalación global desacoplada de Adevv (`adevv instalar` y `adevv orquestar`).

Para migrar proyectos existentes que todavía utilizan el submódulo o retirar junctions locales de forma segura, consulta la [Guía de migración desde submódulo .agents en el README](README.md#--guía-de-migración-desde-submódulo-agents).

## 9. Resumen Visual del Flujo de Trabajo

```text
main (v1.1.0) ── tag: v1.1.0
  │
  ├─> /start-version v1.2
  │    Crea: release/v1.2 + bump manifiestos
  │      │
  │      ├─ T-[PRJ]-XXXX (feature A)
  │      ├─ T-[PRJ]-XXXX (feature B)
  │      ├─ B-[PRJ]-XXXX (bug no urgente, va con el bloque)
  │      └─ T-[PRJ]-XXXX (feature C)
  │
  │   (bloque completo y validado)
  │   /release → merge commit → main (tag v1.2.0)
  │
main (v1.2.0) ─────────> ¡Lanzamiento Oficial v1.2.0!
  │
  ├─> /start-version v1.3
  │     └─ ...
```
