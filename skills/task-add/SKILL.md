---
name: task-add
description: Añade una nueva tarea al backlog del producto siguiendo estándares de Issue-as-Code v3.0
inputs:
  - title: Título de la tarea
  - parent_id: (Opcional) ID de la tarea maestra si es de componente
outputs:
  - task_id: ID de la tarea generada
  - branch: Rama activa donde se registró
  - commit: Hash del commit verificado
---

# Skill: Añadir Tarea al Backlog (/task-add)

Crea y registra una nueva tarea de backlog siguiendo el formato Issue-as-Code v3.0. El alta se completa con un commit en la rama activa, desde la carpeta principal. Una ficha puede asignarse a una versión futura sin abrirla. Si el usuario también pide abrirla, aplica /start-version y comprueba el cierre de la anterior antes de cambiar de rama. Usa un worktree solo por petición explícita de desarrollo paralelo.

## 🎯 Qué es una Tarea Padre

Una **tarea padre representa una única capacidad, mejora o cambio que un usuario percibe como valioso por sí mismo** — la unidad mínima entregable. **Prueba rápida:** si describes el resultado con "permite X **y además** Y", probablemente sean varias tareas padre, no una. Agrupar por afinidad ("todo el login") es una épica difusa; cuando dudes, separa.

**Tareas hijas**: solo si la maestra necesita descomponerse en bloques que conviene tratar por separado: por componente afectado (un cambio de 3 componentes con un solo valor de usuario → una padre + 3 hijas), o por objetivo interno, sin valor propio para el usuario pero aislable (p. ej. una migración o un refactor previo). Si no, la maestra lleva directamente sus criterios técnicos y no tiene hijas.

## 📋 Pasos de la Skill

### 1. Clasificación e Identificación de Destino
- **Master**: Si representa una capacidad o valor del usuario final.
  - Ruta: `docs/plan/tasks/` (según `task_config.yaml`).
  - ID: `T-[PRJ]-XXXX` (autoincremental).
- **Hija** (solo si hay que descomponer): un bloque de la maestra, por componente o por objetivo interno.
  - Ruta: Definida en `task_config.yaml` para el componente (service, app o package).
  - ID: `T-[PRJ]-[COMP]-XXXX` (autoincremental). Debe vincularse a su Master (`parent_id`).

### 2. Inicialización de Metadatos
- `status: backlog` (por defecto) o `planned` (si se especifica versión).
- `depende_de`: IDs de las tareas maestras cuyo resultado necesita esta para poder hacerse (código, contenido o datos que usa); `[]` si ninguna. Solo dependencias reales, no orden preferido: el orden lo da `weight`.
- `origen`: (Opcional) de dónde viene la tarea, p. ej. `P-03 (v0.2-producto.md)` si sale de una revisión de producto.
- `version`: Vacío por defecto, o detectado automáticamente de la rama `release/vX.Y` (ej: `"vX.Y.0"`).
- `dificultad`: `sencilla | media | dificil` (por defecto `media`). Criterio conciso de asignación:
  - `sencilla`: contenido declarativo, documentación, configuración o cambio mecánico localizado.
  - `media`: funcionalidad o corrección estándar en uno o pocos módulos.
  - `dificil`: algoritmos complejos, concurrencia, seguridad crítica o cambio transversal multi-componente.
  Si una tarea preexistente no declara `dificultad`, se trata por defecto como `media`.
- `perfil`: (Opcional, solo lo fija una persona) arnés, modelo y esfuerzo con que se ejecuta esta tarea, en lugar del perfil por dificultad. Perfil único, para el rol que ejecuta el paso (Artemisa en `task-dev` y `bug-fix`): `perfil: {harness: claude, model: claude-opus-5-5, effort: high}`. Por rol, para fijar también la revisión, la especificación o la documentación de esta tarea: `perfil: {artemisa: {...}, hades: {...}, atenea: {...}}`. Lo que falte se toma del perfil por dificultad. Con `estricto: true` no se cambia de modelo: se espera la cuota y, si el arnés no existe o no avanza, se bloquea. Sin el campo manda `orchestration.json`. Un `perfil` inválido (arnés, esfuerzo o rol desconocidos) para el bucle con el error.
- Establecer fechas `created_at` y `updated_at`.

### 3. Plantillas de Archivos
Redacta el Markdown como borrador temporal fuera del árbol de trabajo. Omite `id` del frontmatter y usa `{{ID}}` en el encabezado si necesita mostrar el ID. Conserva los demás campos de la plantilla:

**Para Tarea Maestra (Master):**
```markdown
---
title: "Título descriptivo"
type: funcional | despliegue | diseño | tools | infra
weight: [integer]
dificultad: sencilla | media | dificil
# perfil: {harness: claude, model: claude-opus-5-5, effort: high}  (opcional, solo una persona)
version: ""
status: backlog
depende_de: []
created_at: YYYY-MM-DD
updated_at: YYYY-MM-DD
---

# {{ID}}: [Título]

## 🎯 Objetivo de Negocio
[Descripción del valor de negocio]

## 📋 Criterios de Aceptación (Nivel Máster)
- [ ] **CA-M-1:** [Criterio]

## 🛠 Tareas Hijas (solo si hay descomposición)
- [T-[PRJ]-[COMP]-XXXX: Título]
```

**Para Tarea Hija:**
```markdown
---
title: "Título técnico"
type: feature | enhancement | refactor | technical-debt
parent_id: T-[PRJ]-XXXX
weight: [integer]
dificultad: sencilla | media | dificil
version: ""
status: backlog
created_at: YYYY-MM-DD
updated_at: YYYY-MM-DD
---

# {{ID}}: [Título]

## 🔗 Tarea Maestra
- [T-[PRJ]-XXXX: Título Maestros](docs/plan/tasks/T-[PRJ]-XXXX.md)

## 🎯 Objetivo Técnico
[Descripción técnica]

## 📋 Criterios de Aceptación (BDD)
- [ ] **CA-1:** Escenario: [Descripción]
```

### 4. Registro en Git

- Ejecuta `adevv alta tarea --ficha RUTA_BORRADOR` desde el proyecto. Para una hija añade `--componente COMP --carpeta RUTA_CONFIGURADA` y declara `parent_id` en el borrador. Añade un `--adjunto RUTA` por cada archivo nuevo que deba viajar con la ficha. El comando los copia a `assets/<ID>/` junto a la ficha e incluye los enlaces.
- Si la ficha pertenece a una versión concreta, declárala en el borrador y usa `status: planned`. Para dejarla en backlog en cualquier rama, declara `version: ""` y `status: backlog`. Si omites la versión, el comando la infiere de la rama release/hotfix activa.
- El comando asigna el ID bajo un bloqueo compartido por los worktrees y verifica el commit de la ficha y sus adjuntos. Comunica el ID, la rama y el hash que devuelve. Si falla, comunica el error y conserva el borrador para reintentar. Usa este comando para todas las altas, incluidas las creadas desde otras skills.
